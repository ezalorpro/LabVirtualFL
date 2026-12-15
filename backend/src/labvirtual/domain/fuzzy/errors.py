"""Errores tipificados del dominio difuso.

Los códigos son estables y no dependen de HTTP ni de la persistencia. Los
mensajes visibles se escriben en español.
"""

from __future__ import annotations

from ..errors import DomainError

__all__ = [
    "DefuzzificationError",
    "DomainError",
    "FuzzyEvaluationError",
    "NoRulesActivatedError",
    "NonFiniteResultError",
    "OutOfRangeInputError",
    "UndefinedTskOutputError",
    "ValidationError",
]


class ValidationError(DomainError):
    """Definición inválida de un sistema, variable, término, regla o entrada."""

    default_code = "definicion_invalida"


class FuzzyEvaluationError(DomainError):
    """Fallo durante la evaluación de un sistema difuso."""

    default_code = "error_de_evaluacion"


class OutOfRangeInputError(FuzzyEvaluationError):
    """Entrada nítida fuera del universo con política ``error``."""

    default_code = "entrada_fuera_de_rango"


class NoRulesActivatedError(FuzzyEvaluationError):
    """Ninguna regla habilitada alcanzó un grado de disparo positivo."""

    default_code = "sin_reglas_activadas"


class DefuzzificationError(FuzzyEvaluationError):
    """No hay área definida para defuzzificar una salida Mamdani."""

    default_code = "defuzzificacion_sin_area"


class UndefinedTskOutputError(FuzzyEvaluationError):
    """La suma de activaciones de una salida TSK es cero."""

    default_code = "salida_tsk_no_definida"


class NonFiniteResultError(FuzzyEvaluationError):
    """El cálculo produjo un valor no finito que no se puede devolver."""

    default_code = "resultado_no_finito"
