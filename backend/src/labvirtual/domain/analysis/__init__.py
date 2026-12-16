"""Análisis clásico de plantas lineales y sintonización PID básica."""

from .errors import AnalysisError, AnalysisValidationError
from .frequency import (
    ComplexPair,
    FrequencyResponse,
    PolesZeros,
    StabilityMargins,
    frequency_response,
    log_frequency_grid,
    poles_zeros,
    stability_margins,
)
from .rootlocus import RootLocusBranchPoint, RootLocusResult, root_locus
from .step import impulse_response, step_response
from .tuning import (
    FopdtFit,
    FopdtModel,
    PidGains,
    TuningResult,
    cohen_coon,
    fit_fopdt_step,
    validate_fopdt_model,
    ziegler_nichols_ultimate,
)

__all__ = [
    "AnalysisError",
    "AnalysisValidationError",
    "ComplexPair",
    "FrequencyResponse",
    "FopdtFit",
    "FopdtModel",
    "PidGains",
    "PolesZeros",
    "RootLocusBranchPoint",
    "RootLocusResult",
    "StabilityMargins",
    "TuningResult",
    "cohen_coon",
    "fit_fopdt_step",
    "frequency_response",
    "impulse_response",
    "log_frequency_grid",
    "poles_zeros",
    "root_locus",
    "stability_margins",
    "step_response",
    "validate_fopdt_model",
    "ziegler_nichols_ultimate",
]
