"""Funciones de membresía del dominio con evaluación en ``float64``.

Los parámetros siguen el orden de las funciones clásicas del legado
(``trimf``, ``trapmf``, ``gaussmf``, ``gauss2mf``, ``sigmf``, ``dsigmf``,
``psigmf``, ``smf``, ``zmf``, ``pimf`` y ``gbellmf``) y se validan antes de
evaluar.
"""

from __future__ import annotations

import math
from enum import StrEnum

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .errors import ValidationError

FloatArray = NDArray[np.float64]


class MembershipKind(StrEnum):
    """Tipos de función de membresía soportados."""

    TRIANGULAR = "trimf"
    TRAPEZOIDAL = "trapmf"
    GAUSSIAN = "gaussmf"
    GAUSSIAN2 = "gauss2mf"
    SIGMOID = "sigmf"
    DIFFERENCE_SIGMOID = "dsigmf"
    PRODUCT_SIGMOID = "psigmf"
    S_SHAPED = "smf"
    Z_SHAPED = "zmf"
    PI_SHAPED = "pimf"
    GENERALIZED_BELL = "gbellmf"


_PARAMETER_COUNTS: dict[MembershipKind, int] = {
    MembershipKind.TRIANGULAR: 3,
    MembershipKind.TRAPEZOIDAL: 4,
    MembershipKind.GAUSSIAN: 2,
    MembershipKind.GAUSSIAN2: 4,
    MembershipKind.SIGMOID: 2,
    MembershipKind.DIFFERENCE_SIGMOID: 4,
    MembershipKind.PRODUCT_SIGMOID: 4,
    MembershipKind.S_SHAPED: 2,
    MembershipKind.Z_SHAPED: 2,
    MembershipKind.PI_SHAPED: 4,
    MembershipKind.GENERALIZED_BELL: 3,
}


def _invalid(message: str, **context: object) -> ValidationError:
    return ValidationError(
        message,
        code="parametros_membresia_invalidos",
        context=context,
    )


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool)


def validate_membership_parameters(
    kind: MembershipKind,
    parameters: tuple[float, ...] | list[float],
) -> None:
    """Valida tipo, cantidad, finitud y restricciones de los parámetros."""

    if not isinstance(kind, MembershipKind):
        raise ValidationError(
            f"Función de membresía desconocida: {kind!r}.",
            code="funcion_membresia_desconocida",
            context={"kind": kind},
        )
    if not isinstance(parameters, (tuple, list)):
        raise _invalid("Los parámetros de la función deben ser una secuencia numérica.")
    if len(parameters) != _PARAMETER_COUNTS[kind]:
        raise _invalid(
            f"La función {kind.value} espera {_PARAMETER_COUNTS[kind]} parámetros "
            f"y recibió {len(parameters)}.",
            kind=kind.value,
            expected=_PARAMETER_COUNTS[kind],
            received=len(parameters),
        )
    values: list[float] = []
    for index, parameter in enumerate(parameters):
        if not _is_number(parameter):
            raise _invalid(
                "Los parámetros de la función deben ser números.",
                kind=kind.value,
                index=index,
                value=parameter,
            )
        value = float(parameter)
        if not math.isfinite(value):
            raise _invalid(
                "Los parámetros de la función deben ser finitos.",
                kind=kind.value,
                index=index,
                value=value,
            )
        values.append(value)

    def require(condition: bool, detail: str) -> None:
        if not condition:
            raise _invalid(
                f"Parámetros inválidos para {kind.value}: {detail}.",
                kind=kind.value,
                parameters=values,
            )

    if kind is MembershipKind.TRIANGULAR:
        a, b, c = values
        require(a <= b <= c and a < c, "se requiere a <= b <= c y a < c")
    elif kind is MembershipKind.TRAPEZOIDAL:
        a, b, c, d = values
        require(a <= b <= c <= d and a < d, "se requiere a <= b <= c <= d y a < d")
    elif kind is MembershipKind.GAUSSIAN:
        _mean, sigma = values
        require(sigma > 0.0, "la desviación sigma debe ser positiva")
    elif kind is MembershipKind.GAUSSIAN2:
        mean1, sigma1, mean2, sigma2 = values
        require(
            mean1 <= mean2 and sigma1 > 0.0 and sigma2 > 0.0,
            "se requiere mean1 <= mean2 y sigmas positivas",
        )
    elif kind is MembershipKind.SIGMOID:
        _center, slope = values
        require(slope != 0.0, "la pendiente no puede ser cero")
    elif kind is MembershipKind.DIFFERENCE_SIGMOID:
        center1, slope1, center2, slope2 = values
        require(
            slope1 > 0.0 and slope2 > 0.0 and center1 < center2,
            "se requieren pendientes positivas y center1 < center2",
        )
    elif kind is MembershipKind.PRODUCT_SIGMOID:
        _center1, slope1, _center2, slope2 = values
        require(slope1 != 0.0 and slope2 != 0.0, "las pendientes no pueden ser cero")
    elif kind in (MembershipKind.S_SHAPED, MembershipKind.Z_SHAPED):
        a, b = values
        require(a < b, "se requiere a < b")
    elif kind is MembershipKind.PI_SHAPED:
        a, b, c, d = values
        require(a < b <= c < d, "se requiere a < b <= c < d")
    elif kind is MembershipKind.GENERALIZED_BELL:
        width, exponent, _center = values
        require(width > 0.0 and exponent > 0.0, "el ancho y el exponente deben ser positivos")


