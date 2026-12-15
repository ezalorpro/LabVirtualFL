"""Trabajador que consume la cola persistente de simulaciones en SQLite."""

from __future__ import annotations

import logging
import os
import signal
import socket
import threading
import uuid
from datetime import UTC, datetime, timedelta

from labvirtual.application.execution import process_next_job
from labvirtual.config import Settings
from labvirtual.infrastructure.artifacts import FileArtifactStore
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant
from labvirtual.infrastructure.persistence.database import Database
from labvirtual.infrastructure.persistence.migrations import upgrade_database
from labvirtual.infrastructure.persistence.repository import SqlAlchemyRepository


def _configure_logging(settings: Settings) -> None:
    level = getattr(logging, settings.log_level, None)
    if not isinstance(level, int):
        raise SystemExit(f"Nivel de registro no soportado: {settings.log_level!r}.")
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def main() -> None:
    settings = Settings.from_env()
    _configure_logging(settings)
    logger = logging.getLogger("labvirtual.trabajador")
    settings.ensure_directories()
    upgrade_database(settings.database_url)
    database = Database(settings.database_url)
    repository = SqlAlchemyRepository(database)
    artifact_store = FileArtifactStore(settings.artifacts_dir)
    solver = SciPyLinearSolver()
    worker_id = f"{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    stop = threading.Event()

    def request_stop(signum: int, _frame: object) -> None:
        logger.info("Señal %s recibida; cerrando el trabajador.", signum)
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    logger.info("Trabajador iniciado con id %s.", worker_id)
    try:
        while not stop.is_set():
            try:
                cutoff = datetime.now(UTC) - timedelta(seconds=settings.stale_job_timeout_seconds)
                recovered = repository.recover_stale_simulations(older_than=cutoff)
                if recovered:
                    logger.warning("Se recuperaron %s trabajos abandonados.", recovered)
                processed = process_next_job(
                    repository=repository,
                    artifact_store=artifact_store,
                    plant_realizer=realize_plant,
                    solver=solver,
                    worker_id=worker_id,
                )
            except Exception:
                logger.exception("Error en el bucle del trabajador; se reintentará.")
                processed = None
            if processed is None:
                stop.wait(settings.worker_poll_interval)
    finally:
        database.dispose()
        logger.info("Trabajador detenido.")


if __name__ == "__main__":
    main()
