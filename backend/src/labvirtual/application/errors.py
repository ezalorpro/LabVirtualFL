"""Errores de la capa de aplicación."""

from __future__ import annotations


class ApplicationError(Exception):
    """Error base de aplicación con código estable."""

    default_code = "error_de_aplicacion"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.default_code


class NotFoundError(ApplicationError):
    """El recurso solicitado no existe."""

    default_code = "no_encontrado"


class ConflictError(ApplicationError):
    """Conflicto de unicidad o estado del recurso."""

    default_code = "conflicto"


class ArtifactNotFoundError(ApplicationError):
    """El archivo de un artefacto no existe en el almacén."""

    default_code = "artefacto_faltante"


class ArtifactIntegrityError(ApplicationError):
    """El archivo de un artefacto no coincide con su checksum o tamaño."""

    default_code = "artefacto_corrupto"
