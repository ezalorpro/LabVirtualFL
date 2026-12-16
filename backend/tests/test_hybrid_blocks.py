from __future__ import annotations

import math
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from labvirtual.application.execution import process_next_job
from labvirtual.application.fuzzy_codec import system_from_dict
from labvirtual.domain.control import (
    ControlValidationError,
    PidController,
    SignalConditioner,
    StateSpaceModel,
    TimeDomain,
    build_composite_controller,
)
from labvirtual.domain.fuzzy import build_engine
from labvirtual.domain.simulation import SimulationScenario, StepReference, simulate
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant


def _tsk_system() -> Any:
    return system_from_dict(
        {
            "name": "TSK",
            "inference_type": "tsk",
            "inputs": [
                {
                    "name": "error",
                    "universe_min": -10.0,
                    "universe_max": 10.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-10.0, -5.0, 5.0, 10.0],
                        }
                    ],
                }
            ],
            "outputs": [{"name": "control", "universe_min": -100.0, "universe_max": 100.0}],
            "rules": [
                {
                    "antecedents": [{"variable": "error", "term": "all"}],
                    "consequents": [
                        {
                            "variable": "control",
                            "kind": "linear",
                            "constant": 0.0,
                            "coefficients": {"error": 2.0},
                            "weight": 1.0,
                        }
                    ],
                }
            ],
        }
    )


def _tsk_payload() -> dict[str, Any]:
    return {
        "name": "TSK híbrido",
        "inference_type": "tsk",
        "inputs": [
            {
                "name": "error",
                "universe_min": -10.0,
                "universe_max": 10.0,
                "terms": [
                    {
                        "label": "all",
                        "kind": "trapmf",
                        "parameters": [-10.0, -5.0, 5.0, 10.0],
                    }
                ],
            }
        ],
        "outputs": [{"name": "control", "universe_min": -100.0, "universe_max": 100.0}],
        "rules": [
            {
                "antecedents": [{"variable": "error", "term": "all"}],
                "consequents": [
                    {
                        "variable": "control",
                        "kind": "linear",
                        "constant": 0.0,
                        "coefficients": {"error": 2.0},
                        "weight": 1.0,
                    }
                ],
            }
        ],
    }


def test_signal_conditioner_gain_filter_and_saturation() -> None:
    conditioner = SignalConditioner(
        gain=2.0,
        bias=1.0,
        filter_time_constant=0.1,
        minimum=-4.0,
        maximum=5.0,
    )
    assert conditioner.apply(1.0, 0.0) == pytest.approx(3.0)
    alpha = math.exp(-0.1 / 0.1)
    second = alpha * 3.0 + (1.0 - alpha) * 1.0
    assert conditioner.apply(0.0, 0.1) == pytest.approx(second)
    clipped = SignalConditioner(gain=10.0, minimum=-2.0, maximum=2.0)
    assert clipped.apply(1.0, 0.1) == pytest.approx(2.0)
    assert clipped.apply(-1.0, 0.1) == pytest.approx(-2.0)
    with pytest.raises(ControlValidationError) as error:
        SignalConditioner(minimum=3.0, maximum=1.0)
    assert error.value.code == "limites_invalidos"
    with pytest.raises(ControlValidationError) as error:
        SignalConditioner(filter_time_constant=0.0)
    assert error.value.code == "controlador_invalido"


