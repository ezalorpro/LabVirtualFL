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
    plant_from_record,
    resolve_simulation,
)
from labvirtual.domain.control import (
    ControlValidationError,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
)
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
    delay_seconds: float,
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
        delay_seconds=delay_seconds,
    )
    return plant, {
        "numerator": list(plant.numerator),
        "denominator": list(plant.denominator),
        "sample_time": plant.sample_time,
        "delay_samples": plant.delay_samples,
        "delay_seconds": plant.delay_seconds,
    }


def _state_space_definition(
    *,
    a: Sequence[Sequence[float]] | None,
    b: Sequence[Sequence[float]] | None,
    c: Sequence[Sequence[float]] | None,
    d: Sequence[Sequence[float]] | None,
    time_domain: str,
    sample_time: float | None,
    delay_samples: int,
    delay_seconds: float,
) -> tuple[StateSpaceModel, dict[str, Any]]:
    try:
        domain = TimeDomain(time_domain)
    except ValueError as exc:
        raise ControlValidationError(
            f"Dominio temporal desconocido: {time_domain!r}.",
            code="dominio_temporal_desconocido",
        ) from exc
    if a is None or b is None or c is None or d is None:
        raise ControlValidationError(
            "Una planta en espacio de estados requiere las matrices A, B, C y D.",
            code="planta_invalida",
        )
    try:
        model = StateSpaceModel(
            A=tuple(tuple(float(value) for value in row) for row in a),
            B=tuple(tuple(float(value) for value in row) for row in b),
            C=tuple(tuple(float(value) for value in row) for row in c),
            D=tuple(tuple(float(value) for value in row) for row in d),
            time_domain=domain,
            sample_time=sample_time,
            delay_samples=delay_samples,
            delay_seconds=delay_seconds,
        )
    except (TypeError, ValueError) as exc:
        raise ControlValidationError(
            "Las matrices de la planta no son válidas.",
            code="planta_invalida",
        ) from exc
    return model, {
        "a": [list(row) for row in model.A],
        "b": [list(row) for row in model.B],
        "c": [list(row) for row in model.C],
        "d": [list(row) for row in model.D],
        "sample_time": model.sample_time,
        "delay_samples": model.delay_samples,
        "delay_seconds": model.delay_seconds,
    }


def _plant_delay_column(plant: TransferFunctionPlant | StateSpaceModel) -> float:
    if plant.time_domain is TimeDomain.CONTINUOUS:
        return float(plant.delay_seconds)
    return float(plant.delay_samples)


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
    numerator: Sequence[float] | None,
    denominator: Sequence[float] | None,
    sample_time: float | None,
    delay_samples: int,
    delay_seconds: float = 0.0,
    a: Sequence[Sequence[float]] | None = None,
    b: Sequence[Sequence[float]] | None = None,
    c: Sequence[Sequence[float]] | None = None,
    d: Sequence[Sequence[float]] | None = None,
) -> PlantRecord:
    _project_active(repository, project_id)
    if representation not in {"transfer_function", "state_space"}:
        raise ControlValidationError(
            f"Representación de planta no soportada: {representation!r}.",
            code="representacion_no_soportada",
        )
    if not name.strip():
        raise ConflictError("El nombre de la planta no puede estar vacío.", code="nombre_invalido")
    plant: TransferFunctionPlant | StateSpaceModel
    definition: dict[str, Any]
    if representation == "transfer_function":
        if numerator is None or denominator is None:
            raise ControlValidationError(
                "Una función de transferencia requiere numerador y denominador.",
                code="planta_invalida",
            )
        plant, definition = _transfer_definition(
            numerator=numerator,
            denominator=denominator,
            time_domain=time_domain,
            sample_time=sample_time,
            delay_samples=delay_samples,
            delay_seconds=delay_seconds,
        )
    else:
        plant, definition = _state_space_definition(
            a=a,
            b=b,
            c=c,
            d=d,
            time_domain=time_domain,
            sample_time=sample_time,
            delay_samples=delay_samples,
            delay_seconds=delay_seconds,
        )
    return repository.create_plant(
        project_id=project_id,
        name=name.strip(),
        description=description,
        representation=representation,
        time_domain=plant.time_domain.value,
        definition=definition,
        delay=_plant_delay_column(plant),
    )


