"""Implementación SQLAlchemy de los repositorios de aplicación."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from labvirtual.application.errors import ConflictError
from labvirtual.application.fuzzy_codec import system_from_dict
from labvirtual.application.models import (
    AnalysisRunRecord,
    ArtifactInput,
    ArtifactRecord,
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
    ProjectRecord,
    SimulationRecord,
    SimulationResultRecord,
)
from labvirtual.domain.fuzzy import (
    MamdaniSystem,
    TskSystem,
)
from labvirtual.infrastructure.persistence.database import Database
from labvirtual.infrastructure.persistence.models import (
    AnalysisRunRow,
    ControllerFuzzySystemRow,
    ControllerRow,
    FuzzySystemRow,
    FuzzyVariableRow,
    MamdaniConsequentRow,
    MembershipFunctionRow,
    PlantRow,
    ProjectRow,
    ResultArtifactRow,
    RuleAntecedentRow,
    RuleRow,
    SimulationResultRow,
    SimulationRow,
    TskConsequentRow,
    utcnow,
)


def _project_record(row: ProjectRow) -> ProjectRecord:
    return ProjectRecord(
        id=row.id,
        name=row.name,
        description=row.description,
        created_at=row.created_at,
        updated_at=row.updated_at,
        archived_at=row.archived_at,
    )


def _plant_record(row: PlantRow) -> PlantRecord:
    return PlantRecord(
        id=row.id,
        project_id=row.project_id,
        name=row.name,
        description=row.description,
        representation=row.representation,
        time_domain=row.time_domain,
        definition=dict(row.definition_json),
        delay=row.delay,
        created_at=row.created_at,
        updated_at=row.updated_at,
        archived_at=row.archived_at,
    )


def _simulation_record(row: SimulationRow) -> SimulationRecord:
    return SimulationRecord(
        id=row.id,
        project_id=row.project_id,
        plant_id=row.plant_id,
        controller_id=row.controller_id,
        name=row.name,
        status=row.status,
        engine_version=row.engine_version,
        solver=dict(row.solver_json),
        scenario=dict(row.scenario_json),
        resolved_snapshot=dict(row.resolved_snapshot_json),
        progress=row.progress,
        worker_id=row.worker_id,
        heartbeat_at=row.heartbeat_at,
        cancel_requested=row.cancel_requested,
        created_at=row.created_at,
        queued_at=row.queued_at,
        started_at=row.started_at,
        finished_at=row.finished_at,
        error_code=row.error_code,
        error_message=row.error_message,
    )


def _result_record(row: SimulationResultRow) -> SimulationResultRecord:
    return SimulationResultRecord(
        id=row.id,
        simulation_id=row.simulation_id,
        summary=dict(row.summary_json),
        sample_count=row.sample_count,
        created_at=row.created_at,
    )


def _artifact_record(row: ResultArtifactRow) -> ArtifactRecord:
    return ArtifactRecord(
        id=row.id,
        result_id=row.result_id,
        kind=row.kind,
        format=row.format,
        relative_path=row.relative_path,
        sha256=row.sha256,
        size_bytes=row.size_bytes,
        created_at=row.created_at,
    )


def _analysis_record(row: AnalysisRunRow) -> AnalysisRunRecord:
    return AnalysisRunRecord(
        id=row.id,
        project_id=row.project_id,
        plant_id=row.plant_id,
        kind=row.kind,
        name=row.name,
        parameters=dict(row.parameters_json),
        result=dict(row.result_json),
        engine_version=row.engine_version,
        artifact_relative_path=row.artifact_relative_path,
        artifact_sha256=row.artifact_sha256,
        artifact_size_bytes=row.artifact_size_bytes,
        created_at=row.created_at,
    )


def _fuzzy_row_values(
    name: str,
    description: str | None,
    system: MamdaniSystem | TskSystem,
) -> dict[str, Any]:
    config = system.config
    if isinstance(system, MamdaniSystem):
        return {
            "name": name,
            "description": description,
            "inference_type": "mamdani",
            "and_method": config.and_method.value,
            "or_method": config.or_method.value,
            "negation_method": config.negation_method.value,
            "implication_method": system.config.implication_method.value,
            "aggregation_method": system.config.aggregation_method.value,
            "output_resolution": system.config.output_resolution,
            "tsk_aggregation": None,
            "out_of_range_policy": config.out_of_range_policy.value,
        }
    assert isinstance(system, TskSystem)
    return {
        "name": name,
        "description": description,
        "inference_type": "tsk",
        "and_method": config.and_method.value,
        "or_method": config.or_method.value,
        "negation_method": config.negation_method.value,
        "implication_method": None,
        "aggregation_method": None,
        "output_resolution": None,
        "tsk_aggregation": system.config.tsk_aggregation.value,
        "out_of_range_policy": config.out_of_range_policy.value,
    }


def _insert_fuzzy_structure(
    session: Session,
    row: FuzzySystemRow,
    system: MamdaniSystem | TskSystem,
) -> None:
    """Inserta variables, términos y reglas normalizados para un sistema."""

    input_ids: dict[str, str] = {}
    input_term_ids: dict[tuple[str, str], str] = {}
    output_ids: dict[str, str] = {}
    output_term_ids: dict[tuple[str, str], str] = {}

    for position, variable in enumerate(system.inputs):
        variable_row = FuzzyVariableRow(
            fuzzy_system_id=row.id,
            role="input",
            name=variable.name,
            unit=variable.unit,
            universe_min=variable.universe_min,
            universe_max=variable.universe_max,
            defuzz_method=None,
            position=position,
        )
        session.add(variable_row)
        session.flush()
        input_ids[variable.name] = variable_row.id
        for term_position, term in enumerate(variable.terms):
            term_row = MembershipFunctionRow(
                variable_id=variable_row.id,
                label=term.label,
                kind=term.kind.value,
                parameters_json=list(term.parameters),
                position=term_position,
            )
            session.add(term_row)
            session.flush()
            input_term_ids[(variable.name, term.label)] = term_row.id

    if isinstance(system, MamdaniSystem):
        for position, mamdani_output in enumerate(system.outputs):
            output_row = FuzzyVariableRow(
                fuzzy_system_id=row.id,
                role="output",
                name=mamdani_output.name,
                unit=mamdani_output.unit,
                universe_min=mamdani_output.universe_min,
                universe_max=mamdani_output.universe_max,
                defuzz_method=mamdani_output.defuzz_method.value,
                position=position,
            )
            session.add(output_row)
            session.flush()
            output_ids[mamdani_output.name] = output_row.id
            for term_position, term in enumerate(mamdani_output.terms):
                term_row = MembershipFunctionRow(
                    variable_id=output_row.id,
                    label=term.label,
                    kind=term.kind.value,
                    parameters_json=list(term.parameters),
                    position=term_position,
                )
                session.add(term_row)
                session.flush()
                output_term_ids[(mamdani_output.name, term.label)] = term_row.id
    else:
        assert isinstance(system, TskSystem)
        for position, tsk_output in enumerate(system.outputs):
            output_row = FuzzyVariableRow(
                fuzzy_system_id=row.id,
                role="output",
                name=tsk_output.name,
                unit=tsk_output.unit,
                universe_min=tsk_output.universe_min,
                universe_max=tsk_output.universe_max,
                defuzz_method=None,
                position=position,
            )
            session.add(output_row)
            session.flush()
            output_ids[tsk_output.name] = output_row.id

    if isinstance(system, MamdaniSystem):
        for rule_position, mamdani_rule in enumerate(system.rules):
            rule_row = RuleRow(
                fuzzy_system_id=row.id,
                label=mamdani_rule.label,
                connector=mamdani_rule.connector.value,
                enabled=mamdani_rule.enabled,
                position=rule_position,
            )
            session.add(rule_row)
            session.flush()
            for antecedent_position, antecedent in enumerate(mamdani_rule.antecedents):
                session.add(
                    RuleAntecedentRow(
                        rule_id=rule_row.id,
                        variable_id=input_ids[antecedent.variable],
                        term_id=input_term_ids[(antecedent.variable, antecedent.term)],
                        negated=antecedent.negated,
                        position=antecedent_position,
                    )
                )
            for consequent_position, mamdani_consequent in enumerate(mamdani_rule.consequents):
                session.add(
                    MamdaniConsequentRow(
                        rule_id=rule_row.id,
                        variable_id=output_ids[mamdani_consequent.variable],
                        term_id=output_term_ids[
                            (mamdani_consequent.variable, mamdani_consequent.term)
                        ],
                        weight=mamdani_consequent.weight,
                        position=consequent_position,
                    )
                )
    else:
        assert isinstance(system, TskSystem)
        for rule_position, tsk_rule in enumerate(system.rules):
            rule_row = RuleRow(
                fuzzy_system_id=row.id,
                label=tsk_rule.label,
                connector=tsk_rule.connector.value,
                enabled=tsk_rule.enabled,
                position=rule_position,
            )
            session.add(rule_row)
            session.flush()
            for antecedent_position, antecedent in enumerate(tsk_rule.antecedents):
                session.add(
                    RuleAntecedentRow(
                        rule_id=rule_row.id,
                        variable_id=input_ids[antecedent.variable],
                        term_id=input_term_ids[(antecedent.variable, antecedent.term)],
                        negated=antecedent.negated,
                        position=antecedent_position,
                    )
                )
            for consequent_position, tsk_consequent in enumerate(tsk_rule.consequents):
                coefficients = {
                    input_ids[variable]: coefficient
                    for variable, coefficient in tsk_consequent.coefficients
                }
                session.add(
                    TskConsequentRow(
                        rule_id=rule_row.id,
                        variable_id=output_ids[tsk_consequent.variable],
                        kind=tsk_consequent.kind.value,
                        constant=tsk_consequent.constant,
                        coefficients_json=coefficients,
                        weight=tsk_consequent.weight,
                        position=consequent_position,
                    )
                )


def _delete_fuzzy_structure(session: Session, fuzzy_system_id: str) -> None:
    """Elimina los hijos normalizados antes de reescribir un sistema difuso."""

    rule_ids = select(RuleRow.id).where(RuleRow.fuzzy_system_id == fuzzy_system_id)
    variable_ids = select(FuzzyVariableRow.id).where(
        FuzzyVariableRow.fuzzy_system_id == fuzzy_system_id
    )
    session.execute(delete(TskConsequentRow).where(TskConsequentRow.rule_id.in_(rule_ids)))
    session.execute(delete(MamdaniConsequentRow).where(MamdaniConsequentRow.rule_id.in_(rule_ids)))
    session.execute(delete(RuleAntecedentRow).where(RuleAntecedentRow.rule_id.in_(rule_ids)))
    session.execute(delete(RuleRow).where(RuleRow.fuzzy_system_id == fuzzy_system_id))
    session.execute(
        delete(MembershipFunctionRow).where(MembershipFunctionRow.variable_id.in_(variable_ids))
    )
    session.execute(
        delete(FuzzyVariableRow).where(FuzzyVariableRow.fuzzy_system_id == fuzzy_system_id)
    )
    session.flush()


class SqlAlchemyRepository:
    """Repositorio de proyectos, configuración y ejecuciones sobre SQLite."""

    def __init__(self, database: Database) -> None:
        self._database = database

    # Proyectos -----------------------------------------------------------------
    def list_projects(self, *, include_archived: bool = False) -> list[ProjectRecord]:
        with self._database.session() as session:
            statement = select(ProjectRow).order_by(ProjectRow.created_at, ProjectRow.name)
            if not include_archived:
                statement = statement.where(ProjectRow.archived_at.is_(None))
            return [_project_record(row) for row in session.scalars(statement)]

    def get_project(self, project_id: str) -> ProjectRecord | None:
        with self._database.session() as session:
            row = session.get(ProjectRow, project_id)
            return _project_record(row) if row is not None else None

    def create_project(self, name: str, description: str | None) -> ProjectRecord:
        with self._database.session() as session:
            row = ProjectRow(name=name, description=description)
            session.add(row)
            session.commit()
            session.refresh(row)
            return _project_record(row)

    def update_project(
        self,
        project_id: str,
        changes: Mapping[str, Any],
    ) -> ProjectRecord | None:
        with self._database.session() as session:
            row = session.get(ProjectRow, project_id)
            if row is None:
                return None
            for field in ("name", "description"):
                if field in changes:
                    setattr(row, field, changes[field])
            row.updated_at = utcnow()
            session.commit()
            session.refresh(row)
            return _project_record(row)

    def archive_project(self, project_id: str) -> bool:
        with self._database.session() as session:
            row = session.get(ProjectRow, project_id)
            if row is None:
                return False
            row.archived_at = utcnow()
            row.updated_at = utcnow()
            session.commit()
            return True

    # Plantas -------------------------------------------------------------------
    def list_plants(
        self,
        project_id: str,
        *,
        include_archived: bool = False,
    ) -> list[PlantRecord]:
        with self._database.session() as session:
            statement = (
                select(PlantRow)
                .where(PlantRow.project_id == project_id)
                .order_by(PlantRow.created_at, PlantRow.name)
            )
            if not include_archived:
                statement = statement.where(PlantRow.archived_at.is_(None))
            return [_plant_record(row) for row in session.scalars(statement)]

    def get_plant(self, plant_id: str) -> PlantRecord | None:
        with self._database.session() as session:
            row = session.get(PlantRow, plant_id)
            return _plant_record(row) if row is not None else None

    def create_plant(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        representation: str,
        time_domain: str,
        definition: Mapping[str, Any],
        delay: float,
    ) -> PlantRecord:
        with self._database.session() as session:
            row = PlantRow(
                project_id=project_id,
                name=name,
                description=description,
                representation=representation,
                time_domain=time_domain,
                definition_json=dict(definition),
                delay=delay,
            )
            session.add(row)
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    f"Ya existe una planta llamada '{name}' en el proyecto.",
                    code="nombre_duplicado",
                ) from exc
            session.refresh(row)
            return _plant_record(row)

    def update_plant(
        self,
        plant_id: str,
        changes: Mapping[str, Any],
    ) -> PlantRecord | None:
        with self._database.session() as session:
            row = session.get(PlantRow, plant_id)
            if row is None:
                return None
            for field in (
                "name",
                "description",
                "representation",
                "time_domain",
                "delay",
            ):
                if field in changes:
                    setattr(row, field, changes[field])
            if "definition" in changes:
                row.definition_json = dict(changes["definition"])
            row.updated_at = utcnow()
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    "El nombre de la planta ya existe en el proyecto.",
                    code="nombre_duplicado",
                ) from exc
            session.refresh(row)
            return _plant_record(row)

    def archive_plant(self, plant_id: str) -> bool:
        with self._database.session() as session:
            row = session.get(PlantRow, plant_id)
            if row is None:
                return False
            row.archived_at = utcnow()
            row.updated_at = utcnow()
            session.commit()
            return True

    # Sistemas difusos ----------------------------------------------------------
    def _fuzzy_record(
        self,
        session: Session,
        row: FuzzySystemRow,
    ) -> FuzzySystemRecord:
        variables = list(
            session.scalars(
                select(FuzzyVariableRow)
                .where(FuzzyVariableRow.fuzzy_system_id == row.id)
                .order_by(FuzzyVariableRow.position, FuzzyVariableRow.id)
            )
        )
        variable_ids = [variable.id for variable in variables]
        terms = list(
            session.scalars(
                select(MembershipFunctionRow)
                .where(MembershipFunctionRow.variable_id.in_(variable_ids))
                .order_by(MembershipFunctionRow.position, MembershipFunctionRow.label)
            )
        )
        terms_by_variable: dict[str, list[MembershipFunctionRow]] = {
            variable_id: [] for variable_id in variable_ids
        }
        for term in terms:
            terms_by_variable[term.variable_id].append(term)
        variables_by_id = {variable.id: variable for variable in variables}
        terms_by_id = {term.id: term for term in terms}

        rules_rows = list(
            session.scalars(
                select(RuleRow)
                .where(RuleRow.fuzzy_system_id == row.id)
                .order_by(RuleRow.position, RuleRow.id)
            )
        )
        rule_ids = [rule.id for rule in rules_rows]
        antecedents = list(
            session.scalars(
                select(RuleAntecedentRow)
                .where(RuleAntecedentRow.rule_id.in_(rule_ids))
                .order_by(RuleAntecedentRow.position, RuleAntecedentRow.id)
            )
        )
        antecedents_by_rule: dict[str, list[RuleAntecedentRow]] = {
            rule_id: [] for rule_id in rule_ids
        }
        for antecedent in antecedents:
            antecedents_by_rule[antecedent.rule_id].append(antecedent)

        if row.inference_type == "mamdani":
            mamdani_consequents = list(
                session.scalars(
                    select(MamdaniConsequentRow)
                    .where(MamdaniConsequentRow.rule_id.in_(rule_ids))
                    .order_by(MamdaniConsequentRow.position, MamdaniConsequentRow.id)
                )
            )
            consequents_by_rule: dict[str, list[Any]] = {rule_id: [] for rule_id in rule_ids}
            for consequent in mamdani_consequents:
                consequents_by_rule[consequent.rule_id].append(consequent)
        else:
            tsk_consequents = list(
                session.scalars(
                    select(TskConsequentRow)
                    .where(TskConsequentRow.rule_id.in_(rule_ids))
                    .order_by(TskConsequentRow.position, TskConsequentRow.id)
                )
            )
            consequents_by_rule = {rule_id: [] for rule_id in rule_ids}
            for tsk_consequent in tsk_consequents:
                consequents_by_rule[tsk_consequent.rule_id].append(tsk_consequent)

        def variable_data(variable: FuzzyVariableRow) -> dict[str, Any]:
            base: dict[str, Any] = {
                "name": variable.name,
                "universe_min": variable.universe_min,
                "universe_max": variable.universe_max,
                "unit": variable.unit,
            }
            if variable.role == "output":
                if row.inference_type == "mamdani":
                    base["defuzz_method"] = variable.defuzz_method
                    base["terms"] = [
                        {
                            "label": term.label,
                            "kind": term.kind,
                            "parameters": list(term.parameters_json),
                        }
                        for term in terms_by_variable[variable.id]
                    ]
                else:
                    base["terms"] = []
                    base["defuzz_method"] = None
            else:
                base["terms"] = [
                    {
                        "label": term.label,
                        "kind": term.kind,
                        "parameters": list(term.parameters_json),
                    }
                    for term in terms_by_variable[variable.id]
                ]
            return base

        inputs = [variable_data(v) for v in variables if v.role == "input"]
        outputs = [variable_data(v) for v in variables if v.role == "output"]

        rules: list[dict[str, Any]] = []
        for rule in rules_rows:
            antecedents_data = [
                {
                    "variable": variables_by_id[item.variable_id].name,
                    "term": terms_by_id[item.term_id].label,
                    "negated": item.negated,
                }
                for item in antecedents_by_rule[rule.id]
            ]
            consequents_data: list[dict[str, Any]] = []
            for item in consequents_by_rule[rule.id]:
                if row.inference_type == "mamdani":
                    consequents_data.append(
                        {
                            "variable": variables_by_id[item.variable_id].name,
                            "term": terms_by_id[item.term_id].label,
                            "weight": item.weight,
                        }
                    )
                else:
                    coefficients = {
                        variables_by_id[variable_id].name: coefficient
                        for variable_id, coefficient in dict(item.coefficients_json).items()
                    }
                    consequents_data.append(
                        {
                            "variable": variables_by_id[item.variable_id].name,
                            "kind": item.kind,
                            "constant": item.constant,
                            "coefficients": coefficients,
                            "weight": item.weight,
                        }
                    )
            rules.append(
                {
                    "label": rule.label,
                    "connector": rule.connector,
                    "enabled": rule.enabled,
                    "antecedents": antecedents_data,
                    "consequents": consequents_data,
                }
            )

        config: dict[str, Any] = {
            "and_method": row.and_method,
            "or_method": row.or_method,
            "negation_method": row.negation_method,
            "out_of_range_policy": row.out_of_range_policy,
        }
        if row.inference_type == "mamdani":
            config.update(
                {
                    "implication_method": row.implication_method,
                    "aggregation_method": row.aggregation_method,
                    "output_resolution": row.output_resolution,
                }
            )
        else:
            config["tsk_aggregation"] = row.tsk_aggregation

        system = system_from_dict(
            {
                "name": row.name,
                "inference_type": row.inference_type,
                "config": config,
                "inputs": inputs,
                "outputs": outputs,
                "rules": rules,
            }
        )
        return FuzzySystemRecord(
            id=row.id,
            project_id=row.project_id,
            name=row.name,
            description=row.description,
            inference_type=row.inference_type,
            system=system,
            definition_version=row.definition_version,
            created_at=row.created_at,
            updated_at=row.updated_at,
            archived_at=row.archived_at,
        )

    def list_fuzzy_systems(
        self,
        project_id: str,
        *,
        include_archived: bool = False,
    ) -> list[FuzzySystemRecord]:
        with self._database.session() as session:
            statement = (
                select(FuzzySystemRow)
                .where(FuzzySystemRow.project_id == project_id)
                .order_by(FuzzySystemRow.created_at, FuzzySystemRow.name)
            )
            if not include_archived:
                statement = statement.where(FuzzySystemRow.archived_at.is_(None))
            rows = list(session.scalars(statement))
            return [self._fuzzy_record(session, row) for row in rows]

    def get_fuzzy_system(self, fuzzy_system_id: str) -> FuzzySystemRecord | None:
        with self._database.session() as session:
            row = session.get(FuzzySystemRow, fuzzy_system_id)
            return self._fuzzy_record(session, row) if row is not None else None

    def create_fuzzy_system(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        system: MamdaniSystem | TskSystem,
    ) -> FuzzySystemRecord:
        with self._database.session() as session:
            row = FuzzySystemRow(
                project_id=project_id,
                **_fuzzy_row_values(name, description, system),
            )
            session.add(row)
            try:
                session.flush()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    f"Ya existe un sistema difuso llamado '{name}' en el proyecto.",
                    code="nombre_duplicado",
                ) from exc

            _insert_fuzzy_structure(session, row, system)

            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    f"Ya existe un sistema difuso llamado '{name}' en el proyecto.",
                    code="nombre_duplicado",
                ) from exc
            session.refresh(row)
            return FuzzySystemRecord(
                id=row.id,
                project_id=row.project_id,
                name=row.name,
                description=row.description,
                inference_type=row.inference_type,
                system=system,
                definition_version=row.definition_version,
                created_at=row.created_at,
                updated_at=row.updated_at,
                archived_at=row.archived_at,
            )

    def archive_fuzzy_system(self, fuzzy_system_id: str) -> bool:
        with self._database.session() as session:
            row = session.get(FuzzySystemRow, fuzzy_system_id)
            if row is None:
                return False
            row.archived_at = utcnow()
            row.updated_at = utcnow()
            session.commit()
            return True

    def update_fuzzy_system(
        self,
        fuzzy_system_id: str,
        *,
        name: str,
        description: str | None,
        system: MamdaniSystem | TskSystem,
    ) -> FuzzySystemRecord | None:
        with self._database.session() as session:
            row = session.get(FuzzySystemRow, fuzzy_system_id)
            if row is None:
                return None
            if row.inference_type != ("mamdani" if isinstance(system, MamdaniSystem) else "tsk"):
                raise ConflictError(
                    "No se puede cambiar el tipo de inferencia de un sistema existente.",
                    code="tipo_inferencia_inmutable",
                )
            for field, value in _fuzzy_row_values(name, description, system).items():
                setattr(row, field, value)
            row.updated_at = utcnow()
            _delete_fuzzy_structure(session, fuzzy_system_id)
            _insert_fuzzy_structure(session, row, system)
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    f"Ya existe un sistema difuso llamado '{name}' en el proyecto.",
                    code="nombre_duplicado",
                ) from exc
            session.refresh(row)
            return FuzzySystemRecord(
                id=row.id,
                project_id=row.project_id,
                name=row.name,
                description=row.description,
                inference_type=row.inference_type,
                system=system,
                definition_version=row.definition_version,
                created_at=row.created_at,
                updated_at=row.updated_at,
                archived_at=row.archived_at,
            )

    # Controladores -------------------------------------------------------------
    def _controller_record(self, session: Session, row: ControllerRow) -> ControllerRecord:
        relations = list(
            session.scalars(
                select(ControllerFuzzySystemRow)
                .where(ControllerFuzzySystemRow.controller_id == row.id)
                .order_by(ControllerFuzzySystemRow.position)
            )
        )
        primary = next(
            (item for item in relations if item.block_role == "fuzzy_system"),
            relations[0] if relations else None,
        )
        return ControllerRecord(
            id=row.id,
            project_id=row.project_id,
            name=row.name,
            description=row.description,
            kind=row.kind,
            definition=dict(row.definition_json),
            fuzzy_system_id=primary.fuzzy_system_id if primary is not None else None,
            created_at=row.created_at,
            updated_at=row.updated_at,
            archived_at=row.archived_at,
            fuzzy_system_refs=tuple((item.block_role, item.fuzzy_system_id) for item in relations),
        )

    def list_controllers(
        self,
        project_id: str,
        *,
        include_archived: bool = False,
    ) -> list[ControllerRecord]:
        with self._database.session() as session:
            statement = (
                select(ControllerRow)
                .where(ControllerRow.project_id == project_id)
                .order_by(ControllerRow.created_at, ControllerRow.name)
            )
            if not include_archived:
                statement = statement.where(ControllerRow.archived_at.is_(None))
            return [self._controller_record(session, row) for row in session.scalars(statement)]

    def get_controller(self, controller_id: str) -> ControllerRecord | None:
        with self._database.session() as session:
            row = session.get(ControllerRow, controller_id)
            return self._controller_record(session, row) if row is not None else None

    def create_controller(
        self,
        *,
        project_id: str,
        name: str,
        description: str | None,
        kind: str,
        definition: Mapping[str, Any],
        fuzzy_system_id: str | None = None,
        fuzzy_system_links: Sequence[tuple[str, str]] | None = None,
    ) -> ControllerRecord:
        with self._database.session() as session:
            row = ControllerRow(
                project_id=project_id,
                name=name,
                description=description,
                kind=kind,
                definition_json=dict(definition),
            )
            session.add(row)
            session.flush()
            links: list[tuple[str, str]]
            if fuzzy_system_links is not None:
                links = list(fuzzy_system_links)
            elif fuzzy_system_id is not None:
                links = [("fuzzy_system", fuzzy_system_id)]
            else:
                links = []
            for position, (block_role, linked_fuzzy_id) in enumerate(links):
                session.add(
                    ControllerFuzzySystemRow(
                        controller_id=row.id,
                        fuzzy_system_id=linked_fuzzy_id,
                        block_role=block_role,
                        position=position,
                    )
                )
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    f"Ya existe un controlador llamado '{name}' en el proyecto.",
                    code="nombre_duplicado",
                ) from exc
            session.refresh(row)
            return self._controller_record(session, row)

    def archive_controller(self, controller_id: str) -> bool:
        with self._database.session() as session:
            row = session.get(ControllerRow, controller_id)
            if row is None:
                return False
            row.archived_at = utcnow()
            row.updated_at = utcnow()
            session.commit()
            return True

    def update_controller(
        self,
        controller_id: str,
        changes: Mapping[str, Any],
    ) -> ControllerRecord | None:
        with self._database.session() as session:
            row = session.get(ControllerRow, controller_id)
            if row is None:
                return None
            for field in ("name", "description", "kind"):
                if field in changes:
                    setattr(row, field, changes[field])
            if "definition" in changes:
                row.definition_json = dict(changes["definition"])
            if "fuzzy_system_links" in changes:
                existing_relations = list(
                    session.scalars(
                        select(ControllerFuzzySystemRow).where(
                            ControllerFuzzySystemRow.controller_id == controller_id
                        )
                    )
                )
                for existing_relation in existing_relations:
                    session.delete(existing_relation)
                session.flush()
                for position, (block_role, linked_fuzzy_id) in enumerate(
                    changes.get("fuzzy_system_links") or []
                ):
                    session.add(
                        ControllerFuzzySystemRow(
                            controller_id=controller_id,
                            fuzzy_system_id=linked_fuzzy_id,
                            block_role=block_role,
                            position=position,
                        )
                    )
            elif "fuzzy_system_id" in changes:
                relation = session.scalars(
                    select(ControllerFuzzySystemRow).where(
                        ControllerFuzzySystemRow.controller_id == controller_id
                    )
                ).first()
                fuzzy_system_id = changes["fuzzy_system_id"]
                if fuzzy_system_id is None:
                    if relation is not None:
                        session.delete(relation)
                elif relation is None:
                    session.add(
                        ControllerFuzzySystemRow(
                            controller_id=controller_id,
                            fuzzy_system_id=fuzzy_system_id,
                            block_role="fuzzy_system",
                            position=0,
                        )
                    )
                else:
                    relation.fuzzy_system_id = fuzzy_system_id
            row.updated_at = utcnow()
            new_name = str(changes.get("name", row.name))
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(
                    f"Ya existe un controlador llamado '{new_name}' en el proyecto.",
                    code="nombre_duplicado",
                ) from exc
            session.refresh(row)
            return self._controller_record(session, row)

    # Simulaciones --------------------------------------------------------------
    def create_simulation(
        self,
        *,
        project_id: str,
        plant_id: str | None,
        controller_id: str | None,
        name: str | None,
        engine_version: str,
        solver: Mapping[str, Any],
        scenario: Mapping[str, Any],
        resolved_snapshot: Mapping[str, Any],
    ) -> SimulationRecord:
        now = utcnow()
        with self._database.session() as session:
            row = SimulationRow(
                project_id=project_id,
                plant_id=plant_id,
                controller_id=controller_id,
                name=name,
                status="queued",
                engine_version=engine_version,
                solver_json=dict(solver),
                scenario_json=dict(scenario),
                resolved_snapshot_json=dict(resolved_snapshot),
                progress=0.0,
                created_at=now,
                queued_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return _simulation_record(row)

    def list_simulations(self, project_id: str) -> list[SimulationRecord]:
        with self._database.session() as session:
            rows = session.scalars(
                select(SimulationRow)
                .where(SimulationRow.project_id == project_id)
                .order_by(SimulationRow.created_at.desc())
            )
            return [_simulation_record(row) for row in rows]

    def get_simulation(self, simulation_id: str) -> SimulationRecord | None:
        with self._database.session() as session:
            row = session.get(SimulationRow, simulation_id)
            return _simulation_record(row) if row is not None else None

    def cancel_simulation(self, simulation_id: str) -> SimulationRecord | None:
        with self._database.session() as session:
            row = session.get(SimulationRow, simulation_id)
            if row is None:
                return None
            now = utcnow()
            if row.status == "queued":
                row.status = "cancelled"
                row.cancel_requested = True
                row.finished_at = now
                row.progress = 0.0
            elif row.status == "running":
                row.cancel_requested = True
            session.commit()
            session.refresh(row)
            return _simulation_record(row)

    def claim_next_simulation(self, worker_id: str) -> SimulationRecord | None:
        with self._database.session() as session:
            for _ in range(10):
                row = session.scalars(
                    select(SimulationRow)
                    .where(SimulationRow.status == "queued")
                    .order_by(SimulationRow.queued_at, SimulationRow.created_at)
                    .limit(1)
                ).first()
                if row is None:
                    return None
                if row.cancel_requested:
                    row.status = "cancelled"
                    row.finished_at = utcnow()
                    session.commit()
                    continue
                now = utcnow()
                result = session.execute(
                    update(SimulationRow)
                    .where(SimulationRow.id == row.id, SimulationRow.status == "queued")
                    .values(
                        status="running",
                        worker_id=worker_id,
                        started_at=now,
                        heartbeat_at=now,
                        progress=0.1,
                        error_code=None,
                        error_message=None,
                    )
                )
                if getattr(result, "rowcount", 0) == 1:
                    session.commit()
                    refreshed = session.get(SimulationRow, row.id)
                    return _simulation_record(refreshed) if refreshed is not None else None
                session.rollback()
            return None

    def recover_stale_simulations(self, *, older_than: datetime) -> int:
        with self._database.session() as session:
            rows = list(
                session.scalars(
                    select(SimulationRow).where(
                        SimulationRow.status == "running",
                        (
                            SimulationRow.heartbeat_at.is_(None)
                            | (SimulationRow.heartbeat_at < older_than)
                        ),
                    )
                )
            )
            recovered = 0
            for row in rows:
                if row.cancel_requested:
                    row.status = "cancelled"
                    row.finished_at = utcnow()
                else:
                    row.status = "queued"
                    row.worker_id = None
                    row.started_at = None
                    row.heartbeat_at = None
                    row.progress = 0.0
                recovered += 1
            session.commit()
            return recovered

    def mark_simulation_cancelled(self, simulation_id: str) -> SimulationRecord | None:
        with self._database.session() as session:
            row = session.get(SimulationRow, simulation_id)
            if row is None:
                return None
            row.status = "cancelled"
            row.cancel_requested = True
            row.finished_at = utcnow()
            session.commit()
            session.refresh(row)
            return _simulation_record(row)

    def complete_simulation(
        self,
        *,
        simulation_id: str,
        summary: Mapping[str, Any],
        sample_count: int,
        artifacts: Sequence[ArtifactInput],
    ) -> SimulationResultRecord | None:
        with self._database.session() as session:
            row = session.get(SimulationRow, simulation_id)
            if row is None:
                return None
            now = utcnow()
            result_row = SimulationResultRow(
                simulation_id=simulation_id,
                summary_json=dict(summary),
                sample_count=sample_count,
            )
            session.add(result_row)
            session.flush()
            for artifact in artifacts:
                session.add(
                    ResultArtifactRow(
                        result_id=result_row.id,
                        kind=artifact.kind,
                        format=artifact.format,
                        relative_path=artifact.relative_path,
                        sha256=artifact.sha256,
                        size_bytes=artifact.size_bytes,
                    )
                )
            row.status = "succeeded"
            row.progress = 1.0
            row.finished_at = now
            row.heartbeat_at = now
            row.error_code = None
            row.error_message = None
            session.commit()
            session.refresh(result_row)
            return _result_record(result_row)

    def fail_simulation(
        self,
        simulation_id: str,
        *,
        error_code: str,
        error_message: str,
    ) -> None:
        with self._database.session() as session:
            row = session.get(SimulationRow, simulation_id)
            if row is None:
                return
            row.status = "failed"
            row.finished_at = utcnow()
            row.error_code = error_code
            row.error_message = error_message
            session.commit()

    def get_simulation_result(
        self,
        simulation_id: str,
    ) -> tuple[SimulationResultRecord | None, list[ArtifactRecord]]:
        with self._database.session() as session:
            result_row = session.scalars(
                select(SimulationResultRow).where(
                    SimulationResultRow.simulation_id == simulation_id
                )
            ).first()
            if result_row is None:
                return None, []
            artifacts = session.scalars(
                select(ResultArtifactRow)
                .where(ResultArtifactRow.result_id == result_row.id)
                .order_by(ResultArtifactRow.kind, ResultArtifactRow.format)
            )
            return _result_record(result_row), [_artifact_record(item) for item in artifacts]

    def get_artifact(self, artifact_id: str) -> ArtifactRecord | None:
        with self._database.session() as session:
            row = session.get(ResultArtifactRow, artifact_id)
            return _artifact_record(row) if row is not None else None

    # Análisis y sintonizaciones persistidos ------------------------------------
    def create_analysis_run(
        self,
        *,
        project_id: str,
        plant_id: str | None,
        kind: str,
        name: str | None,
        parameters: Mapping[str, Any],
        result: Mapping[str, Any],
        engine_version: str,
        artifact_relative_path: str | None,
        artifact_sha256: str | None,
        artifact_size_bytes: int | None,
    ) -> AnalysisRunRecord:
        with self._database.session() as session:
            row = AnalysisRunRow(
                project_id=project_id,
                plant_id=plant_id,
                kind=kind,
                name=name,
                parameters_json=dict(parameters),
                result_json=dict(result),
                engine_version=engine_version,
                artifact_relative_path=artifact_relative_path,
                artifact_sha256=artifact_sha256,
                artifact_size_bytes=artifact_size_bytes,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return _analysis_record(row)

    def list_analysis_runs(self, project_id: str) -> list[AnalysisRunRecord]:
        with self._database.session() as session:
            rows = session.scalars(
                select(AnalysisRunRow)
                .where(AnalysisRunRow.project_id == project_id)
                .order_by(AnalysisRunRow.created_at.desc(), AnalysisRunRow.id)
            )
            return [_analysis_record(row) for row in rows]

    def get_analysis_run(self, analysis_id: str) -> AnalysisRunRecord | None:
        with self._database.session() as session:
            row = session.get(AnalysisRunRow, analysis_id)
            return _analysis_record(row) if row is not None else None


# Alias para composición y pruebas
Repository = SqlAlchemyRepository
