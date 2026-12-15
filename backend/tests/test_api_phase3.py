from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient


def _project_and_plants(client: TestClient) -> tuple[str, dict[str, str]]:
    project = client.post("/api/v1/projects", json={"name": "Análisis clásico"}).json()
    project_id = project["id"]
    third = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Tercer orden",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 3.0, 2.0, 0.0],
        },
    )
    assert third.status_code == 201, third.text
    first = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Primer orden",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
    )
    assert first.status_code == 201, first.text
    discrete = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Discreta",
            "time_domain": "discrete",
            "numerator": [0.5],
            "denominator": [1.0, -0.5],
            "sample_time": 0.1,
        },
    )
    assert discrete.status_code == 201, discrete.text
    return project_id, {
        "third": third.json()["id"],
        "first": first.json()["id"],
        "discrete": discrete.json()["id"],
    }


def test_phase3_frequency_margins_and_poles_zeros(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    frequency = client.get(
        f"/api/v1/plants/{plants['first']}/analysis/frequency",
        params={"min_frequency": 0.1, "max_frequency": 10.0, "points": 50},
    )
    assert frequency.status_code == 200, frequency.text
    body = frequency.json()
    assert body["time_domain"] == "continuous"
    assert len(body["frequencies"]) == 50
    assert len(body["magnitude"]) == 50
    assert len(body["phase_degrees"]) == 50
    assert body["magnitude"][0] == pytest.approx(1.0 / math.sqrt(1.01), rel=1e-12)

    margins = client.get(
        f"/api/v1/plants/{plants['third']}/analysis/margins",
    )
    assert margins.status_code == 200, margins.text
    margin_body = margins.json()
    assert margin_body["phase_crossover_frequency"] == pytest.approx(math.sqrt(2.0), 0.01)
    assert margin_body["phase_crossover_magnitude"] == pytest.approx(1.0 / 6.0, 0.01)
    assert margin_body["gain_margin_db"] == pytest.approx(20.0 * math.log10(6.0), 0.1)

    zeros = client.get(f"/api/v1/plants/{plants['third']}/analysis/poles-zeros")
    assert zeros.status_code == 200, zeros.text
    poles = zeros.json()["poles"]
    assert len(poles) == 3
    assert sorted(round(item["real"], 4) for item in poles) == [-2.0, -1.0, 0.0]
    assert zeros.json()["zeros"] == []

    nyquist = client.get(
        f"/api/v1/plants/{plants['discrete']}/analysis/frequency",
        params={"min_frequency": 0.1, "max_frequency": 100.0, "points": 10},
    )
    assert nyquist.status_code == 422
    assert nyquist.json()["code"] == "frecuencia_por_encima_de_nyquist"
    invalid = client.get(
        f"/api/v1/plants/{plants['first']}/analysis/margins",
        params={"min_frequency": 10.0, "max_frequency": 1.0},
    )
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "frecuencias_invalidas"
    assert client.get("/api/v1/plants/missing/analysis/margins").status_code == 404


def test_phase3_step_response_and_tuning(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    step = client.post(
        f"/api/v1/plants/{plants['first']}/analysis/step",
        json={"horizon": 2.0, "step": 0.1, "initial_state": [0.0]},
    )
    assert step.status_code == 200, step.text
    body = step.json()
    assert len(body["time"]) == 21
    assert body["output"][0] == 0.0
    assert body["output"][10] == pytest.approx(1.0 - math.exp(-1.0), 0.002)
    assert body["output"][-1] == pytest.approx(1.0 - math.exp(-2.0), 0.002)
    assert body["time_domain"] == "continuous"

    discrete_step = client.post(
        f"/api/v1/plants/{plants['discrete']}/analysis/step",
        json={"horizon": 0.3, "step": 0.1},
    )
    assert discrete_step.status_code == 200
    assert discrete_step.json()["output"] == pytest.approx([0.0, 0.5, 0.75, 0.875], 0.0001)

    tuning = client.post(
        f"/api/v1/plants/{plants['third']}/tuning",
        json={"method": "ziegler_nichols_ultimate", "controller_type": "pid"},
    )
    assert tuning.status_code == 200, tuning.text
    tuned = tuning.json()
    ultimate_gain = 6.0
    ultimate_period = 2.0 * math.pi / math.sqrt(2.0)
    assert tuned["ultimate_gain"] == pytest.approx(ultimate_gain, 0.02)
    assert tuned["ultimate_period"] == pytest.approx(ultimate_period, 0.05)
    assert tuned["gains"]["kp"] == pytest.approx(0.6 * ultimate_gain, 0.02)
    assert tuned["gains"]["ki"] == pytest.approx(
        0.6 * ultimate_gain / (0.5 * ultimate_period),
        0.05,
    )
    assert tuned["gains"]["kd"] == pytest.approx(
        0.6 * ultimate_gain * 0.125 * ultimate_period,
        0.05,
    )

    no_crossover = client.post(
        f"/api/v1/plants/{plants['first']}/tuning",
        json={"controller_type": "pid"},
    )
    assert no_crossover.status_code == 422
    assert no_crossover.json()["code"] == "margen_infinito"


def test_phase3_impulse_response_and_root_locus(client: TestClient) -> None:
    _project_id, plants = _project_and_plants(client)
    impulse = client.post(
        f"/api/v1/plants/{plants['first']}/analysis/impulse",
        json={"horizon": 2.0, "step": 0.01, "initial_state": [0.0]},
    )
    assert impulse.status_code == 200, impulse.text
    body = impulse.json()
    assert len(body["time"]) == 201
    assert body["output"][0] == 0.0
    assert body["output"][100] == pytest.approx(math.exp(-1.0), abs=0.015)
    assert body["input"][0] == pytest.approx(100.0)

    locus = client.get(
        f"/api/v1/plants/{plants['third']}/analysis/root-locus",
        params={"max_gain": 6.0, "points": 20},
    )
    assert locus.status_code == 200, locus.text
    locus_body = locus.json()
    assert locus_body["time_domain"] == "continuous"
    assert len(locus_body["gains"]) == 20
    assert len(locus_body["roots"]) == 20
    open_loop = sorted(round(item["real"], 4) for item in locus_body["roots"][0])
    assert open_loop == [-2.0, -1.0, 0.0]
    assert len(locus_body["roots"][-1]) == 3
    assert client.get(f"/api/v1/plants/{plants['discrete']}/analysis/root-locus").status_code == 200
