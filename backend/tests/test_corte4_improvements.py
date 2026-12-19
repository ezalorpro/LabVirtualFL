"""Pruebas de dominio y API para las mejoras del Corte 4."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from labvirtual.domain.analysis import closed_loop_sensitivities, root_locus
from labvirtual.domain.control import TimeDomain, TransferFunctionPlant
from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    InputVariable,
    MamdaniConsequent,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    MembershipKind,
    Term,
    TskConsequent,
    TskOutputVariable,
    TskRule,
    TskSystem,
    audit_rule_coverage,
    convert_membership_parameters,
    generate_uniform_partition,
    validate_membership_parameters,
)


def test_generate_uniform_partition_and_convert_all_kinds() -> None:
    for count in (3, 5, 7):
        terms = generate_uniform_partition(-10.0, 10.0, count, MembershipKind.TRIANGULAR)
        assert len(terms) == count
        for term in terms:
            validate_membership_parameters(term.kind, term.parameters)

    trap_terms = generate_uniform_partition(-5.0, 5.0, 5, MembershipKind.TRAPEZOIDAL)
    assert len(trap_terms) == 5
    gauss_terms = generate_uniform_partition(0.0, 100.0, 3, MembershipKind.GAUSSIAN)
    assert [term.label for term in gauss_terms] == ["neg", "cero", "pos"]

    for target in MembershipKind:
        params, note = convert_membership_parameters(
            MembershipKind.TRIANGULAR,
            (-4.0, 0.0, 4.0),
            target,
            -10.0,
            10.0,
        )
        validate_membership_parameters(target, params)
        assert isinstance(note, str) and len(note) > 0


def test_rule_coverage_audit_detects_gaps_for_mamdani_and_tsk() -> None:
    mamdani_with_gap = MamdaniSystem(
        name="Mamdani con hueco",
        inputs=(
            InputVariable(
                name="error",
                universe_min=-10.0,
                universe_max=10.0,
                terms=(
                    Term("neg", MembershipKind.TRIANGULAR, (-10.0, -10.0, -2.0)),
                    Term("pos", MembershipKind.TRIANGULAR, (2.0, 10.0, 10.0)),
                ),
            ),
        ),
        outputs=(
            MamdaniOutputVariable(
                name="control",
                universe_min=-5.0,
                universe_max=5.0,
                terms=(
                    Term("low", MembershipKind.TRIANGULAR, (-5.0, -5.0, 0.0)),
                    Term("high", MembershipKind.TRIANGULAR, (0.0, 5.0, 5.0)),
                ),
                defuzz_method=DefuzzMethod.CENTROID,
            ),
        ),
        rules=(
            MamdaniRule(
                antecedents=(Antecedent("error", "neg"),),
                consequents=(MamdaniConsequent("control", "low"),),
            ),
            MamdaniRule(
                antecedents=(Antecedent("error", "pos"),),
                consequents=(MamdaniConsequent("control", "high"),),
            ),
        ),
    )
    audit = audit_rule_coverage(mamdani_with_gap, samples_per_input=11)
    assert audit.total_points == 11
    assert audit.uncovered_points > 0
    assert audit.coverage_percent < 100.0
    assert len(audit.uncovered_samples) > 0

    tsk_full = TskSystem(
        name="TSK completo",
        inputs=(
            InputVariable(
                name="error",
                universe_min=-1.0,
                universe_max=1.0,
                terms=(Term("all", MembershipKind.TRAPEZOIDAL, (-2.0, -1.0, 1.0, 2.0)),),
            ),
        ),
        outputs=(TskOutputVariable(name="u", universe_min=-10.0, universe_max=10.0),),
        rules=(
            TskRule(
                antecedents=(Antecedent("error", "all"),),
                consequents=(TskConsequent.from_constant("u", 1.0),),
            ),
        ),
    )
    tsk_audit = audit_rule_coverage(tsk_full, samples_per_input=5)
    assert tsk_audit.uncovered_points == 0
    assert tsk_audit.coverage_percent == pytest.approx(100.0)


def test_root_locus_reports_open_loop_zeros_without_padding_artifacts() -> None:
    plant = TransferFunctionPlant(
        numerator=(1.0, 3.0),
        denominator=(1.0, 3.0, 2.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    result = root_locus(plant, max_gain=50.0, points=50)
    assert len(result.zeros) == 1
    assert result.zeros[0].real == pytest.approx(-3.0, abs=1e-9)
    assert result.zeros[0].imag == pytest.approx(0.0, abs=1e-9)

    no_zero_plant = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 2.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    no_zero_result = root_locus(no_zero_plant, max_gain=10.0, points=20)
    assert no_zero_result.zeros == ()


def test_closed_loop_gang_of_four_identity() -> None:
    plant = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 2.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    result = closed_loop_sensitivities(plant, kp=2.0, ki=1.0, kd=0.5, points=40)
    assert len(result.frequencies) == 40
    assert result.ms_peak is not None and result.ms_peak >= 1.0
    assert result.mt_peak is not None and result.mt_peak >= 0.5
    # Verify S + T = 1 in magnitude at DC-ish and high frequencies
    low_s = 10.0 ** ((result.sensitivity_db[0] or -999.0) / 20.0)
    low_t = 10.0 ** ((result.complementary_db[0] or -999.0) / 20.0)
    assert low_s < 0.05
    assert low_t == pytest.approx(1.0, abs=0.05)
    assert math.isfinite(result.ms_peak)


def test_corte4_api_endpoints_end_to_end(client: TestClient) -> None:
    proj = client.post(
        "/api/v1/projects",
        json={"name": "Proyecto Corte 4", "description": "Prueba integral"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    part = client.post(
        "/api/v1/fuzzy/generate-partition",
        json={"universe_min": -10, "universe_max": 10, "count": 5, "kind": "trimf"},
    )
    assert part.status_code == 200
    assert len(part.json()["terms"]) == 5

    conv = client.post(
        "/api/v1/fuzzy/convert-membership",
        json={
            "source_kind": "trimf",
            "source_parameters": [-5, 0, 5],
            "target_kind": "gaussmf",
            "universe_min": -10,
            "universe_max": 10,
        },
    )
    assert conv.status_code == 200
    assert conv.json()["target_kind"] == "gaussmf"
    assert len(conv.json()["parameters"]) == 2

    plant = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "Planta P4",
            "time_domain": "continuous",
            "numerator": [1, 2],
            "denominator": [1, 3, 2],
        },
    )
    assert plant.status_code == 201
    plant_id = plant.json()["id"]

    rl = client.get(f"/api/v1/plants/{plant_id}/analysis/root-locus")
    assert rl.status_code == 200
    assert len(rl.json()["zeros"]) == 1
    assert rl.json()["zeros"][0]["real"] == pytest.approx(-2.0, abs=1e-9)

    cl = client.post(
        f"/api/v1/plants/{plant_id}/analysis/closed-loop",
        json={"kp": 2.0, "ki": 0.5, "kd": 0.1, "points": 30},
    )
    assert cl.status_code == 200
    assert cl.json()["ms_peak"] is not None

    sweep = client.post(
        f"/api/v1/plants/{plant_id}/analysis/sweep",
        json={
            "parameter": "kp",
            "values": [0.5, 1.5, 3.0],
            "kp": 1.0,
            "ki": 0.0,
            "kd": 0.0,
            "horizon": 2.0,
            "step": 0.1,
        },
    )
    assert sweep.status_code == 200
    assert len(sweep.json()["runs"]) == 3

    fuzzy = client.post(
        f"/api/v1/projects/{project_id}/fuzzy-systems",
        json={
            "name": "Mamdani C4",
            "inference_type": "mamdani",
            "inputs": [
                {
                    "name": "error",
                    "universe_min": -10,
                    "universe_max": 10,
                    "terms": [
                        {"label": "neg", "kind": "trimf", "parameters": [-10, -10, -1]},
                        {"label": "pos", "kind": "trimf", "parameters": [1, 10, 10]},
                    ],
                }
            ],
            "outputs": [
                {
                    "name": "control",
                    "universe_min": -5,
                    "universe_max": 5,
                    "defuzz_method": "centroid",
                    "terms": [
                        {"label": "low", "kind": "trimf", "parameters": [-5, -5, 0]},
                        {"label": "high", "kind": "trimf", "parameters": [0, 5, 5]},
                    ],
                }
            ],
            "rules": [
                {
                    "antecedents": [{"variable": "error", "term": "neg"}],
                    "consequents": [{"variable": "control", "term": "low", "weight": 1}],
                },
                {
                    "antecedents": [{"variable": "error", "term": "pos"}],
                    "consequents": [{"variable": "control", "term": "high", "weight": 1}],
                },
            ],
        },
    )
    assert fuzzy.status_code == 201
    fuzzy_id = fuzzy.json()["id"]

    cov = client.post(
        f"/api/v1/fuzzy-systems/{fuzzy_id}/coverage-audit",
        json={"samples_per_input": 11},
    )
    assert cov.status_code == 200
    assert cov.json()["uncovered_points"] > 0

    report = client.get(f"/api/v1/projects/{project_id}/report")
    assert report.status_code == 200
    assert "text/markdown" in report.headers["content-type"]
    assert "# Informe técnico · Proyecto Corte 4" in report.text
    assert "Planta P4" in report.text
    assert "Mamdani C4" in report.text
