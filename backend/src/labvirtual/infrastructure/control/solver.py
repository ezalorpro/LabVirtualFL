"""Solucionador continuo basado en SciPy, detrás del puerto del dominio."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy.integrate import solve_ivp

from labvirtual.domain.simulation import (
    ContinuousStepResult,
    SolverError,
    SolverOptions,
    validate_solver_options,
)


class SciPyLinearSolver:
    """Integra un sistema lineal con control constante en cada intervalo."""

    def integrate_linear_system(
        self,
        *,
        A: tuple[tuple[float, ...], ...],
        B: tuple[tuple[float, ...], ...],
        control: float,
        initial_state: tuple[float, ...],
        t_start: float,
        t_end: float,
        options: SolverOptions,
    ) -> ContinuousStepResult:
        validate_solver_options(options)
        a_matrix = np.asarray(A, dtype=np.float64)
        b_matrix = np.asarray(B, dtype=np.float64)
        state = np.asarray(initial_state, dtype=np.float64)
        if a_matrix.ndim != 2 or b_matrix.ndim != 2 or state.ndim != 1:
            raise SolverError(
                "Dimensiones inválidas para el solucionador continuo.",
                code="solucionador_invalido",
            )
        if b_matrix.shape != (a_matrix.shape[0], 1) or state.shape != (a_matrix.shape[0],):
            raise SolverError(
                "El sistema no es SISO o el estado no coincide con A.",
                code="solucionador_invalido",
            )
        if not np.isfinite(control) or not np.all(np.isfinite(state)):
            raise SolverError(
                "El control o el estado inicial no son finitos.",
                code="solucionador_invalido",
            )

        def rhs(_time: float, current: NDArray[np.float64]) -> NDArray[np.float64]:
            return np.asarray(
                a_matrix @ current + b_matrix[:, 0] * control,
                dtype=np.float64,
            )

        kwargs: dict[str, object] = {
            "method": options.method,
            "rtol": options.rtol,
            "atol": options.atol,
        }
        if options.max_step is not None:
            kwargs["max_step"] = options.max_step
        try:
            solution = solve_ivp(rhs, (t_start, t_end), state, **kwargs)
        except Exception as exc:
            raise SolverError(
                f"SciPy no pudo integrar el intervalo: {exc}",
                code="solucionador_fallido",
                context={"t_start": t_start, "t_end": t_end},
            ) from exc
        if not solution.success:
            raise SolverError(
                f"SciPy no convergió: {solution.message}",
                code="solucionador_fallido",
                context={"t_start": t_start, "t_end": t_end},
            )
        final_state = np.asarray(solution.y[:, -1], dtype=np.float64)
        if not np.all(np.isfinite(final_state)):
            raise SolverError(
                "La integración produjo un estado no finito.",
                code="solucionador_no_finito",
            )
        return ContinuousStepResult(
            state=tuple(float(value) for value in final_state),
            success=True,
            message=str(solution.message),
        )
