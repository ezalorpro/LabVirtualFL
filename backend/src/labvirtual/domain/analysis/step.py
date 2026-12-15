"""Respuesta al escalón en lazo abierto para plantas lineales en espacio de estados."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Real

from ..control import OpenLoopController, StateSpaceModel, TimeDomain
from ..simulation import (
    ContinuousSolver,
    SimulationResult,
    SimulationScenario,
    SolverOptions,
    StepReference,
    simulate,
)
from .errors import AnalysisValidationError


@dataclass(frozen=True)
class _ImpulseSignal:
    amplitude: float
    width: float

    def value(self, time: float) -> float:
        return self.amplitude if 0.0 <= time < self.width else 0.0


def _positive_step(step: float) -> float:
    if isinstance(step, bool) or not isinstance(step, Real):
        raise AnalysisValidationError(
            "step debe ser un número.",
            code="paso_invalido",
        )
    value = float(step)
    if not math.isfinite(value) or value <= 0.0:
        raise AnalysisValidationError(
            "step debe ser finito y positivo.",
            code="paso_invalido",
        )
    return value


def step_response(
    plant: StateSpaceModel,
    *,
    horizon: float,
    step: float,
    initial_state: Sequence[float] = (),
    solver: ContinuousSolver | None = None,
    solver_options: SolverOptions | None = None,
) -> SimulationResult:
    """Simula la respuesta de la planta a un escalón unitario sin realimentación."""

    try:
        initial = tuple(float(value) for value in initial_state)
    except (TypeError, ValueError) as exc:
        raise AnalysisValidationError(
            "El estado inicial debe contener números.",
            code="estado_inicial_invalido",
        ) from exc
    scenario = SimulationScenario(
        plant=plant,
        controller=OpenLoopController(),
        reference=StepReference(
            initial_value=0.0,
            final_value=1.0,
            step_time=0.0,
        ),
        horizon=horizon,
        step=step,
        initial_state=initial,
        solver_options=solver_options or SolverOptions(),
    )
    return simulate(scenario, solver)


def impulse_response(
    plant: StateSpaceModel,
    *,
    horizon: float,
    step: float,
    initial_state: Sequence[float] = (),
    solver: ContinuousSolver | None = None,
    solver_options: SolverOptions | None = None,
) -> SimulationResult:
    """Respuesta a un impulso unitario en la entrada de la planta.

    En dominio discreto el impulso vale 1 en la primera muestra. En continuo se
    aproxima por un pulso de duración ``step`` y área unitaria, coherente con la
    entrada constante por intervalo que usa el simulador.
    """

    width = _positive_step(step)
    try:
        initial = tuple(float(value) for value in initial_state)
    except (TypeError, ValueError) as exc:
        raise AnalysisValidationError(
            "El estado inicial debe contener números.",
            code="estado_inicial_invalido",
        ) from exc
    if plant.time_domain is TimeDomain.DISCRETE:
        reference = _ImpulseSignal(amplitude=1.0, width=width)
    else:
        reference = _ImpulseSignal(amplitude=1.0 / width, width=width)
    scenario = SimulationScenario(
        plant=plant,
        controller=OpenLoopController(),
        reference=reference,
        horizon=horizon,
        step=width,
        initial_state=initial,
        solver_options=solver_options or SolverOptions(),
    )
    return simulate(scenario, solver)
