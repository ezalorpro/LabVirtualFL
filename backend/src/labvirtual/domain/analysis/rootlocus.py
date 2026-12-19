"""Lugar de las raíces muestreado para funciones de transferencia."""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real

import numpy as np

from ..control import StateSpaceModel, TimeDomain, TransferFunctionPlant
from .errors import AnalysisValidationError
from .frequency import ComplexPair
from .rational import rationalize_plant


@dataclass(frozen=True)
class RootLocusBranchPoint:
    """Punto de bifurcación (raíz múltiple) del lugar de las raíces."""

    gain: float
    root: ComplexPair


@dataclass(frozen=True)
class RootLocusResult:
    """Raíces en lazo cerrado para una secuencia de ganancias proporcionales."""

    time_domain: TimeDomain
    gains: tuple[float, ...]
    roots: tuple[tuple[ComplexPair, ...], ...]
    branches: tuple[tuple[ComplexPair, ...], ...] = ()
    branch_points: tuple[RootLocusBranchPoint, ...] = ()
    zeros: tuple[ComplexPair, ...] = ()


def _pair(root: complex) -> ComplexPair:
    return ComplexPair(
        real=float(root.real) if root.real != 0.0 else 0.0,
        imag=float(root.imag) if root.imag != 0.0 else 0.0,
    )


def _pairs(roots: np.ndarray) -> tuple[ComplexPair, ...]:
    pairs = [_pair(complex(root)) for root in roots]
    pairs.sort(key=lambda pair: (pair.real, pair.imag))
    return tuple(pairs)


def _track_branches(
    root_sets: list[np.ndarray],
) -> tuple[tuple[ComplexPair, ...], ...]:
    if not root_sets or root_sets[0].size == 0:
        return ()
    branches: list[list[ComplexPair]] = [[_pair(complex(root))] for root in root_sets[0]]
    previous = [complex(root) for root in root_sets[0]]
    for roots in root_sets[1:]:
        current = [complex(root) for root in roots]
        candidates = sorted(
            (abs(root - previous[index]), index, current_index)
            for current_index, root in enumerate(current)
            for index in range(len(previous))
        )
        assigned_branch: dict[int, int] = {}
        used_branches: set[int] = set()
        for _distance, branch_index, current_index in candidates:
            if current_index in assigned_branch or branch_index in used_branches:
                continue
            assigned_branch[current_index] = branch_index
            used_branches.add(branch_index)
        for current_index, branch_index in assigned_branch.items():
            branches[branch_index].append(_pair(current[current_index]))
        previous = current
    return tuple(tuple(branch) for branch in branches)


def _detect_branch_points(
    denominator: np.ndarray,
    numerator: np.ndarray,
    *,
    max_gain: float,
) -> tuple[RootLocusBranchPoint, ...]:
    wronskian: np.ndarray = np.polysub(
        np.polymul(np.polyder(denominator), numerator),
        np.polymul(denominator, np.polyder(numerator)),
    )
    while wronskian.size > 1 and wronskian[0] == 0.0:
        wronskian = wronskian[1:]
    if wronskian.size <= 1:
        return ()
    candidates = np.roots(wronskian)
    scale = max(
        1.0,
        float(np.max(np.abs(denominator))),
        float(np.max(np.abs(numerator))),
    )
    found: list[RootLocusBranchPoint] = []
    for candidate in candidates:
        if abs(candidate.imag) > 1e-7:
            continue
        denominator_value = np.polyval(denominator, candidate)
        numerator_value = np.polyval(numerator, candidate)
        if abs(numerator_value) <= 1e-14 * scale:
            continue
        raw_gain = -denominator_value / numerator_value
        if abs(raw_gain.imag) > 1e-7 * max(1.0, abs(raw_gain.real)):
            continue
        gain = float(raw_gain.real)
        if gain <= 0.0 or gain > max_gain:
            continue
        residual = abs(np.polyval(np.polyadd(denominator, gain * numerator), candidate))
        if residual > 1e-5 * scale * max(1.0, abs(gain)):
            continue
        root = _pair(complex(candidate))
        if any(
            abs(point.gain - gain) <= 1e-6 * max(1.0, gain)
            and abs(point.root.real - root.real) <= 1e-6
            and abs(point.root.imag - root.imag) <= 1e-6
            for point in found
        ):
            continue
        found.append(RootLocusBranchPoint(gain=gain, root=root))
    return tuple(sorted(found, key=lambda point: point.gain))


def root_locus(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    max_gain: float = 100.0,
    points: int = 200,
    pade_order: int = 4,
) -> RootLocusResult:
    """Evalúa las raíces de ``den(s) + K num(s)`` para un barrido de K.

    Las raíces se devuelven ordenadas en cada ganancia, junto con el seguimiento
    de ramas por proximidad y los puntos de bifurcación reales encontrados.
    """

    if not isinstance(plant, (TransferFunctionPlant, StateSpaceModel)):
        raise AnalysisValidationError(
            "El lugar de las raíces requiere una planta lineal válida.",
            code="representacion_no_soportada",
        )
    rational_plant = rationalize_plant(plant, pade_order=pade_order)
    if isinstance(max_gain, bool) or not isinstance(max_gain, Real):
        raise AnalysisValidationError(
            "max_gain debe ser un número.",
            code="ganancia_invalida",
        )
    maximum = float(max_gain)
    if not math.isfinite(maximum) or maximum <= 0.0:
        raise AnalysisValidationError(
            "max_gain debe ser finito y positivo.",
            code="ganancia_invalida",
        )
    if isinstance(points, bool) or not isinstance(points, int) or points < 2:
        raise AnalysisValidationError(
            "El barrido debe tener al menos dos puntos.",
            code="ganancia_invalida",
            context={"points": points},
        )
    denominator = np.asarray(rational_plant.denominator, dtype=np.float64)
    raw_numerator = np.asarray(rational_plant.numerator, dtype=np.float64)
    nonzero_num = np.trim_zeros(raw_numerator, "f")
    open_loop_zeros: tuple[ComplexPair, ...] = (
        _pairs(np.roots(nonzero_num)) if nonzero_num.size > 1 else ()
    )
    numerator = raw_numerator
    if numerator.size < denominator.size:
        numerator = np.concatenate([np.zeros(denominator.size - numerator.size), numerator])
    elif numerator.size > denominator.size:
        raise AnalysisValidationError(
            "La función de transferencia debe ser propia.",
            code="planta_impropia",
        )
    if points == 2:
        gains = (0.0, maximum)
    else:
        gains = (
            0.0,
            *(float(value) for value in np.geomspace(maximum / (points - 1), maximum, points - 1)),
        )
    root_sets = [np.roots(np.polyadd(denominator, gain * numerator)) for gain in gains]
    roots = tuple(_pairs(root_set) for root_set in root_sets)
    return RootLocusResult(
        time_domain=rational_plant.time_domain,
        gains=tuple(float(gain) for gain in gains),
        roots=roots,
        branches=_track_branches(root_sets),
        branch_points=_detect_branch_points(
            denominator,
            numerator,
            max_gain=maximum,
        ),
        zeros=open_loop_zeros,
    )
