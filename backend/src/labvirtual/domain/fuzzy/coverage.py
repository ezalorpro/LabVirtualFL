"""Auditoría de huecos de cobertura en reglas Mamdani y TSK."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from .errors import FuzzyEvaluationError, ValidationError
from .mamdani import MamdaniEngine
from .model import MamdaniSystem, TskSystem
from .tsk import TskEngine


@dataclass(frozen=True)
class CoverageAuditResult:
    """Resumen de cobertura de reglas sobre una malla uniforme de entradas."""

    total_points: int
    covered_points: int
    uncovered_points: int
    coverage_percent: float
    requested_samples_per_input: int
    effective_samples_per_input: int
    uncovered_samples: tuple[dict[str, float], ...]


def _cartesian_product(axes: Sequence[np.ndarray]) -> Iterator[tuple[float, ...]]:
    """Itera el producto cartesiano de ejes numéricos sin importar itertools."""

    if not axes:
        yield ()
        return
    head, *tail = axes
    for value in head:
        head_value = float(value)
        for rest in _cartesian_product(tail):
            yield (head_value, *rest)


def audit_rule_coverage(
    system: MamdaniSystem | TskSystem,
    *,
    samples_per_input: int = 11,
    max_points: int = 5000,
    max_examples: int = 10,
) -> CoverageAuditResult:
    """Muestrea el espacio de entradas y detecta puntos sin reglas activas o sin salida."""

    if isinstance(samples_per_input, bool) or not isinstance(samples_per_input, int):
        raise ValidationError(
            "samples_per_input debe ser un entero.",
            code="auditoria_invalida",
        )
    if samples_per_input < 2 or samples_per_input > 51:
        raise ValidationError(
            "samples_per_input debe estar entre 2 y 51.",
            code="auditoria_invalida",
            context={"samples_per_input": samples_per_input},
        )
    if isinstance(max_points, bool) or not isinstance(max_points, int) or max_points < 2:
        raise ValidationError(
            "max_points debe ser un entero mayor o igual que 2.",
            code="auditoria_invalida",
        )

    dimension = len(system.inputs)
    if dimension == 0:
        raise ValidationError(
            "El sistema no declara variables de entrada.",
            code="sistema_invalido",
        )

    effective = samples_per_input
    while effective > 2 and (effective**dimension) > max_points:
        effective -= 1
    if (effective**dimension) > max_points:
        raise ValidationError(
            "Demasiadas dimensiones de entrada para auditar dentro del límite de puntos.",
            code="auditoria_excede_limite",
            context={"dimension": dimension, "max_points": max_points},
        )

    engine: MamdaniEngine | TskEngine
    if isinstance(system, MamdaniSystem):
        engine = MamdaniEngine(system)
    elif isinstance(system, TskSystem):
        engine = TskEngine(system)
    else:
        raise ValidationError(
            "Tipo de sistema difuso no soportado.",
            code="tipo_inferencia_incompatible",
        )

    names = [variable.name for variable in system.inputs]
    axes = [
        np.linspace(variable.universe_min, variable.universe_max, effective, dtype=np.float64)
        for variable in system.inputs
    ]

    total = 0
    covered = 0
    uncovered_samples: list[dict[str, float]] = []

    for coords in _cartesian_product(axes):
        total += 1
        point = {name: float(value) for name, value in zip(names, coords, strict=True)}
        is_covered = False
        try:
            result = engine.evaluate(point, include_trace=True)
            if result.trace is not None and any(
                rule.firing_strength > 0.0 for rule in result.trace.rules
            ):
                is_covered = True
        except FuzzyEvaluationError:
            is_covered = False

        if is_covered:
            covered += 1
        elif len(uncovered_samples) < max_examples:
            uncovered_samples.append(point)

    uncovered = total - covered
    coverage_percent = (100.0 * covered / total) if total > 0 else 0.0
    return CoverageAuditResult(
        total_points=total,
        covered_points=covered,
        uncovered_points=uncovered,
        coverage_percent=coverage_percent,
        requested_samples_per_input=samples_per_input,
        effective_samples_per_input=effective,
        uncovered_samples=tuple(uncovered_samples),
    )
