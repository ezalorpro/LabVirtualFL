"""Casos de uso de proyectos, configuración y ejecuciones."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from labvirtual.application import fuzzy_codec
from labvirtual.application.errors import ConflictError, NotFoundError
from labvirtual.application.models import (
    ArtifactRecord,
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
    ProjectRecord,
    SimulationRecord,
    SimulationResultRecord,
)
from labvirtual.application.ports import Repository
from labvirtual.application.simulations import (
    PlantRealizer,
    controller_from_definition,
    resolve_simulation,
)
from labvirtual.domain.control import ControlValidationError, TimeDomain, TransferFunctionPlant
from labvirtual.domain.errors import DomainError
from labvirtual.domain.fuzzy import build_engine


def _project_active(repository: Repository, project_id: str) -> ProjectRecord:
    project = repository.get_project(project_id)
    if project is None or project.archived_at is not None:
        raise NotFoundError(f"Proyecto no encontrado: {project_id}.", code="proyecto_no_encontrado")
    return project


def _plant_active(
    repository: Repository, plant_id: str, project_id: str | None = None
) -> PlantRecord:
    plant = repository.get_plant(plant_id)
    if plant is None or plant.archived_at is not None:
        raise NotFoundError(f"Planta no encontrada: {plant_id}.", code="planta_no_encontrada")
    if project_id is not None and plant.project_id != project_id:
        raise NotFoundError(
            f"La planta {plant_id} no pertenece al proyecto.",
            code="planta_no_encontrada",
        )
    return plant


def _fuzzy_active(repository: Repository, fuzzy_system_id: str) -> FuzzySystemRecord:
    fuzzy = repository.get_fuzzy_system(fuzzy_system_id)
    if fuzzy is None or fuzzy.archived_at is not None:
        raise NotFoundError(
            f"Sistema difuso no encontrado: {fuzzy_system_id}.",
            code="sistema_difuso_no_encontrado",
        )
    return fuzzy


def _controller_active(repository: Repository, controller_id: str) -> ControllerRecord:
    controller = repository.get_controller(controller_id)
    if controller is None or controller.archived_at is not None:
        raise NotFoundError(
            f"Controlador no encontrado: {controller_id}.",
            code="controlador_no_encontrado",
        )
    return controller


# Proyectos ---------------------------------------------------------------------
def list_projects(repository: Repository) -> list[ProjectRecord]:
    return repository.list_projects()


def get_project(repository: Repository, project_id: str) -> ProjectRecord:
    return _project_active(repository, project_id)


def create_project(
    repository: Repository,
    *,
    name: str,
    description: str | None,
) -> ProjectRecord:
    if not name.strip():
        raise ConflictError("El nombre del proyecto no puede estar vacío.", code="nombre_invalido")
    return repository.create_project(name.strip(), description)


def update_project(
    repository: Repository,
    project_id: str,
    changes: Mapping[str, Any],
) -> ProjectRecord:
    _project_active(repository, project_id)
    if "name" in changes:
        name = changes["name"]
        if not isinstance(name, str) or not name.strip():
            raise ConflictError(
                "El nombre del proyecto no puede estar vacío.",
                code="nombre_invalido",
            )
        changes = {**changes, "name": name.strip()}
    updated = repository.update_project(project_id, changes)
    if updated is None:
        raise NotFoundError(f"Proyecto no encontrado: {project_id}.", code="proyecto_no_encontrado")
    return updated


def archive_project(repository: Repository, project_id: str) -> None:
    _project_active(repository, project_id)
    repository.archive_project(project_id)


# Plantas -----------------------------------------------------------------------
def _transfer_definition(
    *,
    numerator: Sequence[float],
    denominator: Sequence[float],
    time_domain: str,
    sample_time: float | None,
    delay_samples: int,
) -> tuple[TransferFunctionPlant, dict[str, Any]]:
    try:
        domain = TimeDomain(time_domain)
    except ValueError as exc:
        raise ControlValidationError(
            f"Dominio temporal desconocido: {time_domain!r}.",
            code="dominio_temporal_desconocido",
        ) from exc
    plant = TransferFunctionPlant(
        numerator=tuple(numerator),
        denominator=tuple(denominator),
        time_domain=domain,
        sample_time=sample_time,
        delay_samples=delay_samples,
    )
    return plant, {
        "numerator": list(plant.numerator),
        "denominator": list(plant.denominator),
        "sample_time": plant.sample_time,
        "delay_samples": plant.delay_samples,
    }


def list_plants(repository: Repository, project_id: str) -> list[PlantRecord]:
    _project_active(repository, project_id)
    return repository.list_plants(project_id)


def get_plant(repository: Repository, plant_id: str) -> PlantRecord:
    return _plant_active(repository, plant_id)


def create_plant(
    repository: Repository,
    *,
    project_id: str,
    name: str,
    description: str | None,
    representation: str,
    time_domain: str,
    numerator: Sequence[float],
    denominator: Sequence[float],
    sample_time: float | None,
    delay_samples: int,
) -> PlantRecord:
    _project_active(repository, project_id)
    if representation != "transfer_function":
        raise ControlValidationError(
            f"Representación de planta no soportada: {representation!r}.",
            code="representacion_no_soportada",
        )
    if not name.strip():
        raise ConflictError("El nombre de la planta no puede estar vacío.", code="nombre_invalido")
    plant, definition = _transfer_definition(
        numerator=numerator,
        denominator=denominator,
        time_domain=time_domain,
        sample_time=sample_time,
        delay_samples=delay_samples,
    )
    return repository.create_plant(
        project_id=project_id,
        name=name.strip(),
        description=description,
        representation=representation,
        time_domain=plant.time_domain.value,
        definition=definition,
        delay=float(plant.delay_samples),
    )


def update_plant(
    repository: Repository,
    plant_id: str,
    changes: Mapping[str, Any],
) -> PlantRecord:
    existing = _plant_active(repository, plant_id)
    definition = dict(existing.definition)
    time_domain = str(changes.get("time_domain", existing.time_domain))
    numerator = changes.get("numerator", definition.get("numerator", []))
    denominator = changes.get("denominator", definition.get("denominator", []))
    sample_time = changes.get("sample_time", definition.get("sample_time"))
    delay_samples = int(
        changes.get("delay_samples", definition.get("delay_samples", existing.delay))
    )
    plant, new_definition = _transfer_definition(
        numerator=numerator,
        denominator=denominator,
        time_domain=time_domain,
        sample_time=sample_time,
        delay_samples=delay_samples,
    )
    updated_changes: dict[str, Any] = {
        "definition": new_definition,
        "time_domain": plant.time_domain.value,
        "delay": float(plant.delay_samples),
    }
    if "name" in changes:
        name = changes["name"]
        if not isinstance(name, str) or not name.strip():
            raise ConflictError(
                "El nombre de la planta no puede estar vacío.",
                code="nombre_invalido",
            )
        updated_changes["name"] = name.strip()
    if "description" in changes:
        updated_changes["description"] = changes["description"]
    updated = repository.update_plant(plant_id, updated_changes)
    if updated is None:
        raise NotFoundError(f"Planta no encontrada: {plant_id}.", code="planta_no_encontrada")
    return updated


def archive_plant(repository: Repository, plant_id: str) -> None:
    _plant_active(repository, plant_id)
    repository.archive_plant(plant_id)


# Sistemas difusos --------------------------------------------------------------
def list_fuzzy_systems(repository: Repository, project_id: str) -> list[FuzzySystemRecord]:
    _project_active(repository, project_id)
    return repository.list_fuzzy_systems(project_id)


def get_fuzzy_system(repository: Repository, fuzzy_system_id: str) -> FuzzySystemRecord:
    return _fuzzy_active(repository, fuzzy_system_id)


def create_fuzzy_system(
    repository: Repository,
    *,
    project_id: str,
    name: str,
    description: str | None,
    definition: Mapping[str, Any],
) -> FuzzySystemRecord:
    _project_active(repository, project_id)
    if not name.strip():
        raise ConflictError(
            "El nombre del sistema difuso no puede estar vacío.",
            code="nombre_invalido",
        )
    data = dict(definition)
    data["name"] = name.strip()
    system = fuzzy_codec.system_from_dict(data)
    build_engine(system)
    return repository.create_fuzzy_system(
        project_id=project_id,
        name=name.strip(),
        description=description,
        system=system,
    )


def archive_fuzzy_system(repository: Repository, fuzzy_system_id: str) -> None:
    _fuzzy_active(repository, fuzzy_system_id)
    repository.archive_fuzzy_system(fuzzy_system_id)


def update_fuzzy_system(
    repository: Repository,
    fuzzy_system_id: str,
    changes: Mapping[str, Any],
) -> FuzzySystemRecord:
    existing = _fuzzy_active(repository, fuzzy_system_id)
    if "inference_type" in changes and (changes["inference_type"] != existing.inference_type):
        raise ConflictError(
            "No se puede cambiar el tipo de inferencia de un sistema existente.",
            code="tipo_inferencia_inmutable",
        )
    name = existing.name
    if "name" in changes:
        raw_name = changes["name"]
        if not isinstance(raw_name, str) or not raw_name.strip():
            raise ConflictError(
                "El nombre del sistema difuso no puede estar vacío.",
                code="nombre_invalido",
            )
        name = raw_name.strip()
    description = changes.get("description", existing.description)
    definition = fuzzy_codec.system_to_dict(existing.system)
    definition["name"] = name
    definition["inference_type"] = existing.inference_type
    for field in ("config", "inputs", "outputs", "rules"):
        if field in changes:
            definition[field] = changes[field]
    system = fuzzy_codec.system_from_dict(definition)
    build_engine(system)
    candidate = replace(existing, name=name, description=description, system=system)
    for controller in repository.list_controllers(existing.project_id):
        if controller.kind != "fuzzy" or controller.fuzzy_system_id != existing.id:
            continue
        try:
            controller_from_definition(controller.kind, controller.definition, candidate)
        except DomainError as exc:
            raise ConflictError(
                "El sistema difuso actualizado no es compatible con los controladores existentes.",
                code="controlador_incompatible",
            ) from exc
    updated = repository.update_fuzzy_system(
        fuzzy_system_id,
        name=name,
        description=description,
        system=system,
    )
    if updated is None:
        raise NotFoundError(
            f"Sistema difuso no encontrado: {fuzzy_system_id}.",
            code="sistema_difuso_no_encontrado",
        )
    return updated


# Controladores -----------------------------------------------------------------
def list_controllers(repository: Repository, project_id: str) -> list[ControllerRecord]:
    _project_active(repository, project_id)
    return repository.list_controllers(project_id)


def get_controller(repository: Repository, controller_id: str) -> ControllerRecord:
    return _controller_active(repository, controller_id)


def create_controller(
    repository: Repository,
    *,
    project_id: str,
    name: str,
    description: str | None,
    kind: str,
    definition: Mapping[str, Any],
) -> ControllerRecord:
    _project_active(repository, project_id)
    if not name.strip():
        raise ConflictError(
            "El nombre del controlador no puede estar vacío.",
            code="nombre_invalido",
        )
    if kind == "pid":
        clean_definition = {
            "kp": float(definition.get("kp", 0.0)),
            "ki": float(definition.get("ki", 0.0)),
            "kd": float(definition.get("kd", 0.0)),
            "output_min": definition.get("output_min"),
            "output_max": definition.get("output_max"),
        }
        controller_from_definition("pid", clean_definition, None)
        return repository.create_controller(
            project_id=project_id,
            name=name.strip(),
            description=description,
            kind="pid",
            definition=clean_definition,
        )
    if kind == "fuzzy":
        fuzzy_system_id = definition.get("fuzzy_system_id")
        if not isinstance(fuzzy_system_id, str) or not fuzzy_system_id:
            raise ControlValidationError(
                "Un controlador difuso requiere fuzzy_system_id.",
                code="controlador_invalido",
            )
        fuzzy_record = _fuzzy_active(repository, fuzzy_system_id)
        if fuzzy_record.project_id != project_id:
            raise ControlValidationError(
                "El sistema difuso no pertenece al proyecto del controlador.",
                code="controlador_invalido",
            )
        clean_definition = {
            "input_map": definition.get("input_map", {"error": "error"}),
            "output_variable": definition.get("output_variable", "control"),
        }
        controller_from_definition("fuzzy", clean_definition, fuzzy_record)
        return repository.create_controller(
            project_id=project_id,
            name=name.strip(),
            description=description,
            kind="fuzzy",
            definition=clean_definition,
            fuzzy_system_id=fuzzy_system_id,
        )
    raise ControlValidationError(
        f"Tipo de controlador desconocido: {kind!r}.",
        code="tipo_controlador_desconocido",
    )


def archive_controller(repository: Repository, controller_id: str) -> None:
    _controller_active(repository, controller_id)
    repository.archive_controller(controller_id)


def update_controller(
    repository: Repository,
    controller_id: str,
    changes: Mapping[str, Any],
) -> ControllerRecord:
    existing = _controller_active(repository, controller_id)
    name = existing.name
    if "name" in changes:
        raw_name = changes["name"]
        if not isinstance(raw_name, str) or not raw_name.strip():
            raise ConflictError(
                "El nombre del controlador no puede estar vacío.",
                code="nombre_invalido",
            )
        name = raw_name.strip()
    description = changes.get("description", existing.description)
    kind = changes.get("kind", existing.kind)
    raw_definition = changes.get("definition")
    if raw_definition is not None and not isinstance(raw_definition, Mapping):
        raise ControlValidationError(
            "La definición del controlador debe ser un objeto.",
            code="controlador_invalido",
        )
    definition_changes: Mapping[str, Any] = raw_definition or {}
    if kind == "pid":
        base: dict[str, Any] = dict(existing.definition) if existing.kind == "pid" else {}
        base.update(definition_changes)
        clean_definition: dict[str, Any] = {
            "kp": float(base.get("kp", 0.0)),
            "ki": float(base.get("ki", 0.0)),
            "kd": float(base.get("kd", 0.0)),
            "output_min": base.get("output_min"),
            "output_max": base.get("output_max"),
        }
        controller_from_definition("pid", clean_definition, None)
        updated = repository.update_controller(
            controller_id,
            {
                "name": name,
                "description": description,
                "kind": "pid",
                "definition": clean_definition,
                "fuzzy_system_id": None,
            },
        )
    elif kind == "fuzzy":
        base = dict(existing.definition) if existing.kind == "fuzzy" else {}
        base.update(definition_changes)
        fuzzy_system_id = base.pop("fuzzy_system_id", None) or existing.fuzzy_system_id
        if not isinstance(fuzzy_system_id, str) or not fuzzy_system_id:
            raise ControlValidationError(
                "Un controlador difuso requiere fuzzy_system_id.",
                code="controlador_invalido",
            )
        fuzzy_record = _fuzzy_active(repository, fuzzy_system_id)
        if fuzzy_record.project_id != existing.project_id:
            raise ControlValidationError(
                "El sistema difuso no pertenece al proyecto del controlador.",
                code="controlador_invalido",
            )
        clean_definition = {
            "input_map": base.get("input_map", {"error": "error"}),
            "output_variable": base.get("output_variable", "control"),
        }
        controller_from_definition("fuzzy", clean_definition, fuzzy_record)
        updated = repository.update_controller(
            controller_id,
            {
                "name": name,
                "description": description,
                "kind": "fuzzy",
                "definition": clean_definition,
                "fuzzy_system_id": fuzzy_system_id,
            },
        )
    else:
        raise ControlValidationError(
            f"Tipo de controlador desconocido: {kind!r}.",
            code="tipo_controlador_desconocido",
        )
    if updated is None:
        raise NotFoundError(
            f"Controlador no encontrado: {controller_id}.",
            code="controlador_no_encontrado",
        )
    return updated


# Simulaciones y artefactos -----------------------------------------------------
def create_simulation(
    repository: Repository,
    *,
    project_id: str,
    plant_id: str,
    controller_id: str,
    name: str | None,
    horizon: float,
    step: float,
    reference: Mapping[str, Any],
    initial_state: Sequence[float] = (),
    solver_options: Mapping[str, Any] | None = None,
    plant_realizer: PlantRealizer,
) -> SimulationRecord:
    _project_active(repository, project_id)
    plant = _plant_active(repository, plant_id, project_id)
    controller = _controller_active(repository, controller_id)
    if controller.project_id != project_id:
        raise NotFoundError(
            f"El controlador {controller_id} no pertenece al proyecto.",
            code="controlador_no_encontrado",
        )
    fuzzy_record: FuzzySystemRecord | None = None
    if controller.kind == "fuzzy":
        if controller.fuzzy_system_id is None:
            raise ConflictError(
                "El controlador difuso no tiene sistema difuso asociado.",
                code="controlador_invalido",
            )
        fuzzy_record = _fuzzy_active(repository, controller.fuzzy_system_id)
    resolved = resolve_simulation(
        plant=plant,
        controller=controller,
        fuzzy_system=fuzzy_record,
        horizon=horizon,
        step=step,
        reference=reference,
        initial_state=initial_state,
        solver_options=solver_options,
        plant_realizer=plant_realizer,
    )
    return repository.create_simulation(
        project_id=project_id,
        plant_id=plant_id,
        controller_id=controller_id,
        name=name,
        engine_version=resolved.engine_version,
        solver=resolved.solver,
        scenario=resolved.scenario,
        resolved_snapshot=resolved.resolved_snapshot,
    )


def list_simulations(repository: Repository, project_id: str) -> list[SimulationRecord]:
    _project_active(repository, project_id)
    return repository.list_simulations(project_id)


def get_simulation(repository: Repository, simulation_id: str) -> SimulationRecord:
    simulation = repository.get_simulation(simulation_id)
    if simulation is None:
        raise NotFoundError(
            f"Simulación no encontrada: {simulation_id}.",
            code="simulacion_no_encontrada",
        )
    return simulation


def cancel_simulation(repository: Repository, simulation_id: str) -> SimulationRecord:
    simulation = get_simulation(repository, simulation_id)
    if simulation.status not in {"queued", "running"}:
        raise ConflictError(
            f"No se puede cancelar una simulación en estado {simulation.status}.",
            code="estado_invalido",
        )
    updated = repository.cancel_simulation(simulation_id)
    if updated is None:
        raise NotFoundError(
            f"Simulación no encontrada: {simulation_id}.",
            code="simulacion_no_encontrada",
        )
    return updated


def get_simulation_result(
    repository: Repository,
    simulation_id: str,
) -> tuple[SimulationResultRecord, list[ArtifactRecord]]:
    get_simulation(repository, simulation_id)
    result, artifacts = repository.get_simulation_result(simulation_id)
    if result is None:
        raise NotFoundError(
            "La simulación todavía no tiene resultado.",
            code="resultado_no_disponible",
        )
    return result, artifacts


def get_simulation_artifact(
    repository: Repository,
    simulation_id: str,
    artifact_id: str,
) -> ArtifactRecord:
    _, artifacts = get_simulation_result(repository, simulation_id)
    for artifact in artifacts:
        if artifact.id == artifact_id:
            return artifact
    raise NotFoundError(
        f"Artefacto no encontrado en la simulación: {artifact_id}.",
        code="artefacto_faltante",
    )


__all__ = [
    "archive_controller",
    "archive_fuzzy_system",
    "archive_plant",
    "archive_project",
    "cancel_simulation",
    "create_controller",
    "create_fuzzy_system",
    "create_plant",
    "create_project",
    "create_simulation",
    "get_controller",
    "get_fuzzy_system",
    "get_plant",
    "get_project",
    "get_simulation",
    "get_simulation_artifact",
    "get_simulation_result",
    "list_controllers",
    "list_fuzzy_systems",
    "list_plants",
    "list_projects",
    "list_simulations",
    "update_plant",
    "update_controller",
    "update_fuzzy_system",
    "update_project",
]
