"""Modelo relacional SQLite/SQLAlchemy para proyectos y simulaciones."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    """Base declarativa de la persistencia."""


class ProjectRow(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PlantRow(Base):
    __tablename__ = "plants"
    __table_args__ = (UniqueConstraint("project_id", "name", name="uq_plants_project_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    representation: Mapped[str] = mapped_column(String(50), nullable=False)
    time_domain: Mapped[str] = mapped_column(String(20), nullable=False)
    definition_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    delay: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FuzzySystemRow(Base):
    __tablename__ = "fuzzy_systems"
    __table_args__ = (UniqueConstraint("project_id", "name", name="uq_fuzzy_systems_project_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    inference_type: Mapped[str] = mapped_column(String(20), nullable=False)
    and_method: Mapped[str] = mapped_column(String(30), nullable=False)
    or_method: Mapped[str] = mapped_column(String(30), nullable=False)
    negation_method: Mapped[str] = mapped_column(String(30), nullable=False)
    implication_method: Mapped[str | None] = mapped_column(String(30), nullable=True)
    aggregation_method: Mapped[str | None] = mapped_column(String(30), nullable=True)
    output_resolution: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tsk_aggregation: Mapped[str | None] = mapped_column(String(30), nullable=True)
    out_of_range_policy: Mapped[str] = mapped_column(String(20), nullable=False)
    definition_version: Mapped[str] = mapped_column(String(30), nullable=False, default="1.0.0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FuzzyVariableRow(Base):
    __tablename__ = "fuzzy_variables"
    __table_args__ = (
        UniqueConstraint("fuzzy_system_id", "name", name="uq_fuzzy_variables_system_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    fuzzy_system_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_systems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(100), nullable=True)
    universe_min: Mapped[float] = mapped_column(Float, nullable=False)
    universe_max: Mapped[float] = mapped_column(Float, nullable=False)
    defuzz_method: Mapped[str | None] = mapped_column(String(30), nullable=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class MembershipFunctionRow(Base):
    __tablename__ = "membership_functions"
    __table_args__ = (
        UniqueConstraint("variable_id", "label", name="uq_membership_functions_variable_label"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    variable_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_variables.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    parameters_json: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class RuleRow(Base):
    __tablename__ = "rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    fuzzy_system_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_systems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str | None] = mapped_column(String(200), nullable=True)
    connector: Mapped[str] = mapped_column(String(20), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class RuleAntecedentRow(Base):
    __tablename__ = "rule_antecedents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(
        ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variable_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_variables.id", ondelete="CASCADE"), nullable=False
    )
    term_id: Mapped[str] = mapped_column(
        ForeignKey("membership_functions.id", ondelete="CASCADE"), nullable=False
    )
    negated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class MamdaniConsequentRow(Base):
    __tablename__ = "mamdani_consequents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(
        ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variable_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_variables.id", ondelete="CASCADE"), nullable=False
    )
    term_id: Mapped[str] = mapped_column(
        ForeignKey("membership_functions.id", ondelete="CASCADE"), nullable=False
    )
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class TskConsequentRow(Base):
    __tablename__ = "tsk_consequents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(
        ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variable_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_variables.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    constant: Mapped[float] = mapped_column(Float, nullable=False)
    coefficients_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class ControllerRow(Base):
    __tablename__ = "controllers"
    __table_args__ = (UniqueConstraint("project_id", "name", name="uq_controllers_project_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    definition_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ControllerFuzzySystemRow(Base):
    __tablename__ = "controller_fuzzy_systems"
    __table_args__ = (
        UniqueConstraint(
            "controller_id",
            "fuzzy_system_id",
            "block_role",
            name="uq_controller_fuzzy_system_role",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    controller_id: Mapped[str] = mapped_column(
        ForeignKey("controllers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    fuzzy_system_id: Mapped[str] = mapped_column(
        ForeignKey("fuzzy_systems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    block_role: Mapped[str] = mapped_column(String(100), nullable=False, default="fuzzy_system")
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class SimulationRow(Base):
    __tablename__ = "simulations"
    __table_args__ = (
        Index("ix_simulations_project_created", "project_id", "created_at"),
        Index("ix_simulations_status_queued", "status", "queued_at"),
        Index("ix_simulations_status_heartbeat", "status", "heartbeat_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    plant_id: Mapped[str | None] = mapped_column(
        ForeignKey("plants.id", ondelete="SET NULL"), nullable=True
    )
    controller_id: Mapped[str | None] = mapped_column(
        ForeignKey("controllers.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    engine_version: Mapped[str] = mapped_column(String(100), nullable=False)
    solver_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    scenario_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    resolved_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    progress: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    worker_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class SimulationResultRow(Base):
    __tablename__ = "simulation_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    simulation_id: Mapped[str] = mapped_column(
        ForeignKey("simulations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ResultArtifactRow(Base):
    __tablename__ = "result_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    result_id: Mapped[str] = mapped_column(
        ForeignKey("simulation_results.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    format: Mapped[str] = mapped_column(String(20), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(500), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AnalysisRunRow(Base):
    __tablename__ = "analysis_runs"
    __table_args__ = (Index("ix_analysis_runs_project_created", "project_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    plant_id: Mapped[str | None] = mapped_column(
        ForeignKey("plants.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    result_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    engine_version: Mapped[str] = mapped_column(String(100), nullable=False)
    artifact_relative_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    artifact_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    artifact_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
