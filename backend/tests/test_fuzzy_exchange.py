from __future__ import annotations

import json
from typing import Any

import pytest

from labvirtual.application.fuzzy_codec import system_from_dict, system_to_dict
from labvirtual.application.fuzzy_exchange import (
    export_fis,
    export_json,
    import_fis,
    import_json,
    import_system,
)
from labvirtual.domain.fuzzy import (
    MamdaniSystem,
    TskSystem,
    ValidationError,
    build_engine,
)


def _mamdani_payload() -> dict[str, Any]:
    return {
        "name": "Mamdani de prueba",
        "inference_type": "mamdani",
        "config": {"output_resolution": 501},
        "inputs": [
            {
                "name": "error",
                "universe_min": -10.0,
                "universe_max": 10.0,
                "terms": [
                    {
                        "label": "negative",
                        "kind": "trimf",
                        "parameters": [-10.0, -10.0, 0.0],
                    },
                    {
                        "label": "positive",
                        "kind": "trimf",
                        "parameters": [0.0, 10.0, 10.0],
                    },
                ],
            }
        ],
        "outputs": [
            {
                "name": "control",
                "universe_min": -10.0,
                "universe_max": 10.0,
                "defuzz_method": "centroid",
                "terms": [
                    {
                        "label": "positive",
                        "kind": "trimf",
                        "parameters": [0.0, 10.0, 10.0],
                    },
                    {
                        "label": "negative",
                        "kind": "trimf",
                        "parameters": [-10.0, -10.0, 0.0],
                    },
                ],
            }
        ],
        "rules": [
            {
                "connector": "and",
                "antecedents": [{"variable": "error", "term": "positive"}],
                "consequents": [{"variable": "control", "term": "positive", "weight": 0.8}],
            }
        ],
    }


def _tsk_payload() -> dict[str, Any]:
    return {
        "name": "TSK de prueba",
        "inference_type": "tsk",
        "inputs": [
            {
                "name": "error",
                "universe_min": -10.0,
                "universe_max": 10.0,
                "terms": [
                    {
                        "label": "all",
                        "kind": "trapmf",
                        "parameters": [-10.0, -5.0, 5.0, 10.0],
                    }
                ],
            }
        ],
        "outputs": [
            {"name": "control", "universe_min": -100.0, "universe_max": 100.0},
            {"name": "aux", "universe_min": -10.0, "universe_max": 10.0},
        ],
        "rules": [
            {
                "antecedents": [{"variable": "error", "term": "all"}],
                "consequents": [
                    {
                        "variable": "control",
                        "kind": "linear",
                        "constant": 0.5,
                        "coefficients": {"error": 2.0},
                        "weight": 0.9,
                    },
                    {
                        "variable": "aux",
                        "kind": "constant",
                        "constant": 1.0,
                        "weight": 1.0,
                    },
                ],
            }
        ],
    }


def test_native_json_roundtrip_without_losses() -> None:
    source = system_from_dict(_mamdani_payload())
    exported = export_json(source)
    assert exported.losses == ()
    imported = import_json(exported.content)
    assert system_to_dict(imported.system) == system_to_dict(source)
    assert imported.losses == ()
    renamed = import_json(exported.content, name="Renombrado")
    assert renamed.system.name == "Renombrado"


def test_legacy_json_list_is_rejected_with_clear_code() -> None:
    with pytest.raises(ValidationError) as error:
        import_json(json.dumps([[], [], []]))
    assert error.value.code == "json_legado_no_soportado"


def test_fis_mamdani_export_import_preserves_behavior() -> None:
    system = system_from_dict(_mamdani_payload())
    exported = export_fis(system)
    assert exported.format == "fis"
    assert "Type='mamdani'" in exported.content
    assert "MF1='negative':'trimf',[-10,-10,0]" in exported.content
    imported = import_fis(exported.content)
    assert isinstance(imported.system, MamdaniSystem)
    assert imported.system.name == system.name
    assert imported.system.inputs[0].terms[0].label == "negative"
    assert imported.system.outputs[0].defuzz_method.value == "centroid"
    assert imported.system.rules[0].consequents[0].weight == pytest.approx(0.8)
    original_engine = build_engine(system)
    imported_engine = build_engine(imported.system)
    for value in (2.0, 8.0):
        assert original_engine.evaluate({"error": value}).outputs == pytest.approx(
            imported_engine.evaluate({"error": value}).outputs,
            abs=1e-3,
        )


def test_fis_mamdani_export_reports_losses() -> None:
    payload = _mamdani_payload()
    payload["inputs"][0]["unit"] = "rad/s"
    payload["config"] = {
        "output_resolution": 501,
        "out_of_range_policy": "clip",
    }
    payload["rules"] = [
        {
            "label": "Regla con etiqueta",
            "connector": "or",
            "antecedents": [
                {"variable": "error", "term": "positive"},
                {"variable": "error", "term": "negative"},
            ],
            "consequents": [{"variable": "control", "term": "positive"}],
        },
        {
            "enabled": False,
            "antecedents": [{"variable": "error", "term": "negative"}],
            "consequents": [{"variable": "control", "term": "negative"}],
        },
    ]
    system = system_from_dict(payload)
    exported = export_fis(system)
    report = " ".join(exported.losses)
    assert "unidades" in report
    assert "etiquetas" in report
    assert "deshabilitadas" in report
    assert "OR" in report
    assert "resolución" in report
    assert "fuera de rango" in report


def test_fis_tsk_export_import_preserves_behavior() -> None:
    system = system_from_dict(_tsk_payload())
    exported = export_fis(system)
    assert "Type='sugeno'" in exported.content
    assert "DefuzzMethod='wtaver'" in exported.content
    imported = import_fis(exported.content)
    assert isinstance(imported.system, TskSystem)
    assert len(imported.system.rules) == 1
    assert len(imported.system.outputs) == 2
    original_engine = build_engine(system)
    imported_engine = build_engine(imported.system)
    for value in (0.5, 3.0):
        expected = original_engine.evaluate({"error": value}).outputs
        actual = imported_engine.evaluate({"error": value}).outputs
        assert actual == pytest.approx(expected, abs=1e-12)


def test_fis_import_rejects_unsupported_or_invalid_content() -> None:
    with pytest.raises(ValidationError) as error:
        import_fis("[System]\nName='roto'\nType='mamdani'\n")
    assert error.value.code == "fis_invalido"
    with pytest.raises(ValidationError) as error:
        import_fis(
            "[System]\nName='roto'\nType='mamdani'\n"
            "[Input1]\nName='x'\nRange=[0 1]\nMF1='a':'desconocida',[0 1]\n"
            "[Output1]\nName='y'\nRange=[0 1]\nMF1='b':'trimf',[0 1 1]\n"
            "[Rules]\n1, 1 : 1\n"
        )
    assert error.value.code == "funcion_membresia_no_soportada"
    with pytest.raises(ValidationError) as error:
        import_system("xml", "<fis/>")
    assert error.value.code == "formato_no_soportado"
