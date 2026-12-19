from __future__ import annotations

import math
from collections.abc import Mapping

import pytest

from labvirtual.domain.control import (
    FuzzyController,
    PidController,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
)
from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    InputVariable,
    MamdaniConsequent,
    MamdaniEngine,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    MembershipKind,
    Term,
    TskConsequent,
    TskEngine,
    TskOutputVariable,
    TskRule,
    TskSystem,
)
from labvirtual.domain.simulation import (
    SimulationScenario,
    SimulationValidationError,
    SolverError,
    SolverOptions,
    StepReference,
    simulate,
)
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant


class ImpulseController:
    def __init__(self) -> None:
        self.index = 0

    @property
    def engine_versions(self) -> tuple[tuple[str, str], ...]:
        return ()

    def reset(self) -> None:
        self.index = 0

    def compute(self, signals: Mapping[str, float], dt: float) -> float:
        value = 1.0 if self.index == 0 else 0.0
        self.index += 1
        return value


class FailingSolver:
    def integrate_linear_system(  # noqa: PLR0913
        self,
        *,
        A,
        B,
        control,
        initial_state,
        t_start,
        t_end,
        options,
    ):
        from labvirtual.domain.simulation import ContinuousStepResult

        return ContinuousStepResult(state=initial_state, success=False, message="fallo simulado")


class ZeroSolver:
    def integrate_linear_system(self, *, A, B, control, initial_state, t_start, t_end, options):
        return initial_state


