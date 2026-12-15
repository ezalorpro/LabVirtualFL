"""Ejecución de trabajos de simulación, artefactos y cierre de estado."""

from __future__ import annotations

import json
import logging
from typing import Any

from labvirtual.application.artifacts import ArtifactStore
from labvirtual.application.errors import ApplicationError
from labvirtual.application.models import ArtifactInput
from labvirtual.application.ports import Repository
from labvirtual.application.simulations import PlantRealizer, scenario_from_snapshot
from labvirtual.domain.errors import DomainError
from labvirtual.domain.simulation import ContinuousSolver, SimulationResult, simulate

logger = logging.getLogger(__name__)


def _format_float(value: float) -> str:
    return repr(float(value))


def result_to_csv(result: SimulationResult) -> str:
    state_dimensions = len(result.state[0]) if result.state else 0
    header = ["time", "reference", "output", "control", "applied_control"] + [
        f"state_{index}" for index in range(state_dimensions)
    ]
    lines = [",".join(header)]
    for index, time in enumerate(result.time):
        state = result.state[index]
        row = [
            _format_float(time),
            _format_float(result.reference[index]),
            _format_float(result.output[index]),
            _format_float(result.control[index]),
            _format_float(result.applied_control[index]),
        ]
        row.extend(_format_float(value) for value in state)
        lines.append(",".join(row))
    return "\n".join(lines) + "\n"


def result_to_payload(result: SimulationResult, simulation_id: str) -> dict[str, Any]:
    solver_options: dict[str, Any] | None = None
    if result.solver_options is not None:
        solver_options = {
            "method": result.solver_options.method,
            "rtol": result.solver_options.rtol,
            "atol": result.solver_options.atol,
            "max_step": result.solver_options.max_step,
        }
    return {
        "simulation_id": simulation_id,
        "simulation_version": result.simulation_version,
        "time_domain": result.time_domain.value,
        "horizon": result.horizon,
        "step": result.step,
        "solver_options": solver_options,
        "engine_versions": [list(pair) for pair in result.engine_versions],
        "metrics": dict(result.metrics),
        "diagnostics": list(result.diagnostics),
        "time": list(result.time),
        "reference": list(result.reference),
        "output": list(result.output),
        "control": list(result.control),
        "applied_control": list(result.applied_control),
        "state": [list(row) for row in result.state],
    }


def process_next_job(
    *,
    repository: Repository,
    artifact_store: ArtifactStore,
    plant_realizer: PlantRealizer,
    solver: ContinuousSolver | None,
    worker_id: str,
) -> str | None:
    """Reclama y ejecuta el siguiente trabajo de la cola; devuelve su id o None."""

    job = repository.claim_next_simulation(worker_id)
    if job is None:
        return None
    try:
        if job.cancel_requested:
            repository.mark_simulation_cancelled(job.id)
            return job.id
        scenario = scenario_from_snapshot(job.resolved_snapshot, plant_realizer)
        result = simulate(scenario, solver)
        latest = repository.get_simulation(job.id)
        if latest is not None and latest.cancel_requested:
            repository.mark_simulation_cancelled(job.id)
            return job.id
        csv_text = result_to_csv(result)
        result_payload = result_to_payload(result, job.id)
        json_text = json.dumps(result_payload, ensure_ascii=False, indent=2, allow_nan=False)
        base_path = f"{job.project_id}/{job.id}"
        csv_written = artifact_store.write_text(f"{base_path}/timeseries.csv", csv_text)
        json_written = artifact_store.write_text(f"{base_path}/result.json", json_text)
        summary: dict[str, Any] = {
            "metrics": dict(result.metrics),
            "sample_count": len(result.time),
            "time_domain": result.time_domain.value,
            "engine_versions": [list(pair) for pair in result.engine_versions],
            "simulation_version": result.simulation_version,
            "final_state": list(result.state[-1]) if result.state else [],
            "horizon": result.horizon,
            "step": result.step,
        }
        repository.complete_simulation(
            simulation_id=job.id,
            summary=summary,
            sample_count=len(result.time),
            artifacts=[
                ArtifactInput(
                    kind="timeseries",
                    format="csv",
                    relative_path=csv_written.relative_path,
                    sha256=csv_written.sha256,
                    size_bytes=csv_written.size_bytes,
                ),
                ArtifactInput(
                    kind="result",
                    format="json",
                    relative_path=json_written.relative_path,
                    sha256=json_written.sha256,
                    size_bytes=json_written.size_bytes,
                ),
            ],
        )
        return job.id
    except Exception as exc:  # noqa: BLE001 - el trabajador debe cerrar el trabajo con error
        if isinstance(exc, (DomainError, ApplicationError)):
            code = exc.code
            message = exc.message
        else:
            code = "error_interno"
            message = str(exc) or type(exc).__name__
            logger.exception("Fallo interno al ejecutar la simulación %s", job.id)
        repository.fail_simulation(
            job.id,
            error_code=code,
            error_message=message,
        )
        return job.id


def recover_stale_jobs(repository: Repository, *, older_than: Any) -> int:
    """Recupera trabajos en ejecución cuyo latido haya caducado."""

    return repository.recover_stale_simulations(older_than=older_than)
