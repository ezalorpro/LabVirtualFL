"""Rutas REST versionadas de la API."""

from __future__ import annotations

import csv
import io
import json
import math
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from fastapi.responses import PlainTextResponse

from labvirtual.api.schemas import (
    ClosedLoopAnalysisRequest,
    ComparisonRequest,
    ControllerCreate,
    ControllerUpdate,
    CoverageAuditRequest,
    DiscretizeRequest,
    ExampleInstantiateRequest,
    FuzzyEvaluateRequest,
    FuzzyImportRequest,
    FuzzySurfaceRequest,
    FuzzySystemCreate,
    FuzzySystemUpdate,
    ManualTuningRequest,
    MembershipConvertRequest,
    MembershipPreviewRequest,
    ParametricSweepRequest,
    PartitionGenerateRequest,
    PlantCreate,
    PlantUpdate,
    ProjectCreate,
    ProjectUpdate,
    SimulationCreate,
    StepAnalysisRequest,
    TuningRequest,
)
from labvirtual.api.serializers import (
    analysis_run_dict,
    artifact_dict,
    closed_loop_dict,
    comparison_dict,
    controller_dict,
    coverage_audit_dict,
    evaluation_dict,
    frequency_response_dict,
    fuzzy_system_dict,
    fuzzy_system_summary,
    manual_tuning_dict,
    margins_dict,
    parametric_sweep_dict,
    plant_dict,
    poles_zeros_dict,
    project_dict,
    result_summary_dict,
    root_locus_dict,
    simulation_dict,
    step_response_dict,
    surface_dict,
    tuning_dict,
)
from labvirtual.application import (
    analysis_runs,
    analysis_service,
    comparison_service,
    examples_service,
    fuzzy_exchange,
    report_service,
    services,
    surface_service,
)
from labvirtual.application.errors import NotFoundError
from labvirtual.application.fuzzy_codec import system_to_dict
from labvirtual.application.ports import Repository
from labvirtual.application.simulations import PlantRealizer
from labvirtual.domain.analysis import FopdtModel
from labvirtual.domain.fuzzy import (
    MamdaniSystem,
    MembershipKind,
    ValidationError,
    audit_rule_coverage,
    build_engine,
    convert_membership_parameters,
    generate_uniform_partition,
    membership_array,
)

router = APIRouter(prefix="/api/v1")


def _repository(request: Request) -> Repository:
    repository: Repository = request.app.state.repository
    return repository


def _analysis_export(
    payload: dict[str, Any],
    filename: str,
    download: bool,
) -> dict[str, Any] | Response:
    if not download:
        return payload
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


def _maybe_save_analysis(
    request: Request,
    *,
    plant_id: str,
    kind: str,
    name: str | None,
    parameters: dict[str, Any],
    payload: dict[str, Any],
    save: bool,
) -> dict[str, Any]:
    if not save:
        return payload
    repository = _repository(request)
    plant = services.get_plant(repository, plant_id)
    stored = analysis_runs.store_analysis_run(
        repository,
        request.app.state.artifact_store,
        project_id=plant.project_id,
        plant_id=plant.id,
        kind=kind,
        name=name,
        parameters=parameters,
        payload=payload,
    )
    payload["saved_analysis"] = analysis_run_dict(stored)
    return payload


def _comparison_csv(payload: dict[str, Any]) -> str:
    simulations = payload.get("simulations", [])
    metric_names = [str(metric) for metric in payload.get("metrics", [])]
    base_headers = [
        "simulation_id",
        "simulation_name",
        "time",
        "reference",
        "output",
        "control",
        "applied_control",
    ]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(base_headers + [f"metric_{name}" for name in metric_names])
    for entry in simulations:
        series = entry.get("series", {})
        metrics = entry.get("metrics", {})
        times = series.get("time", [])
        references = series.get("reference", [])
        outputs = series.get("output", [])
        controls = series.get("control", [])
        applied = series.get("applied_control", controls)
        for index, time in enumerate(times):
            row = [
                entry.get("id"),
                entry.get("name") or "",
                time,
                references[index] if index < len(references) else "",
                outputs[index] if index < len(outputs) else "",
                controls[index] if index < len(controls) else "",
                applied[index] if index < len(applied) else "",
            ]
            row.extend(
                "" if metrics.get(metric) is None else metrics.get(metric)
                for metric in metric_names
            )
            writer.writerow(row)
    return buffer.getvalue()