def test_composite_controller_pid_fuzzy_sum_and_saturation() -> None:
    engine = build_engine(_tsk_system())
    definition = {
        "blocks": [
            {"id": "p", "type": "pid", "input": "error", "kp": 1.0},
            {
                "id": "f",
                "type": "fuzzy",
                "fuzzy_system_id": "ignored",
                "input_map": {"error": "error"},
                "output_variable": "control",
            },
            {
                "id": "sum",
                "type": "sum",
                "inputs": [
                    {"source": "p", "weight": 1.0},
                    {"source": "f", "weight": 0.5},
                ],
            },
            {
                "id": "sat",
                "type": "saturation",
                "input": "sum",
                "minimum": -1.0,
                "maximum": 1.0,
            },
        ],
        "output": "sat",
    }
    controller = build_composite_controller(
        definition,
        fuzzy_engines={"f": engine},
    )
    assert controller.engine_versions == (("tsk", "1.0.0"),)
    signals = {"error": 0.2, "reference": 0.2, "output": 0.0}
    assert controller.compute(signals, 0.1) == pytest.approx(0.4)
    saturated = controller.compute(
        {"error": 2.0, "reference": 2.0, "output": 0.0},
        0.1,
    )
    assert saturated == pytest.approx(1.0)
    controller.reset()
    negative = controller.compute(
        {"error": -0.1, "reference": -0.1, "output": 0.0},
        0.1,
    )
    assert negative == pytest.approx(-0.2)


@pytest.mark.parametrize(
    ("definition", "code"),
    [
        (
            {
                "blocks": [
                    {"id": "a", "type": "gain", "input": "error", "gain": 1.0},
                    {"id": "a", "type": "gain", "input": "error", "gain": 1.0},
                ],
                "output": "a",
            },
            "bloque_duplicado",
        ),
        (
            {
                "blocks": [{"id": "a", "type": "gain", "input": "desconocida", "gain": 1.0}],
                "output": "a",
            },
            "fuente_bloque_inexistente",
        ),
        (
            {
                "blocks": [{"id": "a", "type": "desconocido", "input": "error"}],
                "output": "a",
            },
            "tipo_bloque_desconocido",
        ),
        (
            {
                "blocks": [{"id": "a", "type": "gain", "input": "error", "gain": 1.0}],
                "output": "b",
            },
            "controlador_invalido",
        ),
    ],
)
def test_composite_controller_rejects_invalid_definitions(
    definition: dict[str, Any],
    code: str,
) -> None:
    with pytest.raises(ControlValidationError) as error:
        build_composite_controller(definition)
    assert error.value.code == code


def test_sensor_and_actuator_blocks_in_simulation() -> None:
    plant = StateSpaceModel(
        A=((1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )
    scenario = SimulationScenario(
        plant=plant,
        controller=PidController(kp=2.0),
        reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
        horizon=0.5,
        step=0.1,
        actuator=SignalConditioner(
            gain=2.0,
            minimum=-0.5,
            maximum=0.5,
            filter_time_constant=0.2,
        ),
        sensor=SignalConditioner(gain=0.5, bias=0.0),
    )
    result = simulate(scenario)
    assert len(result.time) == 6
    assert all(-0.5 - 1e-12 <= value <= 0.5 + 1e-12 for value in result.applied_control)
    assert result.applied_control[0] == pytest.approx(0.5)
    assert result.control[0] == pytest.approx(2.0)
    assert result.output[-1] > 0.0
    plain = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=2.0),
            reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
            horizon=0.5,
            step=0.1,
        )
    )
    assert plain.output != result.output


def _run_next(api_app: FastAPI) -> None:
    processed = process_next_job(
        repository=api_app.state.repository,
        artifact_store=api_app.state.artifact_store,
        plant_realizer=realize_plant,
        solver=SciPyLinearSolver(),
        worker_id="hybrid-test",
    )
    assert processed is not None


