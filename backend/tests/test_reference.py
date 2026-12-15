"""Contraste con una implementación independiente (scikit-fuzzy como oráculo)."""

from __future__ import annotations

import numpy as np
import pytest
import skfuzzy

from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    MamdaniConsequent,
    MamdaniEngine,
    MamdaniRule,
    MamdaniSystem,
    MembershipKind,
    TskConsequent,
    TskEngine,
    TskRule,
    TskSystem,
    defuzzify,
    membership_array,
)
from support import input_variable, mamdani_output, triangular, tsk_output

SAMPLE_TERMS = [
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


def _skfuzzy_membership(kind: MembershipKind, x: np.ndarray, parameters: tuple[float, ...]):
    if kind is MembershipKind.TRIANGULAR:
        return skfuzzy.trimf(x, parameters)
    if kind is MembershipKind.TRAPEZOIDAL:
        return skfuzzy.trapmf(x, parameters)
    if kind is MembershipKind.GAUSSIAN:
        return skfuzzy.gaussmf(x, *parameters)
    if kind is MembershipKind.GAUSSIAN2:
        return skfuzzy.gauss2mf(x, *parameters)
    if kind is MembershipKind.SIGMOID:
        return skfuzzy.sigmf(x, *parameters)
    if kind is MembershipKind.DIFFERENCE_SIGMOID:
        return skfuzzy.dsigmf(x, *parameters)
    if kind is MembershipKind.PRODUCT_SIGMOID:
        return skfuzzy.psigmf(x, *parameters)
    if kind is MembershipKind.S_SHAPED:
        return skfuzzy.smf(x, *parameters)
    if kind is MembershipKind.Z_SHAPED:
        return skfuzzy.zmf(x, *parameters)
    if kind is MembershipKind.PI_SHAPED:
        return skfuzzy.pimf(x, *parameters)
    if kind is MembershipKind.GENERALIZED_BELL:
        return skfuzzy.gbellmf(x, *parameters)
    raise AssertionError(f"Tipo sin oráculo: {kind}")


@pytest.mark.parametrize(("kind", "parameters"), SAMPLE_TERMS)
def test_membership_matches_scikit_fuzzy_oracle(kind, parameters) -> None:
    x = np.linspace(-2.0, 4.0, 301, dtype=np.float64)
    expected = np.asarray(_skfuzzy_membership(kind, x, parameters), dtype=np.float64)
    actual = membership_array(kind, parameters, x)
    np.testing.assert_allclose(actual, expected, rtol=0.0, atol=1e-12)


def test_defuzzification_matches_scikit_fuzzy_for_symmetric_sets() -> None:
    mesh = np.linspace(0.0, 1.0, 1001, dtype=np.float64)
    y = skfuzzy.trimf(mesh, [0.0, 0.5, 1.0])
    for method in (DefuzzMethod.CENTROID, DefuzzMethod.MOM, DefuzzMethod.SOM, DefuzzMethod.LOM):
        expected = float(skfuzzy.defuzz(mesh, y, method.value))
        actual = defuzzify(method, mesh, y)
        assert actual == pytest.approx(expected, abs=1e-9)


def test_mamdani_engine_matches_independent_skfuzzy_composition() -> None:
    mesh = np.linspace(0.0, 10.0, 1001, dtype=np.float64)
    input_x = 0.25
    input_mid = float(skfuzzy.trimf(np.asarray([input_x]), [0.0, 0.5, 1.0])[0])
    input_very_low = float(skfuzzy.trimf(np.asarray([input_x]), [0.0, 0.25, 0.5])[0])
    low = skfuzzy.trimf(mesh, [0.0, 0.0, 4.0])
    high = skfuzzy.trimf(mesh, [6.0, 10.0, 10.0])
    aggregated = np.maximum(
        np.minimum(input_mid * 1.0, low),
        np.minimum(input_very_low * 1.0, high),
    )
    expected = float(skfuzzy.defuzz(mesh, aggregated, "centroid"))

    system = MamdaniSystem(
        inputs=(
            input_variable(
                "x",
                0.0,
                1.0,
                [
                    triangular("mid", 0.0, 0.5, 1.0),
                    triangular("very_low", 0.0, 0.25, 0.5),
                ],
            ),
        ),
        outputs=(
            mamdani_output(
                "y",
                0.0,
                10.0,
                [
                    triangular("low", 0.0, 0.0, 4.0),
                    triangular("high", 6.0, 10.0, 10.0),
                ],
            ),
        ),
        rules=(
            MamdaniRule(
                antecedents=(Antecedent(variable="x", term="mid"),),
                consequents=(MamdaniConsequent(variable="y", term="low"),),
            ),
            MamdaniRule(
                antecedents=(Antecedent(variable="x", term="very_low"),),
                consequents=(MamdaniConsequent(variable="y", term="high"),),
            ),
        ),
    )
    actual = MamdaniEngine(system).evaluate({"x": input_x}).outputs["y"]
    # scikit-fuzzy integra el centroide por tramos exactos; nuestro motor usa
    # la regla trapezoidal explícita, así que la diferencia es la de la malla
    # (objetivo inicial 1e-4 relativo según el plan de pruebas).
    assert actual == pytest.approx(expected, rel=1e-4)


def test_tsk_engine_matches_independent_weighted_average_reference() -> None:
    x_value = 0.3
    input_x = np.linspace(0.0, 1.0, 1001, dtype=np.float64)
    low = skfuzzy.trimf(input_x, [0.0, 0.0, 1.0])
    high = skfuzzy.trimf(input_x, [0.0, 1.0, 1.0])
    index = int(np.argmin(np.abs(input_x - x_value)))
    actual_x = float(input_x[index])
    firing_low = float(low[index])
    firing_high = float(high[index])
    value_low = 1.0 + 2.0 * actual_x
    value_high = 4.0 - 1.0 * actual_x
    activation_low = firing_low * 1.0
    activation_high = firing_high * 0.5
    expected = (activation_low * value_low + activation_high * value_high) / (
        activation_low + activation_high
    )

    system = TskSystem(
        inputs=(
            input_variable(
                "x",
                0.0,
                1.0,
                [
                    triangular("low", 0.0, 0.0, 1.0),
                    triangular("high", 0.0, 1.0, 1.0),
                ],
            ),
        ),
        outputs=(tsk_output("y", -100.0, 100.0),),
        rules=(
            TskRule(
                antecedents=(Antecedent(variable="x", term="low"),),
                consequents=(TskConsequent.from_linear("y", 1.0, {"x": 2.0}, weight=1.0),),
            ),
            TskRule(
                antecedents=(Antecedent(variable="x", term="high"),),
                consequents=(TskConsequent.from_linear("y", 4.0, {"x": -1.0}, weight=0.5),),
            ),
        ),
    )
    actual = TskEngine(system).evaluate({"x": actual_x}).outputs["y"]
    assert actual == pytest.approx(expected, abs=1e-12)