@router.get("/examples")
def list_examples() -> list[dict[str, Any]]:
    return examples_service.list_examples()


@router.post("/examples/{example_id}/instantiate", status_code=201)
def instantiate_example(
    example_id: str,
    payload: ExampleInstantiateRequest,
    request: Request,
) -> dict[str, Any]:
    result = examples_service.instantiate_example(
        _repository(request),
        example_id,
        plant_realizer=_plant_realizer(request),
        name=payload.name,
    )
    return {
        "project": project_dict(result.project),
        "plants": [plant_dict(plant) for plant in result.plants],
        "fuzzy_systems": [fuzzy_system_summary(system) for system in result.fuzzy_systems],
        "controllers": [controller_dict(controller) for controller in result.controllers],
        "simulations": [simulation_dict(simulation) for simulation in result.simulations],
    }


def _plant_realizer(request: Request) -> PlantRealizer:
    realizer: PlantRealizer = request.app.state.plant_realizer
    return realizer


@router.get("/health")
def health() -> dict[str, str]:
    from labvirtual import __version__
    from labvirtual.domain.analysis import ANALYSIS_SEMANTICS_VERSION
    from labvirtual.domain.fuzzy.version import (
        MAMDANI_SEMANTICS_VERSION,
        TSK_SEMANTICS_VERSION,
    )

    return {
        "status": "ok",
        "version": __version__,
        "mamdani_semantics_version": MAMDANI_SEMANTICS_VERSION,
        "tsk_semantics_version": TSK_SEMANTICS_VERSION,
        "analysis_semantics_version": ANALYSIS_SEMANTICS_VERSION,
    }


# Proyectos ---------------------------------------------------------------------
@router.get("/projects")
def list_projects(request: Request) -> list[dict[str, Any]]:
    return [project_dict(project) for project in services.list_projects(_repository(request))]


@router.post("/projects", status_code=201)
def create_project(payload: ProjectCreate, request: Request) -> dict[str, Any]:
    project = services.create_project(
        _repository(request),
        name=payload.name,
        description=payload.description,
    )
    return project_dict(project)


@router.get("/projects/{project_id}")
def get_project(project_id: str, request: Request) -> dict[str, Any]:
    return project_dict(services.get_project(_repository(request), project_id))


@router.patch("/projects/{project_id}")
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    request: Request,
) -> dict[str, Any]:
    project = services.update_project(
        _repository(request),
        project_id,
        payload.model_dump(exclude_unset=True),
    )
    return project_dict(project)


@router.delete("/projects/{project_id}", status_code=204)
def archive_project(project_id: str, request: Request) -> Response:
    services.archive_project(_repository(request), project_id)
    return Response(status_code=204)


# Plantas -----------------------------------------------------------------------
@router.get("/projects/{project_id}/plants")
def list_plants(project_id: str, request: Request) -> list[dict[str, Any]]:
    return [plant_dict(plant) for plant in services.list_plants(_repository(request), project_id)]


@router.post("/projects/{project_id}/plants", status_code=201)
def create_plant(
    project_id: str,
    payload: PlantCreate,
    request: Request,
) -> dict[str, Any]:
    plant = services.create_plant(
        _repository(request),
        project_id=project_id,
        name=payload.name,
        description=payload.description,
        representation=payload.representation,
        time_domain=payload.time_domain,
        numerator=payload.numerator,
        denominator=payload.denominator,
        sample_time=payload.sample_time,
        delay_samples=payload.delay_samples,
        delay_seconds=payload.delay_seconds,
        a=payload.a,
        b=payload.b,
        c=payload.c,
        d=payload.d,
    )
    return plant_dict(plant)


@router.get("/plants/{plant_id}")
def get_plant(plant_id: str, request: Request) -> dict[str, Any]:
    return plant_dict(services.get_plant(_repository(request), plant_id))


@router.patch("/plants/{plant_id}")
def update_plant(
    plant_id: str,
    payload: PlantUpdate,
    request: Request,
) -> dict[str, Any]:
    plant = services.update_plant(
        _repository(request),
        plant_id,
        payload.model_dump(exclude_unset=True),
    )
    return plant_dict(plant)


