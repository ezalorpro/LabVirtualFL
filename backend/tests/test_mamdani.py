from __future__ import annotations

import pytest

from labvirtual.domain.fuzzy import (
    AndMethod,
    Antecedent,
    Connector,
    DefuzzificationError,
    DefuzzMethod,
    ImplicationMethod,
    InferenceType,
    MamdaniConfig,
    MamdaniConsequent,
    MamdaniEngine,
    MamdaniRule,
    MamdaniSystem,
    NoRulesActivatedError,
    OutOfRangeInputError,
    OutOfRangePolicy,
    build_engine,
)
from support import input_variable, mamdani_output, triangular


def make_input(terms=None):
    if terms is None:
        terms = [
            triangular("mid", 0.0, 0.5, 1.0),
            triangular("high", 0.0, 1.0, 1.0),
            triangular("very_low", 0.0, 0.25, 0.5),
        ]
    return input_variable("x", 0.0, 1.0, terms)


def make_output(name="y", method=DefuzzMethod.CENTROID):
    return mamdani_output(
        name,
        0.0,
        10.0,
        [
            triangular("low", 0.0, 0.0, 4.0),
            triangular("high", 6.0, 10.0, 10.0),
        ],
        method=method,
    )


def make_rule(
    *antecedents,
    consequents=None,
    connector=Connector.AND,
    enabled=True,
):
    if consequents is None:
        consequents = (MamdaniConsequent(variable="y", term="low"),)
    return MamdaniRule(
        antecedents=tuple(antecedents),
        consequents=tuple(consequents),
        connector=connector,
        enabled=enabled,
    )


def test_single_rule_centroid_matches_hand_calculation() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    engine = MamdaniEngine(system)

    # x=0.5 activa la regla con grado 1; la salida es el término low
    # (triángulo con vértices (0,1), (4,0)): centroide = 4/3.
    result = engine.evaluate({"x": 0.5})
    assert result.outputs["y"] == pytest.approx(4.0 / 3.0, rel=1e-4)
    assert result.inference_type is InferenceType.MAMDANI
    assert result.output_resolution == 1001
    assert result.engine_version == "1.0.0"
    assert result.trace is None
    assert build_engine(system).evaluate({"x": 0.5}).outputs["y"] == result.outputs["y"]


def test_activation_clips_output_with_min_implication() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    result = MamdaniEngine(system).evaluate({"x": 0.25})
    # Disparo 0.5: min(0.5, low) da meseta [0,2] y rampa [2,4];
    # área 1.5 y momento 7/3, centroide = 14/9.
    assert result.outputs["y"] == pytest.approx(14.0 / 9.0, rel=1e-4)


def test_product_implication_changes_centroid() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
        config=MamdaniConfig(implication_method=ImplicationMethod.PRODUCT),
    )
    result = MamdaniEngine(system).evaluate({"x": 0.25})
    # Producto: 0.5 * low(x); el triángulo resultante conserva centroide 4/3.
    assert result.outputs["y"] == pytest.approx(4.0 / 3.0, rel=1e-4)


def test_two_rules_are_aggregated_by_maximum() -> None:
    rule_low = make_rule(
        Antecedent(variable="x", term="mid"),
        consequents=(MamdaniConsequent(variable="y", term="low"),),
    )
    rule_high = make_rule(
        Antecedent(variable="x", term="very_low"),
        consequents=(MamdaniConsequent(variable="y", term="high"),),
    )
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule_low, rule_high),
    )
    result = MamdaniEngine(system).evaluate({"x": 0.25})
    # low activado a 0.5 (área 1.5, momento 7/3) y high a 1 (área 2,
    # momento 52/3); el dominio común es 7/2 y el momento 59/3: 118/21.
    assert result.outputs["y"] == pytest.approx(118.0 / 21.0, rel=1e-4)


