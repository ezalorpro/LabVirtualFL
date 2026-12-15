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
from .rootlocus import RootLocusResult, root_locus
from .step import impulse_response, step_response
from .tuning import PidGains, TuningResult, ziegler_nichols_ultimate

__all__ = [
    "AnalysisError",
    "AnalysisValidationError",
    "ComplexPair",
    "FrequencyResponse",
    "PidGains",
    "PolesZeros",
    "RootLocusResult",
    "StabilityMargins",
    "TuningResult",
    "frequency_response",
    "impulse_response",
    "log_frequency_grid",
    "poles_zeros",
    "root_locus",
    "stability_margins",
    "step_response",
    "ziegler_nichols_ultimate",
]
