"""Definiciones lineales de planta y su realización en espacio de estados."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from numbers import Real

from .errors import ControlValidationError


class TimeDomain(StrEnum):
    """Dominio temporal de una planta."""

    CONTINUOUS = "continuous"
    DISCRETE = "discrete"


def _finite_number(value: object, *, code: str, message: str, **context: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ControlValidationError(message, code=code, context={"value": value, **context})
    result = float(value)
    if not math.isfinite(result):
        raise ControlValidationError(message, code=code, context={"value": value, **context})
    return result


def _vector(values: object, *, name: str) -> tuple[float, ...]:
    if not isinstance(values, (tuple, list)):
        raise ControlValidationError(
            f"{name} debe ser una secuencia de números.",
            code="planta_invalida",
            context={"field": name},
        )
    return tuple(
        _finite_number(
            value,
            code="planta_invalida",
            message=f"{name} contiene un valor no numérico o no finito.",
            field=name,
        )
        for value in values
    )


def _matrix(values: object, *, name: str) -> tuple[tuple[float, ...], ...]:
    if not isinstance(values, (tuple, list)) or not values:
        raise ControlValidationError(
            f"{name} debe ser una matriz no vacía.",
            code="planta_invalida",
            context={"field": name},
        )
    rows: list[tuple[float, ...]] = []
    width: int | None = None
    for row in values:
        if not isinstance(row, (tuple, list)) or not row:
            raise ControlValidationError(
                f"Las filas de {name} deben ser secuencias no vacías.",
                code="planta_invalida",
                context={"field": name},
            )
        parsed = _vector(row, name=name)
        if width is None:
            width = len(parsed)
        if len(parsed) != width:
            raise ControlValidationError(
                f"Las filas de {name} deben tener la misma longitud.",
                code="planta_invalida",
                context={"field": name},
            )
        rows.append(parsed)
    return tuple(rows)


def _validate_time_domain(
    time_domain: object,
    sample_time: object,
    delay_samples: object,
) -> tuple[TimeDomain, float | None, int]:
    if not isinstance(time_domain, TimeDomain):
        raise ControlValidationError(
            f"Dominio temporal desconocido: {time_domain!r}.",
            code="dominio_temporal_desconocido",
            context={"time_domain": time_domain},
        )
    if isinstance(delay_samples, bool) or not isinstance(delay_samples, int) or delay_samples < 0:
        raise ControlValidationError(
            "El retardo debe ser un entero de muestras mayor o igual que cero.",
            code="retardo_invalido",
            context={"delay_samples": delay_samples},
        )
    if time_domain is TimeDomain.DISCRETE:
        if sample_time is None:
            raise ControlValidationError(
                "Una planta discreta requiere sample_time.",
                code="tiempo_muestreo_invalido",
            )
        sample = _finite_number(
            sample_time,
            code="tiempo_muestreo_invalido",
            message="sample_time debe ser un número finito y positivo.",
        )
        if sample <= 0.0:
            raise ControlValidationError(
                "sample_time debe ser positivo.",
                code="tiempo_muestreo_invalido",
                context={"sample_time": sample_time},
            )
        return time_domain, sample, delay_samples
    if sample_time is not None:
        raise ControlValidationError(
            "Una planta continua no debe declarar sample_time.",
            code="tiempo_muestreo_invalido",
            context={"sample_time": sample_time},
        )
    return time_domain, None, delay_samples


@dataclass(frozen=True)
class TransferFunctionPlant:
    """Función de transferencia de una planta, continua o discreta.

    Los coeficientes se ordenan del grado mayor al menor, como en
    ``python-control`` y en la literatura de control. Una planta continua no
    declara ``sample_time``; una discreta lo requiere.
    """

    numerator: tuple[float, ...]
    denominator: tuple[float, ...]
    time_domain: TimeDomain
    sample_time: float | None = None
    delay_samples: int = 0

    def __post_init__(self) -> None:
        numerator = _vector(self.numerator, name="numerator")
        denominator = _vector(self.denominator, name="denominator")
        object.__setattr__(self, "numerator", numerator)
        object.__setattr__(self, "denominator", denominator)
        validate_transfer_function_plant(self)


@dataclass(frozen=True)
class StateSpaceModel:
    """Realización lineal inmutable en espacio de estados."""

    A: tuple[tuple[float, ...], ...]
    B: tuple[tuple[float, ...], ...]
    C: tuple[tuple[float, ...], ...]
    D: tuple[tuple[float, ...], ...]
    time_domain: TimeDomain
    sample_time: float | None = None
    delay_samples: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "A", _matrix(self.A, name="A"))
        object.__setattr__(self, "B", _matrix(self.B, name="B"))
        object.__setattr__(self, "C", _matrix(self.C, name="C"))
        object.__setattr__(self, "D", _matrix(self.D, name="D"))
        validate_state_space_model(self)

    @property
    def state_count(self) -> int:
        return len(self.A)

    @property
    def input_count(self) -> int:
        return len(self.B[0])

    @property
    def output_count(self) -> int:
        return len(self.C)


def validate_transfer_function_plant(plant: object) -> None:
    """Valida una planta definida por función de transferencia."""

    if not isinstance(plant, TransferFunctionPlant):
        raise ControlValidationError(
            "La planta no es una TransferFunctionPlant.",
            code="planta_invalida",
        )
    numerator = _vector(plant.numerator, name="numerator")
    denominator = _vector(plant.denominator, name="denominator")
    if not numerator:
        raise ControlValidationError(
            "El numerador de la función de transferencia no puede estar vacío.",
            code="planta_invalida",
        )
    if not denominator:
        raise ControlValidationError(
            "El denominador de la función de transferencia no puede estar vacío.",
            code="planta_invalida",
        )
    if denominator[0] == 0.0:
        raise ControlValidationError(
            "El coeficiente de mayor grado del denominador no puede ser cero.",
            code="planta_invalida",
        )
    if len(numerator) > len(denominator):
        raise ControlValidationError(
            "Solo se admiten funciones de transferencia propias (grado numerador <= denominador).",
            code="planta_impropia",
        )
    _validate_time_domain(plant.time_domain, plant.sample_time, plant.delay_samples)


def validate_state_space_model(model: object) -> None:
    """Valida una realización en espacio de estados."""

    if not isinstance(model, StateSpaceModel):
        raise ControlValidationError(
            "El modelo no es un StateSpaceModel.",
            code="planta_invalida",
        )
    A = _matrix(model.A, name="A")
    B = _matrix(model.B, name="B")
    C = _matrix(model.C, name="C")
    D = _matrix(model.D, name="D")
    states = len(A)
    if any(len(row) != states for row in A):
        raise ControlValidationError(
            "La matriz A debe ser cuadrada.",
            code="planta_invalida",
        )
    if len(B) != states:
        raise ControlValidationError(
            "La matriz B debe tener el mismo número de filas que A.",
            code="planta_invalida",
        )
    inputs = len(B[0])
    if len(C[0]) != states:
        raise ControlValidationError(
            "La matriz C debe tener el mismo número de columnas que A.",
            code="planta_invalida",
        )
    if len(D) != len(C) or len(D[0]) != inputs:
        raise ControlValidationError(
            "La matriz D debe tener dimensión (salidas x entradas).",
            code="planta_invalida",
        )
    _validate_time_domain(model.time_domain, model.sample_time, model.delay_samples)


def state_space_from_sequences(
    A: Sequence[Sequence[float]],
    B: Sequence[Sequence[float]],
    C: Sequence[Sequence[float]],
    D: Sequence[Sequence[float]],
    *,
    time_domain: TimeDomain,
    sample_time: float | None = None,
    delay_samples: int = 0,
) -> StateSpaceModel:
    """Crea un modelo inmutable a partir de secuencias numéricas."""

    return StateSpaceModel(
        A=tuple(tuple(float(value) for value in row) for row in A),
        B=tuple(tuple(float(value) for value in row) for row in B),
        C=tuple(tuple(float(value) for value in row) for row in C),
        D=tuple(tuple(float(value) for value in row) for row in D),
        time_domain=time_domain,
        sample_time=sample_time,
        delay_samples=delay_samples,
    )
