"""Tipos inmutables del escenario, el solucionador y el resultado de simulación."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from numbers import Real
from types import MappingProxyType
from typing import Protocol, runtime_checkable

from ..control import Controller, SignalConditioner, StateSpaceModel, TimeDomain
from .errors import SimulationValidationError


class ReferenceSignal(Protocol):
    """Señal de referencia evaluable en un instante de tiempo."""

    def value(self, time: float) -> float: ...


@dataclass(frozen=True)
class StepReference:
    """Escalón constante desde el instante indicado."""

    initial_value: float = 0.0
    final_value: float = 1.0
    step_time: float = 0.0

    def value(self, time: float) -> float:
        return self.final_value if time >= self.step_time else self.initial_value


@dataclass(frozen=True)
class RampReference:
    """Rampa lineal desde ``start_time`` con saturación opcional en ``final_value``."""

    initial_value: float = 0.0
    slope: float = 1.0
    start_time: float = 0.0
    final_value: float | None = None

    def value(self, time: float) -> float:
        if time < self.start_time:
            return self.initial_value
        result = self.initial_value + self.slope * (time - self.start_time)
        if self.final_value is not None:
            if self.slope >= 0.0:
                return min(result, self.final_value)
            return max(result, self.final_value)
        return result


@dataclass(frozen=True)
class SineReference:
    """Referencia senoidal a partir de ``start_time``."""

    offset: float = 0.0
    amplitude: float = 1.0
    frequency_hz: float = 0.25
    phase_rad: float = 0.0
    start_time: float = 0.0

    def value(self, time: float) -> float:
        if time < self.start_time:
            return self.offset
        angle = 2.0 * math.pi * self.frequency_hz * (time - self.start_time) + self.phase_rad
        return self.offset + self.amplitude * math.sin(angle)


@dataclass(frozen=True)
class PulseReference:
    """Pulso único o tren periódico de pulsos a partir de ``start_time``."""

    initial_value: float = 0.0
    pulse_value: float = 1.0
    start_time: float = 0.0
    duration: float = 1.0
    period: float | None = None

    def __post_init__(self) -> None:
        values = (
            ("initial_value", self.initial_value),
            ("pulse_value", self.pulse_value),
            ("start_time", self.start_time),
            ("duration", self.duration),
        )
        for name, value in values:
            if (
                isinstance(value, bool)
                or not isinstance(value, Real)
                or not math.isfinite(float(value))
            ):
                raise SimulationValidationError(
                    f"El parámetro {name} del pulso debe ser un número finito.",
                    code="referencia_invalida",
                    context={name: value},
                )
        if self.duration <= 0.0:
            raise SimulationValidationError(
                "La duración del pulso debe ser positiva.",
                code="referencia_invalida",
                context={"duration": self.duration},
            )
        if self.period is not None:
            if (
                isinstance(self.period, bool)
                or not isinstance(self.period, Real)
                or not math.isfinite(float(self.period))
            ):
                raise SimulationValidationError(
                    "El periodo del tren de pulsos debe ser un número finito.",
                    code="referencia_invalida",
                    context={"period": self.period},
                )
            if self.period <= 0.0:
                raise SimulationValidationError(
                    "El periodo del tren de pulsos debe ser positivo.",
                    code="referencia_invalida",
                    context={"period": self.period},
                )
            if self.period <= self.duration:
                raise SimulationValidationError(
                    "El periodo del tren de pulsos debe ser estrictamente mayor que la duración.",
                    code="referencia_invalida",
                    context={"period": self.period, "duration": self.duration},
                )

    def value(self, time: float) -> float:
        if time < self.start_time:
            return self.initial_value
        elapsed = time - self.start_time
        if self.period is None:
            return self.pulse_value if elapsed < self.duration else self.initial_value
        phase = elapsed % self.period
        return self.pulse_value if phase < self.duration else self.initial_value


@dataclass(frozen=True)
class DisturbanceConfig:
    """Perturbación escalón o pulso aplicada a la entrada o salida de la planta."""

    amplitude: float = 0.0
    start_time: float = 0.0
    duration: float | None = None
    target: str = "plant_input"

    def value(self, time: float) -> float:
        if time < self.start_time:
            return 0.0
        if self.duration is not None and time >= self.start_time + self.duration:
            return 0.0
        return self.amplitude


@dataclass(frozen=True)
class NoiseConfig:
    """Ruido gaussiano aditivo y reproducible en la señal medida."""

    std: float = 0.0
    seed: int = 0


@dataclass(frozen=True)
class SolverOptions:
    """Opciones explícitas del integrador continuo."""

    method: str = "RK45"
    rtol: float = 1e-6
    atol: float = 1e-9
    max_step: float | None = None


@dataclass(frozen=True)
class ContinuousStepResult:
    """Estado final de una integración sobre un intervalo."""

    state: tuple[float, ...]
    success: bool = True
    message: str = ""


@runtime_checkable
class ContinuousSolver(Protocol):
    """Puerto de integración para plantas continuas lineales."""

    def integrate_linear_system(
        self,
        *,
        A: tuple[tuple[float, ...], ...],
        B: tuple[tuple[float, ...], ...],
        control: float,
        initial_state: tuple[float, ...],
        t_start: float,
        t_end: float,
        options: SolverOptions,
    ) -> ContinuousStepResult: ...


@dataclass(frozen=True)
class SimulationScenario:
    """Planta, controlador, referencia, horizonte, paso y condiciones iniciales."""

    plant: StateSpaceModel
    controller: Controller
    reference: ReferenceSignal
    horizon: float
    step: float
    initial_state: tuple[float, ...] = ()
    solver_options: SolverOptions = field(default_factory=SolverOptions)
    sensor: SignalConditioner | None = None
    actuator: SignalConditioner | None = None
    disturbance: DisturbanceConfig | None = None
    sensor_noise: NoiseConfig | None = None


@dataclass(frozen=True)
class SimulationResult:
    """Series temporales, estado, métricas y trazabilidad de una simulación."""

    time: tuple[float, ...]
    reference: tuple[float, ...]
    output: tuple[float, ...]
    control: tuple[float, ...]
    applied_control: tuple[float, ...]
    state: tuple[tuple[float, ...], ...]
    metrics: Mapping[str, float | None]
    diagnostics: tuple[str, ...]
    time_domain: TimeDomain
    horizon: float
    step: float
    solver_options: SolverOptions | None
    engine_versions: tuple[tuple[str, str], ...]
    simulation_version: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "metrics", MappingProxyType(dict(self.metrics)))
