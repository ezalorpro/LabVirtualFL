from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _create_two_input_system(client: TestClient) -> str:
    project = client.post("/api/v1/projects", json={"name": "Superficies"}).json()
    system = client.post(
        f"/api/v1/projects/{project['id']}/fuzzy-systems",
        json={
            "name": "TSK dos entradas",
            "inference_type": "tsk",
            "inputs": [
                {
                    "name": "e1",
                    "universe_min": -1.0,
                    "universe_max": 1.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-2.0, -1.0, 1.0, 2.0],
                        }
                    ],
                },
                {
                    "name": "e2",
                    "universe_min": -1.0,
                    "universe_max": 1.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-2.0, -1.0, 1.0, 2.0],
                        }
                    ],
                },
            ],
            "outputs": [{"name": "control", "universe_min": -10.0, "universe_max": 10.0}],
            "rules": [
                {
                    "antecedents": [
                        {"variable": "e1", "term": "all"},
                        {"variable": "e2", "term": "all"},
                    ],
                    "consequents": [
                        {
                            "variable": "control",
                            "kind": "linear",
                            "constant": 0.5,
                            "coefficients": {"e1": 1.0, "e2": 2.0},
                            "weight": 1.0,
                        }
                    ],
                }
            ],
        },
    )
    assert system.status_code == 201, system.text
    return system.json()["id"]


def test_response_surface_grid_and_errors(client: TestClient) -> None:
    fuzzy_id = _create_two_input_system(client)
    surface = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/surface",
        json={
            "x_variable": "e1",
            "y_variable": "e2",
            "x_min": -1.0,
            "x_max": 1.0,
            "y_min": -1.0,
            "y_max": 1.0,
            "resolution": 3,
        },
    )
    assert surface.status_code == 200, surface.text
    body = surface.json()
    assert body["x_variable"] == "e1"
    assert len(body["outputs"]["control"]) == 3
    assert len(body["outputs"]["control"][0]) == 3
    assert body["outputs"]["control"][0][0] == pytest.approx(-2.5)
    assert body["outputs"]["control"][2][2] == pytest.approx(3.5)
    duplicate = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/surface",
        json={
            "x_variable": "e1",
            "y_variable": "e1",
            "x_min": -1.0,
            "x_max": 1.0,
            "y_min": -1.0,
            "y_max": 1.0,
        },
    )
    assert duplicate.status_code == 422
    assert duplicate.json()["code"] == "variables_superficie_duplicadas"
    missing = client.post(
        "/api/v1/fuzzy-systems/missing/surface",
        json={
            "x_variable": "a",
            "y_variable": "b",
            "x_min": -1.0,
            "x_max": 1.0,
            "y_min": -1.0,
            "y_max": 1.0,
        },
    )
    assert missing.status_code == 404


def _create_three_input_system(client: TestClient) -> str:
    project = client.post("/api/v1/projects", json={"name": "Superficies 3D"}).json()
    system = client.post(
        f"/api/v1/projects/{project['id']}/fuzzy-systems",
        json={
            "name": "TSK tres entradas",
            "inference_type": "tsk",
            "inputs": [
                {
                    "name": name,
                    "universe_min": -1.0,
                    "universe_max": 1.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-2.0, -1.0, 1.0, 2.0],
                        }
                    ],
                }
                for name in ("e1", "e2", "e3")
            ],
            "outputs": [{"name": "control", "universe_min": -10.0, "universe_max": 10.0}],
            "rules": [
                {
                    "antecedents": [
                        {"variable": "e1", "term": "all"},
                        {"variable": "e2", "term": "all"},
                        {"variable": "e3", "term": "all"},
                    ],
                    "consequents": [
                        {
                            "variable": "control",
                            "kind": "linear",
                            "constant": 0.5,
                            "coefficients": {"e1": 1.0, "e2": 2.0, "e3": 3.0},
                            "weight": 1.0,
                        }
                    ],
                }
            ],
        },
    )
    assert system.status_code == 201, system.text
    return system.json()["id"]


def test_surface_with_fixed_extra_inputs_and_one_dimensional(client: TestClient) -> None:
    fuzzy_id = _create_three_input_system(client)
    surface = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/surface",
        json={
            "x_variable": "e1",
            "y_variable": "e2",
            "x_min": -1.0,
            "x_max": 1.0,
            "y_min": -1.0,
            "y_max": 1.0,
            "fixed_inputs": {"e3": 0.5},
            "resolution": 3,
        },
    )
    assert surface.status_code == 200, surface.text
    body = surface.json()
    assert body["dimension"] == 2
    assert body["fixed_inputs"] == {"e3": 0.5}
    assert body["outputs"]["control"][0][0] == pytest.approx(-1.0)
    assert body["outputs"]["control"][2][2] == pytest.approx(5.0)

    missing = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/surface",
        json={
            "x_variable": "e1",
            "y_variable": "e2",
            "x_min": -1.0,
            "x_max": 1.0,
            "y_min": -1.0,
            "y_max": 1.0,
            "resolution": 3,
        },
    )
    assert missing.status_code == 422
    assert missing.json()["code"] == "entrada_fija_requerida"

    extra = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/surface",
        json={
            "x_variable": "e1",
            "y_variable": "e2",
            "x_min": -1.0,
            "x_max": 1.0,
            "y_min": -1.0,
            "y_max": 1.0,
            "fixed_inputs": {"e3": 0.5, "e4": 1.0},
            "resolution": 3,
        },
    )
    assert extra.status_code == 422
    assert extra.json()["code"] == "entrada_fija_desconocida"

    one_input = client.post(
        "/api/v1/projects",
        json={"name": "Superficie 1D"},
    ).json()
    one_system = client.post(
        f"/api/v1/projects/{one_input['id']}/fuzzy-systems",
        json={
            "name": "TSK una entrada",
            "inference_type": "tsk",
            "inputs": [
                {
                    "name": "e1",
                    "universe_min": -1.0,
                    "universe_max": 1.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-2.0, -1.0, 1.0, 2.0],
                        }
                    ],
                }
            ],
            "outputs": [{"name": "control", "universe_min": -10.0, "universe_max": 10.0}],
            "rules": [
                {
                    "antecedents": [{"variable": "e1", "term": "all"}],
                    "consequents": [
                        {
                            "variable": "control",
                            "kind": "linear",
                            "constant": 1.0,
                            "coefficients": {"e1": 2.0},
                            "weight": 1.0,
                        }
                    ],
                }
            ],
        },
    )
    assert one_system.status_code == 201, one_system.text
    line = client.post(
        f"/api/v1/fuzzy-systems/{one_system.json()['id']}/surface",
        json={
            "x_variable": "e1",
            "x_min": -1.0,
            "x_max": 1.0,
            "resolution": 3,
            "fixed_inputs": {},
        },
    )
    assert line.status_code == 200, line.text
    line_body = line.json()
    assert line_body["dimension"] == 1
    assert line_body["y_values"] == []
    assert line_body["y_variable"] is None
    assert [row[0] for row in line_body["outputs"]["control"]] == pytest.approx([-1.0, 1.0, 3.0])
