"""Acondicionamiento de señales y controladores híbridos por composición de bloques."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Real
from typing import Any

from ..fuzzy import FuzzyEngine
from .controllers import PidController
from .errors import ControlError, ControlValidationError

SIGNAL_SOURCES = ("error", "reference", "output", "plant_output", "measured_output")
HYBRID_BLOCK_TYPES = (
    "pid",
    "fuzzy",
    "gain",
    "saturation",
    "filter",
    "integrator",
    "derivative",
    "sum",
    "multiply",
)


def _finite(value: object, *, name: str, code: str = "controlador_invalido") -> float:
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


def _optional_finite(
    value: object,
    *,
    name: str,
    code: str = "controlador_invalido",
) -> float | None:
    if value is None:
        return None
    return _finite(value, name=name, code=code)


def _required_number(
    definition: Mapping[str, Any],
    field: str,
    *,
    block_id: str,
    default: float | None = None,
) -> float:
    if field not in definition and default is None:
        raise ControlValidationError(
            f"El bloque '{block_id}' requiere el campo '{field}'.",
            code="controlador_invalido",
            context={"block": block_id, "field": field},
        )
    raw = definition.get(field, default)
    return _finite(raw, name=f"{block_id}.{field}")


def _text(
    definition: Mapping[str, Any],
    field: str,
    *,
    block_id: str,
    default: str | None = None,
) -> str:
    raw = definition.get(field, default)
    if not isinstance(raw, str) or not raw.strip():
        raise ControlValidationError(
            f"El bloque '{block_id}' requiere el campo '{field}' como texto no vacío.",
            code="controlador_invalido",
            context={"block": block_id, "field": field},
        )
    return raw.strip()


def _source_reference(
    raw: object,
    *,
    block_id: str,
    field: str,
) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ControlValidationError(
            f"El bloque '{block_id}' requiere una fuente en '{field}'.",
            code="controlador_invalido",
            context={"block": block_id, "field": field},
        )
    return raw.strip()


class SignalConditioner:
    """Acondiciona una señal con ganancia, sesgo, filtro de primer orden y saturación.

    El orden es: ganancia y sesgo, filtro exponencial de primer orden y recorte
    a los límites. Con ``dt == 0`` el filtro se inicializa en el valor actual.
    """

    def __init__(
        self,
        *,
        gain: float = 1.0,
        bias: float = 0.0,
        minimum: float | None = None,
        maximum: float | None = None,
        filter_time_constant: float | None = None,
    ) -> None:
        self.gain = _finite(gain, name="gain")
        self.bias = _finite(bias, name="bias")
        self.minimum = _optional_finite(minimum, name="minimum")
        self.maximum = _optional_finite(maximum, name="maximum")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ControlValidationError(
                "El mínimo de saturación no puede superar al máximo.",
                code="limites_invalidos",
                context={"minimum": minimum, "maximum": maximum},
            )
        if filter_time_constant is not None:
            tau = _finite(filter_time_constant, name="filter_time_constant")
            if tau <= 0.0:
                raise ControlValidationError(
                    "La constante de tiempo del filtro debe ser positiva.",
                    code="controlador_invalido",
                    context={"filter_time_constant": filter_time_constant},
                )
            self.filter_time_constant: float | None = tau
        else:
            self.filter_time_constant = None
        self._filtered: float | None = None

    def reset(self) -> None:
        self._filtered = None

    def apply(self, value: float, dt: float) -> float:
        raw = _finite(value, name="señal", code="senal_invalida")
        interval = _finite(dt, name="dt", code="tiempo_invalido")
        if interval < 0.0:
            raise ControlValidationError(
                "dt no puede ser negativo.",
                code="tiempo_invalido",
                context={"dt": dt},
            )
        transformed = raw * self.gain + self.bias
        if self.filter_time_constant is not None:
            if self._filtered is None or interval == 0.0:
                self._filtered = transformed
            else:
                alpha = math.exp(-interval / self.filter_time_constant)
                self._filtered = alpha * self._filtered + (1.0 - alpha) * transformed
            transformed = self._filtered
        if self.minimum is not None:
            transformed = max(transformed, self.minimum)
        if self.maximum is not None:
            transformed = min(transformed, self.maximum)
        if not math.isfinite(transformed):
            raise ControlError(
                "El acondicionador de señal produjo un valor no finito.",
                code="control_no_finito",
            )
        return float(transformed)


def _source_value(values: Mapping[str, float], source: str, *, block_id: str) -> float:
    if source not in values:
        raise ControlValidationError(
            f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
            code="fuente_bloque_inexistente",
            context={"block": block_id, "source": source},
        )
    return values[source]


class _RuntimeBlock:
    block_id: str

    def reset(self) -> None:  # pragma: no cover - bloques sin estado
        return None

    def compute(self, values: Mapping[str, float], dt: float) -> float:  # pragma: no cover
        raise NotImplementedError


class _PidBlock(_RuntimeBlock):
    def __init__(
        self,
        block_id: str,
        *,
        source: str,
        kp: float,
        ki: float,
        kd: float,
        output_min: float | None,
        output_max: float | None,
    ) -> None:
        self.block_id = block_id
        self._source = source
        self._controller = PidController(
            kp=kp,
            ki=ki,
            kd=kd,
            output_min=output_min,
            output_max=output_max,
        )

    def reset(self) -> None:
        self._controller.reset()

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        error = _source_value(values, self._source, block_id=self.block_id)
        return self._controller.compute({"error": error}, dt)


class _FuzzyBlock(_RuntimeBlock):
    def __init__(
        self,
        block_id: str,
        *,
        engine: FuzzyEngine,
        input_map: tuple[tuple[str, str], ...],
        output_variable: str,
    ) -> None:
        self.block_id = block_id
        self._engine = engine
        self._input_map = input_map
        self._output_variable = output_variable

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        _finite(dt, name="dt", code="tiempo_invalido")
        inputs = {
            fuzzy_input: _source_value(values, source, block_id=self.block_id)
            for fuzzy_input, source in self._input_map
        }
        result = self._engine.evaluate(inputs)
        if self._output_variable not in result.outputs:
            raise ControlValidationError(
                f"El bloque difuso '{self.block_id}' no declara la salida "
                f"'{self._output_variable}'.",
                code="salida_control_inexistente",
                context={"block": self.block_id, "output": self._output_variable},
            )
        return float(result.outputs[self._output_variable])


class _GainBlock(_RuntimeBlock):
    def __init__(self, block_id: str, *, source: str, gain: float, bias: float) -> None:
        self.block_id = block_id
        self._source = source
        self._gain = gain
        self._bias = bias

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        return _source_value(values, self._source, block_id=self.block_id) * self._gain + self._bias


class _SaturationBlock(_RuntimeBlock):
    def __init__(
        self,
        block_id: str,
        *,
        source: str,
        minimum: float,
        maximum: float,
    ) -> None:
        if minimum > maximum:
            raise ControlValidationError(
                f"El bloque de saturación '{block_id}' tiene límites invertidos.",
                code="limites_invalidos",
                context={"block": block_id},
            )
        self.block_id = block_id
        self._source = source
        self._minimum = minimum
        self._maximum = maximum

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        value = _source_value(values, self._source, block_id=self.block_id)
        return min(max(value, self._minimum), self._maximum)


class _FilterBlock(_RuntimeBlock):
    def __init__(
        self,
        block_id: str,
        *,
        source: str,
        time_constant: float,
        gain: float,
    ) -> None:
        if time_constant <= 0.0:
            raise ControlValidationError(
                f"El filtro '{block_id}' requiere una constante de tiempo positiva.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        self.block_id = block_id
        self._source = source
        self._time_constant = time_constant
        self._gain = gain
        self._filtered: float | None = None

    def reset(self) -> None:
        self._filtered = None

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        interval = _finite(dt, name="dt", code="tiempo_invalido")
        if interval < 0.0:
            raise ControlValidationError("dt no puede ser negativo.", code="tiempo_invalido")
        value = _source_value(values, self._source, block_id=self.block_id) * self._gain
        if self._filtered is None or interval == 0.0:
            self._filtered = value
        else:
            alpha = math.exp(-interval / self._time_constant)
            self._filtered = alpha * self._filtered + (1.0 - alpha) * value
        return float(self._filtered)


class _IntegratorBlock(_RuntimeBlock):
    def __init__(self, block_id: str, *, source: str, gain: float) -> None:
        self.block_id = block_id
        self._source = source
        self._gain = gain
        self._integral = 0.0

    def reset(self) -> None:
        self._integral = 0.0

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        interval = _finite(dt, name="dt", code="tiempo_invalido")
        if interval < 0.0:
            raise ControlValidationError("dt no puede ser negativo.", code="tiempo_invalido")
        value = _source_value(values, self._source, block_id=self.block_id)
        self._integral += value * interval
        return self._integral * self._gain


class _DerivativeBlock(_RuntimeBlock):
    def __init__(
        self,
        block_id: str,
        *,
        source: str,
        gain: float,
        filter_time_constant: float | None,
    ) -> None:
        if filter_time_constant is not None and filter_time_constant <= 0.0:
            raise ControlValidationError(
                f"El bloque derivativo '{block_id}' requiere un filtro positivo.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        self.block_id = block_id
        self._source = source
        self._gain = gain
        self._filter_time_constant = filter_time_constant
        self._previous: float | None = None
        self._filtered = 0.0

    def reset(self) -> None:
        self._previous = None
        self._filtered = 0.0

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        interval = _finite(dt, name="dt", code="tiempo_invalido")
        if interval < 0.0:
            raise ControlValidationError("dt no puede ser negativo.", code="tiempo_invalido")
        value = _source_value(values, self._source, block_id=self.block_id)
        if self._previous is None or interval == 0.0:
            self._previous = value
            return 0.0 if self._previous is None else self._filtered * self._gain
        derivative = (value - self._previous) / interval
        self._previous = value
        if self._filter_time_constant is not None:
            alpha = math.exp(-interval / self._filter_time_constant)
            self._filtered = alpha * self._filtered + (1.0 - alpha) * derivative
        else:
            self._filtered = derivative
        return self._filtered * self._gain


class _SumBlock(_RuntimeBlock):
    def __init__(self, block_id: str, *, terms: tuple[tuple[str, float], ...]) -> None:
        self.block_id = block_id
        self._terms = terms

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        return float(
            sum(
                _source_value(values, source, block_id=self.block_id) * weight
                for source, weight in self._terms
            )
        )


class _MultiplyBlock(_RuntimeBlock):
    def __init__(
        self,
        block_id: str,
        *,
        left: str,
        right: str,
        gain: float,
    ) -> None:
        self.block_id = block_id
        self._left = left
        self._right = right
        self._gain = gain

    def compute(self, values: Mapping[str, float], dt: float) -> float:
        left = _source_value(values, self._left, block_id=self.block_id)
        right = _source_value(values, self._right, block_id=self.block_id)
        return left * right * self._gain


class CompositeController:
    """Controlador híbrido que evalúa bloques en el orden declarado."""

    def __init__(
        self,
        blocks: tuple[_RuntimeBlock, ...],
        *,
        output_block: str,
        engines: tuple[FuzzyEngine, ...] = (),
    ) -> None:
        if not blocks:
            raise ControlValidationError(
                "Un controlador híbrido requiere al menos un bloque.",
                code="controlador_invalido",
            )
        self._blocks = blocks
        self._output_block = output_block
        self._engines = engines

    @property
    def engine_versions(self) -> tuple[tuple[str, str], ...]:
        versions: list[tuple[str, str]] = []
        for engine in self._engines:
            pair = (engine.inference_type.value, engine.semantics_version)
            if pair not in versions:
                versions.append(pair)
        return tuple(versions)

    def reset(self) -> None:
        for block in self._blocks:
            block.reset()

    def compute(self, signals: Mapping[str, float], dt: float) -> float:
        interval = _finite(dt, name="dt", code="tiempo_invalido")
        values: dict[str, float] = {}
        for name in SIGNAL_SOURCES:
            if name in signals:
                values[name] = _finite(signals[name], name=f"señal '{name}'", code="senal_invalida")
        for block in self._blocks:
            output = block.compute(values, interval)
            if not math.isfinite(output):
                raise ControlError(
                    f"El bloque '{block.block_id}' produjo una salida no finita.",
                    code="control_no_finito",
                    context={"block": block.block_id},
                )
            values[block.block_id] = float(output)
        if self._output_block not in values:
            raise ControlValidationError(
                f"La salida del controlador híbrido '{self._output_block}' no existe.",
                code="controlador_invalido",
            )
        return float(values[self._output_block])


def _parse_sum_terms(
    raw: object,
    *,
    block_id: str,
    available: set[str],
) -> tuple[tuple[str, float], ...]:
    if not isinstance(raw, list) or not raw:
        raise ControlValidationError(
            f"El bloque 'sum' '{block_id}' requiere una lista 'inputs' no vacía.",
            code="controlador_invalido",
            context={"block": block_id},
        )
    terms: list[tuple[str, float]] = []
    for index, item in enumerate(raw):
        if isinstance(item, str):
            source = item.strip()
            weight = 1.0
        elif isinstance(item, Mapping):
            source = _source_reference(
                item.get("source"),
                block_id=block_id,
                field=f"inputs[{index}].source",
            )
            weight = _finite(item.get("weight", 1.0), name=f"{block_id}.inputs[{index}].weight")
        else:
            raise ControlValidationError(
                f"El bloque 'sum' '{block_id}' tiene una entrada inválida.",
                code="controlador_invalido",
                context={"block": block_id, "index": index},
            )
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        terms.append((source, weight))
    return tuple(terms)


def _parse_block(
    raw: object,
    *,
    available: set[str],
    fuzzy_engines: Mapping[str, FuzzyEngine],
) -> tuple[_RuntimeBlock, tuple[FuzzyEngine, ...]]:
    if not isinstance(raw, Mapping):
        raise ControlValidationError(
            "Cada bloque del controlador híbrido debe ser un objeto.",
            code="controlador_invalido",
        )
    block_id = _text(raw, "id", block_id="bloque")
    if block_id in available:
        raise ControlValidationError(
            f"El identificador de bloque '{block_id}' está duplicado o reservado.",
            code="bloque_duplicado",
            context={"block": block_id},
        )
    kind = _text(raw, "type", block_id=block_id).lower()
    if kind not in HYBRID_BLOCK_TYPES:
        raise ControlValidationError(
            f"Tipo de bloque híbrido desconocido: {kind!r}.",
            code="tipo_bloque_desconocido",
            context={"block": block_id, "type": kind},
        )
    engines: tuple[FuzzyEngine, ...] = ()
    if kind == "pid":
        source = _source_reference(raw.get("input", "error"), block_id=block_id, field="input")
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        block: _RuntimeBlock = _PidBlock(
            block_id,
            source=source,
            kp=_required_number(raw, "kp", block_id=block_id, default=0.0),
            ki=_required_number(raw, "ki", block_id=block_id, default=0.0),
            kd=_required_number(raw, "kd", block_id=block_id, default=0.0),
            output_min=_optional_finite(raw.get("output_min"), name=f"{block_id}.output_min"),
            output_max=_optional_finite(raw.get("output_max"), name=f"{block_id}.output_max"),
        )
    elif kind == "fuzzy":
        if block_id not in fuzzy_engines:
            raise ControlValidationError(
                f"El bloque difuso '{block_id}' no tiene un sistema difuso resuelto.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        raw_map = raw.get("input_map")
        if not isinstance(raw_map, Mapping) or not raw_map:
            raise ControlValidationError(
                f"El bloque difuso '{block_id}' requiere input_map.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        input_map: list[tuple[str, str]] = []
        for fuzzy_input, source_raw in raw_map.items():
            if not isinstance(fuzzy_input, str) or not fuzzy_input.strip():
                raise ControlValidationError(
                    f"El bloque difuso '{block_id}' tiene una entrada sin nombre.",
                    code="controlador_invalido",
                    context={"block": block_id},
                )
            source = _source_reference(
                source_raw,
                block_id=block_id,
                field=f"input_map.{fuzzy_input}",
            )
            if source not in available:
                raise ControlValidationError(
                    f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                    code="fuente_bloque_inexistente",
                    context={"block": block_id, "source": source},
                )
            input_map.append((fuzzy_input.strip(), source))
        output_variable = _text(raw, "output_variable", block_id=block_id)
        engine = fuzzy_engines[block_id]
        engines = (engine,)
        block = _FuzzyBlock(
            block_id,
            engine=engine,
            input_map=tuple(input_map),
            output_variable=output_variable,
        )
    elif kind == "gain":
        source = _source_reference(raw.get("input"), block_id=block_id, field="input")
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        block = _GainBlock(
            block_id,
            source=source,
            gain=_required_number(raw, "gain", block_id=block_id),
            bias=_required_number(raw, "bias", block_id=block_id, default=0.0),
        )
    elif kind == "saturation":
        source = _source_reference(raw.get("input"), block_id=block_id, field="input")
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        block = _SaturationBlock(
            block_id,
            source=source,
            minimum=_required_number(raw, "minimum", block_id=block_id),
            maximum=_required_number(raw, "maximum", block_id=block_id),
        )
    elif kind == "filter":
        source = _source_reference(raw.get("input"), block_id=block_id, field="input")
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        block = _FilterBlock(
            block_id,
            source=source,
            time_constant=_required_number(raw, "time_constant", block_id=block_id),
            gain=_required_number(raw, "gain", block_id=block_id, default=1.0),
        )
    elif kind == "integrator":
        source = _source_reference(raw.get("input"), block_id=block_id, field="input")
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        block = _IntegratorBlock(
            block_id,
            source=source,
            gain=_required_number(raw, "gain", block_id=block_id, default=1.0),
        )
    elif kind == "derivative":
        source = _source_reference(raw.get("input"), block_id=block_id, field="input")
        if source not in available:
            raise ControlValidationError(
                f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                code="fuente_bloque_inexistente",
                context={"block": block_id, "source": source},
            )
        filter_tau = _optional_finite(
            raw.get("filter_time_constant"),
            name=f"{block_id}.filter_time_constant",
        )
        if filter_tau is not None and filter_tau <= 0.0:
            raise ControlValidationError(
                f"El filtro derivativo del bloque '{block_id}' debe ser positivo.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        block = _DerivativeBlock(
            block_id,
            source=source,
            gain=_required_number(raw, "gain", block_id=block_id, default=1.0),
            filter_time_constant=filter_tau,
        )
    elif kind == "sum":
        block = _SumBlock(
            block_id,
            terms=_parse_sum_terms(raw.get("inputs"), block_id=block_id, available=available),
        )
    else:
        assert kind == "multiply"
        left = _source_reference(raw.get("left"), block_id=block_id, field="left")
        right = _source_reference(raw.get("right"), block_id=block_id, field="right")
        for name, source in (("left", left), ("right", right)):
            if source not in available:
                raise ControlValidationError(
                    f"El bloque '{block_id}' referencia una fuente inexistente: {source!r}.",
                    code="fuente_bloque_inexistente",
                    context={"block": block_id, "source": source, "field": name},
                )
        block = _MultiplyBlock(
            block_id,
            left=left,
            right=right,
            gain=_required_number(raw, "gain", block_id=block_id, default=1.0),
        )
    return block, engines


def build_composite_controller(
    definition: Mapping[str, Any],
    *,
    fuzzy_engines: Mapping[str, FuzzyEngine] | None = None,
) -> CompositeController:
    """Construye y valida un controlador híbrido desde su definición JSON."""

    if not isinstance(definition, Mapping):
        raise ControlValidationError(
            "La definición de un controlador híbrido debe ser un objeto.",
            code="controlador_invalido",
        )
    raw_blocks = definition.get("blocks")
    if not isinstance(raw_blocks, list) or not raw_blocks:
        raise ControlValidationError(
            "La definición híbrida requiere una lista 'blocks' no vacía.",
            code="controlador_invalido",
        )
    engines_map = fuzzy_engines or {}
    available: set[str] = set(SIGNAL_SOURCES) | {"measured_output"}
    blocks: list[_RuntimeBlock] = []
    engines: list[FuzzyEngine] = []
    for raw_block in raw_blocks:
        block, block_engines = _parse_block(
            raw_block,
            available=available,
            fuzzy_engines=engines_map,
        )
        blocks.append(block)
        available.add(block.block_id)
        for engine in block_engines:
            if engine not in engines:
                engines.append(engine)
    output_block = _text(definition, "output", block_id="híbrido")
    if output_block not in {block.block_id for block in blocks}:
        raise ControlValidationError(
            f"La salida del controlador híbrido '{output_block}' no existe.",
            code="controlador_invalido",
            context={"output": output_block},
        )
    return CompositeController(
        tuple(blocks),
        output_block=output_block,
        engines=tuple(engines),
    )


@dataclass(frozen=True)
class PlantBlockDefinition:
    """Definición serializable de un acondicionador de señal."""

    gain: float = 1.0
    bias: float = 0.0
    minimum: float | None = None
    maximum: float | None = None
    filter_time_constant: float | None = None

    def build(self) -> SignalConditioner:
        return SignalConditioner(
            gain=self.gain,
            bias=self.bias,
            minimum=self.minimum,
            maximum=self.maximum,
            filter_time_constant=self.filter_time_constant,
        )
