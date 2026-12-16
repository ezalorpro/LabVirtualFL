from __future__ import annotations

import math

import pytest

from labvirtual.domain.analysis import (
    AnalysisValidationError,
    frequency_response,
    impulse_response,
    log_frequency_grid,
    poles_zeros,
    root_locus,
    stability_margins,
    step_response,
    ziegler_nichols_ultimate,
)
from labvirtual.domain.control import StateSpaceModel, TimeDomain, TransferFunctionPlant
from labvirtual.infrastructure.control import SciPyLinearSolver


def _continuous(
    numerator: list[float],
    denominator: list[float],
) -> TransferFunctionPlant:
    return TransferFunctionPlant(
        numerator=tuple(numerator),
        denominator=tuple(denominator),
        time_domain=TimeDomain.CONTINUOUS,
    )


def _discrete(
    numerator: list[float],
    denominator: list[float],
    *,
    sample_time: float = 0.1,
    delay_samples: int = 0,
) -> TransferFunctionPlant:
    return TransferFunctionPlant(
        numerator=tuple(numerator),
        denominator=tuple(denominator),
        time_domain=TimeDomain.DISCRETE,
        sample_time=sample_time,
        delay_samples=delay_samples,
    )


def test_frequency_response_first_order_continuous() -> None:
    plant = _continuous([1.0], [1.0, 1.0])
    response = frequency_response(plant, (0.1, 1.0, 10.0))
    expected_magnitude = [1.0 / math.sqrt(1.0 + omega**2) for omega in (0.1, 1.0, 10.0)]
    expected_phase = [-math.degrees(math.atan(omega)) for omega in (0.1, 1.0, 10.0)]
    assert response.frequencies == (0.1, 1.0, 10.0)
    assert response.magnitude == pytest.approx(expected_magnitude, rel=1e-12)
    assert response.phase_degrees == pytest.approx(expected_phase, rel=1e-12)
    assert response.magnitude_db[1] == pytest.approx(-3.0102999566, rel=1e-9)
    assert response.real[1] == pytest.approx(0.5, rel=1e-12)
    assert response.imag[1] == pytest.approx(-0.5, rel=1e-12)


def test_frequency_response_discrete_and_delay() -> None:
    plant = _discrete([0.5], [1.0, -0.5], sample_time=0.2)
    omega = 1.0
    z = complex(math.cos(omega * 0.2), math.sin(omega * 0.2))
    expected = 0.5 / (z - 0.5)
    response = frequency_response(plant, (omega,))
    assert response.real[0] == pytest.approx(expected.real, rel=1e-12)
    assert response.imag[0] == pytest.approx(expected.imag, rel=1e-12)

    delayed = _discrete([0.5], [1.0, -0.5], sample_time=0.2, delay_samples=2)
    delayed_response = frequency_response(delayed, (omega,))
    factor = complex(math.cos(-omega * 0.2 * 2), math.sin(-omega * 0.2 * 2))
    expected_delayed = expected * factor
    assert delayed_response.real[0] == pytest.approx(expected_delayed.real, rel=1e-12)
    assert delayed_response.imag[0] == pytest.approx(expected_delayed.imag, rel=1e-12)


def test_frequency_response_validation() -> None:
    plant = _continuous([1.0], [1.0, 1.0])
    with pytest.raises(AnalysisValidationError) as error:
        frequency_response(plant, ())
    assert error.value.code == "frecuencias_invalidas"
    with pytest.raises(AnalysisValidationError) as error:
        frequency_response(plant, (1.0, 0.5))
    assert error.value.code == "frecuencias_invalidas"
    with pytest.raises(AnalysisValidationError) as error:
        frequency_response(_discrete([1.0], [1.0, -0.5], sample_time=0.1), (100.0,))
    assert error.value.code == "frecuencia_por_encima_de_nyquist"
    with pytest.raises(AnalysisValidationError) as error:
        log_frequency_grid(10.0, 1.0, 10)
    assert error.value.code == "frecuencias_invalidas"


