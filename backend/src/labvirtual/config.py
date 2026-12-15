"""Configuración de entorno validada para API y trabajador."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Valores de configuración resueltos al arrancar."""

    env: str
    data_dir: Path
    database_url: str
    artifacts_dir: Path
    log_level: str
    api_host: str
    api_port: int
    frontend_origin: str
    worker_poll_interval: float
    stale_job_timeout_seconds: float

    @classmethod
    def from_env(cls) -> Settings:
        env = os.environ.get("LABVIRTUAL_ENV", "development")
        data_dir = Path(os.environ.get("LABVIRTUAL_DATA_DIR", "./data")).expanduser()
        database_url = os.environ.get(
            "LABVIRTUAL_DATABASE_URL",
            f"sqlite:///{data_dir / 'labvirtual.sqlite3'}",
        )
        artifacts_dir = Path(
            os.environ.get("LABVIRTUAL_ARTIFACTS_DIR", str(data_dir / "artifacts"))
        ).expanduser()
        log_level = os.environ.get("LABVIRTUAL_LOG_LEVEL", "INFO").upper()
        if log_level not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
            raise SystemExit(f"Nivel de registro no soportado: {log_level!r}.")
        api_host = os.environ.get("LABVIRTUAL_API_HOST", "127.0.0.1")
        api_port = _int_env("LABVIRTUAL_API_PORT", 18080)
        if api_port < 1 or api_port > 65535:
            raise SystemExit(
                f"LABVIRTUAL_API_PORT debe estar entre 1 y 65535; recibido {api_port}."
            )
        frontend_origin = os.environ.get(
            "LABVIRTUAL_FRONTEND_ORIGIN",
            "http://localhost:15173",
        )
        worker_poll_interval = _float_env("LABVIRTUAL_WORKER_POLL_INTERVAL", 0.5)
        stale_timeout = _float_env("LABVIRTUAL_STALE_JOB_TIMEOUT", 300.0)
        if worker_poll_interval <= 0.0:
            raise SystemExit("LABVIRTUAL_WORKER_POLL_INTERVAL debe ser positivo.")
        if stale_timeout <= 0.0:
            raise SystemExit("LABVIRTUAL_STALE_JOB_TIMEOUT debe ser positivo.")
        return cls(
            env=env,
            data_dir=data_dir,
            database_url=database_url,
            artifacts_dir=artifacts_dir,
            log_level=log_level,
            api_host=api_host,
            api_port=api_port,
            frontend_origin=frontend_origin,
            worker_poll_interval=worker_poll_interval,
            stale_job_timeout_seconds=stale_timeout,
        )

    def ensure_directories(self) -> None:
        """Crea los directorios de datos y artefactos si no existen."""

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} debe ser un entero; se recibió {raw!r}.") from exc


def _float_env(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} debe ser un número; se recibió {raw!r}.") from exc
