"""Respuesta en frecuencia, márgenes y polos/ceros de plantas lineales."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import NDArray

from ..control import (
    ControlValidationError,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
    to_transfer_function,
)
from .errors import AnalysisValidationError
from .rational import rationalize_plant


@dataclass(frozen=True)
class FrequencyResponse:
    """Datos de Bode y componentes complejas de una planta en una malla."""

    time_domain: TimeDomain
    frequencies: tuple[float, ...]
    magnitude: tuple[float, ...]
    magnitude_db: tuple[float | None, ...]
    phase_degrees: tuple[float, ...]
    real: tuple[float, ...]
    imag: tuple[float, ...]


@dataclass(frozen=True)
class ComplexPair:
    """Parte real e imaginaria de un polo o un cero."""

    real: float
    imag: float


@dataclass(frozen=True)
class PolesZeros:
    """Polos y ceros finitos de una función de transferencia."""

    zeros: tuple[ComplexPair, ...]
    poles: tuple[ComplexPair, ...]


@dataclass(frozen=True)
class StabilityMargins:
    """Márgenes de ganancia y fase, con sus frecuencias de cruce."""

    gain_margin_db: float | None
    phase_margin_degrees: float | None
    gain_crossover_frequency: float | None
    phase_crossover_frequency: float | None
    phase_crossover_magnitude: float | None


def _finite_positive(value: object, *, name: str, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise AnalysisValidationError(
            f"{name} debe ser un número.",
            code=code,
            context={"name": name, "value": value},
        )
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise AnalysisValidationError(
            f"{name} debe ser finito y positivo.",
            code=code,
            context={"name": name, "value": value},
        )
    return result


def _validate_plant(plant: object) -> TransferFunctionPlant:
    if not isinstance(plant, (TransferFunctionPlant, StateSpaceModel)):
        raise AnalysisValidationError(
            "El análisis clásico requiere una planta lineal válida.",
            code="representacion_no_soportada",
        )
    try:
        return to_transfer_function(plant)
    except ControlValidationError as exc:
        raise AnalysisValidationError(exc.message, code=exc.code, context=exc.context) from exc


def _validate_frequencies(frequencies: Sequence[float]) -> tuple[float, ...]:
    values = tuple(
        _finite_positive(value, name="frequency", code="frecuencias_invalidas")
        for value in frequencies
    )
    if not values:
        raise AnalysisValidationError(
            "La malla de frecuencias no puede estar vacía.",
            code="frecuencias_invalidas",
        )
    if any(second <= first for first, second in zip(values, values[1:], strict=False)):
        raise AnalysisValidationError(
            "Las frecuencias deben estar ordenadas estrictamente de menor a mayor.",
            code="frecuencias_invalidas",
        )
    return values


def log_frequency_grid(
    min_frequency: float,
    max_frequency: float,
    points: int,
) -> tuple[float, ...]:
    """Malla logarítmica de frecuencias positivas."""

    minimum = _finite_positive(
        min_frequency,
        name="min_frequency",
        code="frecuencias_invalidas",
    )
    maximum = _finite_positive(
        max_frequency,
        name="max_frequency",
        code="frecuencias_invalidas",
    )
    if maximum <= minimum:
        raise AnalysisValidationError(
            "max_frequency debe ser mayor que min_frequency.",
            code="frecuencias_invalidas",
        )
    if isinstance(points, bool) or not isinstance(points, int) or points < 2:
        raise AnalysisValidationError(
            "La malla debe tener al menos dos puntos.",
            code="frecuencias_invalidas",
            context={"points": points},
        )
    values = np.geomspace(minimum, maximum, num=points, dtype=np.float64)
    return tuple(float(value) for value in values)


def _evaluate(plant: TransferFunctionPlant, omega: float) -> complex:
    if plant.time_domain is TimeDomain.CONTINUOUS:
        if plant.delay_samples != 0:
            raise AnalysisValidationError(
                "El retardo continuo se declara en segundos (delay_seconds).",
                code="retardo_continuo_no_soportado",
            )
        point: complex = 1j * omega
    else:
        if plant.sample_time is None:  # pragma: no cover - validado en la planta
            raise AnalysisValidationError(
                "La planta discreta no tiene sample_time.",
                code="tiempo_muestreo_invalido",
            )
        point = complex(np.exp(1j * omega * plant.sample_time))
    numerator = np.polyval(
        np.asarray(plant.numerator, dtype=np.float64),
        point,
    )
    denominator = np.polyval(
        np.asarray(plant.denominator, dtype=np.float64),
        point,
    )
    if denominator == 0:
        raise AnalysisValidationError(
            "La función de transferencia es singular en una frecuencia de la malla.",
            code="planta_singular_en_frecuencia",
            context={"frequency": omega},
        )
    response = complex(numerator / denominator)
    if plant.time_domain is TimeDomain.CONTINUOUS and plant.delay_seconds != 0.0:
        response *= complex(np.exp(-1j * omega * plant.delay_seconds))
    if plant.time_domain is TimeDomain.DISCRETE and plant.delay_samples != 0:
        if plant.sample_time is None:  # pragma: no cover
            raise AnalysisValidationError(
                "La planta discreta no tiene sample_time.",
                code="tiempo_muestreo_invalido",
            )
        response *= complex(np.exp(-1j * omega * plant.sample_time * plant.delay_samples))
    return response


def frequency_response(
    plant: TransferFunctionPlant | StateSpaceModel,
    frequencies: Sequence[float],
) -> FrequencyResponse:
    """Evalúa la respuesta en frecuencia en una malla ordenada."""

    validated_plant = _validate_plant(plant)
    grid = _validate_frequencies(frequencies)
    if validated_plant.time_domain is TimeDomain.DISCRETE:
        if validated_plant.sample_time is None:  # pragma: no cover
            raise AnalysisValidationError(
                "La planta discreta no tiene sample_time.",
                code="tiempo_muestreo_invalido",
            )
        nyquist = math.pi / validated_plant.sample_time
        if any(omega > nyquist * (1.0 + 1e-12) for omega in grid):
            raise AnalysisValidationError(
                "La malla de frecuencias no puede superar la frecuencia de Nyquist.",
                code="frecuencia_por_encima_de_nyquist",
                context={"nyquist": nyquist},
            )
    values = np.asarray(
        [_evaluate(validated_plant, omega) for omega in grid],
        dtype=np.complex128,
    )
    magnitude = np.abs(values)
    phase = np.degrees(np.unwrap(np.angle(values)))
    magnitude_db = tuple(
        float(20.0 * math.log10(value)) if value > 0.0 else None for value in magnitude
    )
    return FrequencyResponse(
        time_domain=validated_plant.time_domain,
        frequencies=grid,
        magnitude=tuple(float(value) for value in magnitude),
        magnitude_db=magnitude_db,
        phase_degrees=tuple(float(value) for value in phase),
        real=tuple(float(value) for value in np.real(values)),
        imag=tuple(float(value) for value in np.imag(values)),
    )


def _log_frequency_at_crossing(
    frequencies: NDArray[np.float64],
    values: NDArray[np.float64],
    target: float,
) -> float | None:
    for index in range(len(frequencies) - 1):
        first = values[index] - target
        second = values[index + 1] - target
        if first == 0.0:
            return float(frequencies[index])
        if first * second < 0.0:
            fraction = -first / (second - first)
            log_value = math.log(frequencies[index]) + fraction * (
                math.log(frequencies[index + 1]) - math.log(frequencies[index])
            )
            return math.exp(log_value)
    if values[-1] == target:
        return float(frequencies[-1])
    return None


def _phase_at_frequency(
    frequency: float,
    reference_grid: tuple[float, ...],
    phase_grid: NDArray[np.float64],
) -> float:
    log_frequency = math.log(frequency)
    log_grid = np.log(np.asarray(reference_grid, dtype=np.float64))
    return float(np.interp(log_frequency, log_grid, phase_grid))


def stability_margins(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    min_frequency: float = 1e-4,
    max_frequency: float | None = None,
    points: int = 2000,
) -> StabilityMargins:
    """Calcula márgenes de ganancia/fase por cruces en una malla logarítmica."""

    validated_plant = _validate_plant(plant)
    if max_frequency is None:
        if validated_plant.time_domain is TimeDomain.DISCRETE:
            if validated_plant.sample_time is None:  # pragma: no cover
                raise AnalysisValidationError(
                    "La planta discreta no tiene sample_time.",
                    code="tiempo_muestreo_invalido",
                )
            maximum = math.pi / validated_plant.sample_time
        else:
            maximum = 1e4
    else:
        maximum = _finite_positive(
            max_frequency,
            name="max_frequency",
            code="frecuencias_invalidas",
        )
    if validated_plant.time_domain is TimeDomain.DISCRETE:
        if validated_plant.sample_time is None:  # pragma: no cover
            raise AnalysisValidationError(
                "La planta discreta no tiene sample_time.",
                code="tiempo_muestreo_invalido",
            )
        nyquist = math.pi / validated_plant.sample_time
        if maximum > nyquist * (1.0 + 1e-12):
            raise AnalysisValidationError(
                "La frecuencia máxima no puede superar la frecuencia de Nyquist.",
                code="frecuencia_por_encima_de_nyquist",
                context={"nyquist": nyquist, "max_frequency": maximum},
            )
    grid = log_frequency_grid(min_frequency, maximum, points)
    response = frequency_response(validated_plant, grid)
    frequencies = np.asarray(grid, dtype=np.float64)
    magnitudes = np.asarray(response.magnitude, dtype=np.float64)
    phases = np.asarray(response.phase_degrees, dtype=np.float64)

    log_magnitudes = np.log(np.maximum(magnitudes, np.finfo(np.float64).tiny))
    gain_crossover = _log_frequency_at_crossing(frequencies, log_magnitudes, 0.0)
    phase_margin: float | None = None
    if gain_crossover is not None:
        phase_at_gain = _phase_at_frequency(
            gain_crossover,
            grid,
            phases,
        )
        phase_margin = 180.0 + phase_at_gain

    phase_crossover = _log_frequency_at_crossing(
        frequencies,
        phases,
        -180.0,
    )
    gain_margin: float | None = None
    phase_crossover_magnitude: float | None = None
    if phase_crossover is not None:
        crossover_response = frequency_response(validated_plant, (phase_crossover,))
        phase_crossover_magnitude = crossover_response.magnitude[0]
        if phase_crossover_magnitude > 0.0:
            gain_margin = -20.0 * math.log10(phase_crossover_magnitude)
    return StabilityMargins(
        gain_margin_db=gain_margin,
        phase_margin_degrees=phase_margin,
        gain_crossover_frequency=gain_crossover,
        phase_crossover_frequency=phase_crossover,
        phase_crossover_magnitude=phase_crossover_magnitude,
    )


def _roots_pairs(coefficients: Sequence[float]) -> tuple[ComplexPair, ...]:
    array = np.asarray(coefficients, dtype=np.float64).ravel()
    nonzero = np.flatnonzero(array != 0.0)
    if nonzero.size == 0:
        return ()
    trimmed = array[nonzero[0] :]
    if trimmed.size <= 1:
        return ()
    roots = np.roots(trimmed)
    pairs = [
        ComplexPair(
            real=float(root.real) if root.real != 0.0 else 0.0,
            imag=float(root.imag) if root.imag != 0.0 else 0.0,
        )
        for root in roots
    ]
    pairs.sort(key=lambda pair: (pair.real, pair.imag))
    return tuple(pairs)


def poles_zeros(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    pade_order: int = 4,
) -> PolesZeros:
    """Devuelve polos y ceros finitos de la función de transferencia."""

    validated_plant = rationalize_plant(plant, pade_order=pade_order)
    return PolesZeros(
        zeros=_roots_pairs(validated_plant.numerator),
        poles=_roots_pairs(validated_plant.denominator),
    )
