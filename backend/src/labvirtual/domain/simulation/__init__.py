"""Contrato y núcleo de simulación de lazos de control en dominio puro."""

from .errors import (
    SimulationError,
    SimulationValidationError,
    SolverError,
)
from .models import (
    ContinuousSolver,
    ContinuousStepResult,
    DisturbanceConfig,
    NoiseConfig,
    PulseReference,
    RampReference,
    ReferenceSignal,
    SimulationResult,
    SimulationScenario,
    SineReference,
    SolverOptions,
    StepReference,
)
from .runner import simulate, validate_scenario, validate_solver_options
from .version import SIMULATION_SEMANTICS_VERSION

__all__ = [
    "ContinuousSolver",
    "ContinuousStepResult",
    "DisturbanceConfig",
    "NoiseConfig",
    "PulseReference",
    "RampReference",
    "ReferenceSignal",
    "SIMULATION_SEMANTICS_VERSION",
    "SimulationError",
    "SimulationResult",
    "SimulationScenario",
    "SimulationValidationError",
    "SineReference",
    "SolverError",
    "SolverOptions",
    "StepReference",
    "simulate",
    "validate_scenario",
    "validate_solver_options",
]
