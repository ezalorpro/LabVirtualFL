"""Utilidades puras para particiones uniformes y conversión asistida de membresía."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .errors import ValidationError
from .membership import MembershipKind, validate_membership_parameters
from .model import Term

_STANDARD_LABELS: dict[int, tuple[str, ...]] = {
    2: ("neg", "pos"),
    3: ("neg", "cero", "pos"),
    5: ("ng", "np", "cero", "pp", "pg"),
    7: ("ng", "nm", "np", "cero", "pp", "pm", "pg"),
}


def _validate_universe(universe_min: float, universe_max: float) -> tuple[float, float]:
    if isinstance(universe_min, bool) or isinstance(universe_max, bool):
        raise ValidationError(
            "Los límites del universo deben ser numéricos.",
            code="universo_invalido",
        )
    low = float(universe_min)
    high = float(universe_max)
    if not math.isfinite(low) or not math.isfinite(high) or low >= high:
        raise ValidationError(
            "El universo requiere valores finitos con universe_min < universe_max.",
            code="universo_invalido",
            context={"universe_min": universe_min, "universe_max": universe_max},
        )
    return low, high


def _clean_number(value: float) -> float:
    return round(float(value), 8)


def generate_uniform_partition(
    universe_min: float,
    universe_max: float,
    count: int,
    kind: MembershipKind = MembershipKind.TRIANGULAR,
) -> tuple[Term, ...]:
    """Genera una partición difusa uniforme válida sobre ``[universe_min, universe_max]``."""

    low, high = _validate_universe(universe_min, universe_max)
    if isinstance(count, bool) or not isinstance(count, int) or not (2 <= count <= 9):
        raise ValidationError(
            "La cantidad de términos debe ser un entero entre 2 y 9.",
            code="particion_invalida",
            context={"count": count},
        )
    if kind not in (
        MembershipKind.TRIANGULAR,
        MembershipKind.TRAPEZOIDAL,
        MembershipKind.GAUSSIAN,
    ):
        raise ValidationError(
            "La partición uniforme soporta trimf, trapmf y gaussmf.",
            code="particion_invalida",
            context={"kind": kind.value},
        )

    labels = _STANDARD_LABELS.get(count, tuple(f"t{index + 1}" for index in range(count)))
    span = high - low
    step = span / (count - 1)
    terms: list[Term] = []

    for index, label in enumerate(labels):
        center = low + index * step
        params: tuple[float, ...]
        if kind is MembershipKind.TRIANGULAR:
            a = low if index == 0 else center - step
            b = center
            c = high if index == count - 1 else center + step
            params = (_clean_number(a), _clean_number(b), _clean_number(c))
        elif kind is MembershipKind.TRAPEZOIDAL:
            shoulder = step * 0.25
            if index == 0:
                params = (
                    _clean_number(low),
                    _clean_number(low),
                    _clean_number(low + shoulder),
                    _clean_number(low + step),
                )
            elif index == count - 1:
                params = (
                    _clean_number(high - step),
                    _clean_number(high - shoulder),
                    _clean_number(high),
                    _clean_number(high),
                )
            else:
                params = (
                    _clean_number(center - step),
                    _clean_number(center - shoulder),
                    _clean_number(center + shoulder),
                    _clean_number(center + step),
                )
        else:
            sigma = max(step / 2.35482, 1e-6)
            params = (_clean_number(center), _clean_number(sigma))

        validate_membership_parameters(kind, params)
        terms.append(Term(label=label, kind=kind, parameters=params))

    return tuple(terms)


def _extract_bounds(
    source_kind: MembershipKind,
    source_parameters: Sequence[float],
    low: float,
    high: float,
) -> tuple[float, float, float]:
    """Obtiene ``(center, half_width, core_half)`` representativos o usa el universo."""

    span = high - low
    default_center = 0.5 * (low + high)
    default_half = max(span * 0.25, 1e-6)

    finite_values: list[float] = []
    for raw in source_parameters:
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            return default_center, default_half, 0.0
        val = float(raw)
        if not math.isfinite(val):
            return default_center, default_half, 0.0
        finite_values.append(val)

    try:
        validate_membership_parameters(source_kind, finite_values)
    except ValidationError:
        return default_center, default_half, 0.0

    if source_kind is MembershipKind.TRIANGULAR:
        a, b, c = finite_values
        return b, max(0.5 * (c - a), 1e-6), 0.0
    if source_kind is MembershipKind.TRAPEZOIDAL:
        a, b, c, d = finite_values
        return 0.5 * (b + c), max(0.5 * (d - a), 1e-6), max(0.5 * (c - b), 0.0)
    if source_kind is MembershipKind.GAUSSIAN:
        mean, sigma = finite_values
        return mean, max(2.0 * sigma, 1e-6), 0.0
    if source_kind is MembershipKind.GAUSSIAN2:
        m1, s1, m2, s2 = finite_values
        return (
            0.5 * (m1 + m2),
            max(0.5 * (m2 - m1) + s1 + s2, 1e-6),
            max(0.5 * (m2 - m1), 0.0),
        )
    if source_kind is MembershipKind.SIGMOID:
        center, slope = finite_values
        return center, max(min(2.0 / abs(slope), span * 0.5), 1e-6), 0.0
    if source_kind in (MembershipKind.DIFFERENCE_SIGMOID, MembershipKind.PRODUCT_SIGMOID):
        c1, _s1, c2, _s2 = finite_values
        lo, hi = (c1, c2) if c1 <= c2 else (c2, c1)
        return 0.5 * (lo + hi), max(0.5 * (hi - lo) + span * 0.1, 1e-6), 0.25 * (hi - lo)
    if source_kind in (MembershipKind.S_SHAPED, MembershipKind.Z_SHAPED):
        a, b = finite_values
        return 0.5 * (a + b), max(0.5 * (b - a), 1e-6), 0.0
    if source_kind is MembershipKind.PI_SHAPED:
        a, b, c, d = finite_values
        return 0.5 * (b + c), max(0.5 * (d - a), 1e-6), max(0.5 * (c - b), 0.0)
    if source_kind is MembershipKind.GENERALIZED_BELL:
        width, _exp, center = finite_values
        return center, max(width * 2.0, 1e-6), 0.0
    return default_center, default_half, 0.0


def convert_membership_parameters(
    source_kind: MembershipKind,
    source_parameters: Sequence[float],
    target_kind: MembershipKind,
    universe_min: float,
    universe_max: float,
) -> tuple[tuple[float, ...], str]:
    """Convierte parámetros de manera aproximada a un tipo destino válido."""

    if not isinstance(source_kind, MembershipKind) or not isinstance(target_kind, MembershipKind):
        raise ValidationError(
            "Tipo de función de membresía desconocido.",
            code="funcion_membresia_desconocida",
        )
    low, high = _validate_universe(universe_min, universe_max)
    center, half, core_half = _extract_bounds(source_kind, source_parameters, low, high)

    if target_kind is source_kind and len(source_parameters) > 0:
        try:
            values = tuple(float(item) for item in source_parameters)
            validate_membership_parameters(target_kind, values)
            return values, "Sin cambios: los parámetros ya son válidos para el tipo seleccionado."
        except (TypeError, ValueError, ValidationError):
            pass

    left = center - half
    right = center + half
    sigma = max(half / 2.0, 1e-6)
    slope = max(4.0 / max(half, 1e-6), 1e-3)
    plateau = min(core_half if core_half > 0.0 else half * 0.35, half * 0.75)

    if target_kind is MembershipKind.TRIANGULAR:
        params: tuple[float, ...] = (
            _clean_number(left),
            _clean_number(center),
            _clean_number(right),
        )
    elif target_kind is MembershipKind.TRAPEZOIDAL:
        params = (
            _clean_number(left),
            _clean_number(center - plateau),
            _clean_number(center + plateau),
            _clean_number(right),
        )
    elif target_kind is MembershipKind.GAUSSIAN:
        params = (_clean_number(center), _clean_number(sigma))
    elif target_kind is MembershipKind.GAUSSIAN2:
        p = max(plateau * 0.6, 0.0)
        s = max(sigma * 0.7, 1e-6)
        params = (
            _clean_number(center - p),
            _clean_number(s),
            _clean_number(center + p),
            _clean_number(s),
        )
    elif target_kind is MembershipKind.SIGMOID:
        params = (_clean_number(center), _clean_number(slope))
    elif target_kind is MembershipKind.DIFFERENCE_SIGMOID:
        params = (
            _clean_number(center - half * 0.5),
            _clean_number(slope),
            _clean_number(center + half * 0.5),
            _clean_number(slope),
        )
    elif target_kind is MembershipKind.PRODUCT_SIGMOID:
        params = (
            _clean_number(center - half * 0.5),
            _clean_number(slope),
            _clean_number(center + half * 0.5),
            _clean_number(-slope),
        )
    elif target_kind in (MembershipKind.S_SHAPED, MembershipKind.Z_SHAPED):
        params = (_clean_number(left), _clean_number(right))
    elif target_kind is MembershipKind.PI_SHAPED:
        inner_left = center - plateau
        inner_right = center + plateau
        if inner_left <= left:
            inner_left = left + half * 0.25
        if inner_right >= right:
            inner_right = right - half * 0.25
        if inner_left > inner_right:
            inner_left = center
            inner_right = center
        params = (
            _clean_number(left),
            _clean_number(inner_left),
            _clean_number(inner_right),
            _clean_number(right),
        )
    else:  # MembershipKind.GENERALIZED_BELL
        params = (_clean_number(max(half * 0.5, 1e-6)), 2.0, _clean_number(center))

    validate_membership_parameters(target_kind, params)
    note = (
        f"Aproximación automática de {source_kind.value} a {target_kind.value} "
        f"conservando el centro ({center:.4g}) y el soporte aproximado ({half:.4g}). "
        "Revisa la curva antes de guardar."
    )
    return params, note
