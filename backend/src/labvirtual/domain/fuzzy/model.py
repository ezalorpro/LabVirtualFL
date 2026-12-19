"""Modelo inmutable del dominio difuso (Mamdani y TSK)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType

from .defuzzification import DefuzzMethod
from .membership import MembershipKind
from .operators import (
    AggregationMethod,
    AndMethod,
    Connector,
    ImplicationMethod,
    NegationMethod,
    OrMethod,
    OutOfRangePolicy,
    TskAggregation,
)


class InferenceType(StrEnum):
    """Tipo de inferencia de un sistema difuso."""

    MAMDANI = "mamdani"
    TSK = "tsk"


class TskConsequentKind(StrEnum):
    """Orden del consecuente TSK."""

    CONSTANT = "constant"
    LINEAR = "linear"


@dataclass(frozen=True)
class Term:
    """Término lingüístico con su función de membresía."""

    label: str
    kind: MembershipKind
    parameters: tuple[float, ...]


@dataclass(frozen=True)
class InputVariable:
    """Variable de entrada con universo de discurso y términos."""

    name: str
    universe_min: float
    universe_max: float
    terms: tuple[Term, ...]
    unit: str | None = None

    @property
    def universe(self) -> tuple[float, float]:
        return (self.universe_min, self.universe_max)


@dataclass(frozen=True)
class MamdaniOutputVariable:
    """Variable de salida lingüística de Mamdani."""

    name: str
    universe_min: float
    universe_max: float
    terms: tuple[Term, ...]
    defuzz_method: DefuzzMethod
    unit: str | None = None

    @property
    def universe(self) -> tuple[float, float]:
        return (self.universe_min, self.universe_max)


@dataclass(frozen=True)
class TskOutputVariable:
    """Variable de salida numérica de TSK (sin términos ni defuzzificación)."""

    name: str
    universe_min: float
    universe_max: float
    unit: str | None = None

    @property
    def universe(self) -> tuple[float, float]:
        return (self.universe_min, self.universe_max)


@dataclass(frozen=True)
class MamdaniConfig:
    """Configuración explícita de inferencia Mamdani."""

    and_method: AndMethod = AndMethod.MIN
    or_method: OrMethod = OrMethod.MAX
    negation_method: NegationMethod = NegationMethod.STANDARD
    implication_method: ImplicationMethod = ImplicationMethod.MIN
    aggregation_method: AggregationMethod = AggregationMethod.MAX
    output_resolution: int = 1001
    out_of_range_policy: OutOfRangePolicy = OutOfRangePolicy.ERROR


@dataclass(frozen=True)
class TskConfig:
    """Configuración explícita de inferencia TSK."""

    and_method: AndMethod = AndMethod.MIN
    or_method: OrMethod = OrMethod.MAX
    negation_method: NegationMethod = NegationMethod.STANDARD
    tsk_aggregation: TskAggregation = TskAggregation.WEIGHTED_AVERAGE
    out_of_range_policy: OutOfRangePolicy = OutOfRangePolicy.ERROR


@dataclass(frozen=True)
class Antecedent:
    """Premisa que referencia una variable de entrada y un término."""

    variable: str
    term: str
    negated: bool = False


@dataclass(frozen=True)
class MamdaniConsequent:
    """Consecuente lingüístico ponderado de una regla Mamdani."""

    variable: str
    term: str
    weight: float = 1.0


@dataclass(frozen=True)
class TskConsequent:
    """Consecuente constante o lineal de una regla TSK.

    Los coeficientes se guardan como pares ``(variable_de_entrada, coeficiente)``
    para ser inmutables y deterministas. El motor los consulta por nombre, de
    modo que reordenar las variables de entrada no cambia el resultado.
    """

    variable: str
    constant: float
    coefficients: tuple[tuple[str, float], ...] = ()
    weight: float = 1.0
    kind: TskConsequentKind = TskConsequentKind.CONSTANT

    @classmethod
    def from_constant(
        cls,
        variable: str,
        constant: float,
        *,
        weight: float = 1.0,
    ) -> TskConsequent:
        return cls(
            variable=variable,
            constant=constant,
            coefficients=(),
            weight=weight,
            kind=TskConsequentKind.CONSTANT,
        )

    @classmethod
    def from_linear(
        cls,
        variable: str,
        constant: float,
        coefficients: Mapping[str, float],
        *,
        weight: float = 1.0,
    ) -> TskConsequent:
        return cls(
            variable=variable,
            constant=constant,
            coefficients=tuple(sorted(coefficients.items())),
            weight=weight,
            kind=TskConsequentKind.LINEAR,
        )


@dataclass(frozen=True)
class MamdaniRule:
    """Regla Mamdani con antecedentes, conector y consecuentes ponderados."""

    antecedents: tuple[Antecedent, ...]
    consequents: tuple[MamdaniConsequent, ...]
    connector: Connector = Connector.AND
    enabled: bool = True
    label: str | None = None


@dataclass(frozen=True)
class TskRule:
    """Regla TSK con antecedentes, conector y consecuentes funcionales."""

    antecedents: tuple[Antecedent, ...]
    consequents: tuple[TskConsequent, ...]
    connector: Connector = Connector.AND
    enabled: bool = True
    label: str | None = None


@dataclass(frozen=True)
class MamdaniSystem:
    """Agregado completo de un sistema de inferencia Mamdani."""

    inputs: tuple[InputVariable, ...]
    outputs: tuple[MamdaniOutputVariable, ...]
    rules: tuple[MamdaniRule, ...]
    config: MamdaniConfig = field(default_factory=MamdaniConfig)
    name: str = ""


@dataclass(frozen=True)
class TskSystem:
    """Agregado completo de un sistema de inferencia TSK."""

    inputs: tuple[InputVariable, ...]
    outputs: tuple[TskOutputVariable, ...]
    rules: tuple[TskRule, ...]
    config: TskConfig = field(default_factory=TskConfig)
    name: str = ""


@dataclass(frozen=True)
class TermGrade:
    """Grado de pertenencia de un término durante la fuzzificación."""

    variable: str
    term: str
    grade: float


@dataclass(frozen=True)
class AntecedentTrace:
    """Evaluación de un antecedente, con su grado antes y después de negar."""

    variable: str
    term: str
    negated: bool
    raw_grade: float
    grade: float


@dataclass(frozen=True)
class ConsequentTrace:
    """Contribución de un consecuente a una salida."""

    variable: str
    term: str | None
    weight: float
    activation: float
    value: float | None = None


@dataclass(frozen=True)
class RuleTrace:
    """Traza del disparo y los consecuentes de una regla."""

    rule_index: int
    label: str | None
    enabled: bool
    firing_strength: float
    antecedents: tuple[AntecedentTrace, ...]
    consequents: tuple[ConsequentTrace, ...]


@dataclass(frozen=True)
class OutputAggregateTrace:
    """Curva agregada y valor nítido de una salida Mamdani."""

    variable: str
    x_values: tuple[float, ...]
    aggregated: tuple[float, ...]
    crisp_value: float
    defuzz_method: str


@dataclass(frozen=True)
class InferenceTrace:
    """Traza opcional de fuzzificación, reglas, entradas recortadas y agregados."""

    fuzzification: tuple[TermGrade, ...]
    rules: tuple[RuleTrace, ...]
    clipped_inputs: tuple[tuple[str, float, float], ...] = ()
    output_aggregates: tuple[OutputAggregateTrace, ...] = ()


@dataclass(frozen=True)
class EvaluationResult:
    """Salida de una evaluación con su configuración efectiva y versión."""

    inference_type: InferenceType
    engine_version: str
    config: MamdaniConfig | TskConfig
    outputs: Mapping[str, float]
    input_values: Mapping[str, float]
    clipped_inputs: tuple[tuple[str, float, float], ...] = ()
    output_resolution: int | None = None
    trace: InferenceTrace | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "outputs", MappingProxyType(dict(self.outputs)))
        object.__setattr__(self, "input_values", MappingProxyType(dict(self.input_values)))
