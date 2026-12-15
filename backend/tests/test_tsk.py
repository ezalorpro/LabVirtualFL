from __future__ import annotations

import pytest

from labvirtual.domain.fuzzy import (
    Antecedent,
    InferenceType,
    NoRulesActivatedError,
    OutOfRangeInputError,
    OutOfRangePolicy,
    TskConfig,
    TskConsequent,
    TskConsequentKind,
    TskEngine,
    TskRule,
    TskSystem,
    UndefinedTskOutputError,
    build_engine,
)
from support import input_variable, triangular, tsk_output


def make_input(name="x", terms=None):
    if terms is None:
        terms = [
            triangular("low", 0.0, 0.0, 0.5),
            triangular("high", 0.0, 0.5, 1.0),
        ]
    return input_variable(name, 0.0, 1.0, terms)


def make_rule(
    variable,
    term,
    consequents,
    *,
    enabled=True,
):
    return TskRule(
        antecedents=(Antecedent(variable=variable, term=term),),
        consequents=tuple(consequents),
        enabled=enabled,
    )


def test_order_zero_single_rule_returns_constant() -> None:
    rule = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 5.0),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(rule,),
    )
    engine = TskEngine(system)
    assert engine.evaluate({"x": 0.5}).outputs["y"] == pytest.approx(5.0, abs=1e-12)
    assert engine.evaluate({"x": 0.25}).outputs["y"] == pytest.approx(5.0, abs=1e-12)
    result = engine.evaluate({"x": 0.5})
    assert result.inference_type is InferenceType.TSK
    assert result.output_resolution is None
    assert result.engine_version == "1.0.0"
    assert build_engine(system).evaluate({"x": 0.5}).outputs["y"] == 5.0


def test_order_zero_two_rules_weighted_average_and_weights() -> None:
    rule_low = make_rule(
        "x",
        "low",
        (TskConsequent.from_constant("y", 2.0),),
    )
    rule_high = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 6.0),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(rule_low, rule_high),
    )
    # En x=0.25 ambas reglas disparan 0.5; promedio ponderado = (1+3)/1 = 4.
    assert TskEngine(system).evaluate({"x": 0.25}).outputs["y"] == pytest.approx(4.0, abs=1e-12)

    weighted = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(
            make_rule("x", "low", (TskConsequent.from_constant("y", 2.0, weight=1.0),)),
            make_rule("x", "high", (TskConsequent.from_constant("y", 6.0, weight=0.5),)),
        ),
    )
    # Activaciones 0.5 y 0.25: (0.5*2 + 0.25*6) / 0.75 = 10/3.
    assert TskEngine(weighted).evaluate({"x": 0.25}).outputs["y"] == pytest.approx(
        10.0 / 3.0, abs=1e-12
    )


def test_order_one_reproduces_linear_consequent() -> None:
    terms_x1 = [triangular("all", 0.0, 0.5, 1.0)]
    terms_x2 = [triangular("all", 0.0, 0.5, 1.0)]
    rule = TskRule(
        antecedents=(Antecedent(variable="x1", term="all"),),
        consequents=(
            TskConsequent.from_linear(
                "y",
                1.0,
                {"x1": 2.0, "x2": -1.0},
            ),
        ),
    )
    system = TskSystem(
        inputs=(make_input("x1", terms_x1), make_input("x2", terms_x2)),
        outputs=(tsk_output("y", -100.0, 100.0),),
        rules=(rule,),
    )
    inputs = {"x1": 0.25, "x2": 0.5}
    expected = 1.0 + 2.0 * 0.25 - 1.0 * 0.5
    assert TskEngine(system).evaluate(inputs).outputs["y"] == pytest.approx(expected, abs=1e-12)
    # El orden del mapa y el de la pareja de coeficientes no cambia el resultado.
    reversed_inputs = {"x2": 0.5, "x1": 0.25}
    assert TskEngine(system).evaluate(reversed_inputs).outputs["y"] == pytest.approx(
        expected, abs=1e-12
    )

    reversed_consequent = TskConsequent(
        variable="y",
        constant=1.0,
        coefficients=(("x2", -1.0), ("x1", 2.0)),
        kind=TskConsequentKind.LINEAR,
    )
    system_reversed = TskSystem(
        inputs=(make_input("x2", terms_x2), make_input("x1", terms_x1)),
        outputs=(tsk_output("y", -100.0, 100.0),),
        rules=(
            TskRule(
                antecedents=(Antecedent(variable="x1", term="all"),),
                consequents=(reversed_consequent,),
            ),
        ),
    )
    assert TskEngine(system_reversed).evaluate(inputs).outputs["y"] == pytest.approx(
        expected, abs=1e-12
    )


