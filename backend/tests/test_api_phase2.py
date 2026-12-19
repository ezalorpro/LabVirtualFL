from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from labvirtual.application.execution import process_next_job
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant


def _tsk_payload() -> dict[str, Any]:
    return {
        "name": "Controlador Fuzzy P",
        "description": "TSK de una entrada y una salida",
        "inference_type": "tsk",
        "config": {},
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
                "label": "P",
                "connector": "and",
                "enabled": True,
                "antecedents": [{"variable": "error", "term": "all", "negated": False}],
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


def _mamdani_payload() -> dict[str, Any]:
    return {
        "name": "Controlador Mamdani",
        "inference_type": "mamdani",
        "config": {"output_resolution": 501},
        "inputs": [
            {
                "name": "error",
                "universe_min": -10.0,
                "universe_max": 10.0,
                "terms": [
                    {
                        "label": "positive",
                        "kind": "trimf",
                        "parameters": [0.0, 10.0, 10.0],
                    },
                    {
                        "label": "negative",
                        "kind": "trimf",
                        "parameters": [-10.0, -10.0, 0.0],
                    },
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
                    {
                        "label": "positive",
                        "kind": "trimf",
                        "parameters": [0.0, 10.0, 10.0],
                    },
                    {
                        "label": "negative",
                        "kind": "trimf",
                        "parameters": [-10.0, -10.0, 0.0],
                    },
                ],
            }
        ],
        "rules": [
            {
                "connector": "and",
                "antecedents": [{"variable": "error", "term": "positive"}],
                "consequents": [{"variable": "control", "term": "positive", "weight": 1.0}],
            },
            {
                "connector": "and",
                "antecedents": [{"variable": "error", "term": "negative"}],
                "consequents": [{"variable": "control", "term": "negative", "weight": 1.0}],
            },
        ],
    }


def _create_project_plant_controller(
    client: TestClient,
    *,
    inference_type: str = "tsk",
) -> tuple[str, str, str, str]:
    project = client.post("/api/v1/projects", json={"name": "Proyecto E2E"}).json()
    project_id = project["id"]
    plant = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Planta discreta",
            "time_domain": "discrete",
            "numerator": [0.5],
            "denominator": [1.0, -0.5],
            "sample_time": 0.1,
        },
    ).json()
    payload = _tsk_payload() if inference_type == "tsk" else _mamdani_payload()
    fuzzy = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems",
        json=payload,
    ).json()
    definition: dict[str, Any]
    if inference_type == "tsk":
        definition = {
            "fuzzy_system_id": fuzzy["id"],
            "input_map": {"error": "error"},
            "output_variable": "control",
        }
    else:
        definition = {
            "fuzzy_system_id": fuzzy["id"],
            "input_map": {"error": "error"},
            "output_variable": "control",
        }
    controller = client.post(
        f"/api/v1/projects/{project_id}/controllers",
        json={
            "name": "Controlador",
            "kind": "fuzzy",
            "definition": definition,
        },
    ).json()
    return project_id, plant["id"], fuzzy["id"], controller["id"]


def test_phase2_end_to_end_create_execute_retrieve_export(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    project_id, plant_id, _fuzzy_id, controller_id = _create_project_plant_controller(client)
    response = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "name": "Paso de referencia",
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 1.0,
            "step": 0.1,
            "reference": {"initial_value": 0.0, "final_value": 1.0, "step_time": 0.0},
            "initial_state": [0.0],
        },
    )
    assert response.status_code == 202, response.text
    simulation = response.json()
    assert simulation["status"] == "queued"
    simulation_id = simulation["id"]

    app_state = api_app.state
    processed = process_next_job(
        repository=app_state.repository,
        artifact_store=app_state.artifact_store,
        plant_realizer=realize_plant,
        solver=SciPyLinearSolver(),
        worker_id="test-worker",
    )
    assert processed == simulation_id

    detail = client.get(f"/api/v1/simulations/{simulation_id}").json()
    assert detail["status"] == "succeeded"
    assert detail["progress"] == 1.0
    assert "resolved_snapshot" in detail
    assert detail["engine_version"].startswith("simulation-1.1.0")
    assert "tsk-1.0.0" in detail["engine_version"]

    result_response = client.get(f"/api/v1/simulations/{simulation_id}/result")
    assert result_response.status_code == 200, result_response.text
    result_body = result_response.json()
    assert result_body["simulation"]["status"] == "succeeded"
    assert result_body["result"]["simulation_id"] == simulation_id
    assert len(result_body["result"]["time"]) == 11
    assert len(result_body["result"]["output"]) == 11
    assert result_body["artifacts"]
    by_format = {(item["kind"], item["format"]): item for item in result_body["artifacts"]}
    csv_artifact = by_format[("timeseries", "csv")]
    json_artifact = by_format[("result", "json")]

    csv_response = client.get(f"/api/v1/simulations/{simulation_id}/artifacts/{csv_artifact['id']}")
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    csv_text = csv_response.text
    assert csv_text.startswith("time,reference,output,control,applied_control,state_0\n")
    assert hashlib.sha256(csv_text.encode("utf-8")).hexdigest() == csv_artifact["sha256"]

    json_response = client.get(
        f"/api/v1/simulations/{simulation_id}/artifacts/{json_artifact['id']}"
    )
    assert json_response.status_code == 200
    exported = response_json = json.loads(json_response.text)
    assert exported == result_body["result"]
    assert response_json["metrics"]["final_output"] == result_body["result"]["output"][-1]

    history = client.get(f"/api/v1/projects/{project_id}/simulations").json()
    assert [item["id"] for item in history] == [simulation_id]