def _sigmoid(x: FloatArray, center: float, slope: float) -> FloatArray:
    z = np.clip(slope * (x - center), -500.0, 500.0)
    return 1.0 / (1.0 + np.exp(-z))


def _evaluate_array(
    kind: MembershipKind,
    parameters: tuple[float, ...] | list[float],
    x: FloatArray,
) -> FloatArray:
    values = [float(parameter) for parameter in parameters]
    xv = np.asarray(x, dtype=np.float64)

    if kind is MembershipKind.TRIANGULAR:
        a, b, c = values
        y = np.zeros_like(xv)
        if a != b:
            left = (xv > a) & (xv < b)
            y[left] = (xv[left] - a) / (b - a)
        if b != c:
            right = (xv > b) & (xv < c)
            y[right] = (c - xv[right]) / (c - b)
        y[xv == b] = 1.0
    elif kind is MembershipKind.TRAPEZOIDAL:
        a, b, c, d = values
        y = np.ones_like(xv)
        y[xv < a] = 0.0
        if a != b:
            ramp_up = (xv >= a) & (xv < b)
            y[ramp_up] = (xv[ramp_up] - a) / (b - a)
        y[(xv >= b) & (xv <= c)] = 1.0
        if c != d:
            ramp_down = (xv > c) & (xv <= d)
            y[ramp_down] = (d - xv[ramp_down]) / (d - c)
        y[xv > d] = 0.0
    elif kind is MembershipKind.GAUSSIAN:
        mean, sigma = values
        y = np.exp(-0.5 * (((xv - mean) / sigma) ** 2))
    elif kind is MembershipKind.GAUSSIAN2:
        mean1, sigma1, mean2, sigma2 = values
        y1 = np.exp(-0.5 * (((xv - mean1) / sigma1) ** 2))
        y2 = np.exp(-0.5 * (((xv - mean2) / sigma2) ** 2))
        y1 = np.where(xv > mean1, 1.0, y1)
        y2 = np.where(xv < mean2, 1.0, y2)
        y = np.minimum(y1, y2)
    elif kind is MembershipKind.SIGMOID:
        center, slope = values
        y = _sigmoid(xv, center, slope)
    elif kind is MembershipKind.DIFFERENCE_SIGMOID:
        center1, slope1, center2, slope2 = values
        y = _sigmoid(xv, center1, slope1) - _sigmoid(xv, center2, slope2)
    elif kind is MembershipKind.PRODUCT_SIGMOID:
        center1, slope1, center2, slope2 = values
        y = _sigmoid(xv, center1, slope1) * _sigmoid(xv, center2, slope2)
    elif kind is MembershipKind.S_SHAPED:
        a, b = values
        y = np.ones_like(xv)
        y[xv <= a] = 0.0
        rising = (xv > a) & (xv <= (a + b) / 2.0)
        y[rising] = 2.0 * ((xv[rising] - a) / (b - a)) ** 2
        falling = (xv > (a + b) / 2.0) & (xv < b)
        y[falling] = 1.0 - 2.0 * ((xv[falling] - b) / (b - a)) ** 2
    elif kind is MembershipKind.Z_SHAPED:
        a, b = values
        y = np.ones_like(xv)
        y[xv <= a] = 1.0
        falling = (xv > a) & (xv <= (a + b) / 2.0)
        y[falling] = 1.0 - 2.0 * ((xv[falling] - a) / (b - a)) ** 2
        rising = (xv > (a + b) / 2.0) & (xv < b)
        y[rising] = 2.0 * ((xv[rising] - b) / (b - a)) ** 2
        y[xv >= b] = 0.0
    elif kind is MembershipKind.PI_SHAPED:
        a, b, c, d = values
        y = np.ones_like(xv)
        y[xv <= a] = 0.0
        left_rise = (xv > a) & (xv <= (a + b) / 2.0)
        y[left_rise] = 2.0 * ((xv[left_rise] - a) / (b - a)) ** 2
        left_plateau = ((a + b) / 2.0 < xv) & (xv <= b)
        y[left_plateau] = 1.0 - 2.0 * ((xv[left_plateau] - b) / (b - a)) ** 2
        right_plateau = (xv >= c) & (xv < (c + d) / 2.0)
        y[right_plateau] = 1.0 - 2.0 * ((xv[right_plateau] - c) / (d - c)) ** 2
        right_fall = ((c + d) / 2.0 <= xv) & (xv <= d)
        y[right_fall] = 2.0 * ((xv[right_fall] - d) / (d - c)) ** 2
        y[xv >= d] = 0.0
    elif kind is MembershipKind.GENERALIZED_BELL:
        width, exponent, center = values
        y = 1.0 / (1.0 + np.abs((xv - center) / width) ** (2.0 * exponent))
    else:  # pragma: no cover - enum exhaustivo
        raise ValidationError(
            f"Función de membresía desconocida: {kind!r}.",
            code="funcion_membresia_desconocida",
            context={"kind": kind},
        )

    return np.clip(np.asarray(y, dtype=np.float64), 0.0, 1.0)


def membership_array(
    kind: MembershipKind,
    parameters: tuple[float, ...] | list[float],
    x: ArrayLike,
) -> FloatArray:
    """Evalúa una función de membresía sobre una malla o secuencia."""

    validate_membership_parameters(kind, parameters)
    return _evaluate_array(kind, parameters, np.asarray(x, dtype=np.float64))


def membership(
    kind: MembershipKind,
    parameters: tuple[float, ...] | list[float],
    x: float,
) -> float:
    """Evalúa una función de membresía en un punto nítido."""

    if isinstance(x, bool) or not _is_number(x):
        raise ValidationError(
            "La entrada a evaluar debe ser un número.",
            code="entrada_invalida",
            context={"value": x},
        )
    value = float(x)
    if not math.isfinite(value):
        raise ValidationError(
            "La entrada a evaluar debe ser finita.",
            code="entrada_no_finita",
            context={"value": x},
        )
    validate_membership_parameters(kind, parameters)
    result = _evaluate_array(kind, parameters, np.asarray([value], dtype=np.float64))
    return float(result[0])
