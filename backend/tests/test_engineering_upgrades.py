from __future__ import annotations

import math

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from labvirtual.application.execution import process_next_job
from labvirtual.domain.analysis import (
    FopdtModel,
    ziegler_nichols_open_loop,
)
from labvirtual.domain.control import (
    PidController,
    SignalConditioner,
    TimeDomain,
    TransferFunctionPlant,
    build_composite_controller,
)
from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    InputVariable,
    MamdaniConfig,
    MamdaniConsequent,
    MamdaniEngine,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    MembershipKind,
    Term,
)
from labvirtual.domain.simulation import (
    DisturbanceConfig,
    NoiseConfig,
    PulseReference,
    RampReference,
    SimulationScenario,
    SineReference,
    StepReference,
    simulate,
)
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant


def test_hybrid_controller_accepts_measured_output_signal() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    controller = build_composite_controller(
        {
            "blocks": [
                {"id": "fb", "type": "gain", "input": "measured_output", "gain": -1.0},
                {
                    "id": "err",
                    "type": "sum",
                    "inputs": [
                        {"source": "reference", "weight": 1.0},
                        {"source": "fb", "weight": 1.0},
                    ],
                },
                {"id": "pid", "type": "pid", "input": "err", "kp": 2.0, "ki": 0.0, "kd": 0.0},
            ],
            "output": "pid",
        }
    )
    scenario = SimulationScenario(
        plant=plant,
        controller=controller,
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=1.0,
        step=0.05,
        sensor=SignalConditioner(gain=0.5, bias=0.1),
    )
    result = simulate(scenario, SciPyLinearSolver())
    assert len(result.output) == 21
    assert result.control[0] == pytest.approx(2.0 * (1.0 - 0.1), abs=1e-9)


def test_extended_step_metrics_on_underdamped_plant() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 0.8, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    scenario = SimulationScenario(
        plant=plant,
        controller=PidController(kp=2.0, ki=1.0, kd=0.0),
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=30.0,
        step=0.05,
    )
    result = simulate(scenario, SciPyLinearSolver())
    expected_keys = {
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
    assert set(result.metrics) == expected_keys
    overshoot = result.metrics["overshoot_percent"]
    peak_time = result.metrics["peak_time"]
    rise_time = result.metrics["rise_time"]
    settling_time = result.metrics["settling_time_2pct"]
    itae = result.metrics["itae"]
    control_tv = result.metrics["control_tv"]
    assert overshoot is not None and overshoot > 5.0
    assert peak_time is not None and peak_time > 0.0
    assert rise_time is not None and rise_time > 0.0
    assert settling_time is not None and 0.0 < settling_time < 30.0
    assert abs(result.output[-1] - 1.0) <= 0.02
    assert itae is not None and itae > 0.0
    assert control_tv is not None and control_tv > 0.0
    assert result.metrics["steady_state_error"] == pytest.approx(1.0 - result.output[-1], abs=1e-12)


def test_new_reference_signals_disturbances_and_reproducible_noise() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    solver = SciPyLinearSolver()

    ramp = RampReference(initial_value=0.0, slope=0.5, start_time=0.2, final_value=1.0)
    assert ramp.value(0.0) == pytest.approx(0.0)
    assert ramp.value(1.2) == pytest.approx(0.5)
    assert ramp.value(10.0) == pytest.approx(1.0)

    sine = SineReference(offset=1.0, amplitude=2.0, frequency_hz=0.5, phase_rad=0.0, start_time=0.0)
    assert sine.value(0.0) == pytest.approx(1.0)
    assert sine.value(0.5) == pytest.approx(3.0)

    pulse = PulseReference(
        initial_value=0.0, pulse_value=1.5, start_time=0.5, duration=0.5, period=2.0
    )
    assert pulse.value(0.2) == pytest.approx(0.0)
    assert pulse.value(0.6) == pytest.approx(1.5)
    assert pulse.value(1.2) == pytest.approx(0.0)
    assert pulse.value(2.6) == pytest.approx(1.5)

    res_in = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=1.0),
            reference=StepReference(0.0, 1.0, 0.0),
            horizon=2.0,
            step=0.05,
            disturbance=DisturbanceConfig(
                amplitude=0.5, start_time=1.0, duration=0.5, target="plant_input"
            ),
        ),
        solver,
    )
    res_clean = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=1.0),
            reference=StepReference(0.0, 1.0, 0.0),
            horizon=2.0,
            step=0.05,
        ),
        solver,
    )
    assert res_in.output[-1] != pytest.approx(res_clean.output[-1])
    assert res_in.applied_control[22] > res_clean.applied_control[22]

    res_out = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=1.0),
            reference=StepReference(0.0, 1.0, 0.0),
            horizon=2.0,
            step=0.05,
            disturbance=DisturbanceConfig(amplitude=0.3, start_time=0.5, target="plant_output"),
        ),
        solver,
    )
    assert res_out.output[12] > res_clean.output[12]

    noisy_a = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=1.0),
            reference=StepReference(0.0, 1.0, 0.0),
            horizon=1.0,
            step=0.1,
            sensor_noise=NoiseConfig(std=0.05, seed=42),
        ),
        solver,
    )
    noisy_b = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=1.0),
            reference=StepReference(0.0, 1.0, 0.0),
            horizon=1.0,
            step=0.1,
            sensor_noise=NoiseConfig(std=0.05, seed=42),
        ),
        solver,
    )
    noisy_c = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=1.0),
            reference=StepReference(0.0, 1.0, 0.0),
            horizon=1.0,
            step=0.1,
            sensor_noise=NoiseConfig(std=0.05, seed=99),
        ),
        solver,
    )
    assert noisy_a.control == noisy_b.control
    assert noisy_a.control != noisy_c.control


