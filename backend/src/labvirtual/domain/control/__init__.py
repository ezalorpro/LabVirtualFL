"""Modelos lineales, controladores y bloques de control del dominio."""

from .blocks import (
    HYBRID_BLOCK_TYPES,
    SIGNAL_SOURCES,
    CompositeController,
    PlantBlockDefinition,
    SignalConditioner,
    build_composite_controller,
)
from .controllers import Controller, FuzzyController, OpenLoopController, PidController
from .errors import ControlError, ControlValidationError
from .plants import (
    DISCRETIZATION_METHODS,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
    state_space_from_sequences,
    to_transfer_function,
    transfer_function_from_state_space,
    validate_state_space_model,
    validate_transfer_function_plant,
)

__all__ = [
    "DISCRETIZATION_METHODS",
    "HYBRID_BLOCK_TYPES",
    "SIGNAL_SOURCES",
    "CompositeController",
    "ControlError",
    "ControlValidationError",
    "Controller",
    "FuzzyController",
    "OpenLoopController",
    "PidController",
    "PlantBlockDefinition",
    "SignalConditioner",
    "StateSpaceModel",
    "TimeDomain",
    "TransferFunctionPlant",
    "build_composite_controller",
    "state_space_from_sequences",
    "to_transfer_function",
    "transfer_function_from_state_space",
    "validate_state_space_model",
    "validate_transfer_function_plant",
]
