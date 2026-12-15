"""Defuzzificación Mamdani sobre una malla configurable."""

from __future__ import annotations

import math
from enum import StrEnum

import numpy as np
from numpy.typing import ArrayLike

from .errors import DefuzzificationError, ValidationError
from .membership import FloatArray


class DefuzzMethod(StrEnum):
    """Métodos de defuzzificación de la versión 1.0."""

    CENTROID = "centroid"
    BISECTOR = "bisector"
    MOM = "mom"
    SOM = "som"
    LOM = "lom"


def validate_defuzz_method(method: object) -> None:
    if not isinstance(method, DefuzzMethod):
        raise ValidationError(
            f"Método de defuzzificación desconocido: {method!r}.",
            code="metodo_defuzzificacion_desconocido",
            context={"method": method},
        )


def _trapezoid(y: FloatArray, x: FloatArray) -> float:
    return float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(x)))


def _require_mesh(
    method: DefuzzMethod, x: ArrayLike, degrees: ArrayLike
) -> tuple[FloatArray, FloatArray]:
    validate_defuzz_method(method)
    try:
        mesh = np.asarray(x, dtype=np.float64)
        mu = np.asarray(degrees, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            "La malla o los grados de membresía no son numéricos.",
            code="malla_invalida",
        ) from exc
    if mesh.ndim != 1 or mu.ndim != 1 or mesh.shape != mu.shape or mesh.size < 2:
        raise ValidationError(
            "La malla y los grados deben ser vectores de igual longitud con al menos dos puntos.",
            code="malla_invalida",
            context={"mesh_shape": mesh.shape, "degrees_shape": mu.shape},
        )
    if not np.all(np.isfinite(mesh)) or not np.all(np.isfinite(mu)):
        raise ValidationError(
            "La malla y los grados deben contener solo valores finitos.",
            code="malla_invalida",
        )
    if not np.all(np.diff(mesh) > 0.0):
        raise ValidationError(
            "La malla debe ser estrictamente creciente.",
            code="malla_invalida",
        )
    if np.any(mu < -1e-12) or np.any(mu > 1.0 + 1e-12):
        raise ValidationError(
            "Los grados de membresía deben estar en [0, 1].",
            code="malla_invalida",
        )
    return mesh, np.clip(mu, 0.0, 1.0)


def defuzzify(method: DefuzzMethod, x: ArrayLike, degrees: ArrayLike) -> float:
    """Defuzzifica un conjunto agregado definido sobre una malla.

    - ``centroid``: centroide con integración trapezoidal.
    - ``bisector``: menor punto de la malla cuya área acumulada alcanza la
      mitad del área total (con tolerancia relativa ``1e-12`` para empates
      numéricos).
    - ``mom``/``som``/``lom``: media, mínimo y máximo de los puntos de la
      meseta de máximo grado. La meseta se detecta con tolerancia absoluta
      ``1e-12`` sobre el máximo.
    """

    mesh, mu = _require_mesh(method, x, degrees)
    total_area = _trapezoid(mu, mesh)
    if not math.isfinite(total_area) or total_area <= 0.0:
        raise DefuzzificationError(
            "El conjunto agregado tiene área cero o no finita; no se puede defuzzificar.",
            code="defuzzificacion_sin_area",
            context={"method": method.value, "total_area": total_area},
        )

    if method is DefuzzMethod.CENTROID:
        numerator = _trapezoid(mesh * mu, mesh)
        value = numerator / total_area
    elif method is DefuzzMethod.BISECTOR:
        interval_areas = 0.5 * (mu[1:] + mu[:-1]) * np.diff(mesh)
        cumulative = np.cumsum(interval_areas)
        threshold = 0.5 * total_area * (1.0 - 1e-12)
        indices = np.nonzero(cumulative >= threshold)[0]
        interval_index = int(indices[0]) if indices.size else int(cumulative.size - 1)
        value = float(mesh[interval_index + 1])
    else:
        maximum = float(np.max(mu))
        tolerance = 1e-12 * max(1.0, abs(maximum))
        plateau = mesh[np.abs(mu - maximum) <= tolerance]
        if plateau.size == 0:  # pragma: no cover - defensivo
            raise DefuzzificationError(
                "No se encontró la meseta de máximo grado.",
                code="defuzzificacion_sin_area",
            )
        if method is DefuzzMethod.MOM:
            value = float(np.mean(plateau))
        elif method is DefuzzMethod.SOM:
            value = float(np.min(plateau))
        else:
            value = float(np.max(plateau))

    if not math.isfinite(value):
        raise DefuzzificationError(
            "La defuzzificación produjo un valor no finito.",
            code="defuzzificacion_no_finita",
            context={"method": method.value},
        )
    return float(value)