def test_api_simulation_accepts_new_signals_disturbance_and_noise(
    api_app: FastAPI, client: TestClient
) -> None:
    project = client.post("/api/v1/projects", json={"name": "Upgrades"}).json()
    plant = client.post(
        f"/api/v1/projects/{project['id']}/plants",
        json={
            "name": "Planta",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
    ).json()
    controller = client.post(
        f"/api/v1/projects/{project['id']}/controllers",
        json={
            "name": "PID",
            "kind": "pid",
            "definition": {"kp": 1.5, "ki": 0.4, "kd": 0.0},
        },
    ).json()

    created = client.post(
        f"/api/v1/projects/{project['id']}/simulations",
        json={
            "name": "Ramp + perturbación",
            "plant_id": plant["id"],
            "controller_id": controller["id"],
            "horizon": 2.0,
            "step": 0.1,
            "reference": {"kind": "ramp", "initial_value": 0.0, "slope": 0.5, "start_time": 0.0},
            "disturbance": {
                "amplitude": 0.25,
                "start_time": 1.0,
                "duration": 0.5,
                "target": "plant_input",
            },
            "sensor_noise": {"std": 0.01, "seed": 7},
        },
    )
    assert created.status_code == 202, created.text
    sim_id = created.json()["id"]
    assert created.json()["scenario"]["reference"]["kind"] == "ramp"
    assert created.json()["scenario"]["reference"]["final_value"] is None
    assert created.json()["scenario"]["disturbance"]["amplitude"] == pytest.approx(0.25)
    assert created.json()["scenario"]["sensor_noise"] == {"std": 0.01, "seed": 7}

    assert (
        process_next_job(
            repository=api_app.state.repository,
            artifact_store=api_app.state.artifact_store,
            plant_realizer=realize_plant,
            solver=SciPyLinearSolver(),
            worker_id="test-worker",
        )
        == sim_id
    )
    result = client.get(f"/api/v1/simulations/{sim_id}/result").json()
    assert result["simulation"]["status"] == "succeeded"
    assert "overshoot_percent" in result["result"]["metrics"]
    assert "control_tv" in result["result"]["metrics"]
    assert result["result"]["reference"][-1] == pytest.approx(1.0)


def test_ziegler_nichols_open_loop_domain_and_api(client: TestClient) -> None:
    model = FopdtModel(gain=2.0, time_constant=4.0, delay=1.0)
    base = 4.0 / (2.0 * 1.0)

    p_res = ziegler_nichols_open_loop(model, controller_type="p")
    assert p_res.gains.kp == pytest.approx(base)
    assert p_res.gains.ki == 0.0
    assert p_res.gains.kd == 0.0

    pi_res = ziegler_nichols_open_loop(model, controller_type="pi")
    assert pi_res.gains.kp == pytest.approx(0.9 * base)
    assert pi_res.gains.ki == pytest.approx((0.9 * base) / (1.0 / 0.3))
    assert pi_res.gains.kd == 0.0

    pid_res = ziegler_nichols_open_loop(model, controller_type="pid")
    assert pid_res.gains.kp == pytest.approx(1.2 * base)
    assert pid_res.gains.ki == pytest.approx((1.2 * base) / 2.0)
    assert pid_res.gains.kd == pytest.approx((1.2 * base) * 0.5)

    project = client.post("/api/v1/projects", json={"name": "Tuning ZN"}).json()
    plant = client.post(
        f"/api/v1/projects/{project['id']}/plants",
        json={
            "name": "Planta FOPDT",
            "time_domain": "continuous",
            "numerator": [2.0],
            "denominator": [4.0, 1.0],
            "delay_seconds": 1.0,
        },
    ).json()
    response = client.post(
        f"/api/v1/plants/{plant['id']}/tuning",
        json={
            "method": "ziegler_nichols_open_loop",
            "controller_type": "pid",
            "fopdt": {"gain": 2.0, "time_constant": 4.0, "delay": 1.0},
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["method"] == "ziegler_nichols_open_loop"
    assert body["gains"]["kp"] == pytest.approx(1.2 * base)
    assert math.isfinite(body["gains"]["ki"])


def test_mamdani_trace_includes_sampled_output_aggregates_and_api(client: TestClient) -> None:
    system = MamdaniSystem(
        name="Simple",
        inputs=(
            InputVariable(
                name="error",
                universe_min=-10.0,
                universe_max=10.0,
                terms=(
                    Term("neg", MembershipKind.TRIANGULAR, (-10.0, -10.0, 0.0)),
                    Term("pos", MembershipKind.TRIANGULAR, (0.0, 10.0, 10.0)),
                ),
            ),
        ),
        outputs=(
            MamdaniOutputVariable(
                name="control",
                universe_min=-10.0,
                universe_max=10.0,
                defuzz_method=DefuzzMethod.CENTROID,
                terms=(
                    Term("neg", MembershipKind.TRIANGULAR, (-10.0, -10.0, 0.0)),
                    Term("pos", MembershipKind.TRIANGULAR, (0.0, 10.0, 10.0)),
                ),
            ),
        ),
        rules=(
            MamdaniRule((Antecedent("error", "neg"),), (MamdaniConsequent("control", "neg"),)),
            MamdaniRule((Antecedent("error", "pos"),), (MamdaniConsequent("control", "pos"),)),
        ),
        config=MamdaniConfig(output_resolution=501),
    )
    traced = MamdaniEngine(system).evaluate({"error": 5.0}, include_trace=True)
    assert traced.trace is not None
    assert len(traced.trace.output_aggregates) == 1
    agg = traced.trace.output_aggregates[0]
    assert agg.variable == "control"
    assert agg.defuzz_method == "centroid"
    assert agg.crisp_value == pytest.approx(traced.outputs["control"])
    assert len(agg.x_values) == len(agg.aggregated)
    assert len(agg.x_values) <= 201
    assert max(agg.aggregated) > 0.0

    project = client.post("/api/v1/projects", json={"name": "RuleViewer"}).json()
    created = client.post(
        f"/api/v1/projects/{project['id']}/fuzzy-systems",
        json={
            "name": "Mamdani RV",
            "inference_type": "mamdani",
            "config": {"output_resolution": 501},
            "inputs": [
                {
                    "name": "error",
                    "universe_min": -10.0,
                    "universe_max": 10.0,
                    "terms": [
                        {"label": "neg", "kind": "trimf", "parameters": [-10.0, -10.0, 0.0]},
                        {"label": "pos", "kind": "trimf", "parameters": [0.0, 10.0, 10.0]},
                    ],
                }
            ],
            "outputs": [
                {
                    "name": "control",
                    "universe_min": -10.0,
                    "universe_max": 10.0,
                    "defuzz_method": "centroid",
                    "terms": [
                        {"label": "neg", "kind": "trimf", "parameters": [-10.0, -10.0, 0.0]},
                        {"label": "pos", "kind": "trimf", "parameters": [0.0, 10.0, 10.0]},
                    ],
                }
            ],
            "rules": [
                {
                    "antecedents": [{"variable": "error", "term": "pos"}],
                    "consequents": [{"variable": "control", "term": "pos", "weight": 1.0}],
                }
            ],
        },
    ).json()
    eval_resp = client.post(
        f"/api/v1/fuzzy-systems/{created['id']}/evaluate",
        json={"inputs": {"error": 5.0}, "include_trace": True},
    )
    assert eval_resp.status_code == 200, eval_resp.text
    agg_json = eval_resp.json()["trace"]["output_aggregates"]
    assert len(agg_json) == 1
    assert agg_json[0]["variable"] == "control"
    assert len(agg_json[0]["x_values"]) <= 201
