"""Operadores difusos explícitos y validados."""

from __future__ import annotations

import math
from enum import StrEnum

from .errors import ValidationError


class Connector(StrEnum):
    """Conector único que combina los antecedentes de una regla."""

    AND = "and"
    OR = "or"


class AndMethod(StrEnum):
    """Conjunción difusa."""

    MIN = "min"
    PRODUCT = "product"


class OrMethod(StrEnum):
    """Disyunción difusa."""

    MAX = "max"


class NegationMethod(StrEnum):
    """Negación difusa estándar."""

    STANDARD = "standard"


class ImplicationMethod(StrEnum):
    """Implicación Mamdani."""

    MIN = "min"
    PRODUCT = "product"


class AggregationMethod(StrEnum):
    """Agregación Mamdani."""

    MAX = "max"


class TskAggregation(StrEnum):
    """Combinación de consecuentes TSK."""

    WEIGHTED_AVERAGE = "weighted_average"


class OutOfRangePolicy(StrEnum):
    """Política para entradas fuera del universo de discurso."""

    ERROR = "error"
    CLIP = "clip"


def _validate_grade(value: float, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(
            f"El grado {name} debe ser un número.",
            code="grado_invalido",
            context={"name": name, "value": value},
        )
    grade = float(value)
    if not math.isfinite(grade) or grade < 0.0 or grade > 1.0:
        raise ValidationError(
            f"El grado {name} debe ser finito y estar en [0, 1].",
            code="grado_invalido",
            context={"name": name, "value": value},
        )
    return grade


def _require_enum(value: object, enum_type: type[StrEnum], code: str, name: str) -> None:
    if not isinstance(value, enum_type):
        raise ValidationError(
            f"{name} desconocido: {value!r}.",
            code=code,
            context={"name": name, "value": value},
        )


def validate_and_method(method: object) -> None:
    _require_enum(method, AndMethod, "operador_desconocido", "método AND")


def validate_or_method(method: object) -> None:
    _require_enum(method, OrMethod, "operador_desconocido", "método OR")


def validate_negation_method(method: object) -> None:
    _require_enum(method, NegationMethod, "operador_desconocido", "método de negación")


def validate_implication_method(method: object) -> None:
    _require_enum(method, ImplicationMethod, "operador_desconocido", "método de implicación")


def validate_aggregation_method(method: object) -> None:
    _require_enum(method, AggregationMethod, "operador_desconocido", "método de agregación")


def validate_tsk_aggregation(method: object) -> None:
    _require_enum(method, TskAggregation, "operador_desconocido", "agregación TSK")


def validate_out_of_range_policy(policy: object) -> None:
    _require_enum(policy, OutOfRangePolicy, "politica_fuera_de_rango_desconocida", "política")


def and_grade(method: AndMethod, left: float, right: float) -> float:
    """Aplica la conjunción configurada."""

    validate_and_method(method)
    a = _validate_grade(left, name="izquierdo")
    b = _validate_grade(right, name="derecho")
    if method is AndMethod.MIN:
        return min(a, b)
    return a * b


def or_grade(method: OrMethod, left: float, right: float) -> float:
    """Aplica la disyunción configurada."""

    validate_or_method(method)
    a = _validate_grade(left, name="izquierdo")
    b = _validate_grade(right, name="derecho")
    return max(a, b)


def negate_grade(method: NegationMethod, grade: float) -> float:
    """Aplica la negación estándar ``1 - μ``."""

    validate_negation_method(method)
    value = _validate_grade(grade, name="de negación")
    return 1.0 - value


def implicate(method: ImplicationMethod, activation: float, grade: float) -> float:
    """Aplica la implicación Mamdani a un grado de membresía del consecuente."""

    validate_implication_method(method)
    a = _validate_grade(activation, name="de activación")
    mu = _validate_grade(grade, name="de membresía")
    if method is ImplicationMethod.MIN:
        return min(a, mu)
    return a * mu


def aggregate(method: AggregationMethod, current: float, contribution: float) -> float:
    """Agrega una contribución al conjunto de salida Mamdani."""

    validate_aggregation_method(method)
    a = _validate_grade(current, name="actual")
    b = _validate_grade(contribution, name="de contribución")
    return max(a, b)