def test_stability_margins_known_second_order_plant() -> None:
    # G(s) = 1 / (s (s + 1))
    # Cruce de ganancia: omega = sqrt((sqrt(5) - 1) / 2), PM = 90 - atan(omega).
    plant = _continuous([1.0], [1.0, 1.0, 0.0])
    margins = stability_margins(plant)
    expected_gain_crossover = math.sqrt((math.sqrt(5.0) - 1.0) / 2.0)
    expected_phase_margin = 90.0 - math.degrees(math.atan(expected_gain_crossover))
    assert margins.phase_crossover_frequency is None
    assert margins.phase_crossover_magnitude is None
    assert margins.gain_margin_db is None
    assert margins.gain_crossover_frequency == pytest.approx(
        expected_gain_crossover,
        abs=0.01,
    )
    assert margins.phase_margin_degrees == pytest.approx(expected_phase_margin, abs=0.5)


def test_stability_margins_known_third_order_plant() -> None:
    # G(s) = 1 / (s (s + 1) (s + 2))
    # Cruce de fase en omega = sqrt(2): |G| = 1/6, GM = 20 log10(6) dB.
    plant = _continuous([1.0], [1.0, 3.0, 2.0, 0.0])
    margins = stability_margins(plant)
    assert margins.phase_crossover_frequency == pytest.approx(math.sqrt(2.0), abs=0.01)
    assert margins.phase_crossover_magnitude == pytest.approx(1.0 / 6.0, abs=0.01)
    assert margins.gain_margin_db == pytest.approx(20.0 * math.log10(6.0), abs=0.1)


def test_stability_margins_missing_crossings() -> None:
    margins = stability_margins(_continuous([1.0], [1.0, 1.0]))
    assert margins.gain_margin_db is None
    assert margins.phase_crossover_frequency is None
    assert margins.phase_crossover_magnitude is None
    assert margins.gain_crossover_frequency is None
    assert margins.phase_margin_degrees is None


def test_poles_and_zeros() -> None:
    plant = _continuous([1.0, 2.0], [1.0, 3.0, 2.0])
    result = poles_zeros(plant)
    assert [(pair.real, pair.imag) for pair in result.zeros] == [(-2.0, 0.0)]
    assert [(pair.real, pair.imag) for pair in result.poles] == [(-2.0, 0.0), (-1.0, 0.0)]
    delayed = poles_zeros(_discrete([1.0], [1.0, -0.5], delay_samples=1))
    assert [(pair.real, pair.imag) for pair in delayed.poles] == [
        (0.0, 0.0),
        (0.5, 0.0),
    ]