def _integrator_plant(*, delay_samples: int) -> StateSpaceModel:
    return StateSpaceModel(
        A=((1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
        delay_samples=delay_samples,
    )


def test_discrete_delay_shifts_impulse_by_exact_samples() -> None:
    reference = StepReference(initial_value=0.0, final_value=0.0, step_time=0.0)
    scenario0 = SimulationScenario(
        plant=_integrator_plant(delay_samples=0),
        controller=ImpulseController(),
        reference=reference,
        horizon=0.5,
        step=0.1,
    )
    scenario1 = SimulationScenario(
        plant=_integrator_plant(delay_samples=1),
        controller=ImpulseController(),
        reference=reference,
        horizon=0.5,
        step=0.1,
    )
    result0 = simulate(scenario0)
    result1 = simulate(scenario1)

    assert result0.applied_control == (1.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert result1.applied_control == (0.0, 1.0, 0.0, 0.0, 0.0, 0.0)
    assert result0.output == (0.0, 1.0, 1.0, 1.0, 1.0, 1.0)
    assert result1.output == (0.0, 0.0, 1.0, 1.0, 1.0, 1.0)
    assert result1.output[2:] == result0.output[1:-1]


def test_continuous_plant_with_pid_matches_analytic_sampled_solution() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    kp = 2.0
    step = 0.1
    horizon = 2.0
    scenario = SimulationScenario(
        plant=plant,
        controller=PidController(kp=kp),
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=horizon,
        step=step,
        solver_options=SolverOptions(method="RK45", rtol=1e-9, atol=1e-11),
    )
    result = simulate(scenario, SciPyLinearSolver())

    decay = math.exp(-step)
    state = 0.0
    expected_outputs = []
    for _ in range(round(horizon / step) + 1):
        expected_outputs.append(state)
        control = kp * (1.0 - state)
        state = decay * state + (1.0 - decay) * control

    assert len(result.output) == len(expected_outputs)
    for actual, expected in zip(result.output, expected_outputs, strict=True):
        assert actual == pytest.approx(expected, abs=1e-7)
    assert result.time_domain is TimeDomain.CONTINUOUS
    assert result.solver_options is scenario.solver_options
    assert result.engine_versions == ()
    assert set(result.metrics) == {
        "iae",
        "ise",
        "itae",
        "max_abs_error",
        "final_output",
        "steady_state_error",
        "control_tv",
        "overshoot_percent",
        "peak_time",
        "rise_time",
        "settling_time_2pct",
    }
    assert result.metrics["final_output"] == pytest.approx(result.output[-1])
    assert result.state == tuple((value,) for value in result.output)


def test_continuous_plant_with_pi_matches_manual_exact_recurrence() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    kp = 1.5
    ki = 0.5
    step = 0.1
    horizon = 1.0
    scenario = SimulationScenario(
        plant=plant,
        controller=PidController(kp=kp, ki=ki),
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=horizon,
        step=step,
        solver_options=SolverOptions(method="RK45", rtol=1e-10, atol=1e-12),
    )
    result = simulate(scenario, SciPyLinearSolver())

    decay = math.exp(-step)
    state = 0.0
    integral = 0.0
    expected_outputs = []
    for index in range(round(horizon / step) + 1):
        expected_outputs.append(state)
        error = 1.0 - state
        dt = 0.0 if index == 0 else step
        if dt > 0.0:
            integral += error * dt
        if index < round(horizon / step):
            control = kp * error + ki * integral
            state = decay * state + (1.0 - decay) * control
    for actual, expected in zip(result.output, expected_outputs, strict=True):
        assert actual == pytest.approx(expected, abs=1e-7)


def _tsk_p_engine() -> TskEngine:
    inputs = (
        InputVariable(
            name="error",
            universe_min=-100.0,
            universe_max=100.0,
            terms=(
                Term(
                    "all",
                    MembershipKind.TRAPEZOIDAL,
                    (-100.0, -50.0, 50.0, 100.0),
                ),
            ),
        ),
    )
    outputs = (TskOutputVariable(name="control", universe_min=-100.0, universe_max=100.0),)
    rules = (
        TskRule(
            antecedents=(Antecedent("error", "all"),),
            consequents=(TskConsequent.from_linear("control", 0.0, {"error": 0.5}),),
        ),
    )
    return TskEngine(TskSystem(inputs=inputs, outputs=outputs, rules=rules))


def test_discrete_closed_loop_with_tsk_fuzzy_controller() -> None:
    plant = StateSpaceModel(
        A=((0.5,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )
    controller = FuzzyController(
        _tsk_p_engine(),
        input_map={"error": "error"},
        output_variable="control",
    )
    scenario = SimulationScenario(
        plant=plant,
        controller=controller,
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=1.0,
        step=0.1,
    )
    result = simulate(scenario)

    expected = [0.0]
    for _ in range(10):
        current = expected[-1]
        control = 0.5 * (1.0 - current)
        expected.append(0.5 * current + control)
    assert result.output == pytest.approx(tuple(expected), abs=1e-12)
    assert result.engine_versions == (("tsk", "1.0.0"),)


def _mamdani_engine() -> MamdaniEngine:
    inputs = (
        InputVariable(
            name="error",
            universe_min=-10.0,
            universe_max=10.0,
            terms=(
                Term("negative", MembershipKind.TRIANGULAR, (-10.0, -10.0, 0.0)),
                Term("zero", MembershipKind.TRIANGULAR, (-10.0, 0.0, 10.0)),
                Term("positive", MembershipKind.TRIANGULAR, (0.0, 10.0, 10.0)),
            ),
        ),
    )
    outputs = (
        MamdaniOutputVariable(
            name="control",
            universe_min=-10.0,
            universe_max=10.0,
            terms=(
                Term("negative", MembershipKind.TRIANGULAR, (-10.0, -10.0, 0.0)),
                Term("zero", MembershipKind.TRIANGULAR, (-10.0, 0.0, 10.0)),
                Term("positive", MembershipKind.TRIANGULAR, (0.0, 10.0, 10.0)),
            ),
            defuzz_method=DefuzzMethod.CENTROID,
        ),
    )
    rules = (
        MamdaniRule(
            antecedents=(Antecedent("error", "negative"),),
            consequents=(MamdaniConsequent("control", "negative"),),
        ),
        MamdaniRule(
            antecedents=(Antecedent("error", "zero"),),
            consequents=(MamdaniConsequent("control", "zero"),),
        ),
        MamdaniRule(
            antecedents=(Antecedent("error", "positive"),),
            consequents=(MamdaniConsequent("control", "positive"),),
        ),
    )
    return MamdaniEngine(MamdaniSystem(inputs=inputs, outputs=outputs, rules=rules))


def test_discrete_closed_loop_with_mamdani_matches_independent_recurrence() -> None:
    plant = StateSpaceModel(
        A=((0.8,),),
        B=((0.2,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )
    engine = _mamdani_engine()
    controller = FuzzyController(
        engine,
        input_map={"error": "error"},
        output_variable="control",
    )
    scenario = SimulationScenario(
        plant=plant,
        controller=controller,
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=0.5,
        step=0.1,
    )
    result = simulate(scenario)

    state = 0.0
    expected_outputs = []
    expected_controls = []
    for _ in range(6):
        expected_outputs.append(state)
        error = 1.0 - state
        control = engine.evaluate({"error": error}).outputs["control"]
        expected_controls.append(control)
        state = 0.8 * state + 0.2 * control
    assert result.output == pytest.approx(tuple(expected_outputs), abs=1e-12)
    assert result.control == pytest.approx(tuple(expected_controls), abs=1e-12)


def test_simulation_result_metrics_and_immutability() -> None:
    scenario = SimulationScenario(
        plant=_integrator_plant(delay_samples=0),
        controller=ImpulseController(),
        reference=StepReference(initial_value=0.0, final_value=0.0, step_time=0.0),
        horizon=0.2,
        step=0.1,
    )
    result = simulate(scenario)
    assert result.metrics["final_output"] == pytest.approx(1.0)
    with pytest.raises(TypeError):
        result.metrics["iae"] = 0.0  # type: ignore[index]
    assert result.simulation_version == "1.0.0"


def test_simulation_validation_errors_are_explicit() -> None:
    plant_continuous = StateSpaceModel(
        A=((-1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
    )
    reference = StepReference()
    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant_continuous,
                controller=PidController(kp=1.0),
                reference=reference,
                horizon=1.0,
                step=0.1,
            )
        )
    assert exc_info.value.code == "solucionador_requerido"

    continuous_delay = StateSpaceModel(
        A=((-1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
        delay_samples=1,
    )
    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=continuous_delay,
                controller=PidController(kp=1.0),
                reference=reference,
                horizon=1.0,
                step=0.1,
            ),
            SciPyLinearSolver(),
        )
    assert exc_info.value.code == "retardo_continuo_no_soportado"

    plant_discrete = _integrator_plant(delay_samples=0)
    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant_discrete,
                controller=PidController(kp=1.0),
                reference=reference,
                horizon=1.0,
                step=0.2,
            )
        )
    assert exc_info.value.code == "paso_invalido"

    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant_discrete,
                controller=PidController(kp=1.0),
                reference=reference,
                horizon=1.0,
                step=0.3,
            )
        )
    assert exc_info.value.code == "paso_invalido"

    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant_discrete,
                controller=PidController(kp=1.0),
                reference=reference,
                horizon=1.0,
                step=0.1,
                initial_state=(0.0, 1.0),
            )
        )
    assert exc_info.value.code == "estado_inicial_invalido"

    non_siso = StateSpaceModel(
        A=((0.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
    )
    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=non_siso,
                controller=PidController(kp=1.0),
                reference=object(),  # type: ignore[arg-type]
                horizon=1.0,
                step=0.1,
            ),
            SciPyLinearSolver(),
        )
    assert exc_info.value.code == "referencia_invalida"

    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant_discrete,
                controller=object(),  # type: ignore[arg-type]
                reference=reference,
                horizon=1.0,
                step=0.1,
            )
        )
    assert exc_info.value.code == "controlador_invalido"

    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant_discrete,
                controller=PidController(kp=1.0),
                reference=reference,
                horizon=1.0,
                step=0.1,
                solver_options=SolverOptions(rtol=0.0),
            )
        )
    assert exc_info.value.code == "opciones_solucionador_invalidas"


