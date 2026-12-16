from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from test_api_phase3 import _project_and_plants


def _csv_step_response() -> str:
    rows = ["time,response"]
    for index in range(401):
        time = index * 0.1
        response = 0.0 if time <= 1.0 else 2.0 * (1.0 - math.exp(-(time - 1.0) / 4.0))
        rows.append(f"{time:.2f},{response:.9f}")
    return "\n".join(rows)


def test_tuning_cohen_coon_and_fopdt_csv(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    plant_id = plants["first"]
    model = {"gain": 2.0, "time_constant": 4.0, "delay": 1.0}
    cohen = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        json={"method": "cohen_coon", "controller_type": "pid", "fopdt": model},
    )
    assert cohen.status_code == 200, cohen.text
    cohen_body = cohen.json()
    assert cohen_body["method"] == "cohen_coon"
    assert cohen_body["ultimate_gain"] is None
    assert cohen_body["fopdt"] == model
    assert cohen_body["fit"] is None
    assert cohen_body["gains"]["kp"] == pytest.approx(2.0 * (1.35 + 0.25 / 4.0))

    fit = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        json={
            "method": "fopdt_csv",
            "controller_type": "pid",
            "csv": _csv_step_response(),
            "step_amplitude": 1.0,
        },
    )
    assert fit.status_code == 200, fit.text
    fit_body = fit.json()
    assert fit_body["method"] == "fopdt_csv"
    assert fit_body["fopdt"]["gain"] == pytest.approx(2.0, abs=0.02)
    assert fit_body["fopdt"]["time_constant"] == pytest.approx(4.0, abs=0.1)
    assert fit_body["fopdt"]["delay"] == pytest.approx(1.0, abs=0.1)
    assert fit_body["fit"]["samples"] == 401
    assert fit_body["fit"]["relative_rmse"] < 0.01
    assert fit_body["gains"]["kp"] == pytest.approx(
        cohen_body["gains"]["kp"],
        rel=0.03,
    )


def test_tuning_cohen_coon_and_csv_errors(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    plant_id = plants["first"]
    missing_model = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        json={"method": "cohen_coon", "controller_type": "pid"},
    )
    assert missing_model.status_code == 422
    assert missing_model.json()["code"] == "modelo_fopdt_requerido"
    missing_csv = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        json={"method": "fopdt_csv", "controller_type": "pid"},
    )
    assert missing_csv.status_code == 422
    assert missing_csv.json()["code"] == "csv_requerido"
    invalid_csv = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        json={
            "method": "fopdt_csv",
            "controller_type": "pid",
            "csv": "time,response\n0,0\n1,no\n2,1",
        },
    )
    assert invalid_csv.status_code == 422
    assert invalid_csv.json()["code"] == "csv_invalido"


def test_manual_tuning_closed_loop_response(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    plant_id = plants["first"]
    response = client.post(
        f"/api/v1/plants/{plant_id}/tuning/manual",
        json={
            "kp": 1.0,
            "ki": 0.5,
            "kd": 0.1,
            "output_min": -5.0,
            "output_max": 5.0,
            "horizon": 2.0,
            "step": 0.05,
            "reference": {
                "initial_value": 0.0,
                "final_value": 1.0,
                "step_time": 0.0,
            },
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["method"] == "manual"
    assert body["gains"] == {"kp": 1.0, "ki": 0.5, "kd": 0.1}
    assert body["output_min"] == -5.0
    assert body["output_max"] == 5.0
    assert len(body["time"]) == 41
    assert len(body["reference"]) == 41
    assert len(body["output"]) == 41
    assert len(body["control"]) == 41
    assert body["reference"][0] == 1.0
    assert body["output"][-1] > body["output"][0]
    assert "iae" in body["metrics"]
    invalid_limits = client.post(
        f"/api/v1/plants/{plant_id}/tuning/manual",
        json={
            "kp": 1.0,
            "output_min": 5.0,
            "output_max": -5.0,
            "horizon": 1.0,
            "step": 0.1,
        },
    )
    assert invalid_limits.status_code == 422
    assert invalid_limits.json()["code"] == "limites_invalidos"
    missing = client.post(
        "/api/v1/plants/missing/tuning/manual",
        json={"kp": 1.0, "horizon": 1.0, "step": 0.1},
    )
    assert missing.status_code == 404
