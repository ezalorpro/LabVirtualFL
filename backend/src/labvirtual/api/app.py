"""Aplicación FastAPI mínima para verificar el entorno contenedor."""

from __future__ import annotations

from fastapi import FastAPI

from labvirtual import __version__
from labvirtual.domain.fuzzy.version import (
    MAMDANI_SEMANTICS_VERSION,
    TSK_SEMANTICS_VERSION,
)

app = FastAPI(
    title="Laboratorio Virtual de Control con Lógica Difusa",
    version=__version__,
)


@app.get("/health")
def health() -> dict[str, str]:
    """Comprueba que el proceso de la API está vivo y expone versiones."""

    return {
        "status": "ok",
        "version": __version__,
        "mamdani_semantics_version": MAMDANI_SEMANTICS_VERSION,
        "tsk_semantics_version": TSK_SEMANTICS_VERSION,
    }
