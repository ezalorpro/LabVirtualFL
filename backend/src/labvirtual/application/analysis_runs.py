"""Persistencia de análisis clásicos y sintonizaciones como artefactos del proyecto."""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from typing import Any

from labvirtual.application import services
from labvirtual.application.artifacts import ArtifactStore
from labvirtual.application.errors import NotFoundError
from labvirtual.application.models import AnalysisRunRecord
from labvirtual.application.ports import Repository
from labvirtual.domain.analysis import ANALYSIS_SEMANTICS_VERSION


def store_analysis_run(
    repository: Repository,
    artifact_store: ArtifactStore,
    *,
    project_id: str,
    plant_id: str | None,
    kind: str,
    name: str | None,
    parameters: Mapping[str, Any],
    payload: Mapping[str, Any],
    engine_version: str = ANALYSIS_SEMANTICS_VERSION,
) -> AnalysisRunRecord:
    """Guarda el resultado en un artefacto JSON y registra el análisis."""

    services.get_project(repository, project_id)
    artifact_name = f"{project_id}/analyses/{uuid.uuid4().hex}.json"
    content = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    written = artifact_store.write_text(artifact_name, content)
    return repository.create_analysis_run(
        project_id=project_id,
        plant_id=plant_id,
        kind=kind,
        name=name,
        parameters=dict(parameters),
        result=dict(payload),
        engine_version=engine_version,
        artifact_relative_path=written.relative_path,
        artifact_sha256=written.sha256,
        artifact_size_bytes=written.size_bytes,
    )


def list_analysis_runs(repository: Repository, project_id: str) -> list[AnalysisRunRecord]:
    services.get_project(repository, project_id)
    return repository.list_analysis_runs(project_id)


def get_analysis_run(repository: Repository, analysis_id: str) -> AnalysisRunRecord:
    record = repository.get_analysis_run(analysis_id)
    if record is None:
        raise NotFoundError(
            f"Análisis guardado no encontrado: {analysis_id}.",
            code="analisis_no_encontrado",
        )
    return record


def read_analysis_artifact(
    repository: Repository,
    artifact_store: ArtifactStore,
    analysis_id: str,
) -> tuple[AnalysisRunRecord, bytes]:
    record = get_analysis_run(repository, analysis_id)
    if record.artifact_relative_path is None:
        raise NotFoundError(
            "El análisis guardado no tiene artefacto descargable.",
            code="artefacto_faltante",
        )
    content = artifact_store.read_bytes(
        record.artifact_relative_path,
        expected_sha256=record.artifact_sha256,
        expected_size=record.artifact_size_bytes,
    )
    return record, content
