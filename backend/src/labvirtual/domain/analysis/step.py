"""Respuesta al escalón en lazo abierto para plantas lineales en espacio de estados."""

from __future__ import annotations

from collections.abc import Sequence

from ..control import OpenLoopController, StateSpaceModel
from ..simulation import (
    ContinuousSolver,
    SimulationResult,
    SimulationScenario,
    SolverOptions,
    StepReference,
    simulate,
)
from .errors import AnalysisValidationError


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
