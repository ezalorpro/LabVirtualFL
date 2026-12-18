from __future__ import annotations

from fastapi.testclient import TestClient


def test_examples_catalog_and_instantiation(client: TestClient) -> None:
    catalog = client.get("/api/v1/examples")
    assert catalog.status_code == 200
    examples = catalog.json()
    assert {item["id"] for item in examples} == {
        "pid-first-order",
        "mamdani-basic",
        "tsk-basic",
        "mamdani-pd-advanced",
    }
    by_id = {item["id"]: item for item in examples}
    assert by_id["mamdani-basic"]["resource_counts"] == {
        "plants": 1,
        "fuzzy_systems": 1,
        "controllers": 1,
        "simulations": 0,
    }

    pid = client.post(
        "/api/v1/examples/pid-first-order/instantiate",
        json={"name": "Ejemplo PID personalizado"},
    )
    assert pid.status_code == 201, pid.text
    pid_body = pid.json()
    assert pid_body["project"]["name"] == "Ejemplo PID personalizado"
    assert len(pid_body["plants"]) == 1
    assert pid_body["fuzzy_systems"] == []
    assert pid_body["controllers"][0]["kind"] == "pid"
    project_id = pid_body["project"]["id"]
    assert len(client.get(f"/api/v1/projects/{project_id}/plants").json()) == 1
    assert len(client.get(f"/api/v1/projects/{project_id}/controllers").json()) == 1

    mamdani = client.post(
        "/api/v1/examples/mamdani-basic/instantiate",
        json={},
    )
    assert mamdani.status_code == 201, mamdani.text
    mamdani_body = mamdani.json()
    assert len(mamdani_body["fuzzy_systems"]) == 1
    assert mamdani_body["fuzzy_systems"][0]["inference_type"] == "mamdani"
    assert mamdani_body["controllers"][0]["kind"] == "fuzzy"
    assert (
        client.get(f"/api/v1/projects/{mamdani_body['project']['id']}/fuzzy-systems").json()[0][
            "name"
        ]
        == "Mamdani error-control"
    )

    tsk = client.post(
        "/api/v1/examples/tsk-basic/instantiate",
        json={"name": "Ejemplo TSK"},
    )
    assert tsk.status_code == 201, tsk.text
    tsk_body = tsk.json()
    assert tsk_body["fuzzy_systems"][0]["inference_type"] == "tsk"
    assert tsk_body["controllers"][0]["kind"] == "fuzzy"

    advanced = client.post(
        "/api/v1/examples/mamdani-pd-advanced/instantiate",
        json={"name": "Mamdani PD avanzado E2E"},
    )
    assert advanced.status_code == 201, advanced.text
    advanced_body = advanced.json()
    assert advanced_body["project"]["name"] == "Mamdani PD avanzado E2E"
    assert len(advanced_body["plants"]) == 2
    assert len(advanced_body["fuzzy_systems"]) == 1
    assert {item["kind"] for item in advanced_body["controllers"]} == {"hybrid", "pid"}
    assert len(advanced_body["simulations"]) == 4
    assert all(item["status"] == "queued" for item in advanced_body["simulations"])
    advanced_project_id = advanced_body["project"]["id"]
    assert len(client.get(f"/api/v1/projects/{advanced_project_id}/simulations").json()) == 4
    fuzzy = advanced_body["fuzzy_systems"][0]
    fuzzy_detail = client.get(f"/api/v1/fuzzy-systems/{fuzzy['id']}").json()
    assert [item["name"] for item in fuzzy_detail["inputs"]] == ["error", "d_error"]
    assert len(fuzzy_detail["rules"]) == 25
    surface = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy['id']}/surface",
        json={
            "x_variable": "error",
            "y_variable": "d_error",
            "x_min": -2.0,
            "x_max": 2.0,
            "y_min": -2.0,
            "y_max": 2.0,
            "resolution": 5,
        },
    )
    assert surface.status_code == 200, surface.text
    surface_body = surface.json()
    assert surface_body["dimension"] == 2
    assert len(surface_body["outputs"]["control"]) == 5
    assert len(surface_body["outputs"]["control"][0]) == 5

    missing = client.post(
        "/api/v1/examples/no-existe/instantiate",
        json={},
    )
    assert missing.status_code == 404
    assert missing.json()["code"] == "ejemplo_no_encontrado"
