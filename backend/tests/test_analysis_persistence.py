from __future__ import annotations

import hashlib

from fastapi.testclient import TestClient

from test_api_phase3 import _project_and_plants


def test_saved_analysis_lifecycle_api_and_artifact(client: TestClient) -> None:
    project_id, plants = _project_and_plants(client)
    plant_id = plants["first"]

    frequency = client.get(
        f"/api/v1/plants/{plant_id}/analysis/frequency",
        params={"points": 12, "save": "true", "name": "Bode guardado"},
    )
    assert frequency.status_code == 200, frequency.text
    body = frequency.json()
    saved = body["saved_analysis"]
    assert saved["kind"] == "frequency"
    assert saved["name"] == "Bode guardado"
    assert saved["artifact"]["sha256"]
    analysis_id = saved["id"]

    listed = client.get(f"/api/v1/projects/{project_id}/analyses")
    assert listed.status_code == 200, listed.text
    rows = listed.json()
    assert len(rows) == 1
    assert rows[0]["id"] == analysis_id
    assert rows[0]["kind"] == "frequency"

    detail = client.get(f"/api/v1/analyses/{analysis_id}")
    assert detail.status_code == 200, detail.text
    detail_body = detail.json()
    assert detail_body["result"]["frequencies"] == body["frequencies"]
    assert detail_body["parameters"]["points"] == 12

    artifact = client.get(f"/api/v1/analyses/{analysis_id}/artifact")
    assert artifact.status_code == 200, artifact.text
    assert "attachment" in artifact.headers["content-disposition"]
    assert hashlib.sha256(artifact.content).hexdigest() == saved["artifact"]["sha256"]
    assert artifact.json()["plant_id"] == plant_id

    step = client.post(
        f"/api/v1/plants/{plant_id}/analysis/step",
        params={"save": "true", "name": "Escalón guardado"},
        json={"horizon": 1.0, "step": 0.1},
    )
    assert step.status_code == 200, step.text
    assert step.json()["saved_analysis"]["kind"] == "step"

    tuning = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        params={"save": "true"},
        json={
            "method": "cohen_coon",
            "controller_type": "pid",
            "fopdt": {"gain": 2.0, "time_constant": 4.0, "delay": 1.0},
        },
    )
    assert tuning.status_code == 200, tuning.text
    assert tuning.json()["saved_analysis"]["kind"] == "tuning"

    manual = client.post(
        f"/api/v1/plants/{plant_id}/tuning/manual",
        params={"save": "true", "name": "Manual"},
        json={"kp": 1.0, "horizon": 1.0, "step": 0.1},
    )
    assert manual.status_code == 200, manual.text
    assert manual.json()["saved_analysis"]["kind"] == "manual_tuning"

    rows_after = client.get(f"/api/v1/projects/{project_id}/analyses").json()
    assert len(rows_after) == 4
    assert {row["kind"] for row in rows_after} == {
        "frequency",
        "step",
        "tuning",
        "manual_tuning",
    }
    missing = client.get("/api/v1/analyses/no-existe")
    assert missing.status_code == 404
    assert missing.json()["code"] == "analisis_no_encontrado"


def test_saved_analysis_download_without_argument_and_errors(client: TestClient) -> None:
    project_id, plants = _project_and_plants(client)
    plant_id = plants["third"]
    saved = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        params={"save": "true", "name": "ZN"},
        json={"method": "ziegler_nichols_ultimate", "controller_type": "pid"},
    )
    assert saved.status_code == 200, saved.text
    analysis_id = saved.json()["saved_analysis"]["id"]
    download = client.get(
        f"/api/v1/plants/{plant_id}/analysis/margins",
        params={"save": "true", "download": "true"},
    )
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]
    assert "saved_analysis" in download.json()
    missing_plant = client.get(
        "/api/v1/plants/no-existe/analysis/frequency",
        params={"save": "true"},
    )
    assert missing_plant.status_code == 404
    artifact = client.get(f"/api/v1/analyses/{analysis_id}/artifact")
    assert artifact.status_code == 200
    assert artifact.json()["method"] == "ziegler_nichols_ultimate"


def test_saved_closed_loop_and_parametric_sweep_persistence_and_download(
    client: TestClient,
) -> None:
    project_id, plants = _project_and_plants(client)
    plant_id = plants["first"]

    cl_response = client.post(
        f"/api/v1/plants/{plant_id}/analysis/closed-loop",
        params={"save": "true", "download": "true", "name": "GoF guardado"},
        json={"kp": 2.0, "ki": 0.5, "kd": 0.1, "points": 25},
    )
    assert cl_response.status_code == 200, cl_response.text
    assert "attachment" in cl_response.headers["content-disposition"]
    cl_body = cl_response.json()
    cl_saved = cl_body["saved_analysis"]
    assert cl_saved["kind"] == "closed_loop"
    assert cl_saved["name"] == "GoF guardado"

    sweep_response = client.post(
        f"/api/v1/plants/{plant_id}/analysis/sweep",
        params={"save": "true", "download": "true", "name": "Barrido guardado"},
        json={
            "parameter": "kp",
            "values": [0.5, 1.5],
            "kp": 1.0,
            "ki": 0.0,
            "kd": 0.0,
            "horizon": 2.0,
            "step": 0.1,
        },
    )
    assert sweep_response.status_code == 200, sweep_response.text
    assert "attachment" in sweep_response.headers["content-disposition"]
    sweep_body = sweep_response.json()
    sweep_saved = sweep_body["saved_analysis"]
    assert sweep_saved["kind"] == "parametric_sweep"
    assert sweep_saved["name"] == "Barrido guardado"

    listed = client.get(f"/api/v1/projects/{project_id}/analyses").json()
    assert {item["kind"] for item in listed} >= {"closed_loop", "parametric_sweep"}

    for saved in (cl_saved, sweep_saved):
        artifact = client.get(f"/api/v1/analyses/{saved['id']}/artifact")
        assert artifact.status_code == 200, artifact.text
        assert hashlib.sha256(artifact.content).hexdigest() == saved["artifact"]["sha256"]
