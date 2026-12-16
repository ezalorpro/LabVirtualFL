"""Adaptadores de plantas lineales (python-control) y solucionador (SciPy)."""

from .adapter import discretize_plant, realize_plant
from .solver import SciPyLinearSolver

__all__ = ["SciPyLinearSolver", "discretize_plant", "realize_plant"]
