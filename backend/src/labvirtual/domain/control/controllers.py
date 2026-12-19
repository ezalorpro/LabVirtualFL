"""Controladores y bloques de control que consumen señales de error."""

from __future__ import annotations

import math
from collections.abc import Mapping
from numbers import Real
from typing import Protocol, runtime_checkable

from ..fuzzy import FuzzyEngine
from .errors import ControlError, ControlValidationError


@runtime_checkable
class Controller(Protocol):
    """Bloque de control con estado propio, reseteable y sin estado global."""

    @property
    def engine_versions(self) -> tuple[tuple[str, str], ...]: ...

    def reset(self) -> None: ...

    def compute(self, signals: Mapping[str, float], dt: float) -> float: ...


def _finite(value: object, *, name: str, code: str = "valor_invalido") -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ControlValidationError(
            f"{name} debe ser un número.",
            code=code,
            context={"name": name, "value": value},
        )
    result = float(value)
    if not math.isfinite(result):
        raise ControlValidationError(
            f"{name} debe ser finito.",
            code=code,
            context={"name": name, "value": value},
        )
    return result


def _signal(signals: Mapping[str, float], name: str) -> float:
    if name not in signals:
        raise ControlValidationError(
            f"Falta la señal '{name}' para el controlador.",
            code="senal_faltante",
            context={"signal": name},
        )
    return _finite(signals[name], name=f"señal '{name}'", code="senal_invalida")


class PidController:
    """PID clásico discreto con límites de salida y anti-windup condicional.

    La derivada se calcula sobre el error y el integrador usa suma rectangular
    con el ``dt`` indicado en cada muestra. En la primera muestra (``dt == 0``)
    no se integra ni se deriva. Si la salida satura en la dirección del error,
    el integrador no acumula ese paso.
    """

    def __init__(
        self,
        *,
        kp: float = 0.0,
        ki: float = 0.0,
        kd: float = 0.0,
        output_min: float | None = None,
        output_max: float | None = None,
    ) -> None:
        self.kp = _finite(kp, name="kp")
        self.ki = _finite(ki, name="ki")
        self.kd = _finite(kd, name="kd")
        if output_min is not None:
            output_min = _finite(output_min, name="output_min")
        if output_max is not None:
            output_max = _finite(output_max, name="output_max")
        if output_min is not None and output_max is not None and output_min > output_max:
            raise ControlValidationError(
                "output_min no puede ser mayor que output_max.",
                code="limites_invalidos",
                context={"output_min": output_min, "output_max": output_max},
            )
        self.output_min = output_min
        self.output_max = output_max
        self._integral = 0.0
        self._previous_error: float | None = None

    @property
    def engine_versions(self) -> tuple[tuple[str, str], ...]:
        return ()

    def reset(self) -> None:
        self._integral = 0.0
        self._previous_error = None

    def compute(self, signals: Mapping[str, float], dt: float) -> float:
        error = _signal(signals, "error")
        interval = _finite(dt, name="dt", code="tiempo_invalido")
        if interval < 0.0:
            raise ControlValidationError(
                "dt no puede ser negativo.",
                code="tiempo_invalido",
                context={"dt": dt},
            )

        candidate_integral = self._integral
        derivative = 0.0
        if interval > 0.0:
            candidate_integral += error * interval
            if self._previous_error is not None:
                derivative = self.kd * (error - self._previous_error) / interval

        proportional = self.kp * error
        integral_term = self.ki * candidate_integral
        unsaturated = proportional + integral_term + derivative
        saturated_high = self.output_max is not None and unsaturated > self.output_max
        saturated_low = self.output_min is not None and unsaturated < self.output_min
        integral_push = self.ki * error
        pushes_high = saturated_high and integral_push > 0.0
        pushes_low = saturated_low and integral_push < 0.0

        if pushes_high or pushes_low:
            integral_term = self.ki * self._integral
            unsaturated = proportional + integral_term + derivative
        else:
            self._integral = candidate_integral

        output = unsaturated
        if self.output_max is not None:
            output = min(output, self.output_max)
        if self.output_min is not None:
            output = max(output, self.output_min)
        if not math.isfinite(output):
            raise ControlError(
                "El controlador PID produjo una salida no finita.",
                code="control_no_finito",
            )
        self._previous_error = error
        return float(output)


class FuzzyController:
    """Adaptador de un motor difuso al contrato común de controlador."""

    def __init__(
        self,
        engine: FuzzyEngine,
        *,
        input_map: Mapping[str, str],
        output_variable: str,
    ) -> None:
        if not hasattr(engine, "evaluate") or not hasattr(engine, "semantics_version"):
            raise ControlValidationError(
                "El motor difuso no cumple el contrato FuzzyEngine.",
                code="motor_invalido",
            )
        if not input_map:
            raise ControlValidationError(
                "input_map debe relacionar al menos una entrada del motor.",
                code="controlador_invalido",
            )
        validated: dict[str, str] = {}
        for fuzzy_input, signal_name in input_map.items():
            if not isinstance(fuzzy_input, str) or not fuzzy_input.strip():
                raise ControlValidationError(
                    "Los nombres de entrada del motor deben ser texto no vacío.",
                    code="controlador_invalido",
                )
            if not isinstance(signal_name, str) or not signal_name.strip():
                raise ControlValidationError(
                    "Los nombres de señal deben ser texto no vacío.",
                    code="controlador_invalido",
                )
            validated[fuzzy_input] = signal_name
        if not isinstance(output_variable, str) or not output_variable.strip():
            raise ControlValidationError(
                "output_variable debe ser texto no vacío.",
                code="controlador_invalido",
            )
        self.engine = engine
        self._input_map = tuple(validated.items())
        self._output_variable = output_variable

    @property
    def engine_versions(self) -> tuple[tuple[str, str], ...]:
        return ((self.engine.inference_type.value, self.engine.semantics_version),)

    def reset(self) -> None:
        return None

    def compute(self, signals: Mapping[str, float], dt: float) -> float:
        _finite(dt, name="dt", code="tiempo_invalido")
        inputs = {
            fuzzy_input: _signal(signals, signal_name)
            for fuzzy_input, signal_name in self._input_map
        }
        result = self.engine.evaluate(inputs)
        if self._output_variable not in result.outputs:
            raise ControlValidationError(
                f"El motor difuso no declara la salida '{self._output_variable}'.",
                code="salida_control_inexistente",
                context={"output": self._output_variable},
            )
        return float(result.outputs[self._output_variable])


class OpenLoopController:
    """Aplica la referencia como entrada de planta para análisis en lazo abierto."""

    @property
    def engine_versions(self) -> tuple[tuple[str, str], ...]:
        return ()

    def reset(self) -> None:
        return None

    def compute(self, signals: Mapping[str, float], dt: float) -> float:
        _finite(dt, name="dt", code="tiempo_invalido")
        return _signal(signals, "reference")
