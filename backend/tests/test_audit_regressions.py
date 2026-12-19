"""Pruebas de regresión para bugs detectados en la auditoría integral."""

from __future__ import annotations

import math

import pytest

from labvirtual.domain.analysis import (
    AnalysisValidationError,
    FopdtModel,
    closed_loop_sensitivities,
    root_locus,
    ziegler_nichols_open_loop,
)
from labvirtual.domain.control import PidController, TimeDomain, TransferFunctionPlant


def test_pid_anti_windup_works_for_negative_ki() -> None:
    controller = PidController(
        kp=-1.0,
        ki=-1.0,
        kd=0.0,
        output_min=-1.0,
        output_max=1.0,
    )

    for _ in range(5):
        output = controller.compute({"error": -5.0}, dt=0.5)
        assert output == pytest.approx(1.0)
        assert controller._integral == pytest.approx(0.0)

    # Al invertir el signo del error el integrador debe responder sin retardo por windup.
    output_after_reversal = controller.compute({"error": 2.0}, dt=0.5)
    assert output_after_reversal == pytest.approx(-1.0)
    assert controller._integral == pytest.approx(0.0)

    # Con un error pequeño positivo la salida desatura e integra inmediatamente.
    controller.reset()
    assert controller.compute({"error": -5.0}, dt=0.5) == pytest.approx(1.0)
    assert controller._integral == pytest.approx(0.0)
    desaturated = controller.compute({"error": 0.2}, dt=0.5)
    assert desaturated == pytest.approx(-0.3)
    assert controller._integral == pytest.approx(0.1)


def test_closed_loop_discrete_zero_ki_and_complex_complement() -> None:
    plant = TransferFunctionPlant(
        numerator=(0.2,),
        denominator=(1.0, -0.8),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )

    result = closed_loop_sensitivities(
        plant,
        kp=1.0,
        ki=0.0,
        kd=0.0,
        min_frequency=1e-3,
        max_frequency=10.0,
        points=40,
    )

    assert len(result.sensitivity_db) == 40
    assert len(result.complementary_db) == 40
    assert all(value is not None and math.isfinite(value) for value in result.sensitivity_db)
    assert all(value is not None and math.isfinite(value) for value in result.complementary_db)
    assert result.ms_peak is not None and math.isfinite(result.ms_peak) and result.ms_peak > 0.0
    assert result.mt_peak is not None and math.isfinite(result.mt_peak) and result.mt_peak > 0.0

    omega0 = result.frequencies[0]
    z0 = complex(math.cos(omega0 * 0.1), math.sin(omega0 * 0.1))
    loop0 = (0.2 / (z0 - 0.8)) * 1.0
    expected_s = abs(1.0 / (1.0 + loop0))
    expected_t = abs(loop0 / (1.0 + loop0))
    assert result.sensitivity_db[0] is not None
    assert result.complementary_db[0] is not None
    assert 10.0 ** (result.sensitivity_db[0] / 20.0) == pytest.approx(expected_s, rel=1e-10)
    assert 10.0 ** (result.complementary_db[0] / 20.0) == pytest.approx(expected_t, rel=1e-10)


def test_fopdt_validation_message_is_method_agnostic() -> None:
    model = FopdtModel(gain=1.0, time_constant=1.0, delay=0.0)

    with pytest.raises(AnalysisValidationError) as exc_info:
        ziegler_nichols_open_loop(model)

    message = str(exc_info.value)
    assert "sintonización FOPDT" in message
    assert "Cohen-Coon" not in message


def test_root_locus_discrete_delay_has_no_fake_padding_zeros() -> None:
    plant = TransferFunctionPlant(
        numerator=(0.5,),
        denominator=(1.0, -0.5),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
        delay_samples=1,
    )

    result = root_locus(plant)

    assert result.zeros == ()
