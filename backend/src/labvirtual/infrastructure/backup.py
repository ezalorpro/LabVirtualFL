"""Respaldo y restauración de la base SQLite y de los artefactos."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.engine import make_url

from labvirtual import __version__
from labvirtual.config import Settings

BACKUP_FORMAT_VERSION = 1
DATABASE_FILENAME = "labvirtual.sqlite3"
MANIFEST_FILENAME = "manifest.json"


class BackupError(Exception):
    """Error de respaldo o restauración con mensaje para el operador."""


def _database_path(settings: Settings) -> Path:
    url = make_url(settings.database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        raise BackupError("El respaldo solo admite una base SQLite en archivo.")
    return Path(url.database).expanduser()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _artifact_manifest(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    entries: list[dict[str, Any]] = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix()
        entries.append(
            {
                "path": relative,
                "size_bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )
    return entries


def _validate_manifest(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise BackupError("El manifiesto del respaldo no es un objeto JSON.")
    if data.get("format_version") != BACKUP_FORMAT_VERSION:
        raise BackupError(f"Versión de respaldo no soportada: {data.get('format_version')!r}.")
    if data.get("database_filename") != DATABASE_FILENAME:
        raise BackupError("El manifiesto no declara la base de datos esperada.")
    if not isinstance(data.get("database_sha256"), str):
        raise BackupError("El manifiesto no incluye el checksum de la base.")
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, list):
        raise BackupError("El manifiesto no incluye la lista de artefactos.")
    for entry in artifacts:
        if not isinstance(entry, dict):
            raise BackupError("Una entrada de artefacto del manifiesto no es válida.")
        relative = entry.get("path")
        if (
            not isinstance(relative, str)
            or not relative
            or Path(relative).is_absolute()
            or ".." in Path(relative).parts
        ):
            raise BackupError(f"Ruta de artefacto no permitida en el respaldo: {relative!r}.")
        if not isinstance(entry.get("sha256"), str) or not isinstance(entry.get("size_bytes"), int):
            raise BackupError("Metadatos de artefacto incompletos en el manifiesto.")
    return data


def create_backup(settings: Settings, destination: Path) -> Path:
    """Crea un archivo `.tar.gz` consistente con la base y los artefactos."""

    database_path = _database_path(settings)
    if not database_path.exists():
        raise BackupError(f"No existe la base de datos a respaldar: {database_path}.")
    destination = destination.expanduser()
    if destination.exists() and destination.is_dir():
        raise BackupError("El destino del respaldo debe ser una ruta de archivo.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="labvirtual-backup-") as temporary:
        staging = Path(temporary)
        database_copy = staging / DATABASE_FILENAME
        source = sqlite3.connect(database_path)
        target = sqlite3.connect(database_copy)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        artifacts = _artifact_manifest(settings.artifacts_dir)
        manifest = {
            "format_version": BACKUP_FORMAT_VERSION,
            "created_at": datetime.now(UTC).isoformat(),
            "app_version": __version__,
            "database_filename": DATABASE_FILENAME,
            "database_sha256": _sha256(database_copy),
            "database_size_bytes": database_copy.stat().st_size,
            "artifacts": artifacts,
        }
        manifest_path = staging / MANIFEST_FILENAME
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        temporary_archive = destination.with_name(f".{destination.name}.tmp")
        try:
            with tarfile.open(temporary_archive, "w:gz") as archive:
                archive.add(manifest_path, arcname=MANIFEST_FILENAME)
                archive.add(database_copy, arcname=DATABASE_FILENAME)
                for entry in artifacts:
                    source_path = settings.artifacts_dir / entry["path"]
                    archive.add(source_path, arcname=f"artifacts/{entry['path']}")
            os.replace(temporary_archive, destination)
        except Exception:
            temporary_archive.unlink(missing_ok=True)
            raise
    return destination


def restore_backup(settings: Settings, archive_path: Path, *, force: bool = False) -> None:
    """Valida y restaura un respaldo en la base y los artefactos configurados."""

    archive_path = archive_path.expanduser()
    if not archive_path.is_file():
        raise BackupError(f"No existe el archivo de respaldo: {archive_path}.")
    database_path = _database_path(settings)
    artifacts_dir = settings.artifacts_dir
    if not force and (
        database_path.exists() or (artifacts_dir.exists() and any(artifacts_dir.iterdir()))
    ):
        raise BackupError("El destino ya contiene datos; use --force para sobrescribirlos.")
    with tempfile.TemporaryDirectory(prefix="labvirtual-restore-") as temporary:
        staging = Path(temporary)
        try:
            with tarfile.open(archive_path, "r:gz") as archive:
                archive.extractall(path=staging, filter="data")
        except (tarfile.TarError, OSError) as exc:
            raise BackupError(f"El archivo de respaldo no es válido: {exc}") from exc
        manifest_path = staging / MANIFEST_FILENAME
        if not manifest_path.is_file():
            raise BackupError("El respaldo no contiene manifest.json.")
        try:
            raw_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise BackupError(f"El manifiesto del respaldo no se puede leer: {exc}") from exc
        manifest = _validate_manifest(raw_manifest)
        database_copy = staging / DATABASE_FILENAME
        if not database_copy.is_file():
            raise BackupError("El respaldo no contiene la base de datos.")
        if _sha256(database_copy) != manifest["database_sha256"]:
            raise BackupError("El checksum de la base de datos del respaldo no coincide.")
        for entry in manifest["artifacts"]:
            artifact_path = staging / "artifacts" / entry["path"]
            if not artifact_path.is_file():
                raise BackupError(f"Falta un artefacto en el respaldo: {entry['path']}.")
            if artifact_path.stat().st_size != entry["size_bytes"]:
                raise BackupError(f"El tamaño de un artefacto no coincide: {entry['path']}.")
            if _sha256(artifact_path) != entry["sha256"]:
                raise BackupError(f"El checksum de un artefacto no coincide: {entry['path']}.")

        database_path.parent.mkdir(parents=True, exist_ok=True)
        for suffix in ("", "-wal", "-shm"):
            Path(str(database_path) + suffix).unlink(missing_ok=True)
        staged_database = database_path.with_name(f".{database_path.name}.restore.tmp")
        shutil.copy2(database_copy, staged_database)
        os.replace(staged_database, database_path)
        if artifacts_dir.exists():
            shutil.rmtree(artifacts_dir)
        staged_artifacts = staging / "artifacts"
        if staged_artifacts.exists():
            shutil.copytree(staged_artifacts, artifacts_dir)
        else:
            artifacts_dir.mkdir(parents=True, exist_ok=True)
