"""Contrato común de evaluación y utilidades compartidas por los motores."""

from __future__ import annotations

import math
from collections.abc import Mapping
from numbers import Real
from typing import Protocol

from .errors import OutOfRangeInputError, ValidationError
from .membership import membership
from .model import (
    AntecedentTrace,
    EvaluationResult,
    InferenceType,
    InputVariable,
    MamdaniConfig,
    MamdaniRule,
    TermGrade,
    TskConfig,
    TskRule,
)
from .operators import (
    Connector,
    OutOfRangePolicy,
    and_grade,
    negate_grade,
    or_grade,
    validate_out_of_range_policy,
)


class FuzzyEngine(Protocol):
    """Contrato que consumirá el simulador sin conocer el tipo concreto."""

    inference_type: InferenceType
    semantics_version: str

    def evaluate(
        self,
        inputs: Mapping[str, float],
        *,
        include_trace: bool = False,
    ) -> EvaluationResult: ...


def prepare_inputs(
    inputs: Mapping[str, float],
    variables: tuple[InputVariable, ...],
    policy: OutOfRangePolicy,
) -> tuple[dict[str, float], tuple[tuple[str, float, float], ...]]:
    """Valida presencia, tipo, finitud y rango de las entradas nítidas."""

    validate_out_of_range_policy(policy)
    if not isinstance(inputs, Mapping):
        raise ValidationError(
            "Las entradas deben proporcionarse como un mapa nombre -> valor.",
            code="entradas_invalidas",
        )
    expected = {variable.name for variable in variables}
    provided = set(inputs.keys())
    missing = sorted(expected - provided)
    extra = sorted(provided - expected)
    if missing:
        raise ValidationError(
            f"Faltan entradas obligatorias: {', '.join(missing)}.",
            code="entrada_faltante",
            context={"missing": missing},
        )
    if extra:
        raise ValidationError(
            f"Se recibieron entradas desconocidas: {', '.join(extra)}.",
            code="entrada_desconocida",
            context={"extra": extra},
        )

    effective: dict[str, float] = {}
    clipped: list[tuple[str, float, float]] = []
    for variable in variables:
        raw = inputs[variable.name]
        if isinstance(raw, bool) or not isinstance(raw, Real):
            raise ValidationError(
                f"La entrada '{variable.name}' debe ser un número.",
                code="entrada_invalida",
                context={"variable": variable.name, "value": raw},
            )
        value = float(raw)
        if not math.isfinite(value):
            raise ValidationError(
                f"La entrada '{variable.name}' debe ser finita.",
                code="entrada_no_finita",
                context={"variable": variable.name, "value": raw},
            )
        low = float(variable.universe_min)
        high = float(variable.universe_max)
        if value < low or value > high:
            if policy is OutOfRangePolicy.ERROR:
                raise OutOfRangeInputError(
                    f"La entrada '{variable.name}' vale {value} y está fuera del universo "
                    f"[{low}, {high}].",
                    context={
                        "variable": variable.name,
                        "value": value,
                        "min": low,
                        "max": high,
                        "policy": policy.value,
                    },
                )
            clipped_value = min(max(value, low), high)
            clipped.append((variable.name, value, clipped_value))
            value = clipped_value
        effective[variable.name] = value
    return effective, tuple(clipped)


def fuzzify_inputs(
    variables: tuple[InputVariable, ...],
    values: Mapping[str, float],
    *,
    collect_trace: bool,
) -> tuple[dict[str, dict[str, float]], tuple[TermGrade, ...]]:
    """Fuzzificación singleton: evalúa cada término en la entrada nítida."""

    grades: dict[str, dict[str, float]] = {}
    trace: list[TermGrade] = []
    for variable in variables:
        x = values[variable.name]
        variable_grades: dict[str, float] = {}
        for term in variable.terms:
            grade = membership(term.kind, term.parameters, x)
            variable_grades[term.label] = grade
            if collect_trace:
                trace.append(TermGrade(variable=variable.name, term=term.label, grade=grade))
        grades[variable.name] = variable_grades
    return grades, tuple(trace)


def evaluate_antecedents(
    rule: MamdaniRule | TskRule,
    grades: Mapping[str, Mapping[str, float]],
    config: MamdaniConfig | TskConfig,
    *,
    collect_trace: bool,
) -> tuple[float, tuple[AntecedentTrace, ...]]:
    """Combina los antecedentes de una regla y devuelve su grado de disparo."""

    accumulator: float | None = None
    trace: list[AntecedentTrace] = []
    for antecedent in rule.antecedents:
        raw_grade = grades[antecedent.variable][antecedent.term]
        grade = negate_grade(config.negation_method, raw_grade) if antecedent.negated else raw_grade
        if accumulator is None:
            accumulator = grade
        elif rule.connector is Connector.AND:
            accumulator = and_grade(config.and_method, accumulator, grade)
        elif rule.connector is Connector.OR:
            accumulator = or_grade(config.or_method, accumulator, grade)
        else:  # pragma: no cover - validado antes de evaluar
            raise ValidationError(
                f"Conector desconocido: {rule.connector!r}.",
                code="operador_desconocido",
            )
        if collect_trace:
            trace.append(
                AntecedentTrace(
                    variable=antecedent.variable,
                    term=antecedent.term,
                    negated=antecedent.negated,
                    raw_grade=raw_grade,
                    grade=grade,
                )
            )
    if accumulator is None:  # pragma: no cover - validado antes de evaluar
        raise ValidationError(
            "La regla no tiene antecedentes.",
            code="regla_sin_antecedentes",
        )
    return accumulator, tuple(trace)
