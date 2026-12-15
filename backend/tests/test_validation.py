from __future__ import annotations

import pytest

from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    MamdaniConsequent,
    MamdaniEngine,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    TskConsequent,
    TskConsequentKind,
    TskEngine,
    TskOutputVariable,
    TskRule,
    TskSystem,
    ValidationError,
    build_engine,
    validate_mamdani_system,
    validate_tsk_system,
)
from support import (
    input_variable,
    mamdani_output,
    triangular,
    tsk_output,
)


def valid_mamdani() -> MamdaniSystem:
    return MamdaniSystem(
        inputs=(input_variable("x", 0.0, 1.0, [triangular("mid", 0.0, 0.5, 1.0)]),),
        outputs=(
            mamdani_output(
                "y",
                0.0,
                1.0,
                [triangular("mid", 0.0, 0.5, 1.0)],
            ),
        ),
        rules=(
            MamdaniRule(
                antecedents=(Antecedent(variable="x", term="mid"),),
                consequents=(MamdaniConsequent(variable="y", term="mid"),),
            ),
        ),
    )


def valid_tsk() -> TskSystem:
    return TskSystem(
        inputs=(input_variable("x", 0.0, 1.0, [triangular("mid", 0.0, 0.5, 1.0)]),),
        outputs=(tsk_output("y", 0.0, 1.0),),
        rules=(
            TskRule(
                antecedents=(Antecedent(variable="x", term="mid"),),
                consequents=(TskConsequent.from_constant("y", 0.5),),
            ),
        ),
    )


def test_valid_systems_validate_and_build_engines() -> None:
    validate_mamdani_system(valid_mamdani())
    validate_tsk_system(valid_tsk())
    assert isinstance(build_engine(valid_mamdani()), MamdaniEngine)
    assert isinstance(build_engine(valid_tsk()), TskEngine)


def test_build_engine_rejects_unknown_system() -> None:
    with pytest.raises(ValidationError) as exc_info:
        build_engine(object())  # type: ignore[arg-type]
    assert exc_info.value.code == "tipo_inferencia_incompatible"