def test_phase2_creates_mamdani_controller_and_evaluates(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    project_id, plant_id, fuzzy_id, controller_id = _create_project_plant_controller(
        client,
        inference_type="mamdani",
    )
    evaluate = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/evaluate",
        json={"inputs": {"error": 2.0}, "include_trace": True},
    )
    assert evaluate.status_code == 200, evaluate.text
    body = evaluate.json()
    assert body["inference_type"] == "mamdani"
    assert body["output_resolution"] == 501
    assert body["outputs"]["control"] > 0.0
    assert body["trace"]["rules"]

    response = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 0.5,
            "step": 0.1,
            "reference": {"initial_value": 0.0, "final_value": 1.0, "step_time": 0.0},
        },
    )
    assert response.status_code == 202, response.text
    simulation_id = response.json()["id"]
    processed = process_next_job(
        repository=api_app.state.repository,
        artifact_store=api_app.state.artifact_store,
        plant_realizer=realize_plant,
        solver=SciPyLinearSolver(),
        worker_id="test-worker",
    )
    assert processed == simulation_id
    result = client.get(f"/api/v1/simulations/{simulation_id}/result")
    assert result.status_code == 200
    assert result.json()["simulation"]["status"] == "succeeded"
    assert result.json()["result"]["engine_versions"] == [["mamdani", "1.0.0"]]


def test_phase2_validation_conflicts_and_not_found(client: TestClient) -> None:
    project = client.post("/api/v1/projects", json={"name": "Validación"}).json()
    project_id = project["id"]
    plant_payload = {
        "name": "Planta",
        "time_domain": "continuous",
        "numerator": [1.0],
        "denominator": [1.0, 1.0],
    }
    assert (
        client.post(f"/api/v1/projects/{project_id}/plants", json=plant_payload).status_code == 201
    )
    duplicate = client.post(f"/api/v1/projects/{project_id}/plants", json=plant_payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "nombre_duplicado"

    bad_plant = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Improper",
            "time_domain": "continuous",
            "numerator": [1.0, 2.0, 3.0],
            "denominator": [1.0, 1.0],
        },
    )
    assert bad_plant.status_code == 422
    assert bad_plant.json()["code"] == "planta_impropia"

    bad_fuzzy = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems",
        json={
            "name": "Bad",
            "inference_type": "tsk",
            "inputs": [
                {
                    "name": "error",
                    "universe_min": -1.0,
                    "universe_max": 1.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trimf",
                            "parameters": [-1.0, 0.0, 1.0],
                        }
                    ],
                }
            ],
            "outputs": [{"name": "control", "universe_min": -1.0, "universe_max": 1.0}],
            "rules": [
                {
                    "antecedents": [{"variable": "error", "term": "missing"}],
                    "consequents": [{"variable": "control", "kind": "constant", "constant": 1.0}],
                }
            ],
        },
    )
    assert bad_fuzzy.status_code == 422
    assert bad_fuzzy.json()["code"] == "termino_inexistente"
    assert client.get("/api/v1/projects/missing").status_code == 404
    assert client.get("/api/v1/simulations/missing").status_code == 404


def test_phase2_snapshot_is_independent_of_later_plant_edits(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    project_id, plant_id, _fuzzy_id, controller_id = _create_project_plant_controller(client)
    create = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 0.5,
            "step": 0.1,
            "reference": {"initial_value": 0.0, "final_value": 1.0, "step_time": 0.0},
        },
    )
    assert create.status_code == 202
    simulation_id = create.json()["id"]
    edit = client.patch(
        f"/api/v1/plants/{plant_id}",
        json={"numerator": [10.0], "denominator": [1.0, 0.0]},
    )
    assert edit.status_code == 200, edit.text
    processed = process_next_job(
        repository=api_app.state.repository,
        artifact_store=api_app.state.artifact_store,
        plant_realizer=realize_plant,
        solver=SciPyLinearSolver(),
        worker_id="test-worker",
    )
    assert processed == simulation_id
    result = client.get(f"/api/v1/simulations/{simulation_id}/result").json()
    assert result["simulation"]["status"] == "succeeded"
    detail = client.get(f"/api/v1/simulations/{simulation_id}").json()
    snapshot_plant = detail["resolved_snapshot"]["plant"]
    assert snapshot_plant["numerator"] == [0.5]
    assert snapshot_plant["denominator"] == [1.0, -0.5]


