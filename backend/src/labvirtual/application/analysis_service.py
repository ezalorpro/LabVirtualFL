"""Casos de uso de análisis clásico y sintonización PID."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

from labvirtual.application.ports import Repository
from labvirtual.application.services import get_plant
from labvirtual.application.simulations import (
    PlantRealizer,
    plant_from_record,
    solver_options_from_dict,
)
from labvirtual.domain.analysis import (
    AnalysisValidationError,
    FrequencyResponse,
    PolesZeros,
    RootLocusResult,
    StabilityMargins,
    TuningResult,
    frequency_response,
    impulse_response,
    log_frequency_grid,
    poles_zeros,
    root_locus,
    stability_margins,
    step_response,
    ziegler_nichols_ultimate,
)
from labvirtual.domain.control import TimeDomain, TransferFunctionPlant
from labvirtual.domain.simulation import ContinuousSolver, SimulationResult


def _plant_tf(repository: Repository, plant_id: str) -> TransferFunctionPlant:
    return plant_from_record(get_plant(repository, plant_id))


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


def poles_zeros_analysis(repository: Repository, plant_id: str) -> PolesZeros:
    return poles_zeros(_plant_tf(repository, plant_id))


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
    if plant.time_domain is TimeDomain.CONTINUOUS and plant.delay_samples != 0:
        raise AnalysisValidationError(
            "El retardo continuo no está soportado en la respuesta al impulso.",
            code="retardo_continuo_no_soportado",
        )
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
) -> RootLocusResult:
    plant = _plant_tf(repository, plant_id)
    return root_locus(plant, max_gain=max_gain, points=points)


def tune_pid_analysis(
    repository: Repository,
    plant_id: str,
    *,
    controller_type: str = "pid",
) -> TuningResult:
    plant = _plant_tf(repository, plant_id)
    return ziegler_nichols_ultimate(plant, controller_type=controller_type)
