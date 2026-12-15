from __future__ import annotations

import pytest

from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    MamdaniConfig,
    MamdaniConsequent,
    MamdaniEngine,
    MamdaniRule,
    MamdaniSystem,
    MembershipKind,
    Term,
)
from support import input_variable, mamdani_output, triangular


def convergence_system(resolution: int, output_term: Term) -> MamdaniSystem:
    return MamdaniSystem(
        inputs=(input_variable("x", 0.0, 1.0, [triangular("always", 0.0, 0.5, 1.0)]),),
        outputs=(mamdani_output("y", 0.0, 4.0, [output_term]),),
        rules=(
            MamdaniRule(
                antecedents=(Antecedent(variable="x", term="always"),),
                consequents=(MamdaniConsequent(variable="y", term=output_term.label),),
            ),
        ),
        config=MamdaniConfig(output_resolution=resolution),
    )


def test_resolution_is_configurable_and_recorded() -> None:
    system = convergence_system(501, triangular("asym", 0.0, 1.0, 4.0))
    result = MamdaniEngine(system).evaluate({"x": 0.5})
    assert result.output_resolution == 501
    assert result.config.output_resolution == 501
    assert result.outputs["y"] == pytest.approx(5.0 / 3.0, rel=1e-4)


def test_piecewise_linear_centroid_converges_and_is_stable() -> None:
    values = []
    for resolution in (501, 1001, 2001):
        system = convergence_system(resolution, triangular("asym", 0.0, 1.0, 4.0))
        values.append(MamdaniEngine(system).evaluate({"x": 0.5}).outputs["y"])
    expected = 5.0 / 3.0
    for value in values:
        assert value == pytest.approx(expected, rel=1e-4)


def test_smooth_gaussian_centroid_converges_between_resolutions() -> None:
    term = Term(
        label="gauss",
        kind=MembershipKind.GAUSSIAN,
        parameters=(2.0, 0.5),
    )
    results = {}
    for resolution in (501, 1001, 2001):
        system = convergence_system(resolution, term)
        results[resolution] = MamdaniEngine(system).evaluate({"x": 0.5}).outputs["y"]
    assert results[501] == pytest.approx(2.0, abs=1e-4)
    assert results[1001] == pytest.approx(2.0, abs=1e-4)
    assert results[2001] == pytest.approx(2.0, abs=1e-4)
    assert abs(results[501] - results[1001]) < 1e-4
    assert abs(results[1001] - results[2001]) < 1e-4


def test_defuzz_methods_are_available_at_configured_resolution() -> None:
    for method in DefuzzMethod:
        system = convergence_system(
            501,
            triangular("asym", 0.0, 1.0, 4.0),
        )
        output = system.outputs[0]
        system = MamdaniSystem(
            inputs=system.inputs,
            outputs=(
                mamdani_output(
                    output.name,
                    output.universe_min,
                    output.universe_max,
                    output.terms,
                    method=method,
                ),
            ),
            rules=system.rules,
            config=system.config,
        )
        result = MamdaniEngine(system).evaluate({"x": 0.5})
        assert result.output_resolution == 501
        assert 0.0 <= result.outputs["y"] <= 4.0
