"""Serialización JSON de registros y resultados."""

from __future__ import annotations

import dataclasses
from datetime import datetime
from typing import Any

from labvirtual.application.fuzzy_codec import system_to_dict
from labvirtual.application.models import (
    ArtifactRecord,
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
    ProjectRecord,
    SimulationRecord,
    SimulationResultRecord,
)
from labvirtual.domain.fuzzy import EvaluationResult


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
        "numerator": list(definition.get("numerator", [])),
        "denominator": list(definition.get("denominator", [])),
        "sample_time": definition.get("sample_time"),
        "delay_samples": definition.get("delay_samples", int(record.delay)),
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
