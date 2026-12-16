from __future__ import annotations

from fastapi.testclient import TestClient

from test_api_phase3 import _project_and_plants


def test_analysis_and_tuning_json_downloads(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    plant_id = plants["first"]
    frequency = client.get(
        f"/api/v1/plants/{plant_id}/analysis/frequency",
        params={"points": 10, "download": "true"},
    )
    assert frequency.status_code == 200, frequency.text
    assert "attachment" in frequency.headers["content-disposition"]
    assert f"{plant_id}-frequency.json" in frequency.headers["content-disposition"]
    assert len(frequency.json()["frequencies"]) == 10

    step = client.post(
        f"/api/v1/plants/{plant_id}/analysis/step?download=true",
        json={"horizon": 1.0, "step": 0.1},
    )
    assert step.status_code == 200, step.text
    assert "attachment" in step.headers["content-disposition"]
    assert step.json()["plant_id"] == plant_id

    tuning = client.post(
        f"/api/v1/plants/{plant_id}/tuning?download=true",
        json={
            "method": "cohen_coon",
            "controller_type": "pid",
            "fopdt": {"gain": 2.0, "time_constant": 4.0, "delay": 1.0},
        },
    )
    assert tuning.status_code == 200, tuning.text
    assert "attachment" in tuning.headers["content-disposition"]
    assert tuning.json()["method"] == "cohen_coon"

    manual = client.post(
        f"/api/v1/plants/{plant_id}/tuning/manual?download=true",
        json={
            "kp": 1.0,
            "ki": 0.5,
            "kd": 0.1,
            "horizon": 1.0,
            "step": 0.1,
        },
    )
    assert manual.status_code == 200, manual.text
    assert "attachment" in manual.headers["content-disposition"]
    assert manual.json()["method"] == "manual"