def test_phase2_cancel_and_artifact_integrity(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    project_id, plant_id, _fuzzy_id, controller_id = _create_project_plant_controller(client)
    create = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 0.5,
            "step": 0.1,
        },
    )
    simulation_id = create.json()["id"]
    cancelled = client.post(f"/api/v1/simulations/{simulation_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert (
        process_next_job(
            repository=api_app.state.repository,
            artifact_store=api_app.state.artifact_store,
            plant_realizer=realize_plant,
            solver=SciPyLinearSolver(),
            worker_id="test-worker",
        )
        is None
    )

    second = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 0.5,
            "step": 0.1,
        },
    )
    second_id = second.json()["id"]
    process_next_job(
        repository=api_app.state.repository,
        artifact_store=api_app.state.artifact_store,
        plant_realizer=realize_plant,
        solver=SciPyLinearSolver(),
        worker_id="test-worker",
    )
    result = client.get(f"/api/v1/simulations/{second_id}/result").json()
    csv_artifact = next(item for item in result["artifacts"] if item["kind"] == "timeseries")
    api_app.state.artifact_store.write_text(csv_artifact["relative_path"], "corrupto")
    corrupt = client.get(f"/api/v1/simulations/{second_id}/artifacts/{csv_artifact['id']}")
    assert corrupt.status_code == 409
    assert corrupt.json()["code"] == "artefacto_corrupto"


def test_phase2_fuzzy_system_roundtrip_and_cross_project_isolation(
    client: TestClient,
) -> None:
    project_id, plant_id, fuzzy_id, controller_id = _create_project_plant_controller(
        client,
        inference_type="tsk",
    )
    fetched = client.get(f"/api/v1/fuzzy-systems/{fuzzy_id}")
    assert fetched.status_code == 200
    system = fetched.json()
    assert system["inference_type"] == "tsk"
    assert system["inputs"][0]["name"] == "error"
    assert "terms" not in system["outputs"][0]
    assert system["rules"][0]["consequents"][0]["coefficients"] == {"error": 2.0}

    other = client.post("/api/v1/projects", json={"name": "Otro proyecto"}).json()
    cross = client.post(
        f"/api/v1/projects/{other['id']}/simulations",
        json={
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 0.5,
            "step": 0.1,
        },
    )
    assert cross.status_code == 404
    assert cross.json()["code"] == "planta_no_encontrada"
    assert project_id


def test_phase2_updates_fuzzy_system_and_controller(client: TestClient) -> None:
    project_id, _plant_id, fuzzy_id, controller_id = _create_project_plant_controller(
        client,
        inference_type="tsk",
    )
    valid_update = {
        "name": "TSK editado",
        "description": "Regla con coeficiente corregido",
        "rules": [
            {
                "label": "P2",
                "connector": "and",
                "enabled": True,
                "antecedents": [{"variable": "error", "term": "all"}],
                "consequents": [
                    {
                        "variable": "control",
                        "kind": "linear",
                        "constant": 0.5,
                        "coefficients": {"error": 3.0},
                        "weight": 1.0,
                    }
                ],
            }
        ],
    }
    updated = client.patch(f"/api/v1/fuzzy-systems/{fuzzy_id}", json=valid_update)
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["name"] == "TSK editado"
    assert body["rules"][0]["consequents"][0]["coefficients"] == {"error": 3.0}

    incompatible = client.patch(
        f"/api/v1/fuzzy-systems/{fuzzy_id}",
        json={
            "inputs": [
                {
                    "name": "e",
                    "universe_min": -10,
                    "universe_max": 10,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-10, -5, 5, 10],
                        }
                    ],
                }
            ],
            "rules": [
                {
                    "antecedents": [{"variable": "e", "term": "all"}],
                    "consequents": [
                        {
                            "variable": "control",
                            "kind": "linear",
                            "constant": 0,
                            "coefficients": {"e": 2},
                        }
                    ],
                }
            ],
        },
    )
    assert incompatible.status_code == 409
    assert incompatible.json()["code"] == "controlador_incompatible"
    same_type = client.patch(
        f"/api/v1/fuzzy-systems/{fuzzy_id}",
        json={"inference_type": "mamdani"},
    )
    assert same_type.status_code == 409
    assert same_type.json()["code"] == "tipo_inferencia_inmutable"

    controller_update = client.patch(
        f"/api/v1/controllers/{controller_id}",
        json={
            "name": "Controlador TSK editado",
            "definition": {"output_variable": "control"},
        },
    )
    assert controller_update.status_code == 200, controller_update.text
    assert controller_update.json()["name"] == "Controlador TSK editado"
    bad_controller = client.patch(
        f"/api/v1/controllers/{controller_id}",
        json={"definition": {"output_variable": "inexistente"}},
    )
    assert bad_controller.status_code == 422
    assert bad_controller.json()["code"] == "salida_control_inexistente"
    assert (
        client.patch(
            "/api/v1/controllers/inexistente",
            json={"name": "Nada"},
        ).status_code
        == 404
    )
    assert project_id