@router.delete("/plants/{plant_id}", status_code=204)
def archive_plant(plant_id: str, request: Request) -> Response:
    services.archive_plant(_repository(request), plant_id)
    return Response(status_code=204)


@router.post("/plants/{plant_id}/discretize", status_code=201)
def discretize_plant(
    plant_id: str,
    payload: DiscretizeRequest,
    request: Request,
) -> dict[str, Any]:
    plant = services.discretize_plant_record(
        _repository(request),
        plant_id,
        name=payload.name,
        description=payload.description,
        sample_time=payload.sample_time,
        method=payload.method,
        discretizer=request.app.state.plant_discretizer,
    )
    return plant_dict(plant)


# Análisis clásico --------------------------------------------------------------
@router.get("/plants/{plant_id}/analysis/frequency", response_model=None)
def plant_frequency_analysis(
    plant_id: str,
    request: Request,
    min_frequency: float | None = Query(default=None, gt=0),
    max_frequency: float | None = Query(default=None, gt=0),
    points: int = Query(default=200, ge=2, le=2000),
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    response = analysis_service.frequency_analysis(
        _repository(request),
        plant_id,
        min_frequency=min_frequency,
        max_frequency=max_frequency,
        points=points,
    )
    payload = frequency_response_dict(plant_id, response)
    payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="frequency",
        name=name,
        parameters={
            "min_frequency": min_frequency,
            "max_frequency": max_frequency,
            "points": points,
        },
        payload=payload,
        save=save,
    )
    return _analysis_export(
        payload,
        f"{plant_id}-frequency.json",
        download,
    )


@router.get("/plants/{plant_id}/analysis/margins", response_model=None)
def plant_margins_analysis(
    plant_id: str,
    request: Request,
    min_frequency: float | None = Query(default=None, gt=0),
    max_frequency: float | None = Query(default=None, gt=0),
    points: int = Query(default=2000, ge=2, le=10000),
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    margins = analysis_service.margins_analysis(
        _repository(request),
        plant_id,
        min_frequency=min_frequency,
        max_frequency=max_frequency,
        points=points,
    )
    payload = margins_dict(plant_id, margins)
    payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="margins",
        name=name,
        parameters={
            "min_frequency": min_frequency,
            "max_frequency": max_frequency,
            "points": points,
        },
        payload=payload,
        save=save,
    )
    return _analysis_export(
        payload,
        f"{plant_id}-margins.json",
        download,
    )


@router.get("/plants/{plant_id}/analysis/poles-zeros", response_model=None)
def plant_poles_zeros_analysis(
    plant_id: str,
    request: Request,
    pade_order: int = Query(default=4, ge=1, le=10),
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    result = analysis_service.poles_zeros_analysis(
        _repository(request),
        plant_id,
        pade_order=pade_order,
    )
    payload = poles_zeros_dict(plant_id, result)
    payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="poles_zeros",
        name=name,
        parameters={"pade_order": pade_order},
        payload=payload,
        save=save,
    )
    return _analysis_export(
        payload,
        f"{plant_id}-poles-zeros.json",
        download,
    )


@router.post("/plants/{plant_id}/analysis/step", response_model=None)
def plant_step_analysis(
    plant_id: str,
    payload: StepAnalysisRequest,
    request: Request,
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    parameters = payload.model_dump()
    result = analysis_service.step_analysis(
        _repository(request),
        plant_id,
        horizon=payload.horizon,
        step=payload.step,
        initial_state=payload.initial_state,
        solver_options=payload.solver_options.model_dump(),
        plant_realizer=_plant_realizer(request),
        solver=request.app.state.solver,
    )
    response_payload = step_response_dict(plant_id, result)
    response_payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="step",
        name=name,
        parameters=parameters,
        payload=response_payload,
        save=save,
    )
    return _analysis_export(
        response_payload,
        f"{plant_id}-step.json",
        download,
    )


