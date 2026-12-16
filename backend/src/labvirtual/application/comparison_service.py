"""Comparación de simulaciones terminadas de un proyecto."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from labvirtual.application import services
from labvirtual.application.artifacts import ArtifactStore
from labvirtual.application.errors import (
    ArtifactIntegrityError,
    ConflictError,
    NotFoundError,
)
from labvirtual.application.models import (
    ArtifactRecord,
    SimulationRecord,
    SimulationResultRecord,
)
from labvirtual.application.ports import Repository


@dataclass(frozen=True)
class ComparisonEntry:
    simulation: SimulationRecord
    result_record: SimulationResultRecord
    payload: dict[str, Any]
    artifacts: tuple[ArtifactRecord, ...]


@dataclass(frozen=True)
class ComparisonResult:
    project_id: str
    entries: tuple[ComparisonEntry, ...]


def compare_simulations(
    repository: Repository,
    artifact_store: ArtifactStore,
    project_id: str,
    simulation_ids: list[str],
) -> ComparisonResult:
    """Devuelve métricas, configuración y series de dos a cuatro ejecuciones exitosas."""

    services.get_project(repository, project_id)
    if len(simulation_ids) < 2 or len(simulation_ids) > 4:
        raise ConflictError(
            "La comparación requiere entre dos y cuatro simulaciones.",
            code="comparacion_invalida",
        )
    if len(set(simulation_ids)) != len(simulation_ids):
        raise ConflictError(
            "La comparación no admite simulaciones repetidas.",
            code="comparacion_invalida",
        )
    entries: list[ComparisonEntry] = []
    for simulation_id in simulation_ids:
        simulation = services.get_simulation(repository, simulation_id)
        if simulation.project_id != project_id:
            raise NotFoundError(
                f"La simulación {simulation_id} no pertenece al proyecto.",
                code="simulacion_no_encontrada",
            )
        if simulation.status != "succeeded":
            raise ConflictError(
                f"La simulación {simulation_id} no está terminada correctamente.",
                code="simulacion_sin_resultado",
            )
        result_record, artifacts = services.get_simulation_result(
            repository,
            simulation_id,
        )
        result_artifact = next(
            (
                artifact
                for artifact in artifacts
                if artifact.kind == "result" and artifact.format == "json"
            ),
            None,
        )
        if result_artifact is None:
            raise ConflictError(
                f"La simulación {simulation_id} no tiene resultado JSON.",
                code="resultado_no_disponible",
            )
        raw = artifact_store.read_bytes(
            result_artifact.relative_path,
            expected_sha256=result_artifact.sha256,
            expected_size=result_artifact.size_bytes,
        )
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ArtifactIntegrityError(
                "El resultado de una simulación no es JSON válido.",
                code="resultado_corrupto",
            ) from exc
        if not isinstance(payload, dict):
            raise ArtifactIntegrityError(
                "El resultado de una simulación no es un objeto JSON.",
                code="resultado_corrupto",
            )
        entries.append(
            ComparisonEntry(
                simulation=simulation,
                result_record=result_record,
                payload=payload,
                artifacts=tuple(artifacts),
            )
        )
    return ComparisonResult(project_id=project_id, entries=tuple(entries))
