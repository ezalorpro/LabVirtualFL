"""Serialización JSON de registros y resultados."""

from __future__ import annotations

import dataclasses
from datetime import datetime
from typing import Any

from labvirtual.application.analysis_service import ManualTuningResult
from labvirtual.application.comparison_service import ComparisonResult
from labvirtual.application.fuzzy_codec import system_to_dict
from labvirtual.application.models import (
    AnalysisRunRecord,
    ArtifactRecord,
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
    ProjectRecord,
    SimulationRecord,
    SimulationResultRecord,
)
from labvirtual.application.surface_service import SurfaceResult
from labvirtual.domain.analysis import (
    ClosedLoopSensitivityResult,
    ComplexPair,
    FrequencyResponse,
    ParametricSweepResult,
    PolesZeros,
    RootLocusResult,
    StabilityMargins,
    TuningResult,
)
from labvirtual.domain.fuzzy import CoverageAuditResult, EvaluationResult
from labvirtual.domain.simulation import SimulationResult as DomainSimulationResult


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def project_dict(record: ProjectRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "name": record.name,
        "description": record.description,
        "created_at": _iso(record.created_at),
        "updated_at": _iso(record.updated_at),
        "archived_at": _iso(record.archived_at),
    }


def plant_dict(record: PlantRecord) -> dict[str, Any]:
    definition = record.definition
    return {
        "id": record.id,
        "project_id": record.project_id,
        "name": record.name,
        "description": record.description,
        "representation": record.representation,
        "time_domain": record.time_domain,
        "numerator": (
            list(definition.get("numerator", []))
            if record.representation == "transfer_function"
            else None
        ),
        "denominator": (
            list(definition.get("denominator", []))
            if record.representation == "transfer_function"
            else None
        ),
        "a": (
            [list(row) for row in definition.get("a", [])]
            if record.representation == "state_space"
            else None
        ),
        "b": (
            [list(row) for row in definition.get("b", [])]
            if record.representation == "state_space"
            else None
        ),
        "c": (
            [list(row) for row in definition.get("c", [])]
            if record.representation == "state_space"
            else None
        ),
        "d": (
            [list(row) for row in definition.get("d", [])]
            if record.representation == "state_space"
            else None
        ),
        "sample_time": definition.get("sample_time"),
        "delay_samples": definition.get("delay_samples", int(record.delay)),
        "delay_seconds": definition.get(
            "delay_seconds",
            float(record.delay) if record.time_domain == "continuous" else 0.0,
        ),
        "created_at": _iso(record.created_at),
        "updated_at": _iso(record.updated_at),
        "archived_at": _iso(record.archived_at),
    }


def fuzzy_system_dict(record: FuzzySystemRecord) -> dict[str, Any]:
    data = system_to_dict(record.system)
    return {
        "id": record.id,
        "project_id": record.project_id,
        "name": record.name,
        "description": record.description,
        "inference_type": record.inference_type,
        "definition_version": record.definition_version,
        "config": data["config"],
        "inputs": data["inputs"],
        "outputs": data["outputs"],
        "rules": data["rules"],
        "created_at": _iso(record.created_at),
        "updated_at": _iso(record.updated_at),
        "archived_at": _iso(record.archived_at),
    }


def fuzzy_system_summary(record: FuzzySystemRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "project_id": record.project_id,
        "name": record.name,
        "description": record.description,
        "inference_type": record.inference_type,
        "definition_version": record.definition_version,
        "created_at": _iso(record.created_at),
        "updated_at": _iso(record.updated_at),
        "archived_at": _iso(record.archived_at),
    }


def controller_dict(record: ControllerRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "project_id": record.project_id,
        "name": record.name,
        "description": record.description,
        "kind": record.kind,
        "definition": dict(record.definition),
        "fuzzy_system_id": record.fuzzy_system_id,
        "created_at": _iso(record.created_at),
        "updated_at": _iso(record.updated_at),
        "archived_at": _iso(record.archived_at),
    }


def simulation_dict(
    record: SimulationRecord,
    *,
    include_snapshot: bool = False,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": record.id,
        "project_id": record.project_id,
        "plant_id": record.plant_id,
        "controller_id": record.controller_id,
        "name": record.name,
        "status": record.status,
        "progress": record.progress,
        "engine_version": record.engine_version,
        "solver": dict(record.solver),
        "scenario": dict(record.scenario),
        "cancel_requested": record.cancel_requested,
        "created_at": _iso(record.created_at),
        "queued_at": _iso(record.queued_at),
        "started_at": _iso(record.started_at),
        "finished_at": _iso(record.finished_at),
        "error_code": record.error_code,
        "error_message": record.error_message,
    }
    if include_snapshot:
        data["resolved_snapshot"] = record.resolved_snapshot
    return data