@router.post("/plants/{plant_id}/analysis/impulse", response_model=None)
def plant_impulse_analysis(
    plant_id: str,
    payload: StepAnalysisRequest,
    request: Request,
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    parameters = payload.model_dump()
    result = analysis_service.impulse_analysis(
        _repository(request),
        plant_id,
        horizon=payload.horizon,
        step=payload.step,
        initial_state=payload.initial_state,
        solver_options=payload.solver_options.model_dump(),
        plant_realizer=_plant_realizer(request),
        solver=request.app.state.solver,
    )
    response_payload = step_response_dict(plant_id, result)
    response_payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="impulse",
        name=name,
        parameters=parameters,
        payload=response_payload,
        save=save,
    )
    return _analysis_export(
        response_payload,
        f"{plant_id}-impulse.json",
        download,
    )


@router.get("/plants/{plant_id}/analysis/root-locus", response_model=None)
def plant_root_locus_analysis(
    plant_id: str,
    request: Request,
    max_gain: float = Query(default=100.0, gt=0),
    points: int = Query(default=200, ge=2, le=2000),
    pade_order: int = Query(default=4, ge=1, le=10),
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    result = analysis_service.root_locus_analysis(
        _repository(request),
        plant_id,
        max_gain=max_gain,
        points=points,
        pade_order=pade_order,
    )
    payload = root_locus_dict(plant_id, result)
    payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="root_locus",
        name=name,
        parameters={
            "max_gain": max_gain,
            "points": points,
            "pade_order": pade_order,
        },
        payload=payload,
        save=save,
    )
    return _analysis_export(
        payload,
        f"{plant_id}-root-locus.json",
        download,
    )


@router.post("/plants/{plant_id}/tuning", response_model=None)
def plant_tuning(
    plant_id: str,
    payload: TuningRequest,
    request: Request,
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    parameters = payload.model_dump()
    fopdt = (
        FopdtModel(
            gain=payload.fopdt.gain,
            time_constant=payload.fopdt.time_constant,
            delay=payload.fopdt.delay,
        )
        if payload.fopdt is not None
        else None
    )
    result = analysis_service.tune_pid_analysis(
        _repository(request),
        plant_id,
        controller_type=payload.controller_type,
        method=payload.method,
        fopdt=fopdt,
        csv_text=payload.csv,
        step_amplitude=payload.step_amplitude,
    )
    response_payload = tuning_dict(plant_id, result)
    response_payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="tuning",
        name=name,
        parameters=parameters,
        payload=response_payload,
        save=save,
    )
    return _analysis_export(
        response_payload,
        f"{plant_id}-tuning.json",
        download,
    )


@router.post("/plants/{plant_id}/tuning/manual", response_model=None)
def plant_manual_tuning(
    plant_id: str,
    payload: ManualTuningRequest,
    request: Request,
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    parameters = payload.model_dump()
    result = analysis_service.manual_tuning_analysis(
        _repository(request),
        plant_id,
        kp=payload.kp,
        ki=payload.ki,
        kd=payload.kd,
        output_min=payload.output_min,
        output_max=payload.output_max,
        horizon=payload.horizon,
        step=payload.step,
        reference=payload.reference.model_dump(),
        initial_state=payload.initial_state,
        solver_options=payload.solver_options.model_dump(),
        plant_realizer=_plant_realizer(request),
        solver=request.app.state.solver,
    )
    response_payload = manual_tuning_dict(plant_id, result)
    response_payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="manual_tuning",
        name=name,
        parameters=parameters,
        payload=response_payload,
        save=save,
    )
    return _analysis_export(
        response_payload,
        f"{plant_id}-tuning-manual.json",
        download,
    )


# Sistemas difusos --------------------------------------------------------------
@router.get("/projects/{project_id}/fuzzy-systems")
def list_fuzzy_systems(project_id: str, request: Request) -> list[dict[str, Any]]:
    return [
        fuzzy_system_summary(system)
        for system in services.list_fuzzy_systems(_repository(request), project_id)
    ]


@router.post("/projects/{project_id}/fuzzy-systems", status_code=201)
def create_fuzzy_system(
    project_id: str,
    payload: FuzzySystemCreate,
    request: Request,
) -> dict[str, Any]:
    definition = payload.model_dump(exclude={"name", "description"})
    system = services.create_fuzzy_system(
        _repository(request),
        project_id=project_id,
        name=payload.name,
        description=payload.description,
        definition=definition,
    )
    return fuzzy_system_dict(system)


