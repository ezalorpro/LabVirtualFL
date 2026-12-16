"""Aplicación FastAPI del laboratorio."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from labvirtual import __version__
from labvirtual.api.routes import router
from labvirtual.application.errors import (
    ApplicationError,
    ArtifactIntegrityError,
    ArtifactNotFoundError,
    ConflictError,
    NotFoundError,
)
from labvirtual.config import Settings
from labvirtual.domain.analysis import ANALYSIS_SEMANTICS_VERSION
from labvirtual.domain.errors import DomainError
from labvirtual.domain.fuzzy.version import (
    MAMDANI_SEMANTICS_VERSION,
    TSK_SEMANTICS_VERSION,
)
from labvirtual.infrastructure.artifacts import FileArtifactStore
from labvirtual.infrastructure.control import SciPyLinearSolver, discretize_plant, realize_plant
from labvirtual.infrastructure.persistence.database import Database
from labvirtual.infrastructure.persistence.migrations import upgrade_database
from labvirtual.infrastructure.persistence.repository import SqlAlchemyRepository


def _error_response(
    *,
    status: int,
    title: str,
    code: str,
    detail: str,
    context: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "type": "about:blank",
            "title": title,
            "status": status,
            "detail": detail,
            "code": code,
            "context": context or {},
        },
    )


def _application_status(exc: ApplicationError) -> int:
    if isinstance(exc, (NotFoundError, ArtifactNotFoundError)):
        return 404
    if isinstance(exc, (ConflictError, ArtifactIntegrityError)):
        return 409
    if exc.code in {"resultado_no_disponible"}:
        return 404
    return 400


def create_app(
    settings: Settings | None = None,
    *,
    run_migrations: bool = True,
) -> FastAPI:
    """Crea la aplicación con su configuración, base y almacén de artefactos."""

    settings = settings or Settings.from_env()
    settings.ensure_directories()
    if run_migrations:
        upgrade_database(settings.database_url)
    database = Database(settings.database_url)
    application = FastAPI(
        title="Laboratorio Virtual de Control con Lógica Difusa",
        version=__version__,
    )
    application.state.settings = settings
    application.state.database = database
    application.state.repository = SqlAlchemyRepository(database)
    application.state.artifact_store = FileArtifactStore(settings.artifacts_dir)
    application.state.plant_realizer = realize_plant
    application.state.plant_discretizer = discretize_plant
    application.state.solver = SciPyLinearSolver()
    origins = {settings.frontend_origin}
    if "localhost" in settings.frontend_origin:
        origins.add(settings.frontend_origin.replace("localhost", "127.0.0.1"))
    elif "127.0.0.1" in settings.frontend_origin:
        origins.add(settings.frontend_origin.replace("127.0.0.1", "localhost"))
    application.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.exception_handler(DomainError)
    async def _domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        return _error_response(
            status=422,
            title="Error de dominio",
            code=exc.code,
            detail=exc.message,
            context=exc.context,
        )

    @application.exception_handler(ApplicationError)
    async def _application_error(_request: Request, exc: ApplicationError) -> JSONResponse:
        return _error_response(
            status=_application_status(exc),
            title="Error de aplicación",
            code=exc.code,
            detail=exc.message,
        )

    @application.get("/health")
    def health() -> dict[str, str]:
        """Comprueba que el proceso de la API está vivo y expone versiones."""

        return {
            "status": "ok",
            "version": __version__,
            "mamdani_semantics_version": MAMDANI_SEMANTICS_VERSION,
            "tsk_semantics_version": TSK_SEMANTICS_VERSION,
            "analysis_semantics_version": ANALYSIS_SEMANTICS_VERSION,
        }

    application.include_router(router)
    return application


app = create_app()
