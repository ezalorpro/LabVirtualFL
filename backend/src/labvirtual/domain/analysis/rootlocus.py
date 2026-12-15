"""Lugar de las raíces muestreado para funciones de transferencia."""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real

import numpy as np

from ..control import TimeDomain, TransferFunctionPlant
from .errors import AnalysisValidationError
from .frequency import ComplexPair


@dataclass(frozen=True)
class RootLocusResult:
    """Raíces en lazo cerrado para una secuencia de ganancias proporcionales."""

    time_domain: TimeDomain
    gains: tuple[float, ...]
    roots: tuple[tuple[ComplexPair, ...], ...]


def _pairs(roots: np.ndarray) -> tuple[ComplexPair, ...]:
    pairs = [
        ComplexPair(
            real=float(root.real) if root.real != 0.0 else 0.0,
            imag=float(root.imag) if root.imag != 0.0 else 0.0,
        )
        for root in roots
    ]
    pairs.sort(key=lambda pair: (pair.real, pair.imag))
    return tuple(pairs)


def root_locus(
    plant: TransferFunctionPlant,
    *,
    max_gain: float = 100.0,
    points: int = 200,
) -> RootLocusResult:
    """Evalúa las raíces de ``den(s) + K num(s)`` para un barrido de K.

    Las raíces se devuelven ordenadas en cada ganancia; no se hace seguimiento
    de ramas ni detección de puntos de bifurcación en esta etapa.
    """

    if not isinstance(plant, TransferFunctionPlant):
        raise AnalysisValidationError(
            "El lugar de las raíces de esta etapa requiere una TransferFunctionPlant.",
            code="representacion_no_soportada",
        )
    if plant.delay_samples != 0:
        raise AnalysisValidationError(
            "El lugar de las raíces con retardo se abordará en una etapa posterior.",
            code="retardo_no_soportado",
        )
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
    denominator = np.asarray(plant.denominator, dtype=np.float64)
    numerator = np.asarray(plant.numerator, dtype=np.float64)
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
    roots = tuple(_pairs(np.roots(np.polyadd(denominator, gain * numerator))) for gain in gains)
    return RootLocusResult(
        time_domain=plant.time_domain,
        gains=tuple(float(gain) for gain in gains),
        roots=roots,
    )
