from __future__ import annotations

import math

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from labvirtual.domain.fuzzy import (
    MembershipKind,
    ValidationError,
    membership,
    membership_array,
    validate_membership_parameters,
)


@pytest.mark.parametrize(
    ("kind", "parameters", "points", "expected"),
    [
        (
            MembershipKind.TRIANGULAR,
            (0.0, 2.0, 4.0),
            [-1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0],
            [0.0, 0.0, 0.5, 1.0, 0.5, 0.0, 0.0],
        ),
        (
            MembershipKind.TRAPEZOIDAL,
            (0.0, 2.0, 4.0, 6.0),
            [-1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0],
            [0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 0.5, 0.0, 0.0],
        ),
        (
            MembershipKind.GAUSSIAN,
            (0.0, 1.0),
            [-1.0, 0.0, 1.0],
            [math.exp(-0.5), 1.0, math.exp(-0.5)],
        ),
        (
            MembershipKind.GAUSSIAN2,
            (0.0, 1.0, 2.0, 1.0),
            [-1.0, 0.0, 1.0, 2.0, 3.0],
            [math.exp(-0.5), 1.0, 1.0, 1.0, math.exp(-0.5)],
        ),
        (
            MembershipKind.SIGMOID,
            (0.0, 1.0),
            [-1.0, 0.0, 1.0],
            [1.0 / (1.0 + math.e), 0.5, 1.0 / (1.0 + math.exp(-1.0))],
        ),
        (
            MembershipKind.S_SHAPED,
            (1.0, 3.0),
            [0.0, 1.0, 2.0, 3.0, 4.0],
            [0.0, 0.0, 0.5, 1.0, 1.0],
        ),
        (
            MembershipKind.Z_SHAPED,
            (1.0, 3.0),
            [0.0, 1.0, 2.0, 3.0, 4.0],
            [1.0, 1.0, 0.5, 0.0, 0.0],
        ),
        (
            MembershipKind.PI_SHAPED,
            (0.0, 2.0, 4.0, 6.0),
            [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            [0.0, 0.5, 1.0, 1.0, 1.0, 0.5, 0.0],
        ),
        (
            MembershipKind.GENERALIZED_BELL,
            (1.0, 1.0, 0.0),
            [-1.0, 0.0, 1.0],
            [0.5, 1.0, 0.5],
        ),
    ],
)
def test_characteristic_points(kind, parameters, points, expected) -> None:
    for x, value in zip(points, expected, strict=True):
        assert membership(kind, parameters, x) == pytest.approx(value, abs=1e-12)


def test_difference_sigmoid_and_product_sigmoid_values() -> None:
    x = 1.0
    sigmoid_1 = 1.0 / (1.0 + math.exp(-1.0))
    sigmoid_minus_1 = 1.0 / (1.0 + math.exp(1.0))
    assert membership(
        MembershipKind.DIFFERENCE_SIGMOID,
        (0.0, 1.0, 2.0, 1.0),
        x,
    ) == pytest.approx(sigmoid_1 - sigmoid_minus_1, abs=1e-12)
    assert membership(
        MembershipKind.PRODUCT_SIGMOID,
        (0.0, 1.0, 2.0, 1.0),
        x,
    ) == pytest.approx(sigmoid_1 * sigmoid_minus_1, abs=1e-12)


@pytest.mark.parametrize(
    ("kind", "parameters"),
    [
        (MembershipKind.TRIANGULAR, (0.0, 0.5)),
        (MembershipKind.TRAPEZOIDAL, (0.0, 1.0, 2.0)),
        (MembershipKind.GAUSSIAN, (0.0,)),
        (MembershipKind.TRIANGULAR, (2.0, 1.0, 3.0)),
        (MembershipKind.TRIANGULAR, (1.0, 1.0, 1.0)),
        (MembershipKind.TRAPEZOIDAL, (0.0, 3.0, 2.0, 4.0)),
        (MembershipKind.GAUSSIAN, (0.0, 0.0)),
        (MembershipKind.GAUSSIAN, (0.0, -1.0)),
        (MembershipKind.GAUSSIAN2, (2.0, 1.0, 1.0, 1.0)),
        (MembershipKind.GAUSSIAN2, (0.0, 0.0, 1.0, 1.0)),
        (MembershipKind.SIGMOID, (0.0, 0.0)),
        (MembershipKind.DIFFERENCE_SIGMOID, (1.0, 2.0, 1.0, 1.0)),
        (MembershipKind.DIFFERENCE_SIGMOID, (-1.0, 0.0, 1.0, 1.0)),
        (MembershipKind.PRODUCT_SIGMOID, (0.0, 0.0, 1.0, 1.0)),
        (MembershipKind.S_SHAPED, (2.0, 2.0)),
        (MembershipKind.Z_SHAPED, (3.0, 2.0)),
        (MembershipKind.PI_SHAPED, (0.0, 3.0, 2.0, 4.0)),
        (MembershipKind.GENERALIZED_BELL, (0.0, 1.0, 0.0)),
        (MembershipKind.GENERALIZED_BELL, (1.0, 0.0, 0.0)),
        (MembershipKind.TRIANGULAR, (0.0, float("nan"), 1.0)),
        (MembershipKind.TRIANGULAR, (0.0, float("inf"), 1.0)),
        (MembershipKind.TRIANGULAR, ("0", 1.0, 2.0)),
    ],
)
def test_invalid_parameters_are_rejected(kind, parameters) -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate_membership_parameters(kind, parameters)
    assert exc_info.value.code in {
        "parametros_membresia_invalidos",
        "funcion_membresia_desconocida",
    }


def test_unknown_membership_function_is_rejected() -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate_membership_parameters("trimf", (0.0, 1.0, 2.0))  # type: ignore[arg-type]
    assert exc_info.value.code == "funcion_membresia_desconocida"


def test_scalar_evaluation_rejects_non_finite_input() -> None:
    with pytest.raises(ValidationError) as exc_info:
        membership(MembershipKind.TRIANGULAR, (0.0, 1.0, 2.0), float("nan"))
    assert exc_info.value.code == "entrada_no_finita"
    with pytest.raises(ValidationError) as exc_info:
        membership(MembershipKind.TRIANGULAR, (0.0, 1.0, 2.0), True)  # type: ignore[arg-type]
    assert exc_info.value.code == "entrada_invalida"


FIXED_TERMS = [
    (MembershipKind.TRIANGULAR, (0.0, 1.0, 2.0)),
    (MembershipKind.TRAPEZOIDAL, (0.0, 0.5, 1.5, 2.0)),
    (MembershipKind.GAUSSIAN, (1.0, 0.5)),
    (MembershipKind.GAUSSIAN2, (0.0, 0.5, 2.0, 0.75)),
    (MembershipKind.SIGMOID, (1.0, 2.0)),
    (MembershipKind.DIFFERENCE_SIGMOID, (0.0, 2.0, 2.0, 2.0)),
    (MembershipKind.PRODUCT_SIGMOID, (0.5, 2.0, 1.5, 2.0)),
    (MembershipKind.S_SHAPED, (0.0, 2.0)),
    (MembershipKind.Z_SHAPED, (0.0, 2.0)),
    (MembershipKind.PI_SHAPED, (0.0, 0.5, 1.5, 2.0)),
    (MembershipKind.GENERALIZED_BELL, (0.5, 2.0, 1.0)),
]


@pytest.mark.parametrize(("kind", "parameters"), FIXED_TERMS)
@given(x=st.floats(min_value=-5.0, max_value=5.0, allow_nan=False, allow_infinity=False))
@settings(max_examples=30, deadline=None)
def test_membership_bounds_and_scalar_vector_consistency(kind, parameters, x: float) -> None:
    scalar = membership(kind, parameters, x)
    vector = membership_array(kind, parameters, np.asarray([x], dtype=np.float64))
    assert 0.0 <= scalar <= 1.0
    assert scalar == pytest.approx(float(vector[0]), abs=1e-15)


@pytest.mark.parametrize(("kind", "parameters"), FIXED_TERMS)
def test_vectorized_evaluation_matches_scalar(kind, parameters) -> None:
    xs = np.linspace(-2.0, 4.0, 101, dtype=np.float64)
    vector = membership_array(kind, parameters, xs)
    assert vector.shape == xs.shape
    assert np.all(vector >= 0.0)
    assert np.all(vector <= 1.0)
    for x, value in zip(xs, vector, strict=True):
        assert membership(kind, parameters, float(x)) == pytest.approx(float(value), abs=1e-15)