def test_duplicate_names_and_collisions_are_rejected() -> None:
    system = MamdaniSystem(
        inputs=(
            input_variable("x", 0.0, 1.0, [triangular("a", 0.0, 0.5, 1.0)]),
            input_variable("x", 0.0, 1.0, [triangular("b", 0.0, 0.5, 1.0)]),
        ),
        outputs=(mamdani_output("y", 0.0, 1.0, [triangular("c", 0.0, 0.5, 1.0)]),),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "nombre_duplicado"

    collision = MamdaniSystem(
        inputs=(input_variable("x", 0.0, 1.0, [triangular("a", 0.0, 0.5, 1.0)]),),
        outputs=(mamdani_output("x", 0.0, 1.0, [triangular("c", 0.0, 0.5, 1.0)]),),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(collision)
    assert exc_info.value.code == "nombre_duplicado"


def test_duplicate_term_label_is_rejected() -> None:
    system = MamdaniSystem(
        inputs=(
            input_variable(
                "x",
                0.0,
                1.0,
                [
                    triangular("dup", 0.0, 0.5, 1.0),
                    triangular("dup", 0.0, 0.5, 1.0),
                ],
            ),
        ),
        outputs=(mamdani_output("y", 0.0, 1.0, [triangular("c", 0.0, 0.5, 1.0)]),),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "termino_duplicado"


@pytest.mark.parametrize(("low", "high"), [(1.0, 1.0), (2.0, 1.0), (float("nan"), 1.0)])
def test_invalid_universes_are_rejected(low: float, high: float) -> None:
    system = MamdaniSystem(
        inputs=(input_variable("x", low, high, [triangular("a", 0.0, 0.5, 1.0)]),),
        outputs=(mamdani_output("y", 0.0, 1.0, [triangular("c", 0.0, 0.5, 1.0)]),),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "universo_invalido"


def test_missing_terms_are_rejected() -> None:
    system = MamdaniSystem(
        inputs=(input_variable("x", 0.0, 1.0, []),),
        outputs=(mamdani_output("y", 0.0, 1.0, [triangular("c", 0.0, 0.5, 1.0)]),),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "variable_sin_terminos"


def test_rule_without_antecedents_or_consequents_is_rejected() -> None:
    base = valid_mamdani()
    no_antecedents = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            MamdaniRule(
                antecedents=(),
                consequents=base.rules[0].consequents,
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(no_antecedents)
    assert exc_info.value.code == "regla_sin_antecedentes"

    no_consequents = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            MamdaniRule(
                antecedents=base.rules[0].antecedents,
                consequents=(),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(no_consequents)
    assert exc_info.value.code == "regla_sin_consecuentes"


def test_broken_references_are_rejected() -> None:
    base = valid_mamdani()
    cases = [
        (
            Antecedent(variable="missing", term="mid"),
            "antecedente_variable_inexistente",
        ),
        (
            Antecedent(variable="x", term="missing"),
            "termino_inexistente",
        ),
    ]
    for antecedent, code in cases:
        system = MamdaniSystem(
            inputs=base.inputs,
            outputs=base.outputs,
            rules=(
                MamdaniRule(
                    antecedents=(antecedent,),
                    consequents=base.rules[0].consequents,
                ),
            ),
        )
        with pytest.raises(ValidationError) as exc_info:
            validate_mamdani_system(system)
        assert exc_info.value.code == code

    bad_output = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            MamdaniRule(
                antecedents=base.rules[0].antecedents,
                consequents=(MamdaniConsequent(variable="missing", term="mid"),),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(bad_output)
    assert exc_info.value.code == "consecuente_variable_inexistente"

    bad_term = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            MamdaniRule(
                antecedents=base.rules[0].antecedents,
                consequents=(MamdaniConsequent(variable="y", term="missing"),),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(bad_term)
    assert exc_info.value.code == "termino_inexistente"


@pytest.mark.parametrize("weight", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_weights_are_rejected(weight: float) -> None:
    base = valid_mamdani()
    system = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            MamdaniRule(
                antecedents=base.rules[0].antecedents,
                consequents=(MamdaniConsequent(variable="y", term="mid", weight=weight),),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "peso_fuera_de_rango"


def test_unknown_defuzz_method_is_rejected() -> None:
    output = MamdaniOutputVariable(
        name="y",
        universe_min=0.0,
        universe_max=1.0,
        terms=(triangular("mid", 0.0, 0.5, 1.0),),
        defuzz_method="median",  # type: ignore[arg-type]
    )
    system = MamdaniSystem(
        inputs=valid_mamdani().inputs,
        outputs=(output,),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "metodo_defuzzificacion_desconocido"


def test_unknown_operator_and_invalid_resolution_are_rejected() -> None:
    base = valid_mamdani()
    bad_operator = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=base.rules,
        config=base.config.__class__(and_method="min"),  # type: ignore[arg-type]
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(bad_operator)
    assert exc_info.value.code == "operador_desconocido"

    for resolution in (0, 1, -5, 1024.5, True):
        bad_resolution = MamdaniSystem(
            inputs=base.inputs,
            outputs=base.outputs,
            rules=base.rules,
            config=base.config.__class__(output_resolution=resolution),  # type: ignore[arg-type]
        )
        with pytest.raises(ValidationError) as exc_info:
            validate_mamdani_system(bad_resolution)
        assert exc_info.value.code == "resolucion_invalida"


def test_unknown_membership_function_is_rejected_in_system() -> None:
    bad_term = triangular("mid", 0.0, 0.5, 1.0)
    bad_term = bad_term.__class__(
        label="mid",
        kind="unknown",  # type: ignore[arg-type]
        parameters=(0.0, 0.5, 1.0),
    )
    system = MamdaniSystem(
        inputs=(input_variable("x", 0.0, 1.0, [bad_term]),),
        outputs=valid_mamdani().outputs,
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "funcion_membresia_desconocida"


def test_mixed_inference_types_are_rejected() -> None:
    base = valid_mamdani()
    mixed_rules = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            TskRule(
                antecedents=base.rules[0].antecedents,
                consequents=(TskConsequent.from_constant("y", 1.0),),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(mixed_rules)
    assert exc_info.value.code == "tipo_inferencia_incompatible"

    mixed_outputs = MamdaniSystem(
        inputs=base.inputs,
        outputs=(TskOutputVariable(name="y", universe_min=0.0, universe_max=1.0),),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(mixed_outputs)
    assert exc_info.value.code == "tipo_inferencia_incompatible"

    tsk_base = valid_tsk()
    mixed_tsk_rules = TskSystem(
        inputs=tsk_base.inputs,
        outputs=tsk_base.outputs,
        rules=(
            MamdaniRule(
                antecedents=tsk_base.rules[0].antecedents,
                consequents=(MamdaniConsequent(variable="y", term="mid"),),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_tsk_system(mixed_tsk_rules)
    assert exc_info.value.code == "tipo_inferencia_incompatible"

    mixed_tsk_outputs = TskSystem(
        inputs=tsk_base.inputs,
        outputs=(
            MamdaniOutputVariable(
                name="y",
                universe_min=0.0,
                universe_max=1.0,
                terms=(triangular("mid", 0.0, 0.5, 1.0),),
                defuzz_method=DefuzzMethod.CENTROID,
            ),
        ),
        rules=(),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_tsk_system(mixed_tsk_outputs)
    assert exc_info.value.code == "tipo_inferencia_incompatible"


def test_tsk_consequent_validation() -> None:
    base = valid_tsk()
    invalid_consequents = [
        TskConsequent(
            variable="y",
            constant=1.0,
            coefficients=(("x", 2.0),),
            kind=TskConsequentKind.CONSTANT,
        ),
        TskConsequent(
            variable="y",
            constant=1.0,
            coefficients=(),
            kind=TskConsequentKind.LINEAR,
        ),
        TskConsequent(
            variable="y",
            constant=1.0,
            coefficients=(("missing", 2.0),),
            kind=TskConsequentKind.LINEAR,
        ),
        TskConsequent(
            variable="y",
            constant=1.0,
            coefficients=(("x", 2.0), ("x", 3.0)),
            kind=TskConsequentKind.LINEAR,
        ),
        TskConsequent(
            variable="y",
            constant=float("inf"),
        ),
        TskConsequent(
            variable="y",
            constant=1.0,
            coefficients=(("x", float("nan")),),
            kind=TskConsequentKind.LINEAR,
        ),
    ]
    for consequent in invalid_consequents:
        system = TskSystem(
            inputs=base.inputs,
            outputs=base.outputs,
            rules=(
                TskRule(
                    antecedents=base.rules[0].antecedents,
                    consequents=(consequent,),
                ),
            ),
        )
        with pytest.raises(ValidationError) as exc_info:
            validate_tsk_system(system)
        assert exc_info.value.code == "coeficientes_invalidos"

    missing_output = TskSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=(
            TskRule(
                antecedents=base.rules[0].antecedents,
                consequents=(TskConsequent.from_constant("missing", 1.0),),
            ),
        ),
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_tsk_system(missing_output)
    assert exc_info.value.code == "consecuente_variable_inexistente"


def test_input_validation_errors_are_distinct() -> None:
    engine = MamdaniEngine(valid_mamdani())
    with pytest.raises(ValidationError) as exc_info:
        engine.evaluate({})
    assert exc_info.value.code == "entrada_faltante"
    with pytest.raises(ValidationError) as exc_info:
        engine.evaluate({"x": 0.5, "unknown": 1.0})
    assert exc_info.value.code == "entrada_desconocida"
    with pytest.raises(ValidationError) as exc_info:
        engine.evaluate({"x": float("nan")})
    assert exc_info.value.code == "entrada_no_finita"
    with pytest.raises(ValidationError) as exc_info:
        engine.evaluate({"x": True})  # type: ignore[dict-item]
    assert exc_info.value.code == "entrada_invalida"
    with pytest.raises(ValidationError) as exc_info:
        engine.evaluate({"x": "0.5"})  # type: ignore[dict-item]
    assert exc_info.value.code == "entrada_invalida"
    with pytest.raises(ValidationError) as exc_info:
        engine.evaluate("not a mapping")  # type: ignore[arg-type]
    assert exc_info.value.code == "entradas_invalidas"


def test_config_must_match_inference_type() -> None:
    base = valid_mamdani()
    system = MamdaniSystem(
        inputs=base.inputs,
        outputs=base.outputs,
        rules=base.rules,
        config=TskSystem(
            inputs=base.inputs,
            outputs=(tsk_output("y", 0.0, 1.0),),
            rules=(),
        ).config,  # type: ignore[arg-type]
    )
    with pytest.raises(ValidationError) as exc_info:
        validate_mamdani_system(system)
    assert exc_info.value.code == "tipo_inferencia_incompatible"
