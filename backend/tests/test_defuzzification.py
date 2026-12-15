from __future__ import annotations

import numpy as np
import pytest

from labvirtual.domain.fuzzy import DefuzzificationError, DefuzzMethod, ValidationError, defuzzify


@pytest.fixture
def mesh() -> np.ndarray:
    return np.linspace(0.0, 1.0, 1001, dtype=np.float64)


def triangle(mesh: np.ndarray, a: float, b: float, c: float) -> np.ndarray:
    y = np.zeros_like(mesh)
    left = (mesh > a) & (mesh < b)
    y[left] = (mesh[left] - a) / (b - a)
    right = (mesh > b) & (mesh < c)
    y[right] = (c - mesh[right]) / (c - b)
    y[mesh == b] = 1.0
    return y


def test_symmetric_triangle_centroid_bisector_and_plateau(mesh: np.ndarray) -> None:
    y = triangle(mesh, 0.0, 0.5, 1.0)
    assert defuzzify(DefuzzMethod.CENTROID, mesh, y) == pytest.approx(0.5, abs=1e-9)
    assert defuzzify(DefuzzMethod.BISECTOR, mesh, y) == pytest.approx(0.5, abs=1e-9)
    assert defuzzify(DefuzzMethod.MOM, mesh, y) == pytest.approx(0.5, abs=1e-12)
    assert defuzzify(DefuzzMethod.SOM, mesh, y) == pytest.approx(0.5, abs=1e-12)
    assert defuzzify(DefuzzMethod.LOM, mesh, y) == pytest.approx(0.5, abs=1e-12)


def test_symmetric_plateau_has_defined_first_mean_last_of_maximum(mesh: np.ndarray) -> None:
    y = np.zeros_like(mesh)
    y[(mesh >= 0.25) & (mesh <= 0.75)] = 1.0
    assert defuzzify(DefuzzMethod.CENTROID, mesh, y) == pytest.approx(0.5, abs=1e-9)
    assert defuzzify(DefuzzMethod.BISECTOR, mesh, y) == pytest.approx(0.5, abs=1e-9)
    assert defuzzify(DefuzzMethod.SOM, mesh, y) == pytest.approx(0.25, abs=1e-12)
    assert defuzzify(DefuzzMethod.LOM, mesh, y) == pytest.approx(0.75, abs=1e-12)
    assert defuzzify(DefuzzMethod.MOM, mesh, y) == pytest.approx(0.5, abs=1e-9)


def test_two_maxima_plateau_tie_is_deterministic() -> None:
    mesh = np.linspace(0.0, 1.0, 11, dtype=np.float64)
    y = np.zeros_like(mesh)
    y[[2, 3, 8, 9]] = 1.0
    plateau = mesh[[2, 3, 8, 9]]
    assert defuzzify(DefuzzMethod.SOM, mesh, y) == pytest.approx(float(plateau.min()))
    assert defuzzify(DefuzzMethod.LOM, mesh, y) == pytest.approx(float(plateau.max()))
    assert defuzzify(DefuzzMethod.MOM, mesh, y) == pytest.approx(float(plateau.mean()))


@pytest.mark.parametrize("method", list(DefuzzMethod))
def test_zero_area_is_an_error_for_every_method(method: DefuzzMethod) -> None:
    mesh = np.linspace(0.0, 1.0, 11, dtype=np.float64)
    y = np.zeros_like(mesh)
    with pytest.raises(DefuzzificationError) as exc_info:
        defuzzify(method, mesh, y)
    assert exc_info.value.code == "defuzzificacion_sin_area"


def test_unknown_method_is_rejected() -> None:
    mesh = np.linspace(0.0, 1.0, 11, dtype=np.float64)
    y = np.ones_like(mesh)
    with pytest.raises(ValidationError) as exc_info:
        defuzzify("centroid", mesh, y)  # type: ignore[arg-type]
    assert exc_info.value.code == "metodo_defuzzificacion_desconocido"


@pytest.mark.parametrize(
    ("mesh", "degrees"),
    [
        ([0.0], [1.0]),
        ([0.0, 1.0], [1.0]),
        ([0.0, 0.0], [1.0, 1.0]),
        ([0.0, 1.0], [-0.1, 1.0]),
        ([0.0, 1.0], [0.0, 1.1]),
        ([0.0, float("nan")], [1.0, 1.0]),
        ([0.0, 1.0], [0.0, float("inf")]),
    ],
)
def test_invalid_mesh_or_degrees_are_rejected(mesh, degrees) -> None:
    with pytest.raises(ValidationError) as exc_info:
        defuzzify(DefuzzMethod.CENTROID, mesh, degrees)
    assert exc_info.value.code == "malla_invalida"


def test_centroid_translation_follows_mesh_shift() -> None:
    mesh = np.linspace(0.0, 1.0, 1001, dtype=np.float64)
    shifted_mesh = mesh + 3.0
    y = triangle(mesh, 0.0, 0.25, 1.0)
    base = defuzzify(DefuzzMethod.CENTROID, mesh, y)
    shifted = defuzzify(DefuzzMethod.CENTROID, shifted_mesh, y)
    assert shifted == pytest.approx(base + 3.0, abs=1e-9)


def test_centroid_matches_analytic_triangle_centroid() -> None:
    mesh = np.linspace(0.0, 4.0, 4001, dtype=np.float64)
    y = triangle(mesh, 0.0, 1.0, 4.0)
    # Centroide de un triángulo con vértices (0,0), (1,1) y (4,0): (0+1+4)/3 = 5/3.
    assert defuzzify(DefuzzMethod.CENTROID, mesh, y) == pytest.approx(5.0 / 3.0, abs=1e-5)


def test_bisector_prefers_smallest_mesh_point_when_half_area_is_reached() -> None:
    mesh = np.linspace(0.0, 2.0, 5, dtype=np.float64)  # 0, 0.5, 1, 1.5, 2
    y = np.array([0.0, 1.0, 1.0, 1.0, 0.0], dtype=np.float64)
    # Área total 1.5; el área acumulada alcanza 0.75 exactamente en x=1.0.
    assert defuzzify(DefuzzMethod.BISECTOR, mesh, y) == pytest.approx(1.0)