def test_non_siso_and_feedthrough_plants_are_rejected() -> None:
    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=StateSpaceModel(
                    A=((0.0,),),
                    B=((1.0, 1.0),),
                    C=((1.0,),),
                    D=((0.0, 0.0),),
                    time_domain=TimeDomain.DISCRETE,
                    sample_time=0.1,
                ),
                controller=PidController(kp=1.0),
                reference=StepReference(),
                horizon=0.2,
                step=0.1,
            )
        )
    assert exc_info.value.code == "planta_no_siso"

    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=StateSpaceModel(
                    A=((0.0,),),
                    B=((1.0,),),
                    C=((1.0,),),
                    D=((1.0,),),
                    time_domain=TimeDomain.DISCRETE,
                    sample_time=0.1,
                ),
                controller=PidController(kp=1.0),
                reference=StepReference(),
                horizon=0.2,
                step=0.1,
            )
        )
    assert exc_info.value.code == "planta_con_feedthrough_no_soportada"


def test_solver_failure_is_reported() -> None:
    plant = StateSpaceModel(
        A=((-1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
    )
    scenario = SimulationScenario(
        plant=plant,
        controller=PidController(kp=1.0),
        reference=StepReference(),
        horizon=0.2,
        step=0.1,
    )
    with pytest.raises(SolverError) as exc_info:
        simulate(scenario, FailingSolver())
    assert exc_info.value.code == "solucionador_fallido"
    with pytest.raises(SolverError) as exc_info:
        simulate(scenario, ZeroSolver())  # type: ignore[arg-type]
    assert exc_info.value.code == "solucionador_invalido"
