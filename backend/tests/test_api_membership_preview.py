from __future__ import annotations

from fastapi.testclient import TestClient


def test_membership_preview_samples_terms(client: TestClient) -> None:
    response = client.post(
        "/api/v1/fuzzy/membership-preview",
        json={
            "universe_min": -1.0,
            "universe_max": 1.0,
            "points": 5,
            "terms": [
                {
                    "label": "negativo",
                    "kind": "trimf",
                    "parameters": [-1.0, -1.0, 0.0],
                },
                {
                    "label": "campana",
                    "kind": "gaussmf",
                    "parameters": [0.0, 0.5],
                },
            ],
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["points"] == 5
    assert body["x_values"] == [-1.0, -0.5, 0.0, 0.5, 1.0]
    assert [term["label"] for term in body["terms"]] == ["negativo", "campana"]
    assert body["terms"][0]["kind"] == "trimf"
    negative = body["terms"][0]["values"]
    assert negative[0] == 1.0
    assert negative[-1] == 0.0
    gaussian = body["terms"][1]["values"]
    assert gaussian[2] == 1.0
    assert all(0.0 <= value <= 1.0 for value in negative + gaussian)


def test_membership_preview_rejects_invalid_inputs(client: TestClient) -> None:
    bad_kind = client.post(
        "/api/v1/fuzzy/membership-preview",
        json={
            "universe_min": 0.0,
            "universe_max": 1.0,
            "terms": [{"label": "x", "kind": "desconocida", "parameters": [0.0]}],
        },
    )
    assert bad_kind.status_code == 422
    assert bad_kind.json()["code"] == "funcion_membresia_desconocida"

    bad_parameters = client.post(
        "/api/v1/fuzzy/membership-preview",
        json={
            "universe_min": 0.0,
            "universe_max": 1.0,
            "terms": [{"label": "x", "kind": "trimf", "parameters": [1.0, 0.0, 2.0]}],
        },
    )
    assert bad_parameters.status_code == 422
    assert bad_parameters.json()["code"] == "parametros_membresia_invalidos"

    bad_universe = client.post(
        "/api/v1/fuzzy/membership-preview",
        json={
            "universe_min": 2.0,
            "universe_max": 2.0,
            "terms": [{"label": "x", "kind": "trimf", "parameters": [0.0, 1.0, 2.0]}],
        },
    )
    assert bad_universe.status_code == 422
    assert bad_universe.json()["code"] == "universo_invalido"

    bad_points = client.post(
        "/api/v1/fuzzy/membership-preview",
        json={
            "universe_min": 0.0,
            "universe_max": 1.0,
            "points": 1,
            "terms": [],
        },
    )
    assert bad_points.status_code == 422
