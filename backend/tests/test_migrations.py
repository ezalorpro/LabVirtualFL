from __future__ import annotations

from pathlib import Path

from sqlalchemy import inspect

from labvirtual.infrastructure.persistence.database import create_database_engine
from labvirtual.infrastructure.persistence.migrations import upgrade_database


def test_initial_migration_creates_schema_from_empty_database(tmp_path: Path) -> None:
    database_url = f"sqlite:///{tmp_path / 'fresh.sqlite3'}"
    upgrade_database(database_url)
    upgrade_database(database_url)
    engine = create_database_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    assert {
        "projects",
        "plants",
        "fuzzy_systems",
        "fuzzy_variables",
        "membership_functions",
        "rules",
        "rule_antecedents",
        "mamdani_consequents",
        "tsk_consequents",
        "controllers",
        "controller_fuzzy_systems",
        "simulations",
        "simulation_results",
        "result_artifacts",
        "alembic_version",
    } <= tables