@router.get("/fuzzy-systems/{fuzzy_system_id}")
def get_fuzzy_system(fuzzy_system_id: str, request: Request) -> dict[str, Any]:
    return fuzzy_system_dict(services.get_fuzzy_system(_repository(request), fuzzy_system_id))


@router.delete("/fuzzy-systems/{fuzzy_system_id}", status_code=204)
def archive_fuzzy_system(fuzzy_system_id: str, request: Request) -> Response:
    services.archive_fuzzy_system(_repository(request), fuzzy_system_id)
    return Response(status_code=204)


@router.patch("/fuzzy-systems/{fuzzy_system_id}")
def update_fuzzy_system(
    fuzzy_system_id: str,
    payload: FuzzySystemUpdate,
    request: Request,
) -> dict[str, Any]:
    system = services.update_fuzzy_system(
        _repository(request),
        fuzzy_system_id,
        payload.model_dump(exclude_unset=True),
    )
    return fuzzy_system_dict(system)


@router.get("/fuzzy-systems/{fuzzy_system_id}/export/preview")
def fuzzy_system_export_preview(
    fuzzy_system_id: str,
    request: Request,
    format: str = Query(default="json", pattern="^(json|fis)$"),
) -> dict[str, Any]:
    record = services.get_fuzzy_system(_repository(request), fuzzy_system_id)
    exported = fuzzy_exchange.export_system(record.system, format)
    return {
        "system_id": record.id,
        "format": exported.format,
        "filename": exported.filename,
        "losses": list(exported.losses),
    }


@router.get("/projects/{project_id}/analyses")
def list_saved_analyses(project_id: str, request: Request) -> list[dict[str, Any]]:
    return [
        analysis_run_dict(record)
        for record in analysis_runs.list_analysis_runs(_repository(request), project_id)
    ]


@router.get("/analyses/{analysis_id}")
def get_saved_analysis(analysis_id: str, request: Request) -> dict[str, Any]:
    record = analysis_runs.get_analysis_run(_repository(request), analysis_id)
    return analysis_run_dict(record, include_result=True)


@router.get("/analyses/{analysis_id}/artifact")
def download_saved_analysis(analysis_id: str, request: Request) -> Response:
    record, content = analysis_runs.read_analysis_artifact(
        _repository(request),
        request.app.state.artifact_store,
        analysis_id,
    )
    filename = f"{record.id}-{record.kind}.json"
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/fuzzy-systems/{fuzzy_system_id}/export")
def fuzzy_system_export(
    fuzzy_system_id: str,
    request: Request,
    format: str = Query(default="json", pattern="^(json|fis)$"),
) -> Response:
    record = services.get_fuzzy_system(_repository(request), fuzzy_system_id)
    exported = fuzzy_exchange.export_system(record.system, format)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{exported.filename}"',
        },
    )


@router.post("/projects/{project_id}/fuzzy-systems/import")
def import_fuzzy_system(
    project_id: str,
    payload: FuzzyImportRequest,
    request: Request,
) -> dict[str, Any]:
    repository = _repository(request)
    services.get_project(repository, project_id)
    imported = fuzzy_exchange.import_system(
        payload.format,
        payload.content,
        name=payload.name,
    )
    system = imported.system
    build_engine(system)
    result: dict[str, Any] = {
        "preview": not payload.confirm,
        "format": imported.format,
        "name": system.name,
        "inference_type": "mamdani" if isinstance(system, MamdaniSystem) else "tsk",
        "losses": list(imported.losses),
    }
    if not payload.confirm:
        result["system"] = system_to_dict(system)
        return result
    created = services.create_fuzzy_system(
        repository,
        project_id=project_id,
        name=system.name,
        description=payload.description,
        definition=system_to_dict(system),
    )
    result["fuzzy_system"] = fuzzy_system_dict(created)
    return result


@router.post("/fuzzy-systems/{fuzzy_system_id}/evaluate")
def evaluate_fuzzy_system(
    fuzzy_system_id: str,
    payload: FuzzyEvaluateRequest,
    request: Request,
) -> dict[str, Any]:
    record = services.get_fuzzy_system(_repository(request), fuzzy_system_id)
    system = record.system
    assert system is not None
    engine = build_engine(system)
    result = engine.evaluate(payload.inputs, include_trace=payload.include_trace)
    response = evaluation_dict(result)
    response["system"] = {"id": record.id, "name": record.name}
    return response