@pytest.mark.parametrize(
    ("connector", "config", "expected_firing"),
    [
        (Connector.AND, MamdaniConfig(and_method=AndMethod.MIN), 0.25),
        (Connector.AND, MamdaniConfig(and_method=AndMethod.PRODUCT), 0.1875),
        (Connector.OR, MamdaniConfig(), 0.75),
    ],
)
def test_antecedent_connectors_and_and_methods(connector, config, expected_firing) -> None:
    terms = [
        triangular("t_high", 0.0, 0.0, 1.0),  # en x=0.25 vale 0.75
        triangular("t_low", 0.0, 1.0, 1.0),  # en x=0.25 vale 0.25
    ]
    rule = make_rule(
        Antecedent(variable="x", term="t_high"),
        Antecedent(variable="x", term="t_low"),
        connector=connector,
    )
    system = MamdaniSystem(
        inputs=(make_input(terms),),
        outputs=(make_output(),),
        rules=(rule,),
        config=config,
    )
    result = MamdaniEngine(system).evaluate({"x": 0.25}, include_trace=True)
    assert result.trace is not None
    assert result.trace.rules[0].firing_strength == pytest.approx(expected_firing, abs=1e-12)


def test_negated_antecedent_is_applied_before_combination() -> None:
    terms = [triangular("t_low", 0.0, 1.0, 1.0)]  # en x=0.25 vale 0.25
    rule = make_rule(Antecedent(variable="x", term="t_low", negated=True))
    system = MamdaniSystem(
        inputs=(make_input(terms),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    result = MamdaniEngine(system).evaluate({"x": 0.25}, include_trace=True)
    assert result.trace is not None
    trace = result.trace.rules[0]
    assert trace.firing_strength == pytest.approx(0.75, abs=1e-12)
    assert trace.antecedents[0].raw_grade == pytest.approx(0.25, abs=1e-12)
    assert trace.antecedents[0].grade == pytest.approx(0.75, abs=1e-12)


def test_disabled_rule_does_not_contribute_and_appears_in_trace() -> None:
    disabled = make_rule(Antecedent(variable="x", term="mid"), enabled=False)
    enabled = make_rule(
        Antecedent(variable="x", term="high"),
        consequents=(MamdaniConsequent(variable="y", term="high"),),
    )
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(disabled, enabled),
    )
    result = MamdaniEngine(system).evaluate({"x": 1.0}, include_trace=True)
    assert result.outputs["y"] == pytest.approx(26.0 / 3.0, rel=1e-4)
    assert result.trace is not None
    assert result.trace.rules[0].enabled is False
    assert result.trace.rules[0].firing_strength == 0.0
    assert result.trace.rules[1].enabled is True


def test_only_disabled_rules_raises_no_rules_activated() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"), enabled=False)
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    with pytest.raises(NoRulesActivatedError) as exc_info:
        MamdaniEngine(system).evaluate({"x": 0.5})
    assert exc_info.value.code == "sin_reglas_activadas"


def test_no_rule_activated_raises_error_with_context() -> None:
    terms = [triangular("narrow", 0.2, 0.5, 0.8)]
    rule = make_rule(Antecedent(variable="x", term="narrow"))
    system = MamdaniSystem(
        inputs=(make_input(terms),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    with pytest.raises(NoRulesActivatedError) as exc_info:
        MamdaniEngine(system).evaluate({"x": 0.0})
    assert exc_info.value.code == "sin_reglas_activadas"
    assert exc_info.value.context["inputs"] == {"x": 0.0}


def test_empty_system_raises_no_rules_activated() -> None:
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(),
    )
    with pytest.raises(NoRulesActivatedError):
        MamdaniEngine(system).evaluate({"x": 0.5})


def test_out_of_range_error_and_clip_policy() -> None:
    rule = make_rule(Antecedent(variable="x", term="high"))
    terms = [triangular("high", 0.0, 1.0, 1.0)]
    inputs = (make_input(terms),)
    outputs = (make_output(),)

    strict = MamdaniSystem(inputs=inputs, outputs=outputs, rules=(rule,))
    with pytest.raises(OutOfRangeInputError) as exc_info:
        MamdaniEngine(strict).evaluate({"x": 2.0})
    assert exc_info.value.code == "entrada_fuera_de_rango"
    assert exc_info.value.context["variable"] == "x"
    assert exc_info.value.context["policy"] == "error"

    clipped_system = MamdaniSystem(
        inputs=inputs,
        outputs=outputs,
        rules=(rule,),
        config=MamdaniConfig(out_of_range_policy=OutOfRangePolicy.CLIP),
    )
    result = MamdaniEngine(clipped_system).evaluate({"x": 2.0}, include_trace=True)
    assert result.outputs["y"] == pytest.approx(4.0 / 3.0, rel=1e-4)
    assert result.input_values["x"] == 1.0
    assert result.clipped_inputs == (("x", 2.0, 1.0),)
    assert result.trace is not None
    assert result.trace.clipped_inputs == (("x", 2.0, 1.0),)


def test_zero_weight_rule_produces_no_area_error() -> None:
    rule = make_rule(
        Antecedent(variable="x", term="mid"),
        consequents=(MamdaniConsequent(variable="y", term="low", weight=0.0),),
    )
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    with pytest.raises(DefuzzificationError) as exc_info:
        MamdaniEngine(system).evaluate({"x": 0.5})
    assert exc_info.value.code == "defuzzificacion_sin_area"
    assert exc_info.value.context["output"] == "y"


def test_output_without_any_activated_rule_is_an_error() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output("y"), make_output("z")),
        rules=(rule,),
    )
    with pytest.raises(DefuzzificationError) as exc_info:
        MamdaniEngine(system).evaluate({"x": 0.5})
    assert exc_info.value.context["output"] == "z"


