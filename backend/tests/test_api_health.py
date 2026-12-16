from __future__ import annotations

import sys

from fastapi.testclient import TestClient

from labvirtual import __version__
from labvirtual.api.app import app
from labvirtual.domain.analysis import ANALYSIS_SEMANTICS_VERSION
from labvirtual.domain.fuzzy.version import (
    MAMDANI_SEMANTICS_VERSION,
    TSK_SEMANTICS_VERSION,
)


def test_health_endpoint_reports_process_and_engine_versions() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": __version__,
        "mamdani_semantics_version": MAMDANI_SEMANTICS_VERSION,
        "tsk_semantics_version": TSK_SEMANTICS_VERSION,
        "analysis_semantics_version": ANALYSIS_SEMANTICS_VERSION,
    }


def test_runtime_python_is_at_least_312() -> None:
    assert sys.version_info >= (3, 12)
