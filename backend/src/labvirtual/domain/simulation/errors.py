"""Errores del dominio de simulación."""

from __future__ import annotations

from ..errors import DomainError


class SimulationError(DomainError):
    """Error durante la preparación o ejecución de una simulación."""

    default_code = "error_de_simulacion"


class SimulationValidationError(DomainError):
    """Escenario, planta o configuración de simulación inválidos."""

    default_code = "simulacion_invalida"


class SolverError(SimulationError):
    """El solucionador continuo no pudo completar la integración."""

    default_code = "solucionador_fallido"
