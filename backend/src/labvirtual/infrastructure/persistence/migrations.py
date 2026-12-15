"""Ejecución programática de migraciones Alembic."""

from __future__ import annotations

import contextlib
import time
from collections.abc import Iterator
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.exc import OperationalError


def migration_config(database_url: str) -> Config:
    config = Config()
    config.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parent / "migrations"),
    )
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def upgrade_database(database_url: str) -> None:
    """Aplica todas las migraciones hasta la cabeza."""

    lock_path = _sqlite_lock_path(database_url)
    with _migration_lock(lock_path):
        for attempt in range(5):
            try:
                command.upgrade(migration_config(database_url), "head")
                return
            except OperationalError:
                if attempt == 4:
                    raise
                time.sleep(0.2 * (attempt + 1))


def _sqlite_lock_path(database_url: str) -> Path | None:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return None
    raw = database_url[len(prefix) :]
    if not raw or raw == ":memory:":
        return None
    database_path = Path(raw).expanduser()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    return database_path.with_name(database_path.name + ".migration.lock")


@contextlib.contextmanager
def _migration_lock(lock_path: Path | None) -> Iterator[None]:
    if lock_path is None:
        yield
        return
    try:
        import fcntl
    except ImportError:  # pragma: no cover - entorno no POSIX
        yield
        return
    with lock_path.open("a+b") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
