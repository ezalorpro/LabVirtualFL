"""Puertos que la aplicación necesita de la persistencia."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Protocol

from labvirtual.application.models import (
    AnalysisRunRecord,
    ArtifactInput,
    ArtifactRecord,
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
    ProjectRecord,
    SimulationRecord,
    SimulationResultRecord,
)
from labvirtual.domain.fuzzy import MamdaniSystem, TskSystem


class Repository(Protocol):
    def list_projects(self, *, include_archived: bool = False) -> list[ProjectRecord]: ...

    def get_project(self, project_id: str) -> ProjectRecord | None: ...

    def create_project(self, name: str, description: str | None) -> ProjectRecord: ...

    def update_project(
        self,
        project_id: str,
        changes: Mapping[str, Any],
    ) -> ProjectRecord | None: ...

    def archive_project(self, project_id: str) -> bool: ...

    def list_plants(
        self,
        project_id: str,
        *,
        include_archived: bool = False,
    ) -> list[PlantRecord]: ...

    def get_plant(self, plant_id: str) -> PlantRecord | None: ...

    def create_plant(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        representation: str,
        time_domain: str,
        definition: Mapping[str, Any],
        delay: float,
    ) -> PlantRecord: ...

    def update_plant(
        self,
        plant_id: str,
        changes: Mapping[str, Any],
    ) -> PlantRecord | None: ...

    def archive_plant(self, plant_id: str) -> bool: ...

    def list_fuzzy_systems(
        self,
        project_id: str,
        *,
        include_archived: bool = False,
    ) -> list[FuzzySystemRecord]: ...

    def get_fuzzy_system(self, fuzzy_system_id: str) -> FuzzySystemRecord | None: ...

    def create_fuzzy_system(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        system: MamdaniSystem | TskSystem,
    ) -> FuzzySystemRecord: ...

    def update_fuzzy_system(
        self,
        fuzzy_system_id: str,
        *,
        name: str,
        description: str | None,
        system: MamdaniSystem | TskSystem,
    ) -> FuzzySystemRecord | None: ...

    def archive_fuzzy_system(self, fuzzy_system_id: str) -> bool: ...

    def list_controllers(
        self,
        project_id: str,
        *,
        include_archived: bool = False,
    ) -> list[ControllerRecord]: ...

    def get_controller(self, controller_id: str) -> ControllerRecord | None: ...

    def create_controller(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        kind: str,
        definition: Mapping[str, Any],
        fuzzy_system_id: str | None = None,
        fuzzy_system_links: Sequence[tuple[str, str]] | None = None,
    ) -> ControllerRecord: ...

    def update_controller(
        self,
        controller_id: str,
        changes: Mapping[str, Any],
    ) -> ControllerRecord | None: ...

    def archive_controller(self, controller_id: str) -> bool: ...

    def create_simulation(
        self,
        *,
        project_id: str,
        plant_id: str | None,
        controller_id: str | None,
        name: str | None,
        engine_version: str,
        solver: Mapping[str, Any],
        scenario: Mapping[str, Any],
        resolved_snapshot: Mapping[str, Any],
    ) -> SimulationRecord: ...

    def list_simulations(self, project_id: str) -> list[SimulationRecord]: ...

    def get_simulation(self, simulation_id: str) -> SimulationRecord | None: ...

    def cancel_simulation(self, simulation_id: str) -> SimulationRecord | None: ...

    def claim_next_simulation(self, worker_id: str) -> SimulationRecord | None: ...

    def recover_stale_simulations(self, *, older_than: datetime) -> int: ...

    def mark_simulation_cancelled(self, simulation_id: str) -> SimulationRecord | None: ...

    def complete_simulation(
        self,
        *,
        simulation_id: str,
        summary: Mapping[str, Any],
        sample_count: int,
        artifacts: Sequence[ArtifactInput],
    ) -> SimulationResultRecord | None: ...

    def fail_simulation(
        self,
        simulation_id: str,
        *,
        error_code: str,
        error_message: str,
    ) -> None: ...

    def get_simulation_result(
        self,
        simulation_id: str,
    ) -> tuple[SimulationResultRecord | None, list[ArtifactRecord]]: ...

    def get_artifact(self, artifact_id: str) -> ArtifactRecord | None: ...

    def create_analysis_run(
        self,
        *,
        project_id: str,
        plant_id: str | None,
        kind: str,
        name: str | None,
        parameters: Mapping[str, Any],
        result: Mapping[str, Any],
        engine_version: str,
        artifact_relative_path: str | None,
        artifact_sha256: str | None,
        artifact_size_bytes: int | None,
    ) -> AnalysisRunRecord: ...

    def list_analysis_runs(self, project_id: str) -> list[AnalysisRunRecord]: ...

    def get_analysis_run(self, analysis_id: str) -> AnalysisRunRecord | None: ...