@router.post("/fuzzy-systems/{fuzzy_system_id}/surface")
def fuzzy_system_surface(
    fuzzy_system_id: str,
    payload: FuzzySurfaceRequest,
    request: Request,
) -> dict[str, Any]:
    result = surface_service.generate_surface(
        _repository(request),
        fuzzy_system_id,
        x_variable=payload.x_variable,
        y_variable=payload.y_variable,
        x_min=payload.x_min,
        x_max=payload.x_max,
        y_min=payload.y_min,
        y_max=payload.y_max,
        fixed_inputs=payload.fixed_inputs,
        resolution=payload.resolution,
    )
    return surface_dict(result)


@router.post("/fuzzy/membership-preview")
def fuzzy_membership_preview(payload: MembershipPreviewRequest) -> dict[str, Any]:
    """Muestrea funciones de membresía para visualizarlas sin calcular en el cliente."""

    if (
        not math.isfinite(payload.universe_min)
        or not math.isfinite(payload.universe_max)
        or payload.universe_min >= payload.universe_max
    ):
        raise ValidationError(
            "El universo debe ser finito y tener mínimo menor que máximo.",
            code="universo_invalido",
            context={
                "universe_min": payload.universe_min,
                "universe_max": payload.universe_max,
            },
        )
    span = payload.universe_max - payload.universe_min
    grid = [
        payload.universe_min + span * index / (payload.points - 1)
        for index in range(payload.points)
    ]
    preview_terms: list[dict[str, Any]] = []
    for term in payload.terms:
        try:
            kind = MembershipKind(term.kind)
        except ValueError as exc:
            raise ValidationError(
                f"Función de membresía desconocida: {term.kind!r}.",
                code="funcion_membresia_desconocida",
                context={"kind": term.kind},
            ) from exc
        values = membership_array(kind, term.parameters, grid)
        preview_terms.append(
            {
                "label": term.label,
                "kind": term.kind,
                "values": [float(value) for value in values],
            }
        )
    return {
        "x_values": [float(value) for value in grid],
        "points": payload.points,
        "terms": preview_terms,
    }


@router.post("/fuzzy/generate-partition")
def fuzzy_generate_partition(payload: PartitionGenerateRequest) -> dict[str, Any]:
    """Genera una partición uniforme válida para una variable difusa."""

    kind = MembershipKind(payload.kind)
    terms = generate_uniform_partition(
        payload.universe_min,
        payload.universe_max,
        payload.count,
        kind,
    )
    return {
        "terms": [
            {
                "label": term.label,
                "kind": term.kind.value,
                "parameters": list(term.parameters),
            }
            for term in terms
        ]
    }


@router.post("/fuzzy/convert-membership")
def fuzzy_convert_membership(payload: MembershipConvertRequest) -> dict[str, Any]:
    """Sugiere parámetros válidos aproximados al cambiar el tipo de función de membresía."""

    try:
        source_kind = MembershipKind(payload.source_kind)
    except ValueError as exc:
        raise ValidationError(
            f"Función de membresía origen desconocida: {payload.source_kind!r}.",
            code="funcion_membresia_desconocida",
        ) from exc
    try:
        target_kind = MembershipKind(payload.target_kind)
    except ValueError as exc:
        raise ValidationError(
            f"Función de membresía destino desconocida: {payload.target_kind!r}.",
            code="funcion_membresia_desconocida",
        ) from exc
    parameters, note = convert_membership_parameters(
        source_kind,
        payload.source_parameters,
        target_kind,
        payload.universe_min,
        payload.universe_max,
    )
    return {
        "target_kind": target_kind.value,
        "parameters": list(parameters),
        "note": note,
    }


@router.post("/fuzzy-systems/{fuzzy_system_id}/coverage-audit")
def fuzzy_coverage_audit(
    fuzzy_system_id: str,
    payload: CoverageAuditRequest,
    request: Request,
) -> dict[str, Any]:
    """Audita huecos de cobertura de reglas sobre una malla uniforme."""

    record = services.get_fuzzy_system(_repository(request), fuzzy_system_id)
    assert record.system is not None
    result = audit_rule_coverage(record.system, samples_per_input=payload.samples_per_input)
    return coverage_audit_dict(record.id, result)


