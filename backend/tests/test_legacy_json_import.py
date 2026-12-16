from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from labvirtual.application.fuzzy_exchange import import_json
from labvirtual.domain.fuzzy import (
    Connector,
    MamdaniSystem,
    MembershipKind,
    OutOfRangePolicy,
    ValidationError,
    build_engine,
)


def _legacy_payload() -> list[Any]:
    return [
        [
            {
                "nombre": "error",
                "numeroE": 2,
                "etiquetas": [
                    {"nombre": "negativo", "mf": "gaussmf", "definicion": [0.5, -1.0]},
                    {"nombre": "positivo", "mf": "gaussmf", "definicion": [0.5, 1.0]},
                ],
                "rango": [-1.0, 1.0],
            },
            {
                "nombre": "cambio",
                "numeroE": 2,
                "etiquetas": [
                    {"nombre": "negativo", "mf": "trimf", "definicion": [-1.0, -1.0, 0.0]},
                    {"nombre": "positivo", "mf": "trimf", "definicion": [0.0, 1.0, 1.0]},
                ],
                "rango": [-1.0, 1.0],
            },
        ],
        [
            {
                "nombre": "control",
                "numeroE": 2,
                "etiquetas": [
                    {"nombre": "negativo", "mf": "trimf", "definicion": [-1.0, -1.0, 0.0]},
                    {"nombre": "positivo", "mf": "trimf", "definicion": [0.0, 1.0, 1.0]},
                ],
                "rango": [-1.0, 1.0],
                "metodo": "centroid",
            }
        ],
        [
            [
                [["negativo", 0, False], ["positivo", 1, False]],
                [["negativo", 0, 0.8]],
                True,
            ],
            [
                [["positivo", 0, False], ["negativo", 1, False]],
                [["positivo", 0, 1.0]],
                False,
            ],
            [
                [["negativo", 0, True]],
                [["positivo", 0, 0.5]],
                True,
            ],
        ],
    ]


def test_legacy_json_import_preserves_legacy_structure_with_declared_losses() -> None:
    imported = import_json(json.dumps(_legacy_payload()), name="Heredado")
    assert imported.format == "json"
    assert isinstance(imported.system, MamdaniSystem)
    system = imported.system
    assert system.name == "Heredado"
    assert system.config.output_resolution == 501
    assert system.config.out_of_range_policy is OutOfRangePolicy.CLIP
    assert system.inputs[0].terms[0].kind is MembershipKind.GAUSSIAN
    assert system.inputs[0].terms[0].parameters == pytest.approx((-1.0, 0.5))
    assert system.inputs[0].terms[1].parameters == pytest.approx((1.0, 0.5))
    assert system.outputs[0].defuzz_method.value == "centroid"
    assert system.rules[0].connector is Connector.AND
    assert system.rules[1].connector is Connector.OR
    assert system.rules[0].consequents[0].weight == pytest.approx(0.8)
    assert system.rules[2].antecedents[0].negated is True
    report = " ".join(imported.losses)
    assert "501" in report
    assert "clip" in report
    assert "gaussianas" in report
    evaluation = build_engine(system).evaluate({"error": 0.1, "cambio": 0.2})
    assert "control" in evaluation.outputs
    assert -1.0 <= evaluation.outputs["control"] <= 1.0


def test_legacy_json_import_reports_invalid_structures() -> None:
    payload = _legacy_payload()
    payload[0][0]["etiquetas"][0]["mf"] = "piecemf"
    with pytest.raises(ValidationError) as error:
        import_json(json.dumps(payload))
    assert error.value.code == "funcion_membresia_no_soportada"

    payload = _legacy_payload()
    payload[2][0][1][0][1] = 5
    with pytest.raises(ValidationError) as error:
        import_json(json.dumps(payload))
    assert error.value.code == "json_legado_invalido"

    payload = _legacy_payload()
    payload[2][0][0][0][0] = "no-existe"
    with pytest.raises(ValidationError) as error:
        import_json(json.dumps(payload))
    assert error.value.code == "termino_inexistente"

    payload = _legacy_payload()
    payload[1][0]["metodo"] = "metodo-raro"
    with pytest.raises(ValidationError) as error:
        import_json(json.dumps(payload))
    assert error.value.code == "metodo_defuzzificacion_no_soportado"


def test_api_legacy_json_preview_and_import(client: TestClient) -> None:
    project = client.post("/api/v1/projects", json={"name": "Legado"}).json()
    project_id = project["id"]
    content = json.dumps(_legacy_payload())
    preview = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={
            "format": "json",
            "content": content,
            "name": "Controlador heredado",
            "confirm": False,
        },
    )
    assert preview.status_code == 200, preview.text
    preview_body = preview.json()
    assert preview_body["preview"] is True
    assert preview_body["inference_type"] == "mamdani"
    assert preview_body["name"] == "Controlador heredado"
    assert any("501" in loss for loss in preview_body["losses"])
    assert client.get(f"/api/v1/projects/{project_id}/fuzzy-systems").json() == []

    confirmed = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems/import",
        json={
            "format": "json",
            "content": content,
            "name": "Controlador heredado",
            "confirm": True,
        },
    )
    assert confirmed.status_code == 200, confirmed.text
    created = confirmed.json()["fuzzy_system"]
    assert created["name"] == "Controlador heredado"
    assert created["config"]["output_resolution"] == 501
    assert created["config"]["out_of_range_policy"] == "clip"
    evaluated = client.post(
        f"/api/v1/fuzzy-systems/{created['id']}/evaluate",
        json={"inputs": {"error": 0.1, "cambio": 0.2}},
    )
    assert evaluated.status_code == 200, evaluated.text
    assert -1.0 <= evaluated.json()["outputs"]["control"] <= 1.0
