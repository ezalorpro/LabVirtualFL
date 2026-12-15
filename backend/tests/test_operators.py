from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from labvirtual.domain.fuzzy import (
    AggregationMethod,
    AndMethod,
    Connector,
    ImplicationMethod,
    NegationMethod,
    OrMethod,
    ValidationError,
    aggregate,
    and_grade,
    implicate,
    negate_grade,
    or_grade,
)
from labvirtual.domain.fuzzy.operators import (
    validate_aggregation_method,
    validate_and_method,
    validate_implication_method,
    validate_negation_method,
    validate_or_method,
)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (0.0, 0.0),
        (0.0, 0.5),
        (0.25, 0.5),
        (0.5, 0.5),
        (0.5, 1.0),
        (1.0, 1.0),
    ],
)
def test_min_and_max_tables(left: float, right: float) -> None:
    assert and_grade(AndMethod.MIN, left, right) == pytest.approx(min(left, right))
    assert or_grade(OrMethod.MAX, left, right) == pytest.approx(max(left, right))


def test_product_conjunction_and_zero_annihilator() -> None:
    assert and_grade(AndMethod.PRODUCT, 0.25, 0.5) == pytest.approx(0.125)
    assert and_grade(AndMethod.PRODUCT, 0.0, 0.7) == 0.0


def test_negation_is_standard_and_self_inverse() -> None:
    for value in (0.0, 0.25, 0.5, 1.0):
        negated = negate_grade(NegationMethod.STANDARD, value)
        assert negated == pytest.approx(1.0 - value)
        assert negate_grade(NegationMethod.STANDARD, negated) == pytest.approx(value)


def test_implication_methods() -> None:
    assert implicate(ImplicationMethod.MIN, 0.5, 0.25) == pytest.approx(0.25)
    assert implicate(ImplicationMethod.MIN, 0.5, 0.75) == pytest.approx(0.5)
    assert implicate(ImplicationMethod.PRODUCT, 0.5, 0.25) == pytest.approx(0.125)
    assert implicate(ImplicationMethod.PRODUCT, 0.5, 0.75) == pytest.approx(0.375)
    assert aggregate(AggregationMethod.MAX, 0.25, 0.5) == pytest.approx(0.5)
    assert aggregate(AggregationMethod.MAX, 0.75, 0.5) == pytest.approx(0.75)


@given(
    a=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
    b=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
    c=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
)
@settings(max_examples=50, deadline=None)
def test_operator_commutativity_and_associativity(a: float, b: float, c: float) -> None:
    assert and_grade(AndMethod.MIN, a, b) == pytest.approx(and_grade(AndMethod.MIN, b, a))
    assert and_grade(AndMethod.PRODUCT, a, b) == pytest.approx(and_grade(AndMethod.PRODUCT, b, a))
    assert or_grade(OrMethod.MAX, a, b) == pytest.approx(or_grade(OrMethod.MAX, b, a))

    left = and_grade(AndMethod.PRODUCT, and_grade(AndMethod.PRODUCT, a, b), c)
    right = and_grade(AndMethod.PRODUCT, a, and_grade(AndMethod.PRODUCT, b, c))
    assert left == pytest.approx(right)

    left_or = or_grade(OrMethod.MAX, or_grade(OrMethod.MAX, a, b), c)
    right_or = or_grade(OrMethod.MAX, a, or_grade(OrMethod.MAX, b, c))
    assert left_or == pytest.approx(right_or)


@pytest.mark.parametrize(
    ("validator", "value"),
    [
        (validate_and_method, "min"),
        (validate_or_method, "max"),
        (validate_negation_method, "standard"),
        (validate_implication_method, "min"),
        (validate_aggregation_method, "max"),
    ],
)
def test_unknown_operator_is_rejected(validator, value) -> None:
    with pytest.raises(ValidationError) as exc_info:
        validator(value)
    assert exc_info.value.code == "operador_desconocido"


@pytest.mark.parametrize("bad", [-0.1, 1.1, float("nan"), float("inf"), True])
def test_invalid_grade_is_rejected(bad) -> None:
    with pytest.raises(ValidationError) as exc_info:
        and_grade(AndMethod.MIN, bad, 0.5)
    assert exc_info.value.code == "grado_invalido"


def test_connector_values_are_explicit() -> None:
    assert Connector.AND.value == "and"
    assert Connector.OR.value == "or"