@router.post("/plants/{plant_id}/analysis/closed-loop", response_model=None)
def plant_closed_loop_analysis(
    plant_id: str,
    payload: ClosedLoopAnalysisRequest,
    request: Request,
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    """Calcula las sensibilidades Gang of Four (S, T, CS, PS) para lazo cerrado PID."""

    parameters = payload.model_dump()
    result = analysis_service.closed_loop_analysis(
        _repository(request),
        plant_id,
        kp=payload.kp,
        ki=payload.ki,
        kd=payload.kd,
        min_frequency=payload.min_frequency,
        max_frequency=payload.max_frequency,
        points=payload.points,
    )
    response_payload = closed_loop_dict(plant_id, result)
    response_payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="closed_loop",
        name=name,
        parameters=parameters,
        payload=response_payload,
        save=save,
    )
    return _analysis_export(
        response_payload,
        f"{plant_id}-closed-loop.json",
        download,
    )


@router.post("/plants/{plant_id}/analysis/sweep", response_model=None)
def plant_parametric_sweep(
    plant_id: str,
    payload: ParametricSweepRequest,
    request: Request,
    download: bool = Query(default=False),
    save: bool = Query(default=False),
    name: str | None = Query(default=None),
) -> dict[str, Any] | Response:
    """Ejecuta un barrido paramétrico PID de 2 a 6 valores en el servidor."""

    parameters = payload.model_dump()
    result = analysis_service.parametric_sweep_analysis(
        _repository(request),
        plant_id,
        parameter=payload.parameter,
        values=payload.values,
        kp=payload.kp,
        ki=payload.ki,
        kd=payload.kd,
        horizon=payload.horizon,
        step=payload.step,
        solver_options=payload.solver_options.model_dump(),
        plant_realizer=_plant_realizer(request),
        solver=request.app.state.solver,
    )
    response_payload = parametric_sweep_dict(plant_id, result)
    response_payload = _maybe_save_analysis(
        request,
        plant_id=plant_id,
        kind="parametric_sweep",
        name=name,
        parameters=parameters,
        payload=response_payload,
        save=save,
    )
    return _analysis_export(
        response_payload,
        f"{plant_id}-sweep.json",
        download,
    )


@router.get("/projects/{project_id}/report")
def project_markdown_report(project_id: str, request: Request) -> PlainTextResponse:
    """Exporta un informe técnico reproducible del proyecto en Markdown."""

    filename, markdown = report_service.render_project_markdown_report(
        _repository(request),
        project_id,
    )
    return PlainTextResponse(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# Controladores -----------------------------------------------------------------
@router.get("/projects/{project_id}/controllers")
def list_controllers(project_id: str, request: Request) -> list[dict[str, Any]]:
    return [
        controller_dict(controller)
        for controller in services.list_controllers(_repository(request), project_id)
    ]


@router.post("/projects/{project_id}/controllers", status_code=201)
def create_controller(
    project_id: str,
    payload: ControllerCreate,
    request: Request,
) -> dict[str, Any]:
    controller = services.create_controller(
        _repository(request),
        project_id=project_id,
        name=payload.name,
        description=payload.description,
        kind=payload.kind,
        definition=payload.definition,
    )
    return controller_dict(controller)


@router.get("/controllers/{controller_id}")
def get_controller(controller_id: str, request: Request) -> dict[str, Any]:
    return controller_dict(services.get_controller(_repository(request), controller_id))


@router.delete("/controllers/{controller_id}", status_code=204)
def archive_controller(controller_id: str, request: Request) -> Response:
    services.archive_controller(_repository(request), controller_id)
    return Response(status_code=204)


@router.patch("/controllers/{controller_id}")
def update_controller(
    controller_id: str,
    payload: ControllerUpdate,
    request: Request,
) -> dict[str, Any]:
    controller = services.update_controller(
        _repository(request),
        controller_id,
        payload.model_dump(exclude_unset=True),
    )
    return controller_dict(controller)


# Simulaciones ------------------------------------------------------------------
@router.post("/projects/{project_id}/comparisons", response_model=None)
def compare_project_simulations(
    project_id: str,
    payload: ComparisonRequest,
    request: Request,
    download: bool = Query(default=False),
    format: str = Query(default="json", pattern="^(json|csv)$"),
) -> dict[str, Any] | Response:
    result = comparison_service.compare_simulations(
        _repository(request),
        request.app.state.artifact_store,
        project_id,
        payload.simulation_ids,
    )
    body = comparison_dict(result)
    if not download:
        return body
    if format == "csv":
        return Response(
            content=_comparison_csv(body),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="{project_id}-comparison.csv"',
            },
        )
    return Response(
        content=json.dumps(body, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{project_id}-comparison.json"',
        },
    )


