"""Bucle de simulación en lazo cerrado para plantas lineales continuas y discretas."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from numbers import Real

import numpy as np

from ..control import (
    Controller,
    SignalConditioner,
    StateSpaceModel,
    TimeDomain,
    validate_state_space_model,
)
from .errors import SimulationError, SimulationValidationError, SolverError
from .models import (
    ContinuousSolver,
    ContinuousStepResult,
    DisturbanceConfig,
    NoiseConfig,
    ReferenceSignal,
    SimulationResult,
    SimulationScenario,
    SolverOptions,
    StepReference,
)
from .version import SIMULATION_SEMANTICS_VERSION


def _finite(value: object, *, name: str, code: str = "simulacion_invalida") -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise SimulationValidationError(
            f"{name} debe ser un número.",
            code=code,
            context={"name": name, "value": value},
        )
    result = float(value)
    if not math.isfinite(result):
        raise SimulationValidationError(
            f"{name} debe ser finito.",
            code=code,
            context={"name": name, "value": value},
        )
    return result


def _positive(value: object, *, name: str, code: str = "simulacion_invalida") -> float:
    result = _finite(value, name=name, code=code)
    if result <= 0.0:
        raise SimulationValidationError(
            f"{name} debe ser positivo.",
            code=code,
            context={"name": name, "value": value},
        )
    return result


def validate_solver_options(options: object) -> None:
    """Valida las opciones del integrador continuo antes de ejecutar."""

    if not isinstance(options, SolverOptions):
        raise SimulationValidationError(
            "Las opciones del solucionador no son SolverOptions.",
            code="opciones_solucionador_invalidas",
        )
    if not isinstance(options.method, str) or not options.method.strip():
        raise SimulationValidationError(
            "El método del solucionador debe ser texto no vacío.",
            code="opciones_solucionador_invalidas",
            context={"method": options.method},
        )
    _positive(options.rtol, name="rtol", code="opciones_solucionador_invalidas")
    _positive(options.atol, name="atol", code="opciones_solucionador_invalidas")
    if options.max_step is not None:
        _positive(options.max_step, name="max_step", code="opciones_solucionador_invalidas")


def _validate_scenario(scenario: SimulationScenario) -> tuple[int, tuple[float, ...]]:
    if not isinstance(scenario, SimulationScenario):
        raise SimulationValidationError(
            "El escenario no es un SimulationScenario.",
            code="escenario_invalido",
        )
    validate_state_space_model(scenario.plant)
    plant = scenario.plant
    if plant.input_count != 1 or plant.output_count != 1:
        raise SimulationValidationError(
            "La simulación en lazo cerrado de esta etapa requiere una planta SISO.",
            code="planta_no_siso",
            context={"inputs": plant.input_count, "outputs": plant.output_count},
        )
    if any(abs(value) > 0.0 for row in plant.D for value in row):
        raise SimulationValidationError(
            "La simulación en lazo cerrado de esta etapa requiere D = 0 "
            "(planta estrictamente propia).",
            code="planta_con_feedthrough_no_soportada",
        )
    if not isinstance(scenario.controller, Controller):
        raise SimulationValidationError(
            "El controlador no cumple el contrato Controller.",
            code="controlador_invalido",
        )
    if scenario.sensor is not None and not isinstance(scenario.sensor, SignalConditioner):
        raise SimulationValidationError(
            "El bloque de sensor no es un acondicionador de señal válido.",
            code="bloque_invalido",
        )
    if scenario.actuator is not None and not isinstance(scenario.actuator, SignalConditioner):
        raise SimulationValidationError(
            "El bloque de actuador no es un acondicionador de señal válido.",
            code="bloque_invalido",
        )
    if scenario.disturbance is not None:
        if not isinstance(scenario.disturbance, DisturbanceConfig):
            raise SimulationValidationError(
                "La perturbación no es un DisturbanceConfig válido.",
                code="perturbacion_invalida",
            )
        _finite(
            scenario.disturbance.amplitude,
            name="disturbance.amplitude",
            code="perturbacion_invalida",
        )
        _finite(
            scenario.disturbance.start_time,
            name="disturbance.start_time",
            code="perturbacion_invalida",
        )
        if scenario.disturbance.duration is not None:
            _positive(
                scenario.disturbance.duration,
                name="disturbance.duration",
                code="perturbacion_invalida",
            )
        if scenario.disturbance.target not in {"plant_input", "plant_output"}:
            raise SimulationValidationError(
                "El destino de la perturbación debe ser 'plant_input' o 'plant_output'.",
                code="perturbacion_invalida",
                context={"target": scenario.disturbance.target},
            )
    if scenario.sensor_noise is not None:
        if not isinstance(scenario.sensor_noise, NoiseConfig):
            raise SimulationValidationError(
                "El ruido de sensor no es un NoiseConfig válido.",
                code="ruido_invalido",
            )
        std = _finite(scenario.sensor_noise.std, name="sensor_noise.std", code="ruido_invalido")
        if std < 0.0:
            raise SimulationValidationError(
                "La desviación estándar del ruido no puede ser negativa.",
                code="ruido_invalido",
                context={"std": std},
            )
        if isinstance(scenario.sensor_noise.seed, bool) or not isinstance(
            scenario.sensor_noise.seed, int
        ):
            raise SimulationValidationError(
                "La semilla del ruido debe ser un número entero.",
                code="ruido_invalido",
                context={"seed": scenario.sensor_noise.seed},
            )
        if scenario.sensor_noise.seed < 0:
            raise SimulationValidationError(
                "La semilla del ruido debe ser un entero no negativo.",
                code="ruido_invalido",
                context={"seed": scenario.sensor_noise.seed},
            )
    if not hasattr(scenario.reference, "value") or not callable(scenario.reference.value):
        raise SimulationValidationError(
            "La referencia debe implementar value(time).",
            code="referencia_invalida",
        )
    horizon = _positive(scenario.horizon, name="horizon", code="horizonte_invalido")
    step = _positive(scenario.step, name="step", code="paso_invalido")
    intervals = round(horizon / step)
    if intervals < 1 or abs(intervals * step - horizon) > 1e-9 * max(1.0, horizon):
        raise SimulationValidationError(
            "El horizonte debe ser un múltiplo entero positivo del paso.",
            code="paso_invalido",
            context={"horizon": horizon, "step": step, "intervals": intervals},
        )
    state_count = plant.state_count
    if scenario.initial_state == ():
        initial = (0.0,) * state_count
    else:
        if len(scenario.initial_state) != state_count:
            raise SimulationValidationError(
                "El estado inicial no tiene la dimensión de la planta.",
                code="estado_inicial_invalido",
                context={
                    "expected": state_count,
                    "received": len(scenario.initial_state),
                },
            )
        initial = tuple(
            _finite(value, name="initial_state", code="estado_inicial_invalido")
            for value in scenario.initial_state
        )
    validate_solver_options(scenario.solver_options)
    if plant.time_domain is TimeDomain.DISCRETE:
        if plant.sample_time is None:  # pragma: no cover - validado en la planta
            raise SimulationValidationError(
                "La planta discreta no tiene sample_time.",
                code="tiempo_muestreo_invalido",
            )
        if abs(step - plant.sample_time) > 1e-9 * max(1.0, abs(plant.sample_time)):
            raise SimulationValidationError(
                "El paso del escenario debe coincidir con sample_time de la planta discreta.",
                code="paso_invalido",
                context={"step": step, "sample_time": plant.sample_time},
            )
    return intervals, initial


def _dot(row: Sequence[float], vector: Sequence[float]) -> float:
    return float(sum(coefficient * value for coefficient, value in zip(row, vector, strict=True)))


def _output_from_state(plant: StateSpaceModel, state: Sequence[float]) -> float:
    return _dot(plant.C[0], state)


def _next_discrete_state(
    plant: StateSpaceModel,
    state: Sequence[float],
    applied_control: float,
) -> tuple[float, ...]:
    return tuple(
        _dot(row, state) + plant.B[index][0] * applied_control for index, row in enumerate(plant.A)
    )


def _reference_value(reference: ReferenceSignal, time: float) -> float:
    try:
        value = reference.value(time)
    except Exception as exc:
        raise SimulationError(
            f"La referencia falló en t={time}: {exc}",
            code="referencia_fallida",
            context={"time": time},
        ) from exc
    return _finite(value, name="reference", code="referencia_invalida")


def _control_value(
    controller: Controller,
    signals: Mapping[str, float],
    dt: float,
) -> float:
    reference = signals["reference"]
    output = signals["output"]
    value = controller.compute(signals, dt)
    if isinstance(value, bool) or not isinstance(value, Real):
        raise SimulationError(
            "El controlador produjo una salida no numérica.",
            code="control_no_numerico",
            context={"reference": reference, "output": output, "value": value},
        )
    control = float(value)
    if not math.isfinite(control):
        raise SimulationError(
            "El controlador produjo una salida no finita.",
            code="control_no_finito",
            context={"reference": reference, "output": output, "control": control},
        )
    return control


def _crossing_time(
    times: Sequence[float],
    progress: Sequence[float],
    target: float,
) -> float | None:
    for index in range(len(progress) - 1):
        first = progress[index]
        second = progress[index + 1]
        if first >= target:
            return float(times[index])
        if first <= target <= second:
            span = second - first
            if span <= 0.0:
                return float(times[index])
            fraction = (target - first) / span
            return float(times[index] + fraction * (times[index + 1] - times[index]))
    return None


def _metrics(
    times: Sequence[float],
    references: Sequence[float],
    outputs: Sequence[float],
    controls: Sequence[float],
    *,
    reference: ReferenceSignal,
) -> dict[str, float | None]:
    errors = [ref_val - output for ref_val, output in zip(references, outputs, strict=True)]
    iae = 0.0
    ise = 0.0
    itae = 0.0
    control_tv = 0.0
    for index in range(1, len(times)):
        interval = times[index] - times[index - 1]
        iae += 0.5 * (abs(errors[index - 1]) + abs(errors[index])) * interval
        ise += 0.5 * (errors[index - 1] ** 2 + errors[index] ** 2) * interval
        itae += (
            0.5
            * (times[index - 1] * abs(errors[index - 1]) + times[index] * abs(errors[index]))
            * interval
        )
        control_tv += abs(controls[index] - controls[index - 1])

    final_ref = float(references[-1])
    overshoot_percent: float | None = None
    peak_time: float | None = None
    rise_time: float | None = None
    settling_time_2pct: float | None = None
    if isinstance(reference, StepReference):
        step_index = next(
            (idx for idx, time_val in enumerate(times) if time_val >= reference.step_time),
            None,
        )
        if step_index is not None:
            step_times = times[step_index:]
            step_outputs = outputs[step_index:]
            step_origin = float(step_times[0])
            initial_output = float(step_outputs[0])
            step_final_ref = float(reference.final_value)
            delta = step_final_ref - initial_output
            if abs(delta) > 1e-12:
                sign = 1.0 if delta > 0.0 else -1.0
                magnitude = abs(delta)
                progress = [((value - initial_output) * sign) / magnitude for value in step_outputs]
                peak_index = max(range(len(progress)), key=lambda idx: progress[idx])
                peak_progress = progress[peak_index]
                if peak_progress > 1.0 and peak_index > 0:
                    peak_time = float(step_times[peak_index] - step_origin)
                    overshoot_percent = float((peak_progress - 1.0) * 100.0)
                else:
                    peak_time = None
                    overshoot_percent = 0.0
                t10 = _crossing_time(step_times, progress, 0.1)
                t90 = _crossing_time(step_times, progress, 0.9)
                if t10 is not None and t90 is not None and t90 >= t10:
                    rise_time = float(t90 - t10)
                band = 0.02 * magnitude
                if abs(step_outputs[-1] - step_final_ref) <= band:
                    last_outside: int | None = None
                    for index, value in enumerate(step_outputs):
                        if abs(value - step_final_ref) > band:
                            last_outside = index
                    if last_outside is None:
                        settling_time_2pct = 0.0
                    else:
                        settling_time_2pct = float(step_times[last_outside + 1] - step_origin)

    return {
        "iae": float(iae),
        "ise": float(ise),
        "itae": float(itae),
        "max_abs_error": float(max(abs(error) for error in errors)),
        "final_output": float(outputs[-1]),
        "steady_state_error": float(final_ref - outputs[-1]),
        "control_tv": float(control_tv),
        "overshoot_percent": overshoot_percent,
        "peak_time": peak_time,
        "rise_time": rise_time,
        "settling_time_2pct": settling_time_2pct,
    }


def _simulate_discrete(
    scenario: SimulationScenario,
    initial_state: tuple[float, ...],
    intervals: int,
) -> SimulationResult:
    plant = scenario.plant
    controller = scenario.controller
    controller.reset()
    if scenario.sensor is not None:
        scenario.sensor.reset()
    if scenario.actuator is not None:
        scenario.actuator.reset()
    step = scenario.step
    state = initial_state
    times: list[float] = []
    references: list[float] = []
    outputs: list[float] = []
    controls: list[float] = []
    applied_controls: list[float] = []
    states: list[tuple[float, ...]] = []
    history: list[float] = []
    delay = plant.delay_samples
    disturbance = scenario.disturbance
    rng = (
        np.random.default_rng(scenario.sensor_noise.seed)
        if scenario.sensor_noise is not None and scenario.sensor_noise.std > 0.0
        else None
    )

    for index in range(intervals + 1):
        time = index * step
        reference = _reference_value(scenario.reference, time)
        output = _output_from_state(plant, state)
        if disturbance is not None and disturbance.target == "plant_output":
            output += disturbance.value(time)
        dt = 0.0 if index == 0 else step
        measured_output = (
            scenario.sensor.apply(output, dt) if scenario.sensor is not None else output
        )
        if rng is not None and scenario.sensor_noise is not None:
            measured_output += float(rng.normal(0.0, scenario.sensor_noise.std))
        signals: dict[str, float] = {
            "error": reference - measured_output,
            "reference": reference,
            "output": measured_output,
            "measured_output": measured_output,
            "plant_output": output,
        }
        control = _control_value(controller, signals, dt)
        effective_control = (
            scenario.actuator.apply(control, dt) if scenario.actuator is not None else control
        )
        if delay == 0:
            applied = effective_control
        elif index >= delay:
            applied = history[index - delay]
        else:
            applied = 0.0
        if disturbance is not None and disturbance.target == "plant_input":
            applied += disturbance.value(time)
        history.append(effective_control)
        times.append(time)
        references.append(reference)
        outputs.append(output)
        controls.append(control)
        applied_controls.append(applied)
        states.append(state)
        if index < intervals:
            state = _next_discrete_state(plant, state, applied)

    metrics = _metrics(times, references, outputs, controls, reference=scenario.reference)
    return SimulationResult(
        time=tuple(times),
        reference=tuple(references),
        output=tuple(outputs),
        control=tuple(controls),
        applied_control=tuple(applied_controls),
        state=tuple(states),
        metrics=metrics,
        diagnostics=(),
        time_domain=TimeDomain.DISCRETE,
        horizon=scenario.horizon,
        step=step,
        solver_options=None,
        engine_versions=tuple(controller.engine_versions),
        simulation_version=SIMULATION_SEMANTICS_VERSION,
    )


def _validate_solver_result(
    result: object,
    *,
    state_count: int,
) -> tuple[tuple[float, ...], str]:
    if not isinstance(result, ContinuousStepResult):
        raise SolverError(
            "El solucionador devolvió un resultado inválido.",
            code="solucionador_invalido",
        )
    if not result.success:
        raise SolverError(
            f"El solucionador no convergió: {result.message}",
            code="solucionador_fallido",
            context={"message": result.message},
        )
    if len(result.state) != state_count:
        raise SolverError(
            "El solucionador devolvió un estado de dimensión incorrecta.",
            code="solucionador_invalido",
            context={"expected": state_count, "received": len(result.state)},
        )
    state = tuple(
        _finite(value, name="solver_state", code="solucionador_invalido") for value in result.state
    )
    return state, result.message


def _delayed_control_at(
    time: float,
    delay: float,
    history: Sequence[float],
    step: float,
) -> float:
    source_time = time - delay
    if source_time < 0.0 or not history:
        return 0.0
    index = int(math.floor(source_time / step + 1e-12))
    if index < 0:
        return 0.0
    if index >= len(history):
        index = len(history) - 1
    return float(history[index])


def _integrate_continuous_interval(
    *,
    plant: StateSpaceModel,
    state: tuple[float, ...],
    history: Sequence[float],
    step: float,
    delay: float,
    interval_start: float,
    options: SolverOptions,
    solver: ContinuousSolver,
    diagnostics: list[str],
    disturbance: DisturbanceConfig | None = None,
) -> tuple[float, ...]:
    interval_end = interval_start + step
    tolerance = 1e-12 * max(1.0, abs(interval_start), abs(interval_end))
    boundaries = [interval_start]
    if delay > 0.0:
        first_index = max(0, int(math.floor((interval_start - delay) / step)) - 1)
        for boundary_index in range(first_index, first_index + 4):
            boundary = boundary_index * step + delay
            if boundary >= interval_end - tolerance:
                break
            if boundary > interval_start + tolerance:
                boundaries.append(boundary)
    if disturbance is not None and disturbance.target == "plant_input":
        dist_boundaries = [disturbance.start_time]
        if disturbance.duration is not None:
            dist_boundaries.append(disturbance.start_time + disturbance.duration)
        for boundary in dist_boundaries:
            if interval_start + tolerance < boundary < interval_end - tolerance:
                boundaries.append(boundary)
    boundaries.append(interval_end)
    boundaries.sort()
    current_state = state
    for segment_start, segment_end in zip(boundaries, boundaries[1:], strict=False):
        if segment_end - segment_start <= tolerance:
            continue
        midpoint = 0.5 * (segment_start + segment_end)
        control = _delayed_control_at(midpoint, delay, history, step)
        if disturbance is not None and disturbance.target == "plant_input":
            control += disturbance.value(midpoint)
        step_result = solver.integrate_linear_system(
            A=plant.A,
            B=plant.B,
            control=control,
            initial_state=current_state,
            t_start=segment_start,
            t_end=segment_end,
            options=options,
        )
        current_state, message = _validate_solver_result(
            step_result,
            state_count=plant.state_count,
        )
        if message and message not in diagnostics:
            diagnostics.append(message)
    return current_state


def _simulate_continuous(
    scenario: SimulationScenario,
    initial_state: tuple[float, ...],
    intervals: int,
    solver: ContinuousSolver,
) -> SimulationResult:
    plant = scenario.plant
    controller = scenario.controller
    controller.reset()
    if scenario.sensor is not None:
        scenario.sensor.reset()
    if scenario.actuator is not None:
        scenario.actuator.reset()
    step = scenario.step
    options = scenario.solver_options
    delay = plant.delay_seconds
    disturbance = scenario.disturbance
    rng = (
        np.random.default_rng(scenario.sensor_noise.seed)
        if scenario.sensor_noise is not None and scenario.sensor_noise.std > 0.0
        else None
    )
    state = initial_state
    times: list[float] = []
    references: list[float] = []
    outputs: list[float] = []
    controls: list[float] = []
    applied_controls: list[float] = []
    states: list[tuple[float, ...]] = []
    diagnostics: list[str] = []
    history: list[float] = []

    for index in range(intervals + 1):
        time = index * step
        reference = _reference_value(scenario.reference, time)
        output = _output_from_state(plant, state)
        if disturbance is not None and disturbance.target == "plant_output":
            output += disturbance.value(time)
        dt = 0.0 if index == 0 else step
        measured_output = (
            scenario.sensor.apply(output, dt) if scenario.sensor is not None else output
        )
        if rng is not None and scenario.sensor_noise is not None:
            measured_output += float(rng.normal(0.0, scenario.sensor_noise.std))
        signals: dict[str, float] = {
            "error": reference - measured_output,
            "reference": reference,
            "output": measured_output,
            "measured_output": measured_output,
            "plant_output": output,
        }
        control = _control_value(controller, signals, dt)
        effective_control = (
            scenario.actuator.apply(control, dt) if scenario.actuator is not None else control
        )
        history.append(effective_control)
        applied = (
            effective_control if delay == 0.0 else _delayed_control_at(time, delay, history, step)
        )
        if disturbance is not None and disturbance.target == "plant_input":
            applied += disturbance.value(time)
        times.append(time)
        references.append(reference)
        outputs.append(output)
        controls.append(control)
        applied_controls.append(applied)
        states.append(state)
        if index < intervals:
            state = _integrate_continuous_interval(
                plant=plant,
                state=state,
                history=history,
                step=step,
                delay=delay,
                interval_start=time,
                options=options,
                solver=solver,
                diagnostics=diagnostics,
                disturbance=disturbance,
            )

    metrics = _metrics(times, references, outputs, controls, reference=scenario.reference)
    return SimulationResult(
        time=tuple(times),
        reference=tuple(references),
        output=tuple(outputs),
        control=tuple(controls),
        applied_control=tuple(applied_controls),
        state=tuple(states),
        metrics=metrics,
        diagnostics=tuple(diagnostics),
        time_domain=TimeDomain.CONTINUOUS,
        horizon=scenario.horizon,
        step=step,
        solver_options=options,
        engine_versions=tuple(controller.engine_versions),
        simulation_version=SIMULATION_SEMANTICS_VERSION,
    )


def simulate(
    scenario: SimulationScenario,
    solver: ContinuousSolver | None = None,
) -> SimulationResult:
    """Ejecuta una simulación en lazo cerrado y devuelve sus series y métricas."""

    intervals, initial_state = _validate_scenario(scenario)
    plant = scenario.plant
    if plant.time_domain is TimeDomain.CONTINUOUS:
        if plant.delay_samples != 0:
            raise SimulationValidationError(
                "El retardo continuo no está soportado en esta etapa; use una planta discreta.",
                code="retardo_continuo_no_soportado",
                context={"delay_samples": plant.delay_samples},
            )
        if solver is None or not isinstance(solver, ContinuousSolver):
            raise SimulationValidationError(
                "Una planta continua requiere un solucionador que cumpla ContinuousSolver.",
                code="solucionador_requerido",
            )
        return _simulate_continuous(scenario, initial_state, intervals, solver)
    return _simulate_discrete(scenario, initial_state, intervals)


def validate_scenario(
    scenario: SimulationScenario,
    *,
    has_continuous_solver: bool = True,
) -> None:
    """Valida un escenario sin ejecutarlo, incluidas sus restricciones de dominio."""

    _validate_scenario(scenario)
    plant = scenario.plant
    if plant.time_domain is TimeDomain.CONTINUOUS:
        if plant.delay_samples != 0:
            raise SimulationValidationError(
                "El retardo continuo no está soportado en esta etapa; use una planta discreta.",
                code="retardo_continuo_no_soportado",
                context={"delay_samples": plant.delay_samples},
            )
        if not has_continuous_solver:
            raise SimulationValidationError(
                "Una planta continua requiere un solucionador disponible.",
                code="solucionador_requerido",
            )


__all__ = ["simulate", "validate_scenario", "validate_solver_options"]
