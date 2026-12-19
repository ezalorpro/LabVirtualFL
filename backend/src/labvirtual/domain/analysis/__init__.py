"""Análisis clásico de plantas lineales y sintonización PID básica."""

from .closed_loop import (
    ClosedLoopSensitivityResult,
    ParametricSweepResult,
    ParametricSweepRun,
    closed_loop_sensitivities,
    parametric_pid_sweep,
)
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
from .rational import pade_delay_polynomials, rationalize_plant, validate_pade_order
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
    ziegler_nichols_open_loop,
    ziegler_nichols_ultimate,
)
from .version import ANALYSIS_SEMANTICS_VERSION

__all__ = [
    "AnalysisError",
    "AnalysisValidationError",
    "ANALYSIS_SEMANTICS_VERSION",
    "ClosedLoopSensitivityResult",
    "ComplexPair",
    "FrequencyResponse",
    "FopdtFit",
    "FopdtModel",
    "ParametricSweepResult",
    "ParametricSweepRun",
    "PidGains",
    "PolesZeros",
    "RootLocusBranchPoint",
    "RootLocusResult",
    "StabilityMargins",
    "TuningResult",
    "closed_loop_sensitivities",
    "cohen_coon",
    "fit_fopdt_step",
    "frequency_response",
    "impulse_response",
    "log_frequency_grid",
    "parametric_pid_sweep",
    "poles_zeros",
    "root_locus",
    "pade_delay_polynomials",
    "rationalize_plant",
    "stability_margins",
    "step_response",
    "validate_pade_order",
    "validate_fopdt_model",
    "ziegler_nichols_open_loop",
    "ziegler_nichols_ultimate",
]