@router.get("/projects/{project_id}/simulations")
def list_simulations(project_id: str, request: Request) -> list[dict[str, Any]]:
    return [
        simulation_dict(simulation)
        for simulation in services.list_simulations(_repository(request), project_id)
    ]


@router.post("/projects/{project_id}/simulations", status_code=202)
def create_simulation(
    project_id: str,
    payload: SimulationCreate,
    request: Request,
) -> dict[str, Any]:
    simulation = services.create_simulation(
        _repository(request),
        project_id=project_id,
        plant_id=payload.plant_id,
        controller_id=payload.controller_id,
        name=payload.name,
        horizon=payload.horizon,
        step=payload.step,
        reference=payload.reference.model_dump(),
        initial_state=payload.initial_state,
        solver_options=payload.solver_options.model_dump(),
        plant_realizer=_plant_realizer(request),
        sensor=payload.sensor.model_dump() if payload.sensor is not None else None,
        actuator=payload.actuator.model_dump() if payload.actuator is not None else None,
        disturbance=payload.disturbance.model_dump() if payload.disturbance is not None else None,
        sensor_noise=(
            payload.sensor_noise.model_dump() if payload.sensor_noise is not None else None
        ),
    )
    return simulation_dict(simulation)


@router.get("/simulations/{simulation_id}")
def get_simulation(
    simulation_id: str,
    request: Request,
    include_snapshot: bool = True,
) -> dict[str, Any]:
    return simulation_dict(
        services.get_simulation(_repository(request), simulation_id),
        include_snapshot=include_snapshot,
    )


@router.post("/simulations/{simulation_id}/cancel")
def cancel_simulation(simulation_id: str, request: Request) -> dict[str, Any]:
    return simulation_dict(services.cancel_simulation(_repository(request), simulation_id))


@router.get("/simulations/{simulation_id}/result")
def get_simulation_result(
    simulation_id: str,
    request: Request,
) -> dict[str, Any]:
    repository = _repository(request)
    simulation = services.get_simulation(repository, simulation_id)
    result_record, artifacts = services.get_simulation_result(repository, simulation_id)
    artifact_store = request.app.state.artifact_store
    payload: dict[str, Any] | None = None
    for artifact in artifacts:
        if artifact.kind == "result" and artifact.format == "json":
            content = artifact_store.read_bytes(
                artifact.relative_path,
                expected_sha256=artifact.sha256,
                expected_size=artifact.size_bytes,
            )
            payload = json.loads(content)
            break
    if payload is None:
        raise NotFoundError(
            "La simulación no tiene artefacto de resultado JSON.",
            code="resultado_no_disponible",
        )
    return {
        "simulation": simulation_dict(simulation),
        "summary": result_summary_dict(result_record),
        "result": payload,
        "artifacts": [artifact_dict(item) for item in artifacts],
    }


@router.get("/simulations/{simulation_id}/artifacts/{artifact_id}")
def download_artifact(
    simulation_id: str,
    artifact_id: str,
    request: Request,
) -> Response:
    repository = _repository(request)
    artifact = services.get_simulation_artifact(
        repository,
        simulation_id,
        artifact_id,
    )
    content = request.app.state.artifact_store.read_bytes(
        artifact.relative_path,
        expected_sha256=artifact.sha256,
        expected_size=artifact.size_bytes,
    )
    media_type = "text/csv" if artifact.format == "csv" else "application/json"
    filename = f"{simulation_id}-{artifact.kind}.{artifact.format}"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
