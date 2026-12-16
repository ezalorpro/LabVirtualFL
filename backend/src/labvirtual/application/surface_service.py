"""Generación de superficies de respuesta para sistemas con una o más entradas."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Real

from labvirtual.application.ports import Repository
from labvirtual.application.services import get_fuzzy_system
from labvirtual.domain.fuzzy import ValidationError, build_engine


@dataclass(frozen=True)
class SurfaceResult:
    """Malla de salida para una o dos variables seleccionadas y entradas fijas."""

    system_id: str
    system_name: str
    inference_type: str
    engine_version: str
    x_variable: str
    y_variable: str | None
    dimension: int
    fixed_inputs: dict[str, float]
    x_values: tuple[float, ...]
    y_values: tuple[float, ...]
    outputs: dict[str, tuple[tuple[float, ...], ...]]


def _finite(value: object, *, name: str, code: str = "rango_superficie_invalido") -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValidationError(
            f"{name} debe ser un número.",
            code=code,
        )
    result = float(value)
    if not math.isfinite(result):
        raise ValidationError(
            f"{name} debe ser finito.",
            code=code,
        )
    return result


def generate_surface(
    repository: Repository,
    fuzzy_system_id: str,
    *,
    x_variable: str,
    y_variable: str | None,
    x_min: float,
    x_max: float,
    y_min: float | None,
    y_max: float | None,
    fixed_inputs: Mapping[str, float] | None = None,
    resolution: int = 21,
) -> SurfaceResult:
    """Evalúa el motor en una malla de una o dos variables y entradas fijas."""

    record = get_fuzzy_system(repository, fuzzy_system_id)
    input_names = [variable.name for variable in record.system.inputs]
    if x_variable not in input_names:
        raise ValidationError(
            "Las variables de la superficie deben existir en el sistema.",
            code="variable_superficie_inexistente",
            context={"inputs": input_names},
        )
    fixed_raw = dict(fixed_inputs or {})
    one_dimensional = len(input_names) == 1
    if one_dimensional:
        if y_variable is not None:
            raise ValidationError(
                "Un sistema de una entrada no admite variable Y.",
                code="variable_superficie_inexistente",
                context={"inputs": input_names},
            )
        if fixed_raw:
            raise ValidationError(
                "Un sistema de una entrada no admite entradas fijas adicionales.",
                code="entrada_fija_desconocida",
                context={"fixed": sorted(fixed_raw)},
            )
    else:
        if y_variable is None or y_variable not in input_names:
            raise ValidationError(
                "Las variables de la superficie deben existir en el sistema.",
                code="variable_superficie_inexistente",
                context={"inputs": input_names},
            )
    if y_variable is not None and x_variable == y_variable:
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
    if x_high <= x_low:
        raise ValidationError(
            "Los rangos de la superficie deben tener máximo mayor que mínimo.",
            code="rango_superficie_invalido",
        )
    if one_dimensional:
        y_low = y_high = 0.0
    else:
        if y_min is None or y_max is None:
            raise ValidationError(
                "La superficie requiere los rangos de la variable Y.",
                code="rango_superficie_invalido",
            )
        y_low = _finite(y_min, name="y_min")
        y_high = _finite(y_max, name="y_max")
        if y_high <= y_low:
            raise ValidationError(
                "Los rangos de la superficie deben tener máximo mayor que mínimo.",
                code="rango_superficie_invalido",
            )
    extra_inputs = [name for name in input_names if name not in {x_variable, y_variable}]
    missing_fixed = sorted(set(extra_inputs) - set(fixed_raw))
    unknown_fixed = sorted(set(fixed_raw) - set(extra_inputs))
    if missing_fixed:
        raise ValidationError(
            "Faltan valores fijos para las entradas adicionales: " + ", ".join(missing_fixed) + ".",
            code="entrada_fija_requerida",
            context={"missing": missing_fixed},
        )
    if unknown_fixed:
        raise ValidationError(
            "Se recibieron entradas fijas desconocidas o ya representadas en la malla: "
            + ", ".join(unknown_fixed)
            + ".",
            code="entrada_fija_desconocida",
            context={"unknown": unknown_fixed},
        )
    fixed_values = {
        name: _finite(value, name=f"fixed_inputs.{name}", code="entrada_fija_invalida")
        for name, value in fixed_raw.items()
    }
    x_values = tuple(
        x_low + (x_high - x_low) * index / (resolution - 1) for index in range(resolution)
    )
    if one_dimensional:
        y_values: tuple[float, ...] = ()
    else:
        y_values = tuple(
            y_low + (y_high - y_low) * index / (resolution - 1) for index in range(resolution)
        )
    engine = build_engine(record.system)
    output_names = [variable.name for variable in record.system.outputs]
    column_count = 1 if one_dimensional else len(y_values)
    values: dict[str, list[list[float]]] = {
        name: [[0.0 for _ in range(column_count)] for _ in x_values] for name in output_names
    }
    for x_index, x_value in enumerate(x_values):
        y_grid: tuple[float | None, ...] = (None,) if one_dimensional else y_values
        for y_index, y_value in enumerate(y_grid):
            inputs = dict(fixed_values)
            inputs[x_variable] = x_value
            if y_variable is not None and y_value is not None:
                inputs[y_variable] = y_value
            result = engine.evaluate(inputs)
            for name in output_names:
                values[name][x_index][y_index] = float(result.outputs[name])
    return SurfaceResult(
        system_id=record.id,
        system_name=record.name,
        inference_type=record.inference_type,
        engine_version=engine.semantics_version,
        x_variable=x_variable,
        y_variable=y_variable,
        dimension=1 if one_dimensional else 2,
        fixed_inputs=fixed_values,
        x_values=x_values,
        y_values=y_values,
        outputs={name: tuple(tuple(row) for row in rows) for name, rows in values.items()},
    )
