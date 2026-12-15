from __future__ import annotations

import tarfile
from pathlib import Path

import pytest

from labvirtual.application import services
from labvirtual.config import Settings
from labvirtual.infrastructure.backup import (
    BackupError,
    create_backup,
    restore_backup,
)
from labvirtual.infrastructure.persistence.database import Database
from labvirtual.infrastructure.persistence.migrations import upgrade_database
from labvirtual.infrastructure.persistence.repository import SqlAlchemyRepository


def _seed(settings: Settings) -> None:
    upgrade_database(settings.database_url)
    database = Database(settings.database_url)
    repository = SqlAlchemyRepository(database)
    try:
        services.create_project(repository, name="Proyecto original", description="respaldo")
        artifact = settings.artifacts_dir / "resultado" / "result.json"
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text('{"original": true}\n', encoding="utf-8")
    finally:
        database.dispose()


def test_backup_and_restore_roundtrip(test_settings: Settings, tmp_path: Path) -> None:
    _seed(test_settings)
    archive = create_backup(test_settings, tmp_path / "respaldo.tar.gz")
    assert archive.is_file()
    with tarfile.open(archive, "r:gz") as handle:
        names = set(handle.getnames())
    assert {"manifest.json", "labvirtual.sqlite3", "artifacts/resultado/result.json"} <= names

    database = Database(test_settings.database_url)
    repository = SqlAlchemyRepository(database)
    try:
        services.create_project(repository, name="Proyecto posterior", description=None)
    finally:
        database.dispose()
    artifact = test_settings.artifacts_dir / "resultado" / "result.json"
    artifact.write_text('{"modificado": true}\n', encoding="utf-8")

    with pytest.raises(BackupError, match="destino ya contiene datos"):
        restore_backup(test_settings, archive)
    restore_backup(test_settings, archive, force=True)

    restored = Database(test_settings.database_url)
    restored_repo = SqlAlchemyRepository(restored)
    try:
        names = {project.name for project in restored_repo.list_projects()}
    finally:
        restored.dispose()
    assert "Proyecto original" in names
    assert "Proyecto posterior" not in names
    assert artifact.read_text(encoding="utf-8") == '{"original": true}\n'


def test_restore_rejects_archive_without_manifest(
    test_settings: Settings,
    tmp_path: Path,
) -> None:
    test_settings.ensure_directories()
    archive = tmp_path / "invalido.tar.gz"
    with tarfile.open(archive, "w:gz") as handle:
        payload = tmp_path / "nota.txt"
        payload.write_text("hola", encoding="utf-8")
        handle.add(payload, arcname="nota.txt")
    with pytest.raises(BackupError, match="manifest.json"):
        restore_backup(test_settings, archive, force=True)