def test_one_rule_with_two_weighted_consequents() -> None:
    rule = make_rule(
        Antecedent(variable="x", term="high"),
        consequents=(
            MamdaniConsequent(variable="y", term="low", weight=0.5),
            MamdaniConsequent(variable="z", term="high", weight=1.0),
        ),
    )
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output("y"), make_output("z")),
        rules=(rule,),
    )
    result = MamdaniEngine(system).evaluate({"x": 1.0})
    assert result.outputs["y"] == pytest.approx(14.0 / 9.0, rel=1e-4)
    assert result.outputs["z"] == pytest.approx(26.0 / 3.0, rel=1e-4)


@pytest.mark.parametrize("method", [DefuzzMethod.CENTROID, DefuzzMethod.SOM, DefuzzMethod.LOM])
def test_defuzz_method_is_per_output_and_used(method: DefuzzMethod) -> None:
    rule = make_rule(
        Antecedent(variable="x", term="high"),
        consequents=(MamdaniConsequent(variable="y", term="low"),),
    )
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(method=method),),
        rules=(rule,),
    )
    result = MamdaniEngine(system).evaluate({"x": 1.0})
    if method is DefuzzMethod.CENTROID:
        assert result.outputs["y"] == pytest.approx(4.0 / 3.0, rel=1e-4)
    else:
        # El máximo de low está en x=0, tanto SOM como LOM lo eligen.
        assert result.outputs["y"] == pytest.approx(0.0, abs=1e-12)


def test_trace_is_optional_and_does_not_change_results() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    engine = MamdaniEngine(system)
    without_trace = engine.evaluate({"x": 0.25})
    with_trace = engine.evaluate({"x": 0.25}, include_trace=True)
    assert without_trace.outputs == with_trace.outputs
    assert with_trace.trace is not None
    assert len(with_trace.trace.fuzzification) == 3
    assert with_trace.trace.rules[0].firing_strength == pytest.approx(0.5)
    assert with_trace.trace.rules[0].consequents[0].activation == pytest.approx(0.5)
    assert with_trace.trace.rules[0].consequents[0].term == "low"


def test_result_metadata_and_immutability() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    config = MamdaniConfig(output_resolution=501)
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
        config=config,
    )
    result = MamdaniEngine(system).evaluate({"x": 0.5})
    assert result.config is config
    assert result.output_resolution == 501
    assert result.input_values == {"x": 0.5}
    assert result.inference_type is InferenceType.MAMDANI
    with pytest.raises(TypeError):
        result.outputs["y"] = 0.0  # type: ignore[index]
    with pytest.raises(TypeError):
        result.input_values["x"] = 0.0  # type: ignore[index]


def test_evaluation_does_not_keep_hidden_state() -> None:
    rule = make_rule(Antecedent(variable="x", term="mid"))
    system = MamdaniSystem(
        inputs=(make_input(),),
        outputs=(make_output(),),
        rules=(rule,),
    )
    engine = MamdaniEngine(system)
    first = engine.evaluate({"x": 0.25}).outputs["y"]
    engine.evaluate({"x": 0.5})
    second = engine.evaluate({"x": 0.25}).outputs["y"]
    assert first == pytest.approx(second, abs=1e-15)
