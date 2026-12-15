from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from labvirtual.api.app import create_app
from labvirtual.config import Settings


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        env="test",
        data_dir=tmp_path,
        database_url=f"sqlite:///{tmp_path / 'labvirtual.sqlite3'}",
        artifacts_dir=tmp_path / "artifacts",
        log_level="INFO",
        api_host="127.0.0.1",
        api_port=18080,
        frontend_origin="http://localhost:15173",
        worker_poll_interval=0.1,
        stale_job_timeout_seconds=300.0,
    )


@pytest.fixture
def api_app(test_settings: Settings) -> FastAPI:
    return create_app(test_settings, run_migrations=True)


@pytest.fixture
def client(api_app: FastAPI) -> TestClient:
    with TestClient(api_app) as test_client:
        yield test_client
