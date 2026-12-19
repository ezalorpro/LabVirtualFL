"""API pública del dominio difuso.

Expone el modelo, la validación, los operadores, la defuzzificación y los dos
motores detrás de un contrato común de evaluación.
"""

from .coverage import CoverageAuditResult, audit_rule_coverage
from .defuzzification import DefuzzMethod, defuzzify
from .engine import FuzzyEngine
from .errors import (
    DefuzzificationError,
    DomainError,
    FuzzyEvaluationError,
    NonFiniteResultError,
    NoRulesActivatedError,
    OutOfRangeInputError,
    UndefinedTskOutputError,
    ValidationError,
)
from .helpers import convert_membership_parameters, generate_uniform_partition
from .mamdani import MamdaniEngine
from .membership import (
    MembershipKind,
    membership,
    membership_array,
    validate_membership_parameters,
)
from .model import (
    Antecedent,
    AntecedentTrace,
    ConsequentTrace,
    EvaluationResult,
    InferenceTrace,
    InferenceType,
    InputVariable,
    MamdaniConfig,
    MamdaniConsequent,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    OutputAggregateTrace,
    RuleTrace,
    Term,
    TermGrade,
    TskConfig,
    TskConsequent,
    TskConsequentKind,
    TskOutputVariable,
    TskRule,
    TskSystem,
)
from .operators import (
    AggregationMethod,
    AndMethod,
    Connector,
    ImplicationMethod,
    NegationMethod,
    OrMethod,
    OutOfRangePolicy,
    TskAggregation,
    aggregate,
    and_grade,
    implicate,
    negate_grade,
    or_grade,
)
from .tsk import TskEngine
from .validation import validate_mamdani_system, validate_tsk_system
from .version import MAMDANI_SEMANTICS_VERSION, TSK_SEMANTICS_VERSION


def build_engine(system: MamdaniSystem | TskSystem) -> FuzzyEngine:
    """Construye el motor correspondiente al tipo de inferencia del sistema."""

    if isinstance(system, MamdaniSystem):
        return MamdaniEngine(system)
    if isinstance(system, TskSystem):
        return TskEngine(system)
    raise ValidationError(
        "Tipo de sistema difuso no soportado.",
        code="tipo_inferencia_incompatible",
        context={"system": system},
    )


__all__ = [
    "AggregationMethod",
    "AndMethod",
    "Antecedent",
    "AntecedentTrace",
    "ConsequentTrace",
    "Connector",
    "CoverageAuditResult",
    "DefuzzificationError",
    "DefuzzMethod",
    "DomainError",
    "EvaluationResult",
    "FuzzyEngine",
    "FuzzyEvaluationError",
    "ImplicationMethod",
    "InferenceTrace",
    "InferenceType",
    "InputVariable",
    "MAMDANI_SEMANTICS_VERSION",
    "MamdaniConfig",
    "MamdaniConsequent",
    "MamdaniEngine",
    "MamdaniOutputVariable",
    "MamdaniRule",
    "MamdaniSystem",
    "MembershipKind",
    "NegationMethod",
    "NoRulesActivatedError",
    "NonFiniteResultError",
    "OrMethod",
    "OutOfRangeInputError",
    "OutOfRangePolicy",
    "OutputAggregateTrace",
    "RuleTrace",
    "TSK_SEMANTICS_VERSION",
    "Term",
    "TermGrade",
    "TskAggregation",
    "TskConsequent",
    "TskConsequentKind",
    "TskConfig",
    "TskEngine",
    "TskOutputVariable",
    "TskRule",
    "TskSystem",
    "UndefinedTskOutputError",
    "ValidationError",
    "aggregate",
    "and_grade",
    "audit_rule_coverage",
    "build_engine",
    "convert_membership_parameters",
    "defuzzify",
    "generate_uniform_partition",
    "implicate",
    "membership",
    "membership_array",
    "negate_grade",
    "or_grade",
    "validate_mamdani_system",
    "validate_membership_parameters",
    "validate_tsk_system",
]
