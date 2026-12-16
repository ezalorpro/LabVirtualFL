"""Realización de plantas lineales mediante python-control."""

from __future__ import annotations

import math

import control
import numpy as np

from labvirtual.domain.control import (
    DISCRETIZATION_METHODS,
    ControlValidationError,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
    validate_state_space_model,
    validate_transfer_function_plant,
)


def _matrix_tuple(matrix: np.ndarray, *, name: str) -> tuple[tuple[float, ...], ...]:
    array = np.asarray(matrix, dtype=np.float64)
    if array.ndim != 2:
        raise ControlValidationError(
            f"La matriz {name} de python-control no es bidimensional.",
            code="planta_invalida",
        )
    rows: list[tuple[float, ...]] = []
    for row in array:
        values = tuple(float(value) for value in row)
        if not all(math.isfinite(value) for value in values):
            raise ControlValidationError(
                f"La matriz {name} contiene valores no finitos.",
                code="planta_invalida",
            )
        rows.append(values)
    return tuple(rows)


def realize_plant(plant: TransferFunctionPlant | StateSpaceModel) -> StateSpaceModel:
    """Convierte una función de transferencia a espacio de estados o valida un modelo."""

    if isinstance(plant, StateSpaceModel):
        validate_state_space_model(plant)
        return plant
    if not isinstance(plant, TransferFunctionPlant):
        raise ControlValidationError(
            "La planta debe ser TransferFunctionPlant o StateSpaceModel.",
            code="planta_invalida",
        )
    validate_transfer_function_plant(plant)
    numerator = list(plant.numerator)
    denominator = list(plant.denominator)
    try:
        if plant.time_domain is TimeDomain.CONTINUOUS:
            system = control.tf2ss(numerator, denominator)
        else:
            transfer = control.tf(numerator, denominator, dt=plant.sample_time)
            system = control.ss(transfer)
    except Exception as exc:
        raise ControlValidationError(
            f"No se pudo convertir la función de transferencia: {exc}",
            code="planta_invalida",
            context={"time_domain": plant.time_domain.value},
        ) from exc
    return StateSpaceModel(
        A=_matrix_tuple(system.A, name="A"),
        B=_matrix_tuple(system.B, name="B"),
        C=_matrix_tuple(system.C, name="C"),
        D=_matrix_tuple(system.D, name="D"),
        time_domain=plant.time_domain,
        sample_time=plant.sample_time,
        delay_samples=plant.delay_samples,
        delay_seconds=plant.delay_seconds,
    )


def _finite_positive(value: object, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ControlValidationError(
            f"{name} debe ser un número.",
            code="tiempo_muestreo_invalido",
            context={"name": name, "value": value},
        )
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise ControlValidationError(
            f"{name} debe ser finito y positivo.",
            code="tiempo_muestreo_invalido",
            context={"name": name, "value": value},
        )
    return result


def discretize_plant(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    sample_time: float,
    method: str,
) -> TransferFunctionPlant | StateSpaceModel:
    """Discretiza una planta continua con un método del legado."""

    validated = realize_plant(plant)
    if validated.time_domain is not TimeDomain.CONTINUOUS:
        raise ControlValidationError(
            "Solo se pueden discretizar plantas continuas.",
            code="dominio_continuo_requerido",
            context={"time_domain": validated.time_domain.value},
        )
    if validated.delay_samples != 0:
        raise ControlValidationError(
            "El retardo continuo se declara en segundos (delay_seconds).",
            code="retardo_continuo_no_soportado",
            context={"delay_samples": validated.delay_samples},
        )
    period = _finite_positive(sample_time, name="sample_time")
    normalized = method.strip().lower() if isinstance(method, str) else ""
    if normalized not in DISCRETIZATION_METHODS:
        raise ControlValidationError(
            f"Método de discretización no soportado: {method!r}.",
            code="metodo_discretizacion_desconocido",
            context={"method": method, "supported": list(DISCRETIZATION_METHODS)},
        )
    delay_samples = (
        int(math.ceil(validated.delay_seconds / period - 1e-12))
        if validated.delay_seconds > 0.0
        else 0
    )
    if isinstance(plant, TransferFunctionPlant):
        try:
            transfer = control.tf(
                list(plant.numerator),
                list(plant.denominator),
            )
            sampled = control.sample_system(transfer, period, normalized)
            numerator = sampled.num[0][0]
            denominator = sampled.den[0][0]
        except Exception as exc:
            raise ControlValidationError(
                f"No se pudo discretizar la función de transferencia: {exc}",
                code="discretizacion_invalida",
                context={"method": normalized, "sample_time": period},
            ) from exc
        return TransferFunctionPlant(
            numerator=tuple(float(value) for value in numerator),
            denominator=tuple(float(value) for value in denominator),
            time_domain=TimeDomain.DISCRETE,
            sample_time=period,
            delay_samples=delay_samples,
        )
    try:
        if normalized == "matched":
            transfer = control.ss2tf(
                control.ss(
                    np.asarray(validated.A, dtype=np.float64),
                    np.asarray(validated.B, dtype=np.float64),
                    np.asarray(validated.C, dtype=np.float64),
                    np.asarray(validated.D, dtype=np.float64),
                )
            )
            sampled_transfer = control.sample_system(transfer, period, normalized)
            sampled = control.ss(sampled_transfer)
            # control.ss() crea un modelo continuo por defecto si no se indica dt;
            # se conserva la representación discreta del muestreo.
            sampled = control.ss(
                sampled.A,
                sampled.B,
                sampled.C,
                sampled.D,
                dt=period,
            )
        else:
            system = control.ss(
                np.asarray(validated.A, dtype=np.float64),
                np.asarray(validated.B, dtype=np.float64),
                np.asarray(validated.C, dtype=np.float64),
                np.asarray(validated.D, dtype=np.float64),
            )
            sampled = control.sample_system(system, period, normalized)
    except Exception as exc:
        raise ControlValidationError(
            f"No se pudo discretizar el espacio de estados: {exc}",
            code="discretizacion_invalida",
            context={"method": normalized, "sample_time": period},
        ) from exc
    return StateSpaceModel(
        A=_matrix_tuple(sampled.A, name="A"),
        B=_matrix_tuple(sampled.B, name="B"),
        C=_matrix_tuple(sampled.C, name="C"),
        D=_matrix_tuple(sampled.D, name="D"),
        time_domain=TimeDomain.DISCRETE,
        sample_time=period,
        delay_samples=delay_samples,
    )