def test_step_response_continuous_first_order() -> None:
    model = StateSpaceModel(
        A=((-1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
    )
    result = step_response(
        model,
        horizon=2.0,
        step=0.1,
        solver=SciPyLinearSolver(),
    )
    assert result.time[0] == 0.0
    assert result.output[0] == 0.0
    assert result.time[10] == pytest.approx(1.0)
    assert result.output[10] == pytest.approx(1.0 - math.exp(-1.0), abs=1e-3)
    assert result.output[-1] == pytest.approx(1.0 - math.exp(-2.0), abs=1e-3)
    assert result.control == pytest.approx([1.0] * 21)


def test_step_response_discrete_plant() -> None:
    model = StateSpaceModel(
        A=((0.5,),),
        B=((1.0,),),
        C=((0.5,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )
    result = step_response(model, horizon=0.3, step=0.1)
    assert result.output == pytest.approx([0.0, 0.5, 0.75, 0.875])
    assert result.time == pytest.approx([0.0, 0.1, 0.2, 0.3])


def test_impulse_response_continuous_and_discrete() -> None:
    model = StateSpaceModel(
        A=((-1.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
    )
    continuous = impulse_response(
        model,
        horizon=2.0,
        step=0.01,
        solver=SciPyLinearSolver(),
    )
    assert continuous.output[0] == 0.0
    assert continuous.applied_control[0] == pytest.approx(100.0)
    assert continuous.output[100] == pytest.approx(math.exp(-1.0), abs=0.01)
    assert continuous.output[-1] == pytest.approx(math.exp(-2.0), abs=0.01)

    discrete_model = StateSpaceModel(
        A=((0.5,),),
        B=((1.0,),),
        C=((0.5,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )
    discrete = impulse_response(discrete_model, horizon=0.3, step=0.1)
    assert discrete.applied_control == pytest.approx([1.0, 0.0, 0.0, 0.0])
    assert discrete.output == pytest.approx([0.0, 0.5, 0.25, 0.125])


def test_root_locus_known_cubic() -> None:
    # G(s) = 1 / (s (s + 1) (s + 2)); con K=6 el polinomio es s^3 + 3s^2 + 2s + 6.
    plant = _continuous([1.0], [1.0, 3.0, 2.0, 0.0])
    result = root_locus(plant, max_gain=6.0, points=2)
    assert result.gains == (0.0, 6.0)
    assert len(result.roots) == 2
    open_loop = [(pair.real, pair.imag) for pair in result.roots[0]]
    assert open_loop == [(-2.0, 0.0), (-1.0, 0.0), (0.0, 0.0)]
    closed_loop = result.roots[1]
    assert len(closed_loop) == 3
    root_sum = sum(complex(pair.real, pair.imag) for pair in closed_loop)
    assert root_sum.real == pytest.approx(-3.0, abs=1e-10)
    assert root_sum.imag == pytest.approx(0.0, abs=1e-10)
    with pytest.raises(AnalysisValidationError) as error:
        root_locus(plant, max_gain=0.0)
    assert error.value.code == "ganancia_invalida"
    with pytest.raises(AnalysisValidationError) as error:
        root_locus(plant, points=1)
    assert error.value.code == "ganancia_invalida"
    delayed_locus = root_locus(
        _discrete([1.0], [1.0, -0.5], delay_samples=1),
        points=3,
    )
    assert len(delayed_locus.roots) == 3
    assert all(len(root_set) == 2 for root_set in delayed_locus.roots)


def test_ziegler_nichols_ultimate_known_plant() -> None:
    # G(s) = 1 / (s (s + 1) (s + 2)): Ku = 6, Tu = 2 pi / sqrt(2).
    plant = _continuous([1.0], [1.0, 3.0, 2.0, 0.0])
    result = ziegler_nichols_ultimate(plant, controller_type="pid")
    ultimate_gain = 6.0
    ultimate_period = 2.0 * math.pi / math.sqrt(2.0)
    assert result.ultimate_gain == pytest.approx(ultimate_gain, abs=0.01)
    assert result.ultimate_period == pytest.approx(ultimate_period, abs=0.05)
    assert result.gains.kp == pytest.approx(0.6 * ultimate_gain, abs=0.01)
    assert result.gains.ki == pytest.approx(
        0.6 * ultimate_gain / (0.5 * ultimate_period),
        abs=0.01,
    )
    assert result.gains.kd == pytest.approx(
        0.6 * ultimate_gain * 0.125 * ultimate_period,
        abs=0.01,
    )
    p_result = ziegler_nichols_ultimate(plant, controller_type="p")
    assert p_result.gains.ki == 0.0
    assert p_result.gains.kd == 0.0
    pi_result = ziegler_nichols_ultimate(plant, controller_type="pi")
    assert pi_result.gains.kd == 0.0

    with pytest.raises(AnalysisValidationError) as error:
        ziegler_nichols_ultimate(_continuous([1.0], [1.0, 1.0]))
    assert error.value.code == "margen_infinito"
    with pytest.raises(AnalysisValidationError) as error:
        ziegler_nichols_ultimate(plant, controller_type="predictivo")
    assert error.value.code == "tipo_controlador_no_soportado"
