"""Tipos inmutables del escenario, el solucionador y el resultado de simulación."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Protocol, runtime_checkable

from ..control import Controller, SignalConditioner, StateSpaceModel, TimeDomain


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


@dataclass(frozen=True)
class SimulationResult:
    """Series temporales, estado, métricas y trazabilidad de una simulación."""

    time: tuple[float, ...]
    reference: tuple[float, ...]
    output: tuple[float, ...]
    control: tuple[float, ...]
    applied_control: tuple[float, ...]
    state: tuple[tuple[float, ...], ...]
    metrics: Mapping[str, float]
    diagnostics: tuple[str, ...]
    time_domain: TimeDomain
    horizon: float
    step: float
    solver_options: SolverOptions | None
    engine_versions: tuple[tuple[str, str], ...]
    simulation_version: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "metrics", MappingProxyType(dict(self.metrics)))
