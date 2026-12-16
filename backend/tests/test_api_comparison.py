from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from labvirtual.application.execution import process_next_job
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant
from test_api_phase2 import _create_project_plant_controller


def _run_next(api_app: FastAPI) -> None:
    processed = process_next_job(
        repository=api_app.state.repository,
        artifact_store=api_app.state.artifact_store,
        plant_realizer=realize_plant,
        solver=SciPyLinearSolver(),
        worker_id="comparison-test",
    )
    assert processed is not None


def test_compare_finished_simulations(client: TestClient, api_app: FastAPI) -> None:
    project_id, plant_id, _fuzzy_id, controller_id = _create_project_plant_controller(client)
    ids: list[str] = []
    for horizon in (0.5, 1.0):
        created = client.post(
            f"/api/v1/projects/{project_id}/simulations",
            json={
                "plant_id": plant_id,
                "controller_id": controller_id,
                "horizon": horizon,
                "step": 0.1,
            },
        )
        assert created.status_code == 202, created.text
        ids.append(created.json()["id"])
        _run_next(api_app)
    compared = client.post(
        f"/api/v1/projects/{project_id}/comparisons",
        json={"simulation_ids": ids},
    )
    assert compared.status_code == 200, compared.text
    body = compared.json()
    assert body["project_id"] == project_id
    assert len(body["simulations"]) == 2
    assert body["metrics"]
    first, second = body["simulations"]
    assert first["sample_count"] == 6
    assert second["sample_count"] == 11
    assert len(first["series"]["output"]) == 6
    assert first["controller_kind"] == "fuzzy"
    assert first["inference_type"] == "tsk"
    assert "iae" in first["metrics"]

    duplicate = client.post(
        f"/api/v1/projects/{project_id}/comparisons",
        json={"simulation_ids": [ids[0], ids[0]]},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "comparacion_invalida"
    single = client.post(
        f"/api/v1/projects/{project_id}/comparisons",
        json={"simulation_ids": [ids[0]]},
    )
    assert single.status_code == 422

    pending = client.post(
        f"/api/v1/projects/{project_id}/simulations",
        json={
            "plant_id": plant_id,
            "controller_id": controller_id,
            "horizon": 0.2,
            "step": 0.1,
        },
    ).json()["id"]
    not_ready = client.post(
        f"/api/v1/projects/{project_id}/comparisons",
        json={"simulation_ids": [ids[0], pending]},
    )
    assert not_ready.status_code == 409
    assert not_ready.json()["code"] == "simulacion_sin_resultado"

    other = client.post("/api/v1/projects", json={"name": "Otro"}).json()
    cross = client.post(
        f"/api/v1/projects/{other['id']}/comparisons",
        json={"simulation_ids": ids},
    )
    assert cross.status_code == 404
    assert cross.json()["code"] == "simulacion_no_encontrada"

    exported = client.post(
        f"/api/v1/projects/{project_id}/comparisons",
        params={"download": "true", "format": "json"},
        json={"simulation_ids": ids},
    )
    assert exported.status_code == 200, exported.text
    assert "attachment" in exported.headers["content-disposition"]
    assert exported.headers["content-disposition"].endswith('comparison.json"')
    assert len(exported.json()["simulations"]) == 2

    csv_export = client.post(
        f"/api/v1/projects/{project_id}/comparisons",
        params={"download": "true", "format": "csv"},
        json={"simulation_ids": ids},
    )
    assert csv_export.status_code == 200, csv_export.text
    assert "attachment" in csv_export.headers["content-disposition"]
    assert csv_export.headers["content-type"].startswith("text/csv")
    lines = csv_export.text.strip().splitlines()
    assert lines[0].startswith("simulation_id,simulation_name,time")
    assert len(lines) == 1 + 6 + 11
    assert "applied_control" in lines[0]
