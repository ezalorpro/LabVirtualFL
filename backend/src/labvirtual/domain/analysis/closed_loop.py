"""Sensibilidades en lazo cerrado (Gang of Four) y barridos paramétricos PID."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Real

import numpy as np

from ..control import PidController, StateSpaceModel, TimeDomain, TransferFunctionPlant
from ..simulation import (
    ContinuousSolver,
    SimulationScenario,
    SolverOptions,
    StepReference,
    simulate,
)
from .errors import AnalysisValidationError
from .frequency import _validate_plant, log_frequency_grid


@dataclass(frozen=True)
class ClosedLoopSensitivityResult:
    """Respuestas en magnitud (dB) de S, T, CS y PS junto con los picos Ms y Mt."""

    time_domain: TimeDomain
    frequencies: tuple[float, ...]
    sensitivity_db: tuple[float | None, ...]
    complementary_db: tuple[float | None, ...]
    control_sensitivity_db: tuple[float | None, ...]
    load_sensitivity_db: tuple[float | None, ...]
    ms_peak: float | None
    mt_peak: float | None
    kp: float
    ki: float
    kd: float


@dataclass(frozen=True)
class ParametricSweepRun:
    """Respuesta temporal y métricas para un valor del parámetro barrido."""

    value: float
    time: tuple[float, ...]
    output: tuple[float, ...]
    applied_control: tuple[float, ...]
    metrics: dict[str, float | None]


@dataclass(frozen=True)
class ParametricSweepResult:
    """Conjunto de ejecuciones para un barrido paramétrico de controlador PID."""

    parameter: str
    values: tuple[float, ...]
    runs: tuple[ParametricSweepRun, ...]


def _finite(value: object, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise AnalysisValidationError(
            f"{name} debe ser un número.",
            code="parametro_invalido",
            context={"name": name},
        )
    result = float(value)
    if not math.isfinite(result):
        raise AnalysisValidationError(
            f"{name} debe ser finito.",
            code="parametro_invalido",
            context={"name": name},
        )
    return result


def _mag_to_db(magnitudes: np.ndarray) -> tuple[float | None, ...]:
    result: list[float | None] = []
    for raw in magnitudes:
        mag = float(raw)
        if not math.isfinite(mag) or mag <= 0.0:
            result.append(None)
        else:
            result.append(float(20.0 * math.log10(mag)))
    return tuple(result)


def closed_loop_sensitivities(
    plant: TransferFunctionPlant | StateSpaceModel,
    *,
    kp: float,
    ki: float = 0.0,
    kd: float = 0.0,
    min_frequency: float | None = None,
    max_frequency: float | None = None,
    points: int = 200,
) -> ClosedLoopSensitivityResult:
    """Calcula S, T, CS y PS para el lazo unitario con un controlador PID."""

    tf = _validate_plant(plant)
    kp_val = _finite(kp, name="kp")
    ki_val = _finite(ki, name="ki")
    kd_val = _finite(kd, name="kd")

    if tf.time_domain is TimeDomain.DISCRETE:
        assert tf.sample_time is not None
        nyquist = math.pi / tf.sample_time
        maximum = max_frequency if max_frequency is not None else nyquist * 0.999
        minimum = min_frequency if min_frequency is not None else min(1e-3, maximum / 1000.0)
    else:
        minimum = min_frequency if min_frequency is not None else 1e-3
        maximum = max_frequency if max_frequency is not None else 1e2

    frequencies = log_frequency_grid(minimum, maximum, points)
    omega = np.asarray(frequencies, dtype=np.float64)
    numerator = np.asarray(tf.numerator, dtype=np.float64)
    denominator = np.asarray(tf.denominator, dtype=np.float64)

    if tf.time_domain is TimeDomain.CONTINUOUS:
        s = 1j * omega
        plant_values = np.polyval(numerator, s) / np.polyval(denominator, s)
        if tf.delay_seconds > 0.0:
            plant_values = plant_values * np.exp(-1j * omega * tf.delay_seconds)
        controller_values = kp_val + (ki_val / s) + (kd_val * s)
    else:
        assert tf.sample_time is not None
        ts = tf.sample_time
        z = np.exp(1j * omega * ts)
        plant_values = np.polyval(numerator, z) / np.polyval(denominator, z)
        if tf.delay_samples > 0:
            plant_values = plant_values * (z ** (-tf.delay_samples))
        if ki_val == 0.0:
            integral = np.zeros_like(z)
        else:
            integral = np.where(
                np.abs(z - 1.0) > 1e-14,
                (ki_val * ts * z) / np.where(np.abs(z - 1.0) > 1e-14, z - 1.0, 1.0),
                np.inf,
            )
        derivative = kd_val * (z - 1.0) / (ts * z)
        controller_values = kp_val + integral + derivative

    loop = plant_values * controller_values
    denom = 1.0 + loop
    safe_denom = np.where(np.abs(denom) > 1e-15, denom, np.nan + 0j)

    s_tf = 1.0 / safe_denom
    t_tf = loop / safe_denom
    cs_tf = controller_values / safe_denom
    ps_tf = plant_values / safe_denom

    s_mag = np.abs(s_tf)
    t_mag = np.abs(t_tf)
    finite_s = s_mag[np.isfinite(s_mag)]
    finite_t = t_mag[np.isfinite(t_mag)]

    return ClosedLoopSensitivityResult(
        time_domain=tf.time_domain,
        frequencies=frequencies,
        sensitivity_db=_mag_to_db(s_mag),
        complementary_db=_mag_to_db(t_mag),
        control_sensitivity_db=_mag_to_db(np.abs(cs_tf)),
        load_sensitivity_db=_mag_to_db(np.abs(ps_tf)),
        ms_peak=float(np.max(finite_s)) if finite_s.size > 0 else None,
        mt_peak=float(np.max(finite_t)) if finite_t.size > 0 else None,
        kp=kp_val,
        ki=ki_val,
        kd=kd_val,
    )


def parametric_pid_sweep(
    plant: StateSpaceModel,
    *,
    parameter: str,
    values: Sequence[float],
    kp: float,
    ki: float = 0.0,
    kd: float = 0.0,
    horizon: float,
    step: float,
    solver: ContinuousSolver | None = None,
    solver_options: SolverOptions | None = None,
) -> ParametricSweepResult:
    """Ejecuta de 2 a 6 simulaciones variando un único parámetro PID."""

    if parameter not in {"kp", "ki", "kd"}:
        raise AnalysisValidationError(
            "El parámetro a barrer debe ser 'kp', 'ki' o 'kd'.",
            code="parametro_invalido",
            context={"parameter": parameter},
        )
    if len(values) < 2 or len(values) > 6:
        raise AnalysisValidationError(
            "El barrido paramétrico requiere entre 2 y 6 valores.",
            code="barrido_invalido",
            context={"count": len(values)},
        )

    clean_values = tuple(_finite(item, name=parameter) for item in values)
    base_kp = _finite(kp, name="kp")
    base_ki = _finite(ki, name="ki")
    base_kd = _finite(kd, name="kd")
    options = solver_options if solver_options is not None else SolverOptions()

    runs: list[ParametricSweepRun] = []
    for val in clean_values:
        curr_kp = val if parameter == "kp" else base_kp
        curr_ki = val if parameter == "ki" else base_ki
        curr_kd = val if parameter == "kd" else base_kd
        scenario = SimulationScenario(
            plant=plant,
            controller=PidController(kp=curr_kp, ki=curr_ki, kd=curr_kd),
            reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
            horizon=horizon,
            step=step,
            solver_options=options,
        )
        result = simulate(scenario, solver=solver)
        runs.append(
            ParametricSweepRun(
                value=val,
                time=result.time,
                output=result.output,
                applied_control=result.applied_control,
                metrics=dict(result.metrics),
            )
        )

    return ParametricSweepResult(
        parameter=parameter,
        values=clean_values,
        runs=tuple(runs),
    )