def update_plant(
    repository: Repository,
    plant_id: str,
    changes: Mapping[str, Any],
) -> PlantRecord:
    existing = _plant_active(repository, plant_id)
    definition = dict(existing.definition)
    representation = str(changes.get("representation", existing.representation))
    if representation not in {"transfer_function", "state_space"}:
        raise ControlValidationError(
            f"Representación de planta no soportada: {representation!r}.",
            code="representacion_no_soportada",
        )
    time_domain = str(changes.get("time_domain", existing.time_domain))
    sample_time = changes.get("sample_time", definition.get("sample_time"))
    if existing.time_domain == "discrete":
        default_delay_samples = int(existing.delay)
        default_delay_seconds = 0.0
    else:
        default_delay_samples = 0
        default_delay_seconds = float(existing.delay)
    delay_samples = int(
        changes.get(
            "delay_samples",
            definition.get("delay_samples", default_delay_samples),
        )
    )
    delay_seconds = float(
        changes.get("delay_seconds", definition.get("delay_seconds", default_delay_seconds))
    )
    plant: TransferFunctionPlant | StateSpaceModel
    new_definition: dict[str, Any]
    if representation == "transfer_function":
        numerator = changes.get(
            "numerator",
            definition.get("numerator") if existing.representation == representation else None,
        )
        denominator = changes.get(
            "denominator",
            definition.get("denominator") if existing.representation == representation else None,
        )
        if numerator is None or denominator is None:
            raise ControlValidationError(
                "Una función de transferencia requiere numerador y denominador.",
                code="planta_invalida",
            )
        plant, new_definition = _transfer_definition(
            numerator=numerator,
            denominator=denominator,
            time_domain=time_domain,
            sample_time=sample_time,
            delay_samples=delay_samples,
            delay_seconds=delay_seconds,
        )
    else:
        matrices: dict[str, Sequence[Sequence[float]] | None] = {}
        for field in ("a", "b", "c", "d"):
            matrices[field] = changes.get(
                field,
                definition.get(field) if existing.representation == representation else None,
            )
        plant, new_definition = _state_space_definition(
            a=matrices["a"],
            b=matrices["b"],
            c=matrices["c"],
            d=matrices["d"],
            time_domain=time_domain,
            sample_time=sample_time,
            delay_samples=delay_samples,
            delay_seconds=delay_seconds,
        )
    updated_changes: dict[str, Any] = {
        "representation": representation,
        "definition": new_definition,
        "time_domain": plant.time_domain.value,
        "delay": _plant_delay_column(plant),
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


def discretize_plant_record(
    repository: Repository,
    plant_id: str,
    *,
    name: str,
    description: str | None,
    sample_time: float,
    method: str,
    discretizer: Any,
) -> PlantRecord:
    """Crea una planta discreta equivalente a partir de una continua."""

    existing = _plant_active(repository, plant_id)
    if not name.strip():
        raise ConflictError("El nombre de la planta no puede estar vacío.", code="nombre_invalido")
    source = plant_from_record(existing)
    result = discretizer(source, sample_time=sample_time, method=method)
    if isinstance(result, StateSpaceModel):
        representation = "state_space"
        definition = {
            "a": [list(row) for row in result.A],
            "b": [list(row) for row in result.B],
            "c": [list(row) for row in result.C],
            "d": [list(row) for row in result.D],
            "sample_time": result.sample_time,
            "delay_samples": result.delay_samples,
            "delay_seconds": result.delay_seconds,
        }
    else:
        representation = "transfer_function"
        definition = {
            "numerator": list(result.numerator),
            "denominator": list(result.denominator),
            "sample_time": result.sample_time,
            "delay_samples": result.delay_samples,
            "delay_seconds": result.delay_seconds,
        }
    return repository.create_plant(
        project_id=existing.project_id,
        name=name.strip(),
        description=description,
        representation=representation,
        time_domain=result.time_domain.value,
        definition=definition,
        delay=_plant_delay_column(result),
    )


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
        referenced_ids = (
            [controller.fuzzy_system_id]
            if controller.kind == "fuzzy"
            else [fuzzy_id for _, fuzzy_id in controller.fuzzy_system_refs]
        )
        if existing.id not in referenced_ids:
            continue
        try:
            records = _controller_fuzzy_records(
                repository,
                controller,
                override_id=existing.id,
                override_record=candidate,
            )
            controller_from_definition(controller.kind, controller.definition, records)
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
def _controller_fuzzy_records(
    repository: Repository,
    controller: ControllerRecord,
    *,
    override_id: str | None = None,
    override_record: FuzzySystemRecord | None = None,
) -> dict[str, FuzzySystemRecord]:
    references = list(controller.fuzzy_system_refs)
    if not references and controller.kind == "hybrid":
        blocks = controller.definition.get("blocks")
        if isinstance(blocks, list):
            for block in blocks:
                if (
                    isinstance(block, Mapping)
                    and block.get("type") == "fuzzy"
                    and isinstance(block.get("id"), str)
                    and isinstance(block.get("fuzzy_system_id"), str)
                ):
                    references.append((str(block["id"]), str(block["fuzzy_system_id"])))
    if controller.kind == "fuzzy":
        fuzzy_system_id = controller.fuzzy_system_id
        if fuzzy_system_id is None and references:
            fuzzy_system_id = references[0][1]
        if fuzzy_system_id is None:
            raise ConflictError(
                "El controlador difuso no tiene sistema difuso asociado.",
                code="controlador_invalido",
            )
        record = (
            override_record
            if fuzzy_system_id == override_id and override_record is not None
            else _fuzzy_active(repository, fuzzy_system_id)
        )
        return {"fuzzy_system": record}
    if controller.kind == "hybrid":
        records: dict[str, FuzzySystemRecord] = {}
        for role, fuzzy_system_id in references:
            records[role] = (
                override_record
                if fuzzy_system_id == override_id and override_record is not None
                else _fuzzy_active(repository, fuzzy_system_id)
            )
        return records
    return {}


def _hybrid_definition_and_links(
    repository: Repository,
    project_id: str,
    definition: Mapping[str, Any],
) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    if not isinstance(definition, Mapping):
        raise ControlValidationError(
            "La definición de un controlador híbrido debe ser un objeto.",
            code="controlador_invalido",
        )
    blocks = definition.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ControlValidationError(
            "La definición híbrida requiere una lista 'blocks' no vacía.",
            code="controlador_invalido",
        )
    records: dict[str, FuzzySystemRecord] = {}
    links: list[tuple[str, str]] = []
    for block in blocks:
        if not isinstance(block, Mapping) or block.get("type") != "fuzzy":
            continue
        block_id = block.get("id")
        fuzzy_system_id = block.get("fuzzy_system_id")
        if not isinstance(block_id, str) or not block_id:
            raise ControlValidationError(
                "Cada bloque híbrido requiere un id de texto.",
                code="controlador_invalido",
            )
        if not isinstance(fuzzy_system_id, str) or not fuzzy_system_id:
            raise ControlValidationError(
                f"El bloque difuso '{block_id}' requiere fuzzy_system_id.",
                code="controlador_invalido",
            )
        if block_id in records:
            raise ControlValidationError(
                f"El bloque '{block_id}' está duplicado.",
                code="bloque_duplicado",
            )
        fuzzy_record = _fuzzy_active(repository, fuzzy_system_id)
        if fuzzy_record.project_id != project_id:
            raise ControlValidationError(
                "El sistema difuso no pertenece al proyecto del controlador.",
                code="controlador_invalido",
            )
        records[block_id] = fuzzy_record
        links.append((block_id, fuzzy_system_id))
    cloned = dict(definition)
    cloned["blocks"] = [dict(block) if isinstance(block, Mapping) else block for block in blocks]
    controller_from_definition("hybrid", cloned, records)
    return cloned, links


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
        controller_from_definition("fuzzy", clean_definition, {"fuzzy_system": fuzzy_record})
        return repository.create_controller(
            project_id=project_id,
            name=name.strip(),
            description=description,
            kind="fuzzy",
            definition=clean_definition,
            fuzzy_system_id=fuzzy_system_id,
            fuzzy_system_links=[("fuzzy_system", fuzzy_system_id)],
        )
    if kind == "hybrid":
        clean_definition, links = _hybrid_definition_and_links(
            repository,
            project_id,
            definition,
        )
        return repository.create_controller(
            project_id=project_id,
            name=name.strip(),
            description=description,
            kind="hybrid",
            definition=clean_definition,
            fuzzy_system_id=None,
            fuzzy_system_links=links,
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
                "fuzzy_system_links": [],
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
        controller_from_definition("fuzzy", clean_definition, {"fuzzy_system": fuzzy_record})
        updated = repository.update_controller(
            controller_id,
            {
                "name": name,
                "description": description,
                "kind": "fuzzy",
                "definition": clean_definition,
                "fuzzy_system_id": fuzzy_system_id,
                "fuzzy_system_links": [("fuzzy_system", fuzzy_system_id)],
            },
        )
    elif kind == "hybrid":
        if raw_definition is None and existing.kind != "hybrid":
            raise ControlValidationError(
                "Un controlador híbrido requiere la definición de bloques.",
                code="controlador_invalido",
            )
        hybrid_definition: Mapping[str, Any] = (
            raw_definition if raw_definition is not None else existing.definition
        )
        clean_definition, links = _hybrid_definition_and_links(
            repository,
            existing.project_id,
            hybrid_definition,
        )
        updated = repository.update_controller(
            controller_id,
            {
                "name": name,
                "description": description,
                "kind": "hybrid",
                "definition": clean_definition,
                "fuzzy_system_id": None,
                "fuzzy_system_links": links,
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
    sensor: Mapping[str, Any] | None = None,
    actuator: Mapping[str, Any] | None = None,
    disturbance: Mapping[str, Any] | None = None,
    sensor_noise: Mapping[str, Any] | None = None,
) -> SimulationRecord:
    _project_active(repository, project_id)
    plant = _plant_active(repository, plant_id, project_id)
    controller = _controller_active(repository, controller_id)
    if controller.project_id != project_id:
        raise NotFoundError(
            f"El controlador {controller_id} no pertenece al proyecto.",
            code="controlador_no_encontrado",
        )
    fuzzy_records = _controller_fuzzy_records(repository, controller)
    resolved = resolve_simulation(
        plant=plant,
        controller=controller,
        fuzzy_systems=fuzzy_records,
        horizon=horizon,
        step=step,
        reference=reference,
        initial_state=initial_state,
        solver_options=solver_options,
        plant_realizer=plant_realizer,
        sensor=sensor,
        actuator=actuator,
        disturbance=disturbance,
        sensor_noise=sensor_noise,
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
    "discretize_plant_record",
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