def result_summary_dict(record: SimulationResultRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "simulation_id": record.simulation_id,
        "summary": dict(record.summary),
        "sample_count": record.sample_count,
        "created_at": _iso(record.created_at),
    }


def artifact_dict(record: ArtifactRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "result_id": record.result_id,
        "kind": record.kind,
        "format": record.format,
        "relative_path": record.relative_path,
        "sha256": record.sha256,
        "size_bytes": record.size_bytes,
        "created_at": _iso(record.created_at),
    }


def analysis_run_dict(
    record: AnalysisRunRecord,
    *,
    include_result: bool = False,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": record.id,
        "project_id": record.project_id,
        "plant_id": record.plant_id,
        "kind": record.kind,
        "name": record.name,
        "parameters": dict(record.parameters),
        "engine_version": record.engine_version,
        "artifact": (
            {
                "relative_path": record.artifact_relative_path,
                "sha256": record.artifact_sha256,
                "size_bytes": record.artifact_size_bytes,
            }
            if record.artifact_relative_path is not None
            else None
        ),
        "created_at": _iso(record.created_at),
    }
    if include_result:
        data["result"] = record.result
    return data


def evaluation_dict(result: EvaluationResult) -> dict[str, Any]:
    config = dataclasses.asdict(result.config)
    data: dict[str, Any] = {
        "inference_type": result.inference_type.value,
        "engine_version": result.engine_version,
        "config": config,
        "outputs": dict(result.outputs),
        "input_values": dict(result.input_values),
        "clipped_inputs": [list(item) for item in result.clipped_inputs],
        "output_resolution": result.output_resolution,
        "trace": dataclasses.asdict(result.trace) if result.trace is not None else None,
    }
    return data


def surface_dict(result: SurfaceResult) -> dict[str, Any]:
    return {
        "system_id": result.system_id,
        "system_name": result.system_name,
        "inference_type": result.inference_type,
        "engine_version": result.engine_version,
        "x_variable": result.x_variable,
        "y_variable": result.y_variable,
        "dimension": result.dimension,
        "fixed_inputs": dict(result.fixed_inputs),
        "x_values": list(result.x_values),
        "y_values": list(result.y_values),
        "outputs": {name: [list(row) for row in rows] for name, rows in result.outputs.items()},
    }


def _complex_pairs(pairs: tuple[ComplexPair, ...]) -> list[dict[str, float]]:
    return [{"real": pair.real, "imag": pair.imag} for pair in pairs]


def frequency_response_dict(
    plant_id: str,
    response: FrequencyResponse,
) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "time_domain": response.time_domain.value,
        "frequencies": list(response.frequencies),
        "magnitude": list(response.magnitude),
        "magnitude_db": list(response.magnitude_db),
        "phase_degrees": list(response.phase_degrees),
        "real": list(response.real),
        "imag": list(response.imag),
    }


def margins_dict(plant_id: str, margins: StabilityMargins) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "gain_margin_db": margins.gain_margin_db,
        "phase_margin_degrees": margins.phase_margin_degrees,
        "gain_crossover_frequency": margins.gain_crossover_frequency,
        "phase_crossover_frequency": margins.phase_crossover_frequency,
        "phase_crossover_magnitude": margins.phase_crossover_magnitude,
    }


def poles_zeros_dict(plant_id: str, result: PolesZeros) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "zeros": _complex_pairs(result.zeros),
        "poles": _complex_pairs(result.poles),
    }


def tuning_dict(plant_id: str, result: TuningResult) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "method": result.method,
        "controller_type": result.controller_type,
        "gains": {
            "kp": result.gains.kp,
            "ki": result.gains.ki,
            "kd": result.gains.kd,
        },
        "ultimate_gain": result.ultimate_gain,
        "ultimate_period": result.ultimate_period,
        "fopdt": (
            {
                "gain": result.fopdt.gain,
                "time_constant": result.fopdt.time_constant,
                "delay": result.fopdt.delay,
            }
            if result.fopdt is not None
            else None
        ),
        "fit": (
            {
                "samples": result.fit.samples,
                "step_amplitude": result.fit.step_amplitude,
                "rmse": result.fit.rmse,
                "relative_rmse": result.fit.relative_rmse,
            }
            if result.fit is not None
            else None
        ),
    }


def manual_tuning_dict(
    plant_id: str,
    result: ManualTuningResult,
) -> dict[str, Any]:
    simulation = result.result
    return {
        "plant_id": plant_id,
        "method": "manual",
        "controller_type": "pid",
        "gains": {
            "kp": result.gains.kp,
            "ki": result.gains.ki,
            "kd": result.gains.kd,
        },
        "output_min": result.output_min,
        "output_max": result.output_max,
        "time_domain": simulation.time_domain.value,
        "horizon": simulation.horizon,
        "step": simulation.step,
        "time": list(simulation.time),
        "reference": list(simulation.reference),
        "output": list(simulation.output),
        "control": list(simulation.control),
        "applied_control": list(simulation.applied_control),
        "state": [list(row) for row in simulation.state],
        "metrics": dict(simulation.metrics),
        "diagnostics": list(simulation.diagnostics),
        "engine_versions": [list(pair) for pair in simulation.engine_versions],
        "simulation_version": simulation.simulation_version,
    }


