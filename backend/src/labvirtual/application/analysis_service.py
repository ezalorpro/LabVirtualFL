"""Casos de uso de análisis clásico y sintonización PID."""

from __future__ import annotations

import csv
import io
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from labvirtual.application.ports import Repository
from labvirtual.application.services import get_plant
from labvirtual.application.simulations import (
    PlantRealizer,
    plant_from_record,
    reference_from_dict,
    solver_options_from_dict,
)
from labvirtual.domain.analysis import (
    AnalysisValidationError,
    ClosedLoopSensitivityResult,
    FopdtModel,
    FrequencyResponse,
    ParametricSweepResult,
    PidGains,
    PolesZeros,
    RootLocusResult,
    StabilityMargins,
    TuningResult,
    closed_loop_sensitivities,
    cohen_coon,
    fit_fopdt_step,
    frequency_response,
    impulse_response,
    log_frequency_grid,
    parametric_pid_sweep,
    poles_zeros,
    root_locus,
    stability_margins,
    step_response,
    ziegler_nichols_open_loop,
    ziegler_nichols_ultimate,
)
from labvirtual.domain.control import (
    PidController,
    TimeDomain,
    TransferFunctionPlant,
    to_transfer_function,
)
from labvirtual.domain.simulation import (
    ContinuousSolver,
    SimulationResult,
    SimulationScenario,
    simulate,
)


@dataclass(frozen=True)
class ManualTuningResult:
    """Respuesta en lazo cerrado y límites del PID ajustado manualmente."""

    gains: PidGains
    output_min: float | None
    output_max: float | None
    result: SimulationResult


def _plant_tf(repository: Repository, plant_id: str) -> TransferFunctionPlant:
    return to_transfer_function(plant_from_record(get_plant(repository, plant_id)))


def _frequency_range(
    plant: TransferFunctionPlant,
    min_frequency: float | None,
    max_frequency: float | None,
) -> tuple[float, float]:
    if plant.time_domain is TimeDomain.DISCRETE:
        assert plant.sample_time is not None
        nyquist = math.pi / plant.sample_time
        maximum = max_frequency if max_frequency is not None else nyquist * 0.999
        minimum = min_frequency if min_frequency is not None else min(1e-3, maximum / 1000.0)
        return minimum, maximum
    minimum = min_frequency if min_frequency is not None else 1e-3
    maximum = max_frequency if max_frequency is not None else 1e2
    return minimum, maximum


def frequency_analysis(
    repository: Repository,
    plant_id: str,
    *,
    min_frequency: float | None = None,
    max_frequency: float | None = None,
    points: int = 200,
) -> FrequencyResponse:
    plant = _plant_tf(repository, plant_id)
    minimum, maximum = _frequency_range(plant, min_frequency, max_frequency)
    grid = log_frequency_grid(minimum, maximum, points)
    return frequency_response(plant, grid)


def margins_analysis(
    repository: Repository,
    plant_id: str,
    *,
    min_frequency: float | None = None,
    max_frequency: float | None = None,
    points: int = 2000,
) -> StabilityMargins:
    plant = _plant_tf(repository, plant_id)
    minimum, maximum = _frequency_range(plant, min_frequency, max_frequency)
    return stability_margins(
        plant,
        min_frequency=minimum,
        max_frequency=maximum,
        points=points,
    )


def poles_zeros_analysis(
    repository: Repository,
    plant_id: str,
    *,
    pade_order: int = 4,
) -> PolesZeros:
    return poles_zeros(
        plant_from_record(get_plant(repository, plant_id)),
        pade_order=pade_order,
    )


def step_analysis(
    repository: Repository,
    plant_id: str,
    *,
    horizon: float,
    step: float,
    initial_state: Sequence[float] = (),
    solver_options: Mapping[str, object] | None = None,
    plant_realizer: PlantRealizer,
    solver: ContinuousSolver | None,
) -> SimulationResult:
    plant = plant_from_record(get_plant(repository, plant_id))
    model = plant_realizer(plant)
    options, _ = solver_options_from_dict(solver_options)
    return step_response(
        model,
        horizon=horizon,
        step=step,
        initial_state=initial_state,
        solver=solver,
        solver_options=options,
    )


