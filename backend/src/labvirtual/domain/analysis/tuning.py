"""Sintonización PID por Ziegler-Nichols de ciclo límite."""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..control import TransferFunctionPlant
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
    ultimate_gain: float
    ultimate_period: float


def ziegler_nichols_ultimate(
    plant: TransferFunctionPlant,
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