def root_locus_dict(plant_id: str, result: RootLocusResult) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "time_domain": result.time_domain.value,
        "gains": list(result.gains),
        "roots": [
            [{"real": pair.real, "imag": pair.imag} for pair in root_set]
            for root_set in result.roots
        ],
        "branches": [
            [{"real": pair.real, "imag": pair.imag} for pair in branch]
            for branch in result.branches
        ],
        "branch_points": [
            {
                "gain": point.gain,
                "root": {"real": point.root.real, "imag": point.root.imag},
            }
            for point in result.branch_points
        ],
        "zeros": [{"real": pair.real, "imag": pair.imag} for pair in result.zeros],
    }


def closed_loop_dict(plant_id: str, result: ClosedLoopSensitivityResult) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "time_domain": result.time_domain.value,
        "frequencies": list(result.frequencies),
        "sensitivity_db": list(result.sensitivity_db),
        "complementary_db": list(result.complementary_db),
        "control_sensitivity_db": list(result.control_sensitivity_db),
        "load_sensitivity_db": list(result.load_sensitivity_db),
        "ms_peak": result.ms_peak,
        "mt_peak": result.mt_peak,
        "kp": result.kp,
        "ki": result.ki,
        "kd": result.kd,
    }


def parametric_sweep_dict(plant_id: str, result: ParametricSweepResult) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "parameter": result.parameter,
        "values": list(result.values),
        "runs": [
            {
                "value": run.value,
                "time": list(run.time),
                "output": list(run.output),
                "applied_control": list(run.applied_control),
                "metrics": dict(run.metrics),
            }
            for run in result.runs
        ],
    }


def coverage_audit_dict(system_id: str, result: CoverageAuditResult) -> dict[str, Any]:
    return {
        "system_id": system_id,
        "total_points": result.total_points,
        "covered_points": result.covered_points,
        "uncovered_points": result.uncovered_points,
        "coverage_percent": result.coverage_percent,
        "requested_samples_per_input": result.requested_samples_per_input,
        "effective_samples_per_input": result.effective_samples_per_input,
        "uncovered_samples": [dict(sample) for sample in result.uncovered_samples],
    }


def step_response_dict(
    plant_id: str,
    result: DomainSimulationResult,
) -> dict[str, Any]:
    return {
        "plant_id": plant_id,
        "time_domain": result.time_domain.value,
        "horizon": result.horizon,
        "step": result.step,
        "time": list(result.time),
        "input": list(result.applied_control),
        "output": list(result.output),
        "state": [list(row) for row in result.state],
        "diagnostics": list(result.diagnostics),
        "simulation_version": result.simulation_version,
    }


def comparison_dict(result: ComparisonResult) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    metric_names: set[str] = set()
    for entry in result.entries:
        simulation = entry.simulation
        payload = entry.payload
        metrics = payload.get("metrics")
        if isinstance(metrics, dict):
            metric_names.update(str(key) for key in metrics)
        snapshot = simulation.resolved_snapshot
        controller_snapshot = snapshot.get("controller")
        controller_kind: str | None = None
        inference_type: str | None = None
        if isinstance(controller_snapshot, dict):
            raw_kind = controller_snapshot.get("kind")
            controller_kind = str(raw_kind) if raw_kind is not None else None
            fuzzy_system = controller_snapshot.get("fuzzy_system")
            if isinstance(fuzzy_system, dict):
                raw_inference = fuzzy_system.get("inference_type")
                if raw_inference is not None:
                    inference_type = str(raw_inference)
        entries.append(
            {
                "id": simulation.id,
                "name": simulation.name,
                "plant_id": simulation.plant_id,
                "controller_id": simulation.controller_id,
                "status": simulation.status,
                "engine_version": simulation.engine_version,
                "created_at": _iso(simulation.created_at),
                "controller_kind": controller_kind,
                "inference_type": inference_type,
                "solver": dict(simulation.solver),
                "scenario": dict(simulation.scenario),
                "sample_count": entry.result_record.sample_count,
                "metrics": dict(metrics) if isinstance(metrics, dict) else {},
                "series": {
                    "time": payload.get("time", []),
                    "reference": payload.get("reference", []),
                    "output": payload.get("output", []),
                    "control": payload.get("control", []),
                    "applied_control": payload.get("applied_control", []),
                },
                "artifacts": [artifact_dict(item) for item in entry.artifacts],
            }
        )
    return {
        "project_id": result.project_id,
        "metrics": sorted(metric_names),
        "simulations": entries,
    }