def impulse_analysis(
    repository: Repository,
    plant_id: str,
    *,
    horizon: float,
    step: float,
    initial_state: Sequence[float] = (),
    solver_options: Mapping[str, object] | None = None,
    plant_realizer: PlantRealizer,
    solver: ContinuousSolver | None,
) -> SimulationResult:
    plant = plant_from_record(get_plant(repository, plant_id))
    model = plant_realizer(plant)
    options, _ = solver_options_from_dict(solver_options)
    return impulse_response(
        model,
        horizon=horizon,
        step=step,
        initial_state=initial_state,
        solver=solver,
        solver_options=options,
    )


def root_locus_analysis(
    repository: Repository,
    plant_id: str,
    *,
    max_gain: float = 100.0,
    points: int = 200,
    pade_order: int = 4,
) -> RootLocusResult:
    plant = plant_from_record(get_plant(repository, plant_id))
    return root_locus(plant, max_gain=max_gain, points=points, pade_order=pade_order)


def tune_pid_analysis(
    repository: Repository,
    plant_id: str,
    *,
    controller_type: str = "pid",
    method: str = "ziegler_nichols_ultimate",
    fopdt: FopdtModel | None = None,
    csv_text: str | None = None,
    step_amplitude: float = 1.0,
) -> TuningResult:
    get_plant(repository, plant_id)
    if method == "ziegler_nichols_ultimate":
        plant = _plant_tf(repository, plant_id)
        return ziegler_nichols_ultimate(plant, controller_type=controller_type)
    if method == "ziegler_nichols_open_loop":
        if fopdt is None:
            raise AnalysisValidationError(
                "El método Ziegler-Nichols en lazo abierto requiere el modelo FOPDT "
                "(ganancia, constante de tiempo y tiempo muerto).",
                code="modelo_fopdt_requerido",
            )
        return ziegler_nichols_open_loop(fopdt, controller_type=controller_type)
    if method == "cohen_coon":
        if fopdt is None:
            raise AnalysisValidationError(
                "El método Cohen-Coon requiere el modelo FOPDT (ganancia, "
                "constante de tiempo y tiempo muerto).",
                code="modelo_fopdt_requerido",
            )
        return cohen_coon(fopdt, controller_type=controller_type)
    if method == "fopdt_csv":
        if csv_text is None or not csv_text.strip():
            raise AnalysisValidationError(
                "El ajuste desde CSV requiere el contenido del archivo.",
                code="csv_requerido",
            )
        times, responses = _parse_step_csv(csv_text)
        model, fit = fit_fopdt_step(
            times,
            responses,
            step_amplitude=step_amplitude,
        )
        result = cohen_coon(model, controller_type=controller_type)
        return replace(result, method="fopdt_csv", fopdt=model, fit=fit)
    raise AnalysisValidationError(
        f"Método de sintonización no soportado: {method}.",
        code="metodo_sintonizacion_no_soportado",
        context={"method": method},
    )


def _parse_step_csv(text: str) -> tuple[list[float], list[float]]:
    lines = [
        line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")
    ]
    if not lines:
        raise AnalysisValidationError(
            "El CSV no contiene filas de datos.",
            code="csv_invalido",
        )
    delimiter = ";" if ";" in lines[0] and "," not in lines[0] else ","
    rows = [
        [cell.strip() for cell in row]
        for row in csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter)
        if row
    ]
    if not rows:
        raise AnalysisValidationError(
            "El CSV no contiene filas de datos.",
            code="csv_invalido",
        )
    if len(rows) > 100001:
        raise AnalysisValidationError(
            "El CSV supera el máximo de 100 000 muestras.",
            code="csv_invalido",
        )
    header = [cell.lower() for cell in rows[0]]
    time_column = _find_column(header, ("time", "tiempo", "t"))
    response_column = _find_column(
        header,
        ("response", "respuesta", "output", "salida", "value", "valor", "y"),
    )
    if time_column is not None or response_column is not None:
        if time_column is None or response_column is None:
            raise AnalysisValidationError(
                "El encabezado CSV debe incluir columnas de tiempo y respuesta.",
                code="csv_invalido",
            )
        data_rows = rows[1:]
    else:
        time_column = 0
        response_column = 1
        data_rows = rows
    if len(data_rows) < 3:
        raise AnalysisValidationError(
            "El CSV debe incluir al menos tres muestras de tiempo y respuesta.",
            code="csv_invalido",
        )
    times: list[float] = []
    responses: list[float] = []
    for row_index, row in enumerate(data_rows, start=1):
        if len(row) <= max(time_column, response_column):
            raise AnalysisValidationError(
                f"La fila {row_index} del CSV no tiene las columnas requeridas.",
                code="csv_invalido",
            )
        try:
            times.append(float(row[time_column]))
            responses.append(float(row[response_column]))
        except ValueError as exc:
            raise AnalysisValidationError(
                f"La fila {row_index} del CSV contiene un valor no numérico.",
                code="csv_invalido",
            ) from exc
    return times, responses


