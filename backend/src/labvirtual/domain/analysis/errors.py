"""Errores del análisis clásico."""

from __future__ import annotations

from ..errors import DomainError


class AnalysisError(DomainError):
    """Error del análisis clásico."""

    default_code = "error_de_analisis"


class AnalysisValidationError(AnalysisError):
    """Entrada o planta inválida para el análisis."""

    default_code = "analisis_invalido"
