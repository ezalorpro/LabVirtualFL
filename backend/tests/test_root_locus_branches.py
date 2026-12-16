from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from labvirtual.domain.analysis import root_locus
from labvirtual.domain.control import TimeDomain, TransferFunctionPlant


def test_root_locus_branch_tracking_and_breakaway() -> None:
    plant = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 2.0, 0.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    result = root_locus(plant, max_gain=4.0, points=41)
    assert len(result.branches) == 2
    assert all(len(branch) == len(result.gains) for branch in result.branches)
    assert len(result.branch_points) == 1
    point = result.branch_points[0]
    assert point.gain == pytest.approx(1.0, abs=0.01)
    assert point.root.real == pytest.approx(-1.0, abs=0.01)
    assert point.root.imag == pytest.approx(0.0, abs=1e-6)
    for index in range(len(result.gains)):
        branch_roots = sorted(
            (round(branch[index].real, 6), round(branch[index].imag, 6))
            for branch in result.branches
        )
        sorted_roots = sorted(
            (round(root.real, 6), round(root.imag, 6)) for root in result.roots[index]
        )
        assert branch_roots == sorted_roots


def test_root_locus_first_order_has_no_branch_points() -> None:
    plant = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    result = root_locus(plant, max_gain=2.0, points=5)
    assert len(result.branches) == 1
    assert result.branch_points == ()


def test_root_locus_api_reports_branches_and_points(client: TestClient) -> None:
    project = client.post("/api/v1/projects", json={"name": "Ramas"}).json()
    plant = client.post(
        f"/api/v1/projects/{project['id']}/plants",
        json={
            "name": "Integrador doble",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 2.0, 0.0],
        },
    )
    assert plant.status_code == 201, plant.text
    response = client.get(
        f"/api/v1/plants/{plant.json()['id']}/analysis/root-locus",
        params={"max_gain": 4.0, "points": 41},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["branches"]) == 2
    assert body["branches"][0][0]["real"] == pytest.approx(-2.0)
    assert body["branch_points"][0]["gain"] == pytest.approx(1.0, abs=0.01)
    assert body["branch_points"][0]["root"]["real"] == pytest.approx(-1.0, abs=0.01)