def test_partition_of_linear_consequents_reproduces_the_function() -> None:
    terms = [
        triangular("low", 0.0, 0.0, 1.0),
        triangular("high", 0.0, 1.0, 1.0),
    ]
    rule_low = make_rule(
        "x",
        "low",
        (TskConsequent.from_linear("y", 2.0, {"x": 3.0}),),
    )
    rule_high = make_rule(
        "x",
        "high",
        (TskConsequent.from_linear("y", 2.0, {"x": 3.0}),),
    )
    system = TskSystem(
        inputs=(make_input(terms=terms),),
        outputs=(tsk_output("y", -10.0, 10.0),),
        rules=(rule_low, rule_high),
    )
    engine = TskEngine(system)
    for x in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0):
        assert engine.evaluate({"x": x}).outputs["y"] == pytest.approx(2.0 + 3.0 * x, abs=1e-12)


def test_zero_weight_rule_does_not_contribute() -> None:
    rule_ignored = make_rule(
        "x",
        "low",
        (TskConsequent.from_constant("y", 999.0, weight=0.0),),
    )
    rule_used = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 2.0),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(rule_ignored, rule_used),
    )
    assert TskEngine(system).evaluate({"x": 0.25}).outputs["y"] == pytest.approx(2.0, abs=1e-12)


def test_rule_without_positive_activation_for_output_is_undefined() -> None:
    rule = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 2.0, weight=0.0),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(rule,),
    )
    with pytest.raises(UndefinedTskOutputError) as exc_info:
        TskEngine(system).evaluate({"x": 0.5})
    assert exc_info.value.code == "salida_tsk_no_definida"
    assert exc_info.value.context["output"] == "y"


def test_multiple_outputs_are_independent_with_their_own_weights() -> None:
    terms = [
        triangular("t1", 0.0, 0.0, 0.5),
        triangular("t2", 0.0, 1.0, 1.0),
    ]
    rule_one = make_rule(
        "x",
        "t1",
        (
            TskConsequent.from_constant("y", 10.0),
            TskConsequent.from_constant("z", 20.0),
        ),
    )
    rule_two = make_rule(
        "x",
        "t2",
        (
            TskConsequent.from_constant("y", 30.0),
            TskConsequent.from_constant("z", 40.0, weight=0.5),
        ),
    )
    system = TskSystem(
        inputs=(make_input(terms=terms),),
        outputs=(tsk_output("y", 0.0, 100.0), tsk_output("z", 0.0, 100.0)),
        rules=(rule_one, rule_two),
    )
    # En x=0.25: t1 dispara 0.5, t2 dispara 0.25.
    result = TskEngine(system).evaluate({"x": 0.25})
    assert result.outputs["y"] == pytest.approx(50.0 / 3.0, abs=1e-12)
    assert result.outputs["z"] == pytest.approx(24.0, abs=1e-12)


def test_output_without_rules_is_undefined() -> None:
    rule = make_rule("x", "high", (TskConsequent.from_constant("y", 2.0),))
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0), tsk_output("z", 0.0, 100.0)),
        rules=(rule,),
    )
    with pytest.raises(UndefinedTskOutputError) as exc_info:
        TskEngine(system).evaluate({"x": 0.5})
    assert exc_info.value.context["output"] == "z"