def test_api_hybrid_controller_and_plant_blocks(client: TestClient, api_app: FastAPI) -> None:
    project = client.post("/api/v1/projects", json={"name": "Híbridos"}).json()
    project_id = project["id"]
    plant = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Integrador discreto",
            "time_domain": "discrete",
            "numerator": [0.1],
            "denominator": [1.0, -1.0],
            "sample_time": 0.1,
        },
    )
    assert plant.status_code == 201, plant.text
    fuzzy = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems",
        json=_tsk_payload(),
    )
    assert fuzzy.status_code == 201, fuzzy.text
    fuzzy_id = fuzzy.json()["id"]
    definition = {
        "blocks": [
            {"id": "p", "type": "pid", "input": "error", "kp": 0.5, "ki": 0.2, "kd": 0.0},
            {
                "id": "f",
                "type": "fuzzy",
                "fuzzy_system_id": fuzzy_id,
                "input_map": {"error": "error"},
                "output_variable": "control",
            },
            {
                "id": "sum",
                "type": "sum",
                "inputs": [
                    {"source": "p", "weight": 1.0},
                    {"source": "f", "weight": 0.1},
                ],
            },
            {
                "id": "sat",
                "type": "saturation",
                "input": "sum",
                "minimum": -2.0,
                "maximum": 2.0,
            },
        ],
        "output": "sat",
    }
    controller = client.post(
        f"/api/v1/projects/{project_id}/controllers",
        json={"name": "Híbrido", "kind": "hybrid", "definition": definition},
    )
    assert controller.status_code == 201, controller.text
    controller_body = controller.json()
    assert controller_body["kind"] == "hybrid"
    assert controller_body["definition"]["output"] == "sat"
    controller_id = controller_body["id"]

    simulation = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "plant_id": plant.json()["id"],
            "controller_id": controller_id,
            "horizon": 0.5,
            "step": 0.1,
            "sensor": {"gain": 0.5, "bias": 0.0},
            "actuator": {
                "gain": 1.5,
                "minimum": -1.0,
                "maximum": 1.0,
                "filter_time_constant": 0.2,
            },
        },
    )
    assert simulation.status_code == 202, simulation.text
    scenario = simulation.json()["scenario"]
    assert scenario["sensor"]["gain"] == pytest.approx(0.5)
    assert scenario["actuator"]["maximum"] == pytest.approx(1.0)
    simulation_id = simulation.json()["id"]
    _run_next(api_app)
    stored = client.get(f"/api/v1/simulations/{simulation_id}")
    assert stored.status_code == 200
    assert stored.json()["status"] == "succeeded"
    snapshot = stored.json()["resolved_snapshot"]
    assert snapshot["controller"]["kind"] == "hybrid"
    assert "f" in snapshot["controller"]["fuzzy_systems"]
    result = client.get(f"/api/v1/simulations/{simulation_id}/result")
    assert result.status_code == 200, result.text
    payload = result.json()["result"]
    assert max(payload["applied_control"]) <= 1.0 + 1e-12
    assert any(
        abs(control - applied) > 1e-9
        for control, applied in zip(
            payload["control"],
            payload["applied_control"],
            strict=True,
        )
    )

    updated_definition = {
        "blocks": [
            {"id": "p", "type": "pid", "input": "error", "kp": 1.0},
            {
                "id": "f",
                "type": "fuzzy",
                "fuzzy_system_id": fuzzy_id,
                "input_map": {"error": "error"},
                "output_variable": "control",
            },
            {
                "id": "sum",
                "type": "sum",
                "inputs": [
                    {"source": "p", "weight": 1.0},
                    {"source": "f", "weight": 0.1},
                ],
            },
        ],
        "output": "sum",
    }
    updated = client.patch(
        f"/api/v1/controllers/{controller_id}",
        json={"definition": updated_definition},
    )
    assert updated.status_code == 200, updated.text
    assert len(updated.json()["definition"]["blocks"]) == 3

    invalid = client.post(
        f"/api/v1/projects/{project_id}/controllers",
        json={
            "name": "Híbrido roto",
            "kind": "hybrid",
            "definition": {
                "blocks": [{"id": "g", "type": "gain", "input": "no-existe", "gain": 1.0}],
                "output": "g",
            },
        },
    )
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "fuente_bloque_inexistente"

    incompatible = client.patch(
        f"/api/v1/fuzzy-systems/{fuzzy_id}",
        json={
            "outputs": [{"name": "u", "universe_min": -100.0, "universe_max": 100.0}],
            "rules": [
                {
                    "antecedents": [{"variable": "error", "term": "all"}],
                    "consequents": [
                        {
                            "variable": "u",
                            "kind": "linear",
                            "constant": 0.0,
                            "coefficients": {"error": 2.0},
                            "weight": 1.0,
                        }
                    ],
                }
            ],
        },
    )
    assert incompatible.status_code == 409
    assert incompatible.json()["code"] == "controlador_incompatible"
