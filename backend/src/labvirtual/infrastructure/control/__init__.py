"""Adaptadores de plantas lineales (python-control) y solucionador (SciPy)."""

from .adapter import realize_plant
from .solver import SciPyLinearSolver

__all__ = ["SciPyLinearSolver", "realize_plant"]
