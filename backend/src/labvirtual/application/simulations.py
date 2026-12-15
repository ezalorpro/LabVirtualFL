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
    Controller,
    ControlValidationError,
    FuzzyController,
    PidController,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
)
from labvirtual.domain.fuzzy import build_engine
from labvirtual.domain.simulation import (
    SIMULATION_SEMANTICS_VERSION,
    SimulationScenario,
    SimulationValidationError,
    SolverOptions,
    StepReference,
    validate_scenario,
    validate_solver_options,
)

PlantRealizer = Callable[[TransferFunctionPlant], StateSpaceModel]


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


def plant_from_record(record: PlantRecord) -> TransferFunctionPlant:
    """Construye y valida la planta de dominio desde un registro persistido."""

    if record.representation != "transfer_function":
        raise ControlValidationError(
            f"Representación de planta no soportada: {record.representation!r}.",
            code="representacion_no_soportada",
        )
    definition = record.definition
    try:
        time_domain = TimeDomain(record.time_domain)
        numerator = tuple(float(value) for value in definition.get("numerator", []))
        denominator = tuple(float(value) for value in definition.get("denominator", []))
        sample_time = definition.get("sample_time")
        delay_samples = int(definition.get("delay_samples", int(record.delay)))
    except (TypeError, ValueError, KeyError) as exc:
        raise ControlValidationError(
            "La definición de planta persistida no es válida.",
            code="planta_invalida",
        ) from exc
    return TransferFunctionPlant(
        numerator=numerator,
        denominator=denominator,
        time_domain=time_domain,
        sample_time=float(sample_time) if sample_time is not None else None,
        delay_samples=delay_samples,
    )


def plant_snapshot(record: PlantRecord) -> dict[str, Any]:
    plant = plant_from_record(record)
    return {
        "representation": "transfer_function",
        "time_domain": plant.time_domain.value,
        "numerator": list(plant.numerator),
        "denominator": list(plant.denominator),
        "sample_time": plant.sample_time,
        "delay_samples": plant.delay_samples,
    }


def plant_from_snapshot(snapshot: Mapping[str, Any]) -> TransferFunctionPlant:
    try:
        representation = snapshot.get("representation", "transfer_function")
        if representation != "transfer_function":
            raise ControlValidationError(
                f"Representación de planta no soportada: {representation!r}.",
                code="representacion_no_soportada",
            )
        return TransferFunctionPlant(
            numerator=tuple(float(value) for value in snapshot["numerator"]),
            denominator=tuple(float(value) for value in snapshot["denominator"]),
            time_domain=TimeDomain(snapshot["time_domain"]),
            sample_time=(
                float(snapshot["sample_time"]) if snapshot.get("sample_time") is not None else None
            ),
            delay_samples=int(snapshot.get("delay_samples", 0)),
        )
    except ControlValidationError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise ControlValidationError(
            "La instantánea de planta no es válida.",
            code="planta_invalida",
        ) from exc


def controller_from_definition(
    kind: str,
    definition: Mapping[str, Any],
    fuzzy_system: FuzzySystemRecord | None,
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
    if kind == "fuzzy":
        if fuzzy_system is None:
            raise ControlValidationError(
                "Un controlador difuso requiere un sistema difuso existente.",
                code="controlador_invalido",
            )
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
        engine = build_engine(fuzzy_system.system)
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
        return FuzzyController(
            engine,
            input_map={str(key): str(value) for key, value in input_map.items()},
            output_variable=output_variable,
        )
    raise ControlValidationError(
        f"Tipo de controlador desconocido: {kind!r}.",
        code="tipo_controlador_desconocido",
    )


def controller_from_record(
    record: ControllerRecord,
    fuzzy_system: FuzzySystemRecord | None,
) -> Controller:
    return controller_from_definition(record.kind, record.definition, fuzzy_system)


def controller_snapshot(
    record: ControllerRecord,
    fuzzy_system: FuzzySystemRecord | None,
) -> dict[str, Any]:
    controller_from_record(record, fuzzy_system)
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
    raise ControlValidationError(
        f"Tipo de controlador desconocido en instantánea: {kind!r}.",
        code="tipo_controlador_desconocido",
    )


def reference_from_dict(raw: Mapping[str, Any]) -> StepReference:
    try:
        initial = _finite(
            raw.get("initial_value", 0.0),
            name="reference.initial_value",
            code="referencia_invalida",
        )
        final = _finite(
            raw.get("final_value", 1.0),
            name="reference.final_value",
            code="referencia_invalida",
        )
        step_time = _finite(
            raw.get("step_time", 0.0),
            name="reference.step_time",
            code="referencia_invalida",
        )
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError(
            "La definición de referencia no es válida.",
            code="referencia_invalida",
        ) from exc
    return StepReference(
        initial_value=initial,
        final_value=final,
        step_time=step_time,
    )


def reference_to_dict(reference: StepReference) -> dict[str, float]:
    return {
        "initial_value": reference.initial_value,
        "final_value": reference.final_value,
        "step_time": reference.step_time,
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
    reference: StepReference,
    horizon: float,
    step: float,
    initial_state: Sequence[float],
    solver_options: SolverOptions,
) -> dict[str, Any]:
    return {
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
    }


def resolve_simulation(
    *,
    plant: PlantRecord,
    controller: ControllerRecord,
    fuzzy_system: FuzzySystemRecord | None,
    horizon: float,
    step: float,
    reference: Mapping[str, Any],
    initial_state: Sequence[float],
    solver_options: Mapping[str, Any] | None,
    plant_realizer: PlantRealizer,
) -> ResolvedSimulation:
    """Valida la configuración efectiva y construye la instantánea de ejecución."""

    transfer = plant_from_record(plant)
    plant_model = plant_realizer(transfer)
    controller_object = controller_from_record(controller, fuzzy_system)
    reference_object = reference_from_dict(reference)
    options_object, options_dict = solver_options_from_dict(solver_options)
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
    )
    validate_scenario(scenario_object)
    scenario_dict = scenario_to_dict(
        reference_object,
        horizon,
        step,
        initial,
        options_object,
    )
    snapshot = {
        "simulation_version": SIMULATION_SEMANTICS_VERSION,
        "plant": plant_snapshot(plant),
        "controller": controller_snapshot(controller, fuzzy_system),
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
        return SimulationScenario(
            plant=plant_model,
            controller=controller,
            reference=reference,
            horizon=float(scenario_data["horizon"]),
            step=float(scenario_data["step"]),
            initial_state=initial,
            solver_options=options_object,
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
