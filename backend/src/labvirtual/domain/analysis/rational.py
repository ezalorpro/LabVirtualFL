"""Aproximaciones racionales de retardo para análisis de raíces."""

from __future__ import annotations

import math
from numbers import Real

import numpy as np

from ..control import StateSpaceModel, TimeDomain, TransferFunctionPlant, to_transfer_function
from .errors import AnalysisValidationError


def validate_pade_order(order: object) -> int:
    if isinstance(order, bool) or not isinstance(order, int) or not (1 <= order <= 10):
        raise AnalysisValidationError(
            "El orden de Padé debe ser un entero entre 1 y 10.",
            code="orden_pade_invalido",
            context={"order": order},
        )
    return order


def pade_delay_polynomials(delay: float, order: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """Devuelve numerador y denominador de Padé [order/order] de ``e^{-delay s}``."""

    if isinstance(delay, bool) or not isinstance(delay, Real):
        raise AnalysisValidationError(
            "El retardo debe ser un número de segundos.",
            code="retardo_invalido",
        )
    value = float(delay)
    if not math.isfinite(value) or value < 0.0:
        raise AnalysisValidationError(
            "El retardo debe ser finito y no negativo.",
            code="retardo_invalido",
            context={"delay": delay},
        )
    validated_order = validate_pade_order(order)
    if value == 0.0:
        return np.asarray([1.0]), np.asarray([1.0])
    denominator_coefficients: list[float] = []
    numerator_coefficients: list[float] = []
    factorial = math.factorial
    for exponent in range(validated_order, -1, -1):
        coefficient = (
            factorial(2 * validated_order - exponent)
            * factorial(validated_order)
            / (
                factorial(2 * validated_order)
                * factorial(exponent)
                * factorial(validated_order - exponent)
            )
        )
        denominator_coefficients.append(coefficient * (value**exponent))
        numerator_coefficients.append(coefficient * ((-value) ** exponent))
    return np.asarray(numerator_coefficients), np.asarray(denominator_coefficients)


def rationalize_plant(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    pade_order: int = 4,
) -> TransferFunctionPlant:
    """Convierte la planta a función de transferencia racional con retardo incorporado.

    En dominio discreto el retardo de ``d`` muestras multiplica el denominador
    por ``z^d``. En dominio continuo el retardo se aproxima por Padé del orden
    indicado. La planta resultante tiene los campos de retardo a cero porque ya
    están incorporados en sus polinomios.
    """

    if not isinstance(plant, (TransferFunctionPlant, StateSpaceModel)):
        raise AnalysisValidationError(
            "La planta debe ser TransferFunctionPlant o StateSpaceModel.",
            code="representacion_no_soportada",
        )
    validated_order = validate_pade_order(pade_order)
    transfer = to_transfer_function(plant)
    numerator = np.asarray(transfer.numerator, dtype=np.float64)
    denominator = np.asarray(transfer.denominator, dtype=np.float64)
    if transfer.time_domain is TimeDomain.CONTINUOUS:
        if transfer.delay_samples != 0:
            raise AnalysisValidationError(
                "El retardo continuo se declara en segundos (delay_seconds).",
                code="retardo_continuo_no_soportado",
                context={"delay_samples": transfer.delay_samples},
            )
        if transfer.delay_seconds > 0.0:
            pade_numerator, pade_denominator = pade_delay_polynomials(
                transfer.delay_seconds,
                validated_order,
            )
            numerator = np.polymul(numerator, pade_numerator)
            denominator = np.polymul(denominator, pade_denominator)
        return TransferFunctionPlant(
            numerator=tuple(float(value) for value in numerator),
            denominator=tuple(float(value) for value in denominator),
            time_domain=TimeDomain.CONTINUOUS,
        )
    if transfer.delay_samples > 0:
        delay = transfer.delay_samples
        denominator = np.concatenate([denominator, np.zeros(delay, dtype=np.float64)])
    return TransferFunctionPlant(
        numerator=tuple(float(value) for value in numerator),
        denominator=tuple(float(value) for value in denominator),
        time_domain=TimeDomain.DISCRETE,
        sample_time=transfer.sample_time,
    )
