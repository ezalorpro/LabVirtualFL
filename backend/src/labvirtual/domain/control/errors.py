"""Errores del subsistema de control clásico y composición de bloques."""

from __future__ import annotations

from ..errors import DomainError


class ControlError(DomainError):
    """Error del subsistema de control."""

    default_code = "error_de_control"


class ControlValidationError(ControlError):
    """Definición inválida de planta, controlador o señal."""

    default_code = "control_invalido"
