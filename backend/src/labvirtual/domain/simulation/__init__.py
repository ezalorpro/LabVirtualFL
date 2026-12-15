"""Contrato y núcleo de simulación de lazos de control en dominio puro."""

from .errors import (
    SimulationError,
    SimulationValidationError,
    SolverError,
)
from .models import (
    ContinuousSolver,
    ContinuousStepResult,
    ReferenceSignal,
    SimulationResult,
    SimulationScenario,
    SolverOptions,
    StepReference,
)
from .runner import simulate, validate_scenario, validate_solver_options
from .version import SIMULATION_SEMANTICS_VERSION

__all__ = [
    "ContinuousSolver",
    "ContinuousStepResult",
    "ReferenceSignal",
    "SIMULATION_SEMANTICS_VERSION",
    "SimulationError",
    "SimulationResult",
    "SimulationScenario",
    "SimulationValidationError",
    "SolverError",
    "SolverOptions",
    "StepReference",
    "simulate",
    "validate_scenario",
    "validate_solver_options",
]
