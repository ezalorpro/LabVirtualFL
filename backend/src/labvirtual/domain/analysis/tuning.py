"""Sintonización PID por Ziegler-Nichols, Cohen-Coon y ajuste FOPDT."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from ..control import StateSpaceModel, TransferFunctionPlant
from .errors import AnalysisValidationError
from .frequency import stability_margins

CONTROLLER_TYPES = ("p", "pi", "pid")


@dataclass(frozen=True)
class PidGains:
    """Ganancias continuas kp, ki y kd."""

    kp: float
    ki: float
    kd: float


@dataclass(frozen=True)
class TuningResult:
    """Resultado de sintonización con los datos del ciclo límite."""

    method: str
    controller_type: str
    gains: PidGains
    ultimate_gain: float | None = None
    ultimate_period: float | None = None
    fopdt: FopdtModel | None = None
    fit: FopdtFit | None = None


@dataclass(frozen=True)
class FopdtModel:
    """Modelo de primer orden con tiempo muerto."""

    gain: float
    time_constant: float
    delay: float


@dataclass(frozen=True)
class FopdtFit:
    """Diagnóstico del ajuste de un modelo FOPDT a una respuesta escalón."""

    samples: int
    step_amplitude: float
    rmse: float
    relative_rmse: float


def ziegler_nichols_ultimate(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    controller_type: str = "pid",
    min_frequency: float = 1e-4,
    max_frequency: float | None = None,
    points: int = 4000,
) -> TuningResult:
    """Calcula ganancias Ziegler-Nichols a partir del cruce de fase -180°."""

    normalized_type = controller_type.lower()
    if normalized_type not in CONTROLLER_TYPES:
        raise AnalysisValidationError(
            "Tipo de controlador no soportado para sintonización; use p, pi o pid.",
            code="tipo_controlador_no_soportado",
            context={"controller_type": controller_type},
        )
    margins = stability_margins(
        plant,
        min_frequency=min_frequency,
        max_frequency=max_frequency,
        points=points,
    )
    if (
        margins.phase_crossover_frequency is None
        or margins.phase_crossover_magnitude is None
        or margins.phase_crossover_magnitude <= 0.0
    ):
        raise AnalysisValidationError(
            "La planta no alcanza el cruce de fase de -180°; Ziegler-Nichols por "
            "ciclo límite no aplica en el rango analizado.",
            code="margen_infinito",
        )
    ultimate_period = 2.0 * math.pi / margins.phase_crossover_frequency
    ultimate_gain = 1.0 / margins.phase_crossover_magnitude
    if not math.isfinite(ultimate_period) or not math.isfinite(ultimate_gain):
        raise AnalysisValidationError(
            "El ciclo límite calculado no es finito.",
            code="sintonizacion_invalida",
        )
    if normalized_type == "p":
        kp = 0.5 * ultimate_gain
        ki = 0.0
        kd = 0.0
    elif normalized_type == "pi":
        kp = 0.45 * ultimate_gain
        integral_time = ultimate_period / 1.2
        ki = kp / integral_time
        kd = 0.0
    else:
        kp = 0.6 * ultimate_gain
        integral_time = 0.5 * ultimate_period
        derivative_time = 0.125 * ultimate_period
        ki = kp / integral_time
        kd = kp * derivative_time
    return TuningResult(
        method="ziegler_nichols_ultimate",
        controller_type=normalized_type,
        gains=PidGains(kp=float(kp), ki=float(ki), kd=float(kd)),
        ultimate_gain=float(ultimate_gain),
        ultimate_period=float(ultimate_period),
    )


def validate_fopdt_model(model: FopdtModel) -> None:
    """Valida un FOPDT con tiempo muerto positivo."""

    values = (model.gain, model.time_constant, model.delay)
    if any(not math.isfinite(value) for value in values):
        raise AnalysisValidationError(
            "El modelo FOPDT debe tener parámetros finitos.",
            code="modelo_fopdt_invalido",
        )
    if model.gain == 0.0:
        raise AnalysisValidationError(
            "La ganancia del modelo FOPDT no puede ser cero.",
            code="modelo_fopdt_invalido",
        )
    if model.time_constant <= 0.0:
        raise AnalysisValidationError(
            "La constante de tiempo del modelo FOPDT debe ser positiva.",
            code="modelo_fopdt_invalido",
        )
    if model.delay <= 0.0:
        raise AnalysisValidationError(
            "El tiempo muerto del modelo FOPDT debe ser positivo para sintonización FOPDT.",
            code="modelo_fopdt_invalido",
        )


def ziegler_nichols_open_loop(
    model: FopdtModel,
    *,
    controller_type: str = "pid",
) -> TuningResult:
    """Calcula ganancias Ziegler-Nichols en lazo abierto desde un modelo FOPDT."""

    normalized_type = controller_type.lower()
    if normalized_type not in CONTROLLER_TYPES:
        raise AnalysisValidationError(
            "Tipo de controlador no soportado para sintonización; use p, pi o pid.",
            code="tipo_controlador_no_soportado",
            context={"controller_type": controller_type},
        )
    validate_fopdt_model(model)
    base = model.time_constant / (model.gain * model.delay)
    if normalized_type == "p":
        kp = base
        ki = 0.0
        kd = 0.0
    elif normalized_type == "pi":
        kp = 0.9 * base
        integral_time = model.delay / 0.3
        ki = kp / integral_time
        kd = 0.0
    else:
        kp = 1.2 * base
        integral_time = 2.0 * model.delay
        derivative_time = 0.5 * model.delay
        ki = kp / integral_time
        kd = kp * derivative_time
    if any(not math.isfinite(value) for value in (kp, ki, kd)):
        raise AnalysisValidationError(
            "Las ganancias Ziegler-Nichols calculadas no son finitas.",
            code="sintonizacion_invalida",
        )
    return TuningResult(
        method="ziegler_nichols_open_loop",
        controller_type=normalized_type,
        gains=PidGains(kp=float(kp), ki=float(ki), kd=float(kd)),
        fopdt=model,
    )


def cohen_coon(
    model: FopdtModel,
    *,
    controller_type: str = "pid",
) -> TuningResult:
    """Calcula ganancias Cohen-Coon a partir de un FOPDT con retardo positivo."""

    normalized_type = controller_type.lower()
    if normalized_type not in CONTROLLER_TYPES:
        raise AnalysisValidationError(
            "Tipo de controlador no soportado para sintonización; use p, pi o pid.",
            code="tipo_controlador_no_soportado",
            context={"controller_type": controller_type},
        )
    validate_fopdt_model(model)
    ratio = model.delay / model.time_constant
    base = (1.0 / model.gain) * (model.time_constant / model.delay)
    if normalized_type == "p":
        kp = base * (1.0 + ratio / 3.0)
        ki = 0.0
        kd = 0.0
    elif normalized_type == "pi":
        kp = base * (0.9 + ratio / 12.0)
        integral_time = model.delay * (30.0 + 3.0 * ratio) / (9.0 + 20.0 * ratio)
        ki = kp / integral_time
        kd = 0.0
    else:
        kp = base * (1.35 + ratio / 4.0)
        integral_time = model.delay * (32.0 + 6.0 * ratio) / (13.0 + 8.0 * ratio)
        derivative_time = model.delay * 4.0 / (11.0 + 2.0 * ratio)
        ki = kp / integral_time
        kd = kp * derivative_time
    if any(not math.isfinite(value) for value in (kp, ki, kd)):
        raise AnalysisValidationError(
            "Las ganancias Cohen-Coon calculadas no son finitas.",
            code="sintonizacion_invalida",
        )
    return TuningResult(
        method="cohen_coon",
        controller_type=normalized_type,
        gains=PidGains(kp=float(kp), ki=float(ki), kd=float(kd)),
        fopdt=model,
    )


def _crossing_time(
    time: Sequence[float],
    normalized: Sequence[float],
    level: float,
) -> float:
    for index in range(len(normalized) - 1):
        first = normalized[index]
        second = normalized[index + 1]
        if (first <= level <= second) or (second <= level <= first):
            denominator = second - first
            if denominator == 0.0:
                return float(time[index])
            fraction = (level - first) / denominator
            return float(time[index] + fraction * (time[index + 1] - time[index]))
    raise AnalysisValidationError(
        f"La respuesta no alcanza el {level * 100:.1f}% del cambio total.",
        code="respuesta_incompleta",
        context={"level": level},
    )


def fit_fopdt_step(
    time: Sequence[float],
    response: Sequence[float],
    *,
    step_amplitude: float = 1.0,
) -> tuple[FopdtModel, FopdtFit]:
    """Ajusta un FOPDT por dos puntos (28,3 % y 63,2 %) a una respuesta escalón."""

    times = [float(value) for value in time]
    values = [float(value) for value in response]
    if len(times) != len(values):
        raise AnalysisValidationError(
            "Los vectores de tiempo y respuesta deben tener la misma longitud.",
            code="csv_invalido",
        )
    if len(times) < 3:
        raise AnalysisValidationError(
            "El ajuste FOPDT requiere al menos tres muestras.",
            code="csv_invalido",
        )
    if any(not math.isfinite(value) for value in (*times, *values)):
        raise AnalysisValidationError(
            "El CSV contiene valores no finitos.",
            code="csv_invalido",
        )
    if any(second <= first for first, second in zip(times, times[1:], strict=False)):
        raise AnalysisValidationError(
            "Los tiempos del CSV deben ser estrictamente crecientes.",
            code="csv_invalido",
        )
    if (
        isinstance(step_amplitude, bool)
        or not isinstance(step_amplitude, (int, float))
        or not math.isfinite(step_amplitude)
        or step_amplitude <= 0.0
    ):
        raise AnalysisValidationError(
            "La amplitud del escalón debe ser un número positivo finito.",
            code="escalon_invalido",
        )
    initial = values[0]
    final = values[-1]
    change = final - initial
    if abs(change) <= 1e-12 * max(1.0, abs(initial), abs(final)):
        raise AnalysisValidationError(
            "La respuesta del CSV no tiene un cambio observable.",
            code="respuesta_sin_cambio",
        )
    tail_size = min(len(values), max(2, len(values) // 10))
    tail_change = abs(values[-1] - values[-tail_size])
    if tail_change > 0.05 * abs(change):
        raise AnalysisValidationError(
            "La respuesta del CSV no ha alcanzado el estado estacionario.",
            code="respuesta_incompleta",
        )
    normalized = [(value - initial) / change for value in values]
    t28 = _crossing_time(times, normalized, 0.283)
    t63 = _crossing_time(times, normalized, 0.632)
    time_constant = 1.5 * (t63 - t28)
    if time_constant <= 0.0:
        raise AnalysisValidationError(
            "El ajuste FOPDT no pudo obtener una constante de tiempo positiva.",
            code="ajuste_fopdt_invalido",
        )
    delay = max(0.0, t63 - time_constant)
    gain = change / float(step_amplitude)
    model = FopdtModel(
        gain=float(gain),
        time_constant=float(time_constant),
        delay=float(delay),
    )
    if not math.isfinite(gain) or gain == 0.0:
        raise AnalysisValidationError(
            "La ganancia ajustada del FOPDT no es válida.",
            code="ajuste_fopdt_invalido",
        )
    squared_errors: list[float] = []
    for time_value, response_value in zip(times, values, strict=True):
        elapsed = time_value - delay
        if elapsed <= 0.0:
            predicted = initial
        else:
            predicted = initial + change * (1.0 - math.exp(-elapsed / time_constant))
        squared_errors.append((response_value - predicted) ** 2)
    rmse = math.sqrt(sum(squared_errors) / len(squared_errors))
    relative_rmse = rmse / max(abs(change), 1e-12)
    fit = FopdtFit(
        samples=len(times),
        step_amplitude=float(step_amplitude),
        rmse=float(rmse),
        relative_rmse=float(relative_rmse),
    )
    return model, fit
