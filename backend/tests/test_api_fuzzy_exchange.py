from __future__ import annotations

from fastapi.testclient import TestClient

from test_api_phase2 import _tsk_payload


def test_fuzzy_system_export_preview_and_import(client: TestClient) -> None:
    project = client.post("/api/v1/projects", json={"name": "Intercambio"}).json()
    project_id = project["id"]
    created = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems",
        json=_tsk_payload(),
    )
    assert created.status_code == 201, created.text
    fuzzy_id = created.json()["id"]

    exported_json = client.get(f"/api/v1/fuzzy-systems/{fuzzy_id}/export?format=json")
    assert exported_json.status_code == 200
    assert exported_json.headers["content-type"].startswith("application/json")
    assert "attachment" in exported_json.headers["content-disposition"]
    assert exported_json.json()["name"] == _tsk_payload()["name"]

    exported_fis = client.get(f"/api/v1/fuzzy-systems/{fuzzy_id}/export?format=fis")
    assert exported_fis.status_code == 200
    assert "Type='sugeno'" in exported_fis.text
    preview_export = client.get(f"/api/v1/fuzzy-systems/{fuzzy_id}/export/preview?format=fis")
    assert preview_export.status_code == 200
    assert preview_export.json()["format"] == "fis"
    assert any("etiquetas" in loss for loss in preview_export.json()["losses"])

    preview = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={
            "format": "fis",
            "content": exported_fis.text,
            "name": "TSK importado",
            "description": "Desde FIS",
            "confirm": False,
        },
    )
    assert preview.status_code == 200, preview.text
    preview_body = preview.json()
    assert preview_body["preview"] is True
    assert preview_body["name"] == "TSK importado"
    assert preview_body["inference_type"] == "tsk"
    assert preview_body["system"]["name"] == "TSK importado"
    listed = client.get(f"/api/v1/projects/{project_id}/fuzzy-systems").json()
    assert len(listed) == 1

    confirmed = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={
            "format": "fis",
            "content": exported_fis.text,
            "name": "TSK importado",
            "description": "Desde FIS",
            "confirm": True,
        },
    )
    assert confirmed.status_code == 200, confirmed.text
    confirmed_body = confirmed.json()
    assert confirmed_body["preview"] is False
    assert confirmed_body["fuzzy_system"]["name"] == "TSK importado"
    listed_after = client.get(f"/api/v1/projects/{project_id}/fuzzy-systems").json()
    assert len(listed_after) == 2
    duplicate = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={
            "format": "fis",
            "content": exported_fis.text,
            "name": "TSK importado",
            "confirm": True,
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "nombre_duplicado"

    bad = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={"format": "fis", "content": "no es fis", "confirm": False},
    )
    assert bad.status_code == 422
    legacy = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={
            "format": "json",
            "content": "[[], [], []]",
            "confirm": False,
        },
    )
    assert legacy.status_code == 422
    assert legacy.json()["code"] == "json_legado_no_soportado"
