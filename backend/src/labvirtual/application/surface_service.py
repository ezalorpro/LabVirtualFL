"""Generación de superficies de respuesta para sistemas de dos entradas."""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real

from labvirtual.application.ports import Repository
from labvirtual.application.services import get_fuzzy_system
from labvirtual.domain.fuzzy import ValidationError, build_engine


@dataclass(frozen=True)
class SurfaceResult:
    """Malla de salida para dos variables de entrada seleccionadas."""

    system_id: str
    system_name: str
    inference_type: str
    engine_version: str
    x_variable: str
    y_variable: str
    x_values: tuple[float, ...]
    y_values: tuple[float, ...]
    outputs: dict[str, tuple[tuple[float, ...], ...]]


def _finite(value: object, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValidationError(
            f"{name} debe ser un número.",
            code="rango_superficie_invalido",
        )
    result = float(value)
    if not math.isfinite(result):
        raise ValidationError(
            f"{name} debe ser finito.",
            code="rango_superficie_invalido",
        )
    return result


def generate_surface(
    repository: Repository,
    fuzzy_system_id: str,
    *,
    x_variable: str,
    y_variable: str,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    resolution: int = 21,
) -> SurfaceResult:
    """Evalúa el motor en una malla regular de dos variables de entrada."""

    record = get_fuzzy_system(repository, fuzzy_system_id)
    input_names = [variable.name for variable in record.system.inputs]
    if len(input_names) != 2:
        raise ValidationError(
            "La superficie de respuesta de esta etapa requiere exactamente dos entradas.",
            code="superficie_requiere_dos_entradas",
            context={"inputs": input_names},
        )
    if x_variable not in input_names or y_variable not in input_names:
        raise ValidationError(
            "Las variables de la superficie deben existir en el sistema.",
            code="variable_superficie_inexistente",
            context={"inputs": input_names},
        )
    if x_variable == y_variable:
        raise ValidationError(
            "Las variables de la superficie deben ser distintas.",
            code="variables_superficie_duplicadas",
        )
    if (
        isinstance(resolution, bool)
        or not isinstance(resolution, int)
        or not (2 <= resolution <= 101)
    ):
        raise ValidationError(
            "La resolución de la superficie debe estar entre 2 y 101.",
            code="resolucion_superficie_invalida",
        )
    x_low = _finite(x_min, name="x_min")
    x_high = _finite(x_max, name="x_max")
    y_low = _finite(y_min, name="y_min")
    y_high = _finite(y_max, name="y_max")
    if x_high <= x_low or y_high <= y_low:
        raise ValidationError(
            "Los rangos de la superficie deben tener máximo mayor que mínimo.",
            code="rango_superficie_invalido",
        )
    x_values = tuple(
        x_low + (x_high - x_low) * index / (resolution - 1) for index in range(resolution)
    )
    y_values = tuple(
        y_low + (y_high - y_low) * index / (resolution - 1) for index in range(resolution)
    )
    engine = build_engine(record.system)
    output_names = [variable.name for variable in record.system.outputs]
    values: dict[str, list[list[float]]] = {
        name: [[0.0 for _ in y_values] for _ in x_values] for name in output_names
    }
    for x_index, x_value in enumerate(x_values):
        for y_index, y_value in enumerate(y_values):
            result = engine.evaluate({x_variable: x_value, y_variable: y_value})
            for name in output_names:
                values[name][x_index][y_index] = float(result.outputs[name])
    return SurfaceResult(
        system_id=record.id,
        system_name=record.name,
        inference_type=record.inference_type,
        engine_version=engine.semantics_version,
        x_variable=x_variable,
        y_variable=y_variable,
        x_values=x_values,
        y_values=y_values,
        outputs={name: tuple(tuple(row) for row in rows) for name, rows in values.items()},
    )
