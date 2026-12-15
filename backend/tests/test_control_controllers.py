from __future__ import annotations

import pytest

from labvirtual.domain.control import (
    Controller,
    ControlValidationError,
    FuzzyController,
    PidController,
)
from labvirtual.domain.fuzzy import (
    Antecedent,
    InferenceType,
    InputVariable,
    MembershipKind,
    Term,
    TskConsequent,
    TskEngine,
    TskOutputVariable,
    TskRule,
    TskSystem,
)


def _tsk_controller_engine() -> TskEngine:
    inputs = (
        InputVariable(
            name="error",
            universe_min=-10.0,
            universe_max=10.0,
            terms=(Term("all", MembershipKind.TRAPEZOIDAL, (-100.0, -50.0, 50.0, 100.0)),),
        ),
    )
    outputs = (TskOutputVariable(name="control", universe_min=-100.0, universe_max=100.0),)
    rules = (
        TskRule(
            antecedents=(Antecedent("error", "all"),),
            consequents=(TskConsequent.from_constant("control", 3.0),),
        ),
    )
    return TskEngine(TskSystem(inputs=inputs, outputs=outputs, rules=rules))


def test_pid_proportional_and_reset() -> None:
    controller = PidController(kp=3.0)
    assert isinstance(controller, Controller)
    assert controller.engine_versions == ()
    assert controller.compute({"error": 2.0}, 0.0) == pytest.approx(6.0)
    controller.reset()
    assert controller.compute({"error": -1.0}, 0.0) == pytest.approx(-3.0)


def test_pid_integral_and_derivative_are_explicit() -> None:
    integral = PidController(ki=1.0)
    assert integral.compute({"error": 1.0}, 0.0) == pytest.approx(0.0)
    assert integral.compute({"error": 1.0}, 0.1) == pytest.approx(0.1)
    assert integral.compute({"error": 1.0}, 0.1) == pytest.approx(0.2)
    integral.reset()
    assert integral.compute({"error": 0.0}, 0.0) == pytest.approx(0.0)
    assert integral.compute({"error": 0.0}, 0.1) == pytest.approx(0.0)

    derivative = PidController(kd=1.0)
    assert derivative.compute({"error": 1.0}, 0.0) == pytest.approx(0.0)
    assert derivative.compute({"error": 2.0}, 0.5) == pytest.approx(2.0)
    assert derivative.compute({"error": 2.0}, 0.5) == pytest.approx(0.0)


def test_pid_saturation_limits_output_and_freezes_integrator_when_needed() -> None:
    controller = PidController(kp=1.0, ki=1.0, output_min=-10.0, output_max=10.0)
    assert controller.compute({"error": 100.0}, 0.1) == pytest.approx(10.0)
    assert controller.compute({"error": 100.0}, 0.1) == pytest.approx(10.0)
    # El integrador no acumuló mientras la salida saturaba en la dirección del error.
    assert controller.compute({"error": 0.0}, 0.1) == pytest.approx(0.0)

    negative = PidController(kp=1.0, output_min=-2.0, output_max=2.0)
    assert negative.compute({"error": 10.0}, 0.0) == pytest.approx(2.0)


def test_pid_rejects_invalid_definition_and_inputs() -> None:
    with pytest.raises(ControlValidationError) as exc_info:
        PidController(kp=float("nan"))
    assert exc_info.value.code == "valor_invalido"
    with pytest.raises(ControlValidationError) as exc_info:
        PidController(kp=1.0, output_min=2.0, output_max=1.0)
    assert exc_info.value.code == "limites_invalidos"
    controller = PidController(kp=1.0)
    with pytest.raises(ControlValidationError) as exc_info:
        controller.compute({}, 0.1)
    assert exc_info.value.code == "senal_faltante"
    with pytest.raises(ControlValidationError) as exc_info:
        controller.compute({"error": 1.0}, -0.1)
    assert exc_info.value.code == "tiempo_invalido"


def test_fuzzy_controller_adapts_engine_and_reports_versions() -> None:
    engine = _tsk_controller_engine()
    controller = FuzzyController(
        engine,
        input_map={"error": "error"},
        output_variable="control",
    )
    assert isinstance(controller, Controller)
    assert controller.compute(
        {"error": 0.5, "reference": 1.0, "output": 0.5},
        0.1,
    ) == pytest.approx(3.0)
    assert controller.engine_versions == (("tsk", "1.0.0"),)
    assert engine.inference_type is InferenceType.TSK
    with pytest.raises(ControlValidationError) as exc_info:
        controller.compute({"reference": 1.0, "output": 0.0}, 0.1)
    assert exc_info.value.code == "senal_faltante"


def test_fuzzy_controller_rejects_invalid_configuration_and_output() -> None:
    engine = _tsk_controller_engine()
    with pytest.raises(ControlValidationError) as exc_info:
        FuzzyController(engine, input_map={}, output_variable="control")
    assert exc_info.value.code == "controlador_invalido"
    controller = FuzzyController(
        engine,
        input_map={"error": "error"},
        output_variable="missing",
    )
    with pytest.raises(ControlValidationError) as exc_info:
        controller.compute({"error": 0.0}, 0.1)
    assert exc_info.value.code == "salida_control_inexistente"
    with pytest.raises(ControlValidationError) as exc_info:
        FuzzyController(object(), input_map={"error": "error"}, output_variable="y")  # type: ignore[arg-type]
    assert exc_info.value.code == "motor_invalido"
