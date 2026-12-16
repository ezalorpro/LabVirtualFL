from __future__ import annotations

import math

import pytest

from labvirtual.domain.analysis import (
    AnalysisValidationError,
    FopdtModel,
    cohen_coon,
    fit_fopdt_step,
)


def test_cohen_coon_formulas_for_p_pi_and_pid() -> None:
    model = FopdtModel(gain=2.0, time_constant=4.0, delay=1.0)
    proportional = cohen_coon(model, controller_type="p")
    assert proportional.gains.kp == pytest.approx(2.0 * (1.0 + 0.25 / 3.0))
    assert proportional.gains.ki == 0.0
    assert proportional.gains.kd == 0.0
    assert proportional.ultimate_gain is None
    integral = cohen_coon(model, controller_type="pi")
    kp_pi = 2.0 * (0.9 + 0.25 / 12.0)
    ti_pi = (30.0 + 3.0 * 0.25) / (9.0 + 20.0 * 0.25)
    assert integral.gains.kp == pytest.approx(kp_pi)
    assert integral.gains.ki == pytest.approx(kp_pi / ti_pi)
    assert integral.gains.kd == 0.0
    derivative = cohen_coon(model, controller_type="pid")
    kp_pid = 2.0 * (1.35 + 0.25 / 4.0)
    ti_pid = (32.0 + 6.0 * 0.25) / (13.0 + 8.0 * 0.25)
    td_pid = 4.0 / (11.0 + 2.0 * 0.25)
    assert derivative.gains.kp == pytest.approx(kp_pid)
    assert derivative.gains.ki == pytest.approx(kp_pid / ti_pid)
    assert derivative.gains.kd == pytest.approx(kp_pid * td_pid)
    assert derivative.method == "cohen_coon"
    assert derivative.fopdt == model


def test_cohen_coon_rejects_invalid_model() -> None:
    with pytest.raises(AnalysisValidationError) as error:
        cohen_coon(FopdtModel(gain=2.0, time_constant=4.0, delay=0.0))
    assert error.value.code == "modelo_fopdt_invalido"
    with pytest.raises(AnalysisValidationError):
        cohen_coon(FopdtModel(gain=0.0, time_constant=4.0, delay=1.0))


def test_fit_fopdt_recovers_synthetic_model() -> None:
    times = [index * 0.02 for index in range(2001)]
    responses = [
        0.0 if time <= 1.0 else 2.0 * (1.0 - math.exp(-(time - 1.0) / 4.0)) for time in times
    ]
    model, fit = fit_fopdt_step(times, responses, step_amplitude=1.0)
    assert model.gain == pytest.approx(2.0, abs=0.02)
    assert model.time_constant == pytest.approx(4.0, abs=0.05)
    assert model.delay == pytest.approx(1.0, abs=0.05)
    assert fit.samples == len(times)
    assert fit.rmse < 0.01
    assert fit.relative_rmse < 0.01


def test_fit_fopdt_rejects_incomplete_or_flat_response() -> None:
    with pytest.raises(AnalysisValidationError) as incomplete:
        fit_fopdt_step([0.0, 1.0, 2.0, 3.0], [0.0, 0.1, 0.2, 0.3])
    assert incomplete.value.code == "respuesta_incompleta"
    with pytest.raises(AnalysisValidationError) as flat:
        fit_fopdt_step([0.0, 1.0, 2.0, 3.0], [1.0, 1.0, 1.0, 1.0])
    assert flat.value.code == "respuesta_sin_cambio"
