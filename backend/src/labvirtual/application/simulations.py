"""Resolución validada de escenarios y serialización de instantáneas."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from labvirtual.application.fuzzy_codec import system_from_dict, system_to_dict
from labvirtual.application.models import (
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
)
from labvirtual.domain.control import (
    CompositeController,
    Controller,
    ControlValidationError,
    FuzzyController,
    PidController,
    SignalConditioner,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
    build_composite_controller,
)
from labvirtual.domain.fuzzy import build_engine
from labvirtual.domain.simulation import (
    SIMULATION_SEMANTICS_VERSION,
    DisturbanceConfig,
    NoiseConfig,
    PulseReference,
    RampReference,
    SimulationScenario,
    SimulationValidationError,
    SineReference,
    SolverOptions,
    StepReference,
    validate_scenario,
    validate_solver_options,
)

ReferenceModel = StepReference | RampReference | SineReference | PulseReference

PlantModel = TransferFunctionPlant | StateSpaceModel
PlantRealizer = Callable[[PlantModel], StateSpaceModel]
FuzzyRecordMap = Mapping[str, FuzzySystemRecord]
_SIGNAL_CONDITIONER_FIELDS = {
    "gain",
    "bias",
    "minimum",
    "maximum",
    "filter_time_constant",
}


@dataclass(frozen=True)
class ResolvedSimulation:
    engine_version: str
    solver: dict[str, Any]
    scenario: dict[str, Any]
    resolved_snapshot: dict[str, Any]


def _finite(value: object, *, name: str, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SimulationValidationError(
            f"{name} debe ser numérico.",
            code=code,
            context={"name": name},
        )
    result = float(value)
    if not math.isfinite(result):
        raise SimulationValidationError(
            f"{name} debe ser finito.",
            code=code,
            context={"name": name},
        )
    return result


def _optional_float(value: object, *, name: str) -> float | None:
    if value is None:
        return None
    return _finite(value, name=name, code="controlador_invalido")


def _plant_delays(
    record: PlantRecord,
    definition: Mapping[str, Any],
    time_domain: TimeDomain,
) -> tuple[int, float]:
    raw_samples = definition.get("delay_samples")
    raw_seconds = definition.get("delay_seconds")
    if raw_samples is None:
        delay_samples = int(record.delay) if time_domain is TimeDomain.DISCRETE else 0
    else:
        try:
            delay_samples = int(raw_samples)
        except (TypeError, ValueError) as exc:
            raise ControlValidationError(
                "La definición de planta persistida no es válida.",
                code="planta_invalida",
            ) from exc
    if raw_seconds is None:
        delay_seconds = float(record.delay) if time_domain is TimeDomain.CONTINUOUS else 0.0
    else:
        try:
            delay_seconds = float(raw_seconds)
        except (TypeError, ValueError) as exc:
            raise ControlValidationError(
                "La definición de planta persistida no es válida.",
                code="planta_invalida",
            ) from exc
    return delay_samples, delay_seconds


def _state_space_values(
    raw: Mapping[str, Any],
    *,
    error_code: str = "planta_invalida",
) -> tuple[
    tuple[tuple[float, ...], ...],
    tuple[tuple[float, ...], ...],
    tuple[tuple[float, ...], ...],
    tuple[tuple[float, ...], ...],
]:
    names = ("a", "b", "c", "d")
    parsed: list[tuple[tuple[float, ...], ...]] = []
    for name in names:
        value = raw.get(name)
        if not isinstance(value, (list, tuple)) or not value:
            raise ControlValidationError(
                f"La planta en espacio de estados requiere la matriz '{name}'.",
                code=error_code,
                context={"field": name},
            )
        rows: list[tuple[float, ...]] = []
        for row in value:
            if not isinstance(row, (list, tuple)) or not row:
                raise ControlValidationError(
                    f"La matriz '{name}' debe contener filas no vacías.",
                    code=error_code,
                    context={"field": name},
                )
            rows.append(tuple(float(item) for item in row))
        parsed.append(tuple(rows))
    return parsed[0], parsed[1], parsed[2], parsed[3]


def plant_from_record(record: PlantRecord) -> PlantModel:
    """Construye y valida la planta de dominio desde un registro persistido."""

    definition = record.definition
    try:
        time_domain = TimeDomain(record.time_domain)
    except (TypeError, ValueError) as exc:
        raise ControlValidationError(
            "La definición de planta persistida no es válida.",
            code="planta_invalida",
        ) from exc
    delay_samples, delay_seconds = _plant_delays(record, definition, time_domain)
    sample_time_raw = definition.get("sample_time")
    try:
        sample_time = float(sample_time_raw) if sample_time_raw is not None else None
    except (TypeError, ValueError) as exc:
        raise ControlValidationError(
            "La definición de planta persistida no es válida.",
            code="planta_invalida",
        ) from exc
    if record.representation == "transfer_function":
        try:
            numerator = tuple(float(value) for value in definition.get("numerator", []))
            denominator = tuple(float(value) for value in definition.get("denominator", []))
        except (TypeError, ValueError) as exc:
            raise ControlValidationError(
                "La definición de planta persistida no es válida.",
                code="planta_invalida",
            ) from exc
        return TransferFunctionPlant(
            numerator=numerator,
            denominator=denominator,
            time_domain=time_domain,
            sample_time=sample_time,
            delay_samples=delay_samples,
            delay_seconds=delay_seconds,
        )
    if record.representation == "state_space":
        try:
            a, b, c, d = _state_space_values(definition)
            return StateSpaceModel(
                A=a,
                B=b,
                C=c,
                D=d,
                time_domain=time_domain,
                sample_time=sample_time,
                delay_samples=delay_samples,
                delay_seconds=delay_seconds,
            )
        except (TypeError, ValueError) as exc:
            raise ControlValidationError(
                "La definición de planta persistida no es válida.",
                code="planta_invalida",
            ) from exc
    raise ControlValidationError(
        f"Representación de planta no soportada: {record.representation!r}.",
        code="representacion_no_soportada",
    )


def plant_snapshot(record: PlantRecord) -> dict[str, Any]:
    plant = plant_from_record(record)
    if isinstance(plant, StateSpaceModel):
        return {
            "representation": "state_space",
            "time_domain": plant.time_domain.value,
            "a": [list(row) for row in plant.A],
            "b": [list(row) for row in plant.B],
            "c": [list(row) for row in plant.C],
            "d": [list(row) for row in plant.D],
            "sample_time": plant.sample_time,
            "delay_samples": plant.delay_samples,
            "delay_seconds": plant.delay_seconds,
        }
    return {
        "representation": "transfer_function",
        "time_domain": plant.time_domain.value,
        "numerator": list(plant.numerator),
        "denominator": list(plant.denominator),
        "sample_time": plant.sample_time,
        "delay_samples": plant.delay_samples,
        "delay_seconds": plant.delay_seconds,
    }


def plant_from_snapshot(snapshot: Mapping[str, Any]) -> PlantModel:
    try:
        representation = snapshot.get("representation", "transfer_function")
        time_domain = TimeDomain(snapshot["time_domain"])
        sample_time = (
            float(snapshot["sample_time"]) if snapshot.get("sample_time") is not None else None
        )
        delay_samples = int(snapshot.get("delay_samples", 0))
        delay_seconds = float(snapshot.get("delay_seconds", 0.0))
        if representation == "transfer_function":
            return TransferFunctionPlant(
                numerator=tuple(float(value) for value in snapshot["numerator"]),
                denominator=tuple(float(value) for value in snapshot["denominator"]),
                time_domain=time_domain,
                sample_time=sample_time,
                delay_samples=delay_samples,
                delay_seconds=delay_seconds,
            )
        if representation == "state_space":
            a, b, c, d = _state_space_values(snapshot)
            return StateSpaceModel(
                A=a,
                B=b,
                C=c,
                D=d,
                time_domain=time_domain,
                sample_time=sample_time,
                delay_samples=delay_samples,
                delay_seconds=delay_seconds,
            )
        raise ControlValidationError(
            f"Representación de planta no soportada: {representation!r}.",
            code="representacion_no_soportada",
        )
    except ControlValidationError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise ControlValidationError(
            "La instantánea de planta no es válida.",
            code="planta_invalida",
        ) from exc


def signal_conditioner_from_dict(
    raw: Mapping[str, Any] | None,
) -> SignalConditioner | None:
    """Construye un acondicionador de señal desde su definición JSON."""

    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ControlValidationError(
            "La definición de un bloque de planta debe ser un objeto.",
            code="bloque_invalido",
        )
    unknown = sorted(set(raw.keys()) - _SIGNAL_CONDITIONER_FIELDS)
    if unknown:
        raise ControlValidationError(
            f"El bloque de planta contiene campos desconocidos: {', '.join(unknown)}.",
            code="bloque_invalido",
            context={"unknown": unknown},
        )
    try:
        return SignalConditioner(
            gain=_finite(raw.get("gain", 1.0), name="gain", code="bloque_invalido"),
            bias=_finite(raw.get("bias", 0.0), name="bias", code="bloque_invalido"),
            minimum=_optional_float(raw.get("minimum"), name="minimum"),
            maximum=_optional_float(raw.get("maximum"), name="maximum"),
            filter_time_constant=(
                _optional_float(
                    raw.get("filter_time_constant"),
                    name="filter_time_constant",
                )
            ),
        )
    except ControlValidationError:
        raise
    except (TypeError, ValueError) as exc:
        raise ControlValidationError(
            "La definición del bloque de planta no es válida.",
            code="bloque_invalido",
        ) from exc


def signal_conditioner_to_dict(conditioner: SignalConditioner | None) -> dict[str, Any] | None:
    if conditioner is None:
        return None
    return {
        "gain": conditioner.gain,
        "bias": conditioner.bias,
        "minimum": conditioner.minimum,
        "maximum": conditioner.maximum,
        "filter_time_constant": conditioner.filter_time_constant,
    }


def _validate_fuzzy_definition(
    definition: Mapping[str, Any],
    fuzzy_system: FuzzySystemRecord,
) -> dict[str, Any]:
    input_map = definition.get("input_map")
    if not isinstance(input_map, Mapping):
        raise ControlValidationError(
            "input_map debe ser un objeto entrada_difusa -> señal.",
            code="controlador_invalido",
        )
    output_variable = definition.get("output_variable", "control")
    if not isinstance(output_variable, str):
        raise ControlValidationError(
            "output_variable debe ser texto.",
            code="controlador_invalido",
        )
    system_inputs = {variable.name for variable in fuzzy_system.system.inputs}
    system_outputs = {output.name for output in fuzzy_system.system.outputs}
    if set(input_map.keys()) != system_inputs:
        raise ControlValidationError(
            "input_map debe declarar exactamente las entradas del sistema difuso.",
            code="controlador_invalido",
            context={
                "expected": sorted(system_inputs),
                "received": sorted(str(key) for key in input_map),
            },
        )
    if output_variable not in system_outputs:
        raise ControlValidationError(
            f"El sistema difuso no declara la salida '{output_variable}'.",
            code="salida_control_inexistente",
        )
    return {
        "input_map": {str(key): str(value) for key, value in input_map.items()},
        "output_variable": output_variable,
    }


def _build_hybrid_controller(
    definition: Mapping[str, Any],
    fuzzy_systems: Mapping[str, FuzzySystemRecord],
) -> CompositeController:
    raw_blocks = definition.get("blocks") if isinstance(definition, Mapping) else None
    if not isinstance(raw_blocks, list):
        raise ControlValidationError(
            "La definición híbrida requiere una lista 'blocks'.",
            code="controlador_invalido",
        )
    engines: dict[str, Any] = {}
    for raw_block in raw_blocks:
        if not isinstance(raw_block, Mapping) or raw_block.get("type") != "fuzzy":
            continue
        block_id = raw_block.get("id")
        if not isinstance(block_id, str) or not block_id:
            raise ControlValidationError(
                "Cada bloque difuso híbrido requiere un id.",
                code="controlador_invalido",
            )
        record = fuzzy_systems.get(block_id)
        if record is None:
            raise ControlValidationError(
                f"El bloque difuso '{block_id}' no tiene un sistema difuso resuelto.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        expected_id = raw_block.get("fuzzy_system_id")
        if isinstance(expected_id, str) and expected_id and expected_id != record.id:
            raise ControlValidationError(
                "El sistema difuso del bloque no coincide con la referencia declarada.",
                code="controlador_invalido",
                context={"block": block_id},
            )
        _validate_fuzzy_definition(
            {
                "input_map": raw_block.get("input_map"),
                "output_variable": raw_block.get("output_variable", "control"),
            },
            record,
        )
        engines[block_id] = build_engine(record.system)
    return build_composite_controller(definition, fuzzy_engines=engines)


def controller_from_definition(
    kind: str,
    definition: Mapping[str, Any],
    fuzzy_systems: FuzzyRecordMap | None = None,
) -> Controller:
    """Construye y valida un controlador del dominio."""

    if kind == "pid":
        try:
            return PidController(
                kp=_finite(definition.get("kp", 0.0), name="kp", code="controlador_invalido"),
                ki=_finite(definition.get("ki", 0.0), name="ki", code="controlador_invalido"),
                kd=_finite(definition.get("kd", 0.0), name="kd", code="controlador_invalido"),
                output_min=_optional_float(definition.get("output_min"), name="output_min"),
                output_max=_optional_float(definition.get("output_max"), name="output_max"),
            )
        except (TypeError, ValueError) as exc:
            raise ControlValidationError(
                "La definición del controlador PID no es válida.",
                code="controlador_invalido",
            ) from exc
    records = fuzzy_systems or {}
    if kind == "fuzzy":
        fuzzy_system = records.get("fuzzy_system")
        if fuzzy_system is None:
            raise ControlValidationError(
                "Un controlador difuso requiere un sistema difuso existente.",
                code="controlador_invalido",
            )
        validated = _validate_fuzzy_definition(definition, fuzzy_system)
        engine = build_engine(fuzzy_system.system)
        return FuzzyController(
            engine,
            input_map=validated["input_map"],
            output_variable=validated["output_variable"],
        )
    if kind == "hybrid":
        return _build_hybrid_controller(definition, records)
    raise ControlValidationError(
        f"Tipo de controlador desconocido: {kind!r}.",
        code="tipo_controlador_desconocido",
    )


def controller_from_record(
    record: ControllerRecord,
    fuzzy_systems: FuzzyRecordMap | None = None,
) -> Controller:
    return controller_from_definition(record.kind, record.definition, fuzzy_systems)


def controller_snapshot(
    record: ControllerRecord,
    fuzzy_systems: FuzzyRecordMap | None = None,
) -> dict[str, Any]:
    controller_from_record(record, fuzzy_systems)
    if record.kind == "pid":
        definition = record.definition
        return {
            "kind": "pid",
            "definition": {
                "kp": float(definition.get("kp", 0.0)),
                "ki": float(definition.get("ki", 0.0)),
                "kd": float(definition.get("kd", 0.0)),
                "output_min": (
                    float(definition["output_min"])
                    if definition.get("output_min") is not None
                    else None
                ),
                "output_max": (
                    float(definition["output_max"])
                    if definition.get("output_max") is not None
                    else None
                ),
            },
        }
    records = fuzzy_systems or {}
    if record.kind == "fuzzy":
        fuzzy_system = records.get("fuzzy_system")
        if fuzzy_system is None:  # pragma: no cover - validado por controller_from_record
            raise ControlValidationError(
                "El controlador difuso no tiene sistema difuso.",
                code="controlador_invalido",
            )
        return {
            "kind": "fuzzy",
            "input_map": dict(record.definition.get("input_map", {})),
            "output_variable": record.definition.get("output_variable", "control"),
            "fuzzy_system": system_to_dict(fuzzy_system.system),
        }
    if record.kind == "hybrid":
        return {
            "kind": "hybrid",
            "definition": dict(record.definition),
            "fuzzy_systems": {
                block_id: system_to_dict(record_item.system)
                for block_id, record_item in records.items()
            },
        }
    raise ControlValidationError(
        f"Tipo de controlador desconocido en instantánea: {record.kind!r}.",
        code="tipo_controlador_desconocido",
    )


def controller_from_snapshot(snapshot: Mapping[str, Any]) -> Controller:
    kind = snapshot.get("kind")
    if kind == "pid":
        raw = snapshot.get("definition")
        if not isinstance(raw, Mapping):
            raise ControlValidationError(
                "La instantánea PID no contiene definición.",
                code="controlador_invalido",
            )
        return controller_from_definition("pid", raw, None)
    if kind == "fuzzy":
        fuzzy_data = snapshot.get("fuzzy_system")
        if not isinstance(fuzzy_data, Mapping):
            raise ControlValidationError(
                "La instantánea difusa no contiene el sistema difuso.",
                code="controlador_invalido",
            )
        system = system_from_dict(fuzzy_data)
        engine = build_engine(system)
        input_map = snapshot.get("input_map")
        if not isinstance(input_map, Mapping):
            raise ControlValidationError(
                "La instantánea difusa no contiene input_map.",
                code="controlador_invalido",
            )
        output_variable = snapshot.get("output_variable", "control")
        if not isinstance(output_variable, str):
            raise ControlValidationError(
                "La salida del controlador difuso debe ser texto.",
                code="controlador_invalido",
            )
        return FuzzyController(
            engine,
            input_map={str(key): str(value) for key, value in input_map.items()},
            output_variable=output_variable,
        )
    if kind == "hybrid":
        definition = snapshot.get("definition")
        if not isinstance(definition, Mapping):
            raise ControlValidationError(
                "La instantánea híbrida no contiene su definición.",
                code="controlador_invalido",
            )
        raw_systems = snapshot.get("fuzzy_systems")
        if not isinstance(raw_systems, Mapping):
            raise ControlValidationError(
                "La instantánea híbrida no contiene los sistemas difusos.",
                code="controlador_invalido",
            )
        raw_blocks = definition.get("blocks")
        if not isinstance(raw_blocks, list):
            raise ControlValidationError(
                "La definición híbrida no contiene bloques.",
                code="controlador_invalido",
            )
        engines: dict[str, Any] = {}
        for raw_block in raw_blocks:
            if not isinstance(raw_block, Mapping) or raw_block.get("type") != "fuzzy":
                continue
            block_id = raw_block.get("id")
            if not isinstance(block_id, str) or block_id not in raw_systems:
                raise ControlValidationError(
                    "Falta el sistema difuso de un bloque híbrido en la instantánea.",
                    code="controlador_invalido",
                )
            raw_system = raw_systems[block_id]
            if not isinstance(raw_system, Mapping):
                raise ControlValidationError(
                    "El sistema difuso de la instantánea no es un objeto.",
                    code="controlador_invalido",
                )
            system = system_from_dict(raw_system)
            engines[block_id] = build_engine(system)
        return build_composite_controller(definition, fuzzy_engines=engines)
    raise ControlValidationError(
        f"Tipo de controlador desconocido en instantánea: {kind!r}.",
        code="tipo_controlador_desconocido",
    )


def reference_from_dict(raw: Mapping[str, Any]) -> ReferenceModel:
    kind = str(raw.get("kind", "step")).lower()
    try:
        if kind == "step":
            initial = _finite(
                raw.get("initial_value", 0.0),
                name="reference.initial_value",
                code="referencia_invalida",
            )
            raw_final = raw.get("final_value")
            final = _finite(
                1.0 if raw_final is None else raw_final,
                name="reference.final_value",
                code="referencia_invalida",
            )
            step_time = _finite(
                raw.get("step_time", 0.0),
                name="reference.step_time",
                code="referencia_invalida",
            )
            return StepReference(
                initial_value=initial,
                final_value=final,
                step_time=step_time,
            )
        if kind == "ramp":
            initial = _finite(
                raw.get("initial_value", 0.0),
                name="reference.initial_value",
                code="referencia_invalida",
            )
            slope = _finite(
                raw.get("slope", 1.0),
                name="reference.slope",
                code="referencia_invalida",
            )
            start_time = _finite(
                raw.get("start_time", 0.0),
                name="reference.start_time",
                code="referencia_invalida",
            )
            raw_final = raw.get("final_value")
            final_opt = (
                _finite(raw_final, name="reference.final_value", code="referencia_invalida")
                if raw_final is not None
                else None
            )
            return RampReference(
                initial_value=initial,
                slope=slope,
                start_time=start_time,
                final_value=final_opt,
            )
        if kind == "sine":
            offset = _finite(
                raw.get("offset", 0.0),
                name="reference.offset",
                code="referencia_invalida",
            )
            amplitude = _finite(
                raw.get("amplitude", 1.0),
                name="reference.amplitude",
                code="referencia_invalida",
            )
            frequency_hz = _finite(
                raw.get("frequency_hz", 0.25),
                name="reference.frequency_hz",
                code="referencia_invalida",
            )
            if frequency_hz <= 0.0:
                raise SimulationValidationError(
                    "La frecuencia senoidal debe ser positiva.",
                    code="referencia_invalida",
                    context={"frequency_hz": frequency_hz},
                )
            phase_rad = _finite(
                raw.get("phase_rad", 0.0),
                name="reference.phase_rad",
                code="referencia_invalida",
            )
            start_time = _finite(
                raw.get("start_time", 0.0),
                name="reference.start_time",
                code="referencia_invalida",
            )
            return SineReference(
                offset=offset,
                amplitude=amplitude,
                frequency_hz=frequency_hz,
                phase_rad=phase_rad,
                start_time=start_time,
            )
        if kind == "pulse":
            initial = _finite(
                raw.get("initial_value", 0.0),
                name="reference.initial_value",
                code="referencia_invalida",
            )
            pulse_value = _finite(
                raw.get("pulse_value", 1.0),
                name="reference.pulse_value",
                code="referencia_invalida",
            )
            start_time = _finite(
                raw.get("start_time", 0.0),
                name="reference.start_time",
                code="referencia_invalida",
            )
            duration = _finite(
                raw.get("duration", 1.0),
                name="reference.duration",
                code="referencia_invalida",
            )
            if duration <= 0.0:
                raise SimulationValidationError(
                    "La duración del pulso debe ser positiva.",
                    code="referencia_invalida",
                    context={"duration": duration},
                )
            raw_period = raw.get("period")
            period_opt: float | None = None
            if raw_period is not None:
                period_opt = _finite(
                    raw_period,
                    name="reference.period",
                    code="referencia_invalida",
                )
                if period_opt <= 0.0:
                    raise SimulationValidationError(
                        "El periodo del tren de pulsos debe ser positivo.",
                        code="referencia_invalida",
                        context={"period": period_opt},
                    )
                if period_opt <= duration:
                    raise SimulationValidationError(
                        "El periodo del tren de pulsos debe ser estrictamente mayor "
                        "que la duración.",
                        code="referencia_invalida",
                        context={"period": period_opt, "duration": duration},
                    )
            return PulseReference(
                initial_value=initial,
                pulse_value=pulse_value,
                start_time=start_time,
                duration=duration,
                period=period_opt,
            )
    except SimulationValidationError:
        raise
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError(
            "La definición de referencia no es válida.",
            code="referencia_invalida",
        ) from exc
    raise SimulationValidationError(
        f"Tipo de señal de referencia no soportado: {kind!r}.",
        code="referencia_invalida",
        context={"kind": kind},
    )


def reference_to_dict(reference: ReferenceModel) -> dict[str, Any]:
    if isinstance(reference, RampReference):
        return {
            "kind": "ramp",
            "initial_value": reference.initial_value,
            "slope": reference.slope,
            "start_time": reference.start_time,
            "final_value": reference.final_value,
        }
    if isinstance(reference, SineReference):
        return {
            "kind": "sine",
            "offset": reference.offset,
            "amplitude": reference.amplitude,
            "frequency_hz": reference.frequency_hz,
            "phase_rad": reference.phase_rad,
            "start_time": reference.start_time,
        }
    if isinstance(reference, PulseReference):
        return {
            "kind": "pulse",
            "initial_value": reference.initial_value,
            "pulse_value": reference.pulse_value,
            "start_time": reference.start_time,
            "duration": reference.duration,
            "period": reference.period,
        }
    return {
        "kind": "step",
        "initial_value": reference.initial_value,
        "final_value": reference.final_value,
        "step_time": reference.step_time,
    }


def disturbance_from_dict(raw: Mapping[str, Any] | None) -> DisturbanceConfig | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise SimulationValidationError(
            "La definición de perturbación debe ser un objeto.",
            code="perturbacion_invalida",
        )
    raw_duration = raw.get("duration")
    duration = (
        _finite(raw_duration, name="disturbance.duration", code="perturbacion_invalida")
        if raw_duration is not None
        else None
    )
    if duration is not None and duration <= 0.0:
        raise SimulationValidationError(
            "La duración de la perturbación debe ser positiva.",
            code="perturbacion_invalida",
        )
    target = str(raw.get("target", "plant_input"))
    if target not in {"plant_input", "plant_output"}:
        raise SimulationValidationError(
            "El destino de la perturbación debe ser 'plant_input' o 'plant_output'.",
            code="perturbacion_invalida",
            context={"target": target},
        )
    return DisturbanceConfig(
        amplitude=_finite(
            raw.get("amplitude", 0.0),
            name="disturbance.amplitude",
            code="perturbacion_invalida",
        ),
        start_time=_finite(
            raw.get("start_time", 0.0),
            name="disturbance.start_time",
            code="perturbacion_invalida",
        ),
        duration=duration,
        target=target,
    )


def disturbance_to_dict(disturbance: DisturbanceConfig | None) -> dict[str, Any] | None:
    if disturbance is None:
        return None
    return {
        "amplitude": disturbance.amplitude,
        "start_time": disturbance.start_time,
        "duration": disturbance.duration,
        "target": disturbance.target,
    }


def noise_from_dict(raw: Mapping[str, Any] | None) -> NoiseConfig | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise SimulationValidationError(
            "La definición de ruido de sensor debe ser un objeto.",
            code="ruido_invalido",
        )
    std = _finite(raw.get("std", 0.0), name="sensor_noise.std", code="ruido_invalido")
    if std < 0.0:
        raise SimulationValidationError(
            "La desviación estándar del ruido no puede ser negativa.",
            code="ruido_invalido",
        )
    raw_seed = raw.get("seed", 0)
    if isinstance(raw_seed, bool) or not isinstance(raw_seed, int):
        raise SimulationValidationError(
            "La semilla del ruido debe ser un entero.",
            code="ruido_invalido",
        )
    return NoiseConfig(std=std, seed=raw_seed)


def noise_to_dict(noise: NoiseConfig | None) -> dict[str, Any] | None:
    if noise is None:
        return None
    return {
        "std": noise.std,
        "seed": noise.seed,
    }


def solver_options_from_dict(
    raw: Mapping[str, Any] | None,
) -> tuple[SolverOptions, dict[str, Any]]:
    data = dict(raw or {})
    method = data.get("method", "RK45")
    max_step = data.get("max_step")
    try:
        options = SolverOptions(
            method=str(method),
            rtol=float(data.get("rtol", 1e-6)),
            atol=float(data.get("atol", 1e-9)),
            max_step=float(max_step) if max_step is not None else None,
        )
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError(
            "Las opciones del solucionador no son válidas.",
            code="opciones_solucionador_invalidas",
        ) from exc
    validate_solver_options(options)
    return options, {
        "method": options.method,
        "rtol": options.rtol,
        "atol": options.atol,
        "max_step": options.max_step,
    }


def scenario_to_dict(
    reference: ReferenceModel,
    horizon: float,
    step: float,
    initial_state: Sequence[float],
    solver_options: SolverOptions,
    sensor: Mapping[str, Any] | None = None,
    actuator: Mapping[str, Any] | None = None,
    disturbance: Mapping[str, Any] | None = None,
    sensor_noise: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "reference": reference_to_dict(reference),
        "horizon": float(horizon),
        "step": float(step),
        "initial_state": [float(value) for value in initial_state],
        "solver_options": {
            "method": solver_options.method,
            "rtol": solver_options.rtol,
            "atol": solver_options.atol,
            "max_step": solver_options.max_step,
        },
        "sensor": dict(sensor) if sensor is not None else None,
        "actuator": dict(actuator) if actuator is not None else None,
    }
    if disturbance is not None:
        data["disturbance"] = dict(disturbance)
    if sensor_noise is not None:
        data["sensor_noise"] = dict(sensor_noise)
    return data


def resolve_simulation(
    *,
    plant: PlantRecord,
    controller: ControllerRecord,
    fuzzy_systems: FuzzyRecordMap | None,
    horizon: float,
    step: float,
    reference: Mapping[str, Any],
    initial_state: Sequence[float],
    solver_options: Mapping[str, Any] | None,
    plant_realizer: PlantRealizer,
    sensor: Mapping[str, Any] | None = None,
    actuator: Mapping[str, Any] | None = None,
    disturbance: Mapping[str, Any] | None = None,
    sensor_noise: Mapping[str, Any] | None = None,
) -> ResolvedSimulation:
    """Valida la configuración efectiva y construye la instantánea de ejecución."""

    plant_definition = plant_from_record(plant)
    plant_model = plant_realizer(plant_definition)
    controller_object = controller_from_record(controller, fuzzy_systems)
    reference_object = reference_from_dict(reference)
    options_object, options_dict = solver_options_from_dict(solver_options)
    sensor_object = signal_conditioner_from_dict(sensor)
    actuator_object = signal_conditioner_from_dict(actuator)
    disturbance_object = disturbance_from_dict(disturbance)
    noise_object = noise_from_dict(sensor_noise)
    try:
        initial = tuple(float(value) for value in initial_state)
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError(
            "El estado inicial debe ser una lista de números.",
            code="estado_inicial_invalido",
        ) from exc
    scenario_object = SimulationScenario(
        plant=plant_model,
        controller=controller_object,
        reference=reference_object,
        horizon=horizon,
        step=step,
        initial_state=initial,
        solver_options=options_object,
        sensor=sensor_object,
        actuator=actuator_object,
        disturbance=disturbance_object,
        sensor_noise=noise_object,
    )
    validate_scenario(scenario_object)
    scenario_dict = scenario_to_dict(
        reference_object,
        horizon,
        step,
        initial,
        options_object,
        signal_conditioner_to_dict(sensor_object),
        signal_conditioner_to_dict(actuator_object),
        disturbance_to_dict(disturbance_object),
        noise_to_dict(noise_object),
    )
    snapshot = {
        "simulation_version": SIMULATION_SEMANTICS_VERSION,
        "plant": plant_snapshot(plant),
        "controller": controller_snapshot(controller, fuzzy_systems),
        "scenario": scenario_dict,
        "engine_versions": [list(pair) for pair in controller_object.engine_versions],
    }
    version_parts = [f"simulation-{SIMULATION_SEMANTICS_VERSION}"]
    version_parts.extend(f"{name}-{version}" for name, version in controller_object.engine_versions)
    return ResolvedSimulation(
        engine_version=";".join(version_parts),
        solver=options_dict,
        scenario=scenario_dict,
        resolved_snapshot=snapshot,
    )


def scenario_from_snapshot(
    snapshot: Mapping[str, Any],
    plant_realizer: PlantRealizer,
) -> SimulationScenario:
    """Reconstruye el escenario de dominio desde la instantánea persistida."""

    try:
        plant_data = snapshot["plant"]
        if not isinstance(plant_data, Mapping):
            raise KeyError("plant")
        plant_model = plant_realizer(plant_from_snapshot(plant_data))
        controller_data = snapshot["controller"]
        if not isinstance(controller_data, Mapping):
            raise KeyError("controller")
        controller = controller_from_snapshot(controller_data)
        scenario_data = snapshot["scenario"]
        if not isinstance(scenario_data, Mapping):
            raise KeyError("scenario")
        reference_data = scenario_data["reference"]
        if not isinstance(reference_data, Mapping):
            raise KeyError("reference")
        reference = reference_from_dict(reference_data)
        options_object, _ = solver_options_from_dict(scenario_data.get("solver_options"))
        initial = tuple(float(value) for value in scenario_data.get("initial_state", []))
        sensor_data = scenario_data.get("sensor")
        actuator_data = scenario_data.get("actuator")
        disturbance_data = scenario_data.get("disturbance")
        noise_data = scenario_data.get("sensor_noise")
        if sensor_data is not None and not isinstance(sensor_data, Mapping):
            raise KeyError("sensor")
        if actuator_data is not None and not isinstance(actuator_data, Mapping):
            raise KeyError("actuator")
        if disturbance_data is not None and not isinstance(disturbance_data, Mapping):
            raise KeyError("disturbance")
        if noise_data is not None and not isinstance(noise_data, Mapping):
            raise KeyError("sensor_noise")
        return SimulationScenario(
            plant=plant_model,
            controller=controller,
            reference=reference,
            horizon=float(scenario_data["horizon"]),
            step=float(scenario_data["step"]),
            initial_state=initial,
            solver_options=options_object,
            sensor=signal_conditioner_from_dict(sensor_data),
            actuator=signal_conditioner_from_dict(actuator_data),
            disturbance=disturbance_from_dict(disturbance_data),
            sensor_noise=noise_from_dict(noise_data),
        )
    except KeyError as exc:
        raise SimulationValidationError(
            f"La instantánea de simulación está incompleta: falta {exc.args[0]}.",
            code="instantanea_invalida",
        ) from exc
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError(
            "La instantánea de simulación no es válida.",
            code="instantanea_invalida",
        ) from exc
