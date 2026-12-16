"""Registros de aplicación independientes del ORM."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from labvirtual.domain.fuzzy import MamdaniSystem, TskSystem


@dataclass(frozen=True)
class ProjectRecord:
    id: str
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None


@dataclass(frozen=True)
class PlantRecord:
    id: str
    project_id: str
    name: str
    description: str | None
    representation: str
    time_domain: str
    definition: dict[str, Any]
    delay: float
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None


@dataclass(frozen=True)
class FuzzySystemRecord:
    id: str
    project_id: str
    name: str
    description: str | None
    inference_type: str
    system: MamdaniSystem | TskSystem
    definition_version: str
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None


@dataclass(frozen=True)
class ControllerRecord:
    id: str
    project_id: str
    name: str
    description: str | None
    kind: str
    definition: dict[str, Any]
    fuzzy_system_id: str | None
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None
    fuzzy_system_refs: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class SimulationRecord:
    id: str
    project_id: str
    plant_id: str | None
    controller_id: str | None
    name: str | None
    status: str
    engine_version: str
    solver: dict[str, Any]
    scenario: dict[str, Any]
    resolved_snapshot: dict[str, Any]
    progress: float
    worker_id: str | None
    heartbeat_at: datetime | None
    cancel_requested: bool
    created_at: datetime
    queued_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error_code: str | None
    error_message: str | None


@dataclass(frozen=True)
class SimulationResultRecord:
    id: str
    simulation_id: str
    summary: dict[str, Any]
    sample_count: int
    created_at: datetime


@dataclass(frozen=True)
class ArtifactRecord:
    id: str
    result_id: str
    kind: str
    format: str
    relative_path: str
    sha256: str
    size_bytes: int
    created_at: datetime


@dataclass(frozen=True)
class ArtifactInput:
    kind: str
    format: str
    relative_path: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class AnalysisRunRecord:
    """Análisis clásico o sintonización persistido en el proyecto."""

    id: str
    project_id: str
    plant_id: str | None
    kind: str
    name: str | None
    parameters: dict[str, Any]
    result: dict[str, Any]
    engine_version: str
    artifact_relative_path: str | None
    artifact_sha256: str | None
    artifact_size_bytes: int | None
    created_at: datetime
