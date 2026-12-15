"""Realización de plantas lineales mediante python-control."""

from __future__ import annotations

import math

import control
import numpy as np

from labvirtual.domain.control import (
    ControlValidationError,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
    validate_state_space_model,
    validate_transfer_function_plant,
)


def _matrix_tuple(matrix: np.ndarray, *, name: str) -> tuple[tuple[float, ...], ...]:
    array = np.asarray(matrix, dtype=np.float64)
    if array.ndim != 2:
        raise ControlValidationError(
            f"La matriz {name} de python-control no es bidimensional.",
            code="planta_invalida",
        )
    rows: list[tuple[float, ...]] = []
    for row in array:
        values = tuple(float(value) for value in row)
        if not all(math.isfinite(value) for value in values):
            raise ControlValidationError(
                f"La matriz {name} contiene valores no finitos.",
                code="planta_invalida",
            )
        rows.append(values)
    return tuple(rows)


def realize_plant(plant: TransferFunctionPlant | StateSpaceModel) -> StateSpaceModel:
    """Convierte una función de transferencia a espacio de estados o valida un modelo."""

    if isinstance(plant, StateSpaceModel):
        validate_state_space_model(plant)
        return plant
    if not isinstance(plant, TransferFunctionPlant):
        raise ControlValidationError(
            "La planta debe ser TransferFunctionPlant o StateSpaceModel.",
            code="planta_invalida",
        )
    validate_transfer_function_plant(plant)
    numerator = list(plant.numerator)
    denominator = list(plant.denominator)
    try:
        if plant.time_domain is TimeDomain.CONTINUOUS:
            system = control.tf2ss(numerator, denominator)
        else:
            transfer = control.tf(numerator, denominator, dt=plant.sample_time)
            system = control.ss(transfer)
    except Exception as exc:
        raise ControlValidationError(
            f"No se pudo convertir la función de transferencia: {exc}",
            code="planta_invalida",
            context={"time_domain": plant.time_domain.value},
        ) from exc
    return StateSpaceModel(
        A=_matrix_tuple(system.A, name="A"),
        B=_matrix_tuple(system.B, name="B"),
        C=_matrix_tuple(system.C, name="C"),
        D=_matrix_tuple(system.D, name="D"),
        time_domain=plant.time_domain,
        sample_time=plant.sample_time,
        delay_samples=plant.delay_samples,
    )
