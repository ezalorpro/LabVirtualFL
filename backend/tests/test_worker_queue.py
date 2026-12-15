from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from labvirtual.application import services
from labvirtual.application.errors import ConflictError
from labvirtual.application.execution import process_next_job
from labvirtual.domain.simulation import SolverError
from labvirtual.infrastructure.artifacts import FileArtifactStore
from labvirtual.infrastructure.control import realize_plant
from labvirtual.infrastructure.persistence.database import Database
from labvirtual.infrastructure.persistence.migrations import upgrade_database
from labvirtual.infrastructure.persistence.repository import SqlAlchemyRepository


class FailingSolver:
    def integrate_linear_system(self, **kwargs):  # noqa: ANN003, ANN201
        raise SolverError("fallo de integración simulado", code="solucionador_fallido")


@pytest.fixture
def repository(tmp_path: Path):
    database_url = f"sqlite:///{tmp_path / 'queue.sqlite3'}"
    upgrade_database(database_url)
    database = Database(database_url)
    yield SqlAlchemyRepository(database)
    database.dispose()


def _create_queued_simulation(repository, *, continuous: bool = False):
    project = services.create_project(repository, name="Cola", description=None)
    if continuous:
        plant = services.create_plant(
            repository,
            project_id=project.id,
            name="Continua",
            description=None,
            representation="transfer_function",
            time_domain="continuous",
            numerator=[1.0],
            denominator=[1.0, 1.0],
            sample_time=None,
            delay_samples=0,
        )
    else:
        plant = services.create_plant(
            repository,
            project_id=project.id,
            name="Discreta",
            description=None,
            representation="transfer_function",
            time_domain="discrete",
            numerator=[0.5],
            denominator=[1.0, -0.5],
            sample_time=0.1,
            delay_samples=0,
        )
    fuzzy = services.create_fuzzy_system(
        repository,
        project_id=project.id,
        name="TSK",
        description=None,
        definition={
            "inference_type": "tsk",
            "inputs": [
                {
                    "name": "error",
                    "universe_min": -10.0,
                    "universe_max": 10.0,
                    "terms": [
                        {
                            "label": "all",
                            "kind": "trapmf",
                            "parameters": [-10.0, -5.0, 5.0, 10.0],
                        }
                    ],
                }
            ],
            "outputs": [{"name": "control", "universe_min": -100.0, "universe_max": 100.0}],
            "rules": [
                {
                    "antecedents": [{"variable": "error", "term": "all"}],
                    "consequents": [
                        {
                            "variable": "control",
                            "kind": "linear",
                            "constant": 0.0,
                            "coefficients": {"error": 2.0},
                            "weight": 1.0,
                        }
                    ],
                }
            ],
        },
    )
    controller = services.create_controller(
        repository,
        project_id=project.id,
        name="Control",
        description=None,
        kind="fuzzy",
        definition={
            "fuzzy_system_id": fuzzy.id,
            "input_map": {"error": "error"},
            "output_variable": "control",
        },
    )
    simulation = services.create_simulation(
        repository,
        project_id=project.id,
        plant_id=plant.id,
        controller_id=controller.id,
        name="Trabajo",
        horizon=0.5,
        step=0.1,
        reference={"initial_value": 0.0, "final_value": 1.0, "step_time": 0.0},
        initial_state=[0.0],
        solver_options={},
        plant_realizer=realize_plant,
    )
    return project, plant, controller, simulation


def test_queue_claim_process_and_artifact_cleanup(repository, tmp_path: Path) -> None:
    project, _plant, _controller, simulation = _create_queued_simulation(repository)
    artifacts = FileArtifactStore(tmp_path / "artifacts")
    processed = process_next_job(
        repository=repository,
        artifact_store=artifacts,
        plant_realizer=realize_plant,
        solver=None,
        worker_id="worker-1",
    )
    assert processed == simulation.id
    stored = services.get_simulation(repository, simulation.id)
    assert stored.status == "succeeded"
    result, records = services.get_simulation_result(repository, simulation.id)
    assert result.sample_count == 6
    assert len(records) == 2
    for record in records:
        content = artifacts.read_bytes(
            record.relative_path,
            expected_sha256=record.sha256,
            expected_size=record.size_bytes,
        )
        assert content
    assert services.get_project(repository, project.id).id == project.id


def test_worker_failure_marks_job_failed(repository, tmp_path: Path) -> None:
    project, plant, controller, simulation = _create_queued_simulation(
        repository,
        continuous=True,
    )
    artifacts = FileArtifactStore(tmp_path / "artifacts")
    processed = process_next_job(
        repository=repository,
        artifact_store=artifacts,
        plant_realizer=realize_plant,
        solver=FailingSolver(),  # type: ignore[arg-type]
        worker_id="worker-1",
    )
    assert processed == simulation.id
    stored = services.get_simulation(repository, simulation.id)
    assert stored.status == "failed"
    assert stored.error_code == "solucionador_fallido"
    with pytest.raises(Exception) as exc_info:
        services.get_simulation_result(repository, simulation.id)
    assert exc_info.value.code == "resultado_no_disponible"
    assert project.id and plant.id and controller.id


def test_cancel_running_and_stale_recovery(repository, tmp_path: Path) -> None:
    _project, _plant, _controller, simulation = _create_queued_simulation(repository)
    claimed = repository.claim_next_simulation("worker-1")
    assert claimed is not None and claimed.id == simulation.id
    assert claimed.status == "running"
    cancelled = services.cancel_simulation(repository, simulation.id)
    assert cancelled.cancel_requested is True
    assert cancelled.status == "running"
    recovered = repository.recover_stale_simulations(
        older_than=datetime.now(UTC) + timedelta(seconds=1)
    )
    assert recovered == 1
    stored = services.get_simulation(repository, simulation.id)
    assert stored.status == "cancelled"
    assert (
        process_next_job(
            repository=repository,
            artifact_store=FileArtifactStore(tmp_path / "artifacts"),
            plant_realizer=realize_plant,
            solver=None,
            worker_id="worker-1",
        )
        is None
    )


def test_queued_cancel_does_not_run_and_terminal_cancel_conflicts(
    repository,
    tmp_path: Path,
) -> None:
    _project, _plant, _controller, simulation = _create_queued_simulation(repository)
    cancelled = services.cancel_simulation(repository, simulation.id)
    assert cancelled.status == "cancelled"
    assert (
        process_next_job(
            repository=repository,
            artifact_store=FileArtifactStore(tmp_path / "artifacts"),
            plant_realizer=realize_plant,
            solver=None,
            worker_id="worker-1",
        )
        is None
    )
    with pytest.raises(ConflictError):
        services.cancel_simulation(repository, simulation.id)