def test_disabled_rule_is_skipped_and_traced() -> None:
    disabled = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 99.0),),
        enabled=False,
    )
    enabled = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 2.0),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(disabled, enabled),
    )
    result = TskEngine(system).evaluate({"x": 0.5}, include_trace=True)
    assert result.outputs["y"] == pytest.approx(2.0, abs=1e-12)
    assert result.trace is not None
    assert result.trace.rules[0].enabled is False
    assert result.trace.rules[0].firing_strength == 0.0
    assert result.trace.rules[1].enabled is True


def test_only_disabled_rules_raises_no_rules_activated() -> None:
    rule = make_rule(
        "x",
        "high",
        (TskConsequent.from_constant("y", 2.0),),
        enabled=False,
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(rule,),
    )
    with pytest.raises(NoRulesActivatedError) as exc_info:
        TskEngine(system).evaluate({"x": 0.5})
    assert exc_info.value.code == "sin_reglas_activadas"


def test_no_rule_activated_by_input_raises_no_rules_activated() -> None:
    terms = [triangular("narrow", 0.2, 0.5, 0.8)]
    rule = make_rule("x", "narrow", (TskConsequent.from_constant("y", 2.0),))
    system = TskSystem(
        inputs=(make_input(terms=terms),),
        outputs=(tsk_output("y", 0.0, 100.0),),
        rules=(rule,),
    )
    with pytest.raises(NoRulesActivatedError) as exc_info:
        TskEngine(system).evaluate({"x": 0.0})
    assert exc_info.value.context["inputs"] == {"x": 0.0}


def test_out_of_range_error_and_clip_policy() -> None:
    terms = [triangular("high", 0.0, 1.0, 1.0)]
    rule = make_rule(
        "x",
        "high",
        (TskConsequent.from_linear("y", 1.0, {"x": 2.0}),),
    )
    inputs = (make_input(terms=terms),)
    outputs = (tsk_output("y", -100.0, 100.0),)
    strict = TskSystem(inputs=inputs, outputs=outputs, rules=(rule,))
    with pytest.raises(OutOfRangeInputError) as exc_info:
        TskEngine(strict).evaluate({"x": 2.0})
    assert exc_info.value.code == "entrada_fuera_de_rango"

    clipped_system = TskSystem(
        inputs=inputs,
        outputs=outputs,
        rules=(rule,),
        config=TskConfig(out_of_range_policy=OutOfRangePolicy.CLIP),
    )
    result = TskEngine(clipped_system).evaluate({"x": 2.0}, include_trace=True)
    assert result.outputs["y"] == pytest.approx(3.0, abs=1e-12)
    assert result.input_values["x"] == 1.0
    assert result.clipped_inputs == (("x", 2.0, 1.0),)
    assert result.trace is not None
    assert result.trace.clipped_inputs == (("x", 2.0, 1.0),)


def test_trace_is_optional_and_contains_consequent_values() -> None:
    rule = make_rule(
        "x",
        "high",
        (TskConsequent.from_linear("y", 1.0, {"x": 2.0}),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", -100.0, 100.0),),
        rules=(rule,),
    )
    engine = TskEngine(system)
    plain = engine.evaluate({"x": 0.25})
    traced = engine.evaluate({"x": 0.25}, include_trace=True)
    assert plain.outputs == traced.outputs
    assert plain.trace is None
    assert traced.trace is not None
    assert traced.trace.rules[0].firing_strength == pytest.approx(0.5)
    consequent_trace = traced.trace.rules[0].consequents[0]
    assert consequent_trace.value == pytest.approx(1.5)
    assert consequent_trace.activation == pytest.approx(0.5)
    assert consequent_trace.term is None


def test_evaluation_does_not_keep_hidden_state() -> None:
    rule = make_rule(
        "x",
        "high",
        (TskConsequent.from_linear("y", 1.0, {"x": 2.0}),),
    )
    system = TskSystem(
        inputs=(make_input(),),
        outputs=(tsk_output("y", -100.0, 100.0),),
        rules=(rule,),
    )
    engine = TskEngine(system)
    first = engine.evaluate({"x": 0.25}).outputs["y"]
    engine.evaluate({"x": 0.5})
    second = engine.evaluate({"x": 0.25}).outputs["y"]
    assert first == pytest.approx(second, abs=1e-15)