def _find_column(header: list[str], aliases: tuple[str, ...]) -> int | None:
    for index, name in enumerate(header):
        if name in aliases:
            return index
    return None


def manual_tuning_analysis(
    repository: Repository,
    plant_id: str,
    *,
    kp: float,
    ki: float,
    kd: float,
    output_min: float | None,
    output_max: float | None,
    horizon: float,
    step: float,
    reference: Mapping[str, object],
    initial_state: Sequence[float],
    solver_options: Mapping[str, object],
    plant_realizer: PlantRealizer,
    solver: ContinuousSolver | None,
) -> ManualTuningResult:
    """Simula lazo cerrado con un PID definido por el usuario, sin persistirlo."""

    plant = plant_from_record(get_plant(repository, plant_id))
    model = plant_realizer(plant)
    controller = PidController(
        kp=kp,
        ki=ki,
        kd=kd,
        output_min=output_min,
        output_max=output_max,
    )
    reference_object = reference_from_dict(reference)
    options, _ = solver_options_from_dict(solver_options)
    try:
        initial = tuple(float(value) for value in initial_state)
    except (TypeError, ValueError) as exc:
        raise AnalysisValidationError(
            "El estado inicial debe contener números.",
            code="estado_inicial_invalido",
        ) from exc
    scenario = SimulationScenario(
        plant=model,
        controller=controller,
        reference=reference_object,
        horizon=horizon,
        step=step,
        initial_state=initial,
        solver_options=options,
    )
    result = simulate(scenario, solver=solver)
    return ManualTuningResult(
        gains=PidGains(kp=float(kp), ki=float(ki), kd=float(kd)),
        output_min=output_min,
        output_max=output_max,
        result=result,
    )


def closed_loop_analysis(
    repository: Repository,
    plant_id: str,
    *,
    kp: float,
    ki: float = 0.0,
    kd: float = 0.0,
    min_frequency: float | None = None,
    max_frequency: float | None = None,
    points: int = 200,
) -> ClosedLoopSensitivityResult:
    plant = plant_from_record(get_plant(repository, plant_id))
    return closed_loop_sensitivities(
        plant,
        kp=kp,
        ki=ki,
        kd=kd,
        min_frequency=min_frequency,
        max_frequency=max_frequency,
        points=points,
    )


def parametric_sweep_analysis(
    repository: Repository,
    plant_id: str,
    *,
    parameter: str,
    values: Sequence[float],
    kp: float,
    ki: float = 0.0,
    kd: float = 0.0,
    horizon: float,
    step: float,
    solver_options: Mapping[str, object] | None = None,
    plant_realizer: PlantRealizer,
    solver: ContinuousSolver | None,
) -> ParametricSweepResult:
    plant = plant_from_record(get_plant(repository, plant_id))
    model = plant_realizer(plant)
    options, _ = solver_options_from_dict(solver_options)
    return parametric_pid_sweep(
        model,
        parameter=parameter,
        values=values,
        kp=kp,
        ki=ki,
        kd=kd,
        horizon=horizon,
        step=step,
        solver=solver,
        solver_options=options,
    )
