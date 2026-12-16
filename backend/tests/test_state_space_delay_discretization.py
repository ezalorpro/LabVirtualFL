from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from labvirtual.domain.analysis import (
    AnalysisValidationError,
    frequency_response,
    poles_zeros,
    root_locus,
    stability_margins,
    step_response,
)
from labvirtual.domain.control import (
    ControlValidationError,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
    to_transfer_function,
)
from labvirtual.infrastructure.control import SciPyLinearSolver, discretize_plant


def _second_order() -> StateSpaceModel:
    return StateSpaceModel(
        A=((0.0, 1.0), (-4.0, -2.0)),
        B=((0.0,), (1.0,)),
        C=((1.0, 0.0),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
    )


def test_state_space_conversion_and_analysis_match_transfer_function() -> None:
    model = _second_order()
    transfer = to_transfer_function(model)
    reference = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 2.0, 4.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    assert transfer.numerator[-1] == pytest.approx(1.0)
    assert transfer.denominator == pytest.approx((1.0, 2.0, 4.0))
    frequencies = (0.1, 0.5, 1.0, 2.0, 5.0)
    from_model = frequency_response(model, frequencies)
    from_reference = frequency_response(reference, frequencies)
    assert from_model.magnitude == pytest.approx(from_reference.magnitude)
    assert from_model.phase_degrees == pytest.approx(from_reference.phase_degrees)
    margins_model = stability_margins(model)
    margins_reference = stability_margins(reference)
    assert margins_model == margins_reference
    assert len(poles_zeros(model).poles) == 2
    assert len(root_locus(model, points=5).roots) == 5


def test_non_siso_state_space_is_rejected_by_conversion() -> None:
    model = StateSpaceModel(
        A=((0.0,),),
        B=((1.0, 1.0),),
        C=((1.0,),),
        D=((0.0, 0.0),),
        time_domain=TimeDomain.CONTINUOUS,
    )
    with pytest.raises(ControlValidationError) as error:
        to_transfer_function(model)
    assert error.value.code == "planta_no_siso"
    with pytest.raises(AnalysisValidationError) as analysis_error:
        frequency_response(model, (1.0,))
    assert analysis_error.value.code == "planta_no_siso"


def test_continuous_delay_in_frequency_response_and_simulation() -> None:
    undelayed = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    delayed = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
        delay_seconds=0.5,
    )
    omega = 1.3
    base = frequency_response(undelayed, (omega,))
    shifted = frequency_response(delayed, (omega,))
    assert shifted.magnitude[0] == pytest.approx(base.magnitude[0])
    expected = complex(base.real[0], base.imag[0]) * complex(
        math.cos(-omega * 0.5),
        math.sin(-omega * 0.5),
    )
    assert shifted.real[0] == pytest.approx(expected.real, rel=1e-12)
    assert shifted.imag[0] == pytest.approx(expected.imag, rel=1e-12)

    integrator = StateSpaceModel(
        A=((0.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.CONTINUOUS,
        delay_seconds=0.2,
    )
    result = step_response(
        integrator,
        horizon=0.5,
        step=0.1,
        solver=SciPyLinearSolver(),
    )
    assert result.applied_control == pytest.approx((0.0, 0.0, 1.0, 1.0, 1.0, 1.0))
    assert result.output[:3] == pytest.approx((0.0, 0.0, 0.0), abs=1e-9)
    assert result.output[3] == pytest.approx(0.1, abs=1e-4)
    assert result.output[5] == pytest.approx(0.3, abs=1e-4)


def test_poles_zeros_and_root_locus_accept_continuous_delay_with_pade() -> None:
    delayed = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
        delay_seconds=0.2,
    )
    result = poles_zeros(delayed, pade_order=4)
    assert len(result.poles) == 5
    assert len(result.zeros) == 4
    locus = root_locus(delayed, points=5, pade_order=3)
    assert len(locus.roots) == 5
    assert all(len(root_set) == 4 for root_set in locus.roots)
    with pytest.raises(AnalysisValidationError) as error:
        poles_zeros(delayed, pade_order=0)
    assert error.value.code == "orden_pade_invalido"


def test_discretization_methods_and_errors() -> None:
    first_order = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    zoh = discretize_plant(first_order, sample_time=0.1, method="zoh")
    assert zoh.time_domain is TimeDomain.DISCRETE
    assert zoh.sample_time == pytest.approx(0.1)
    assert zoh.denominator == pytest.approx((1.0, -math.exp(-0.1)))
    assert zoh.numerator == pytest.approx((1.0 - math.exp(-0.1),))
    euler = discretize_plant(first_order, sample_time=0.1, method="euler")
    assert euler.numerator == pytest.approx((0.1,))
    assert euler.denominator == pytest.approx((1.0, -0.9))
    tustin = discretize_plant(first_order, sample_time=0.1, method="tustin")
    assert tustin.numerator == pytest.approx((0.1 / 2.1, 0.1 / 2.1))
    assert tustin.denominator == pytest.approx((1.0, -1.9 / 2.1))
    for method in ("zoh", "foh", "backward_diff", "euler", "tustin", "matched", "impulse"):
        discrete = discretize_plant(first_order, sample_time=0.1, method=method)
        assert discrete.time_domain is TimeDomain.DISCRETE
        assert discrete.sample_time == pytest.approx(0.1)
        assert discrete.numerator
        assert discrete.denominator
    delayed = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(1.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
        delay_seconds=0.25,
    )
    delayed_discrete = discretize_plant(delayed, sample_time=0.1, method="zoh")
    assert delayed_discrete.delay_samples == 3
    state_discrete = discretize_plant(
        _second_order(),
        sample_time=0.1,
        method="zoh",
    )
    assert isinstance(state_discrete, StateSpaceModel)
    assert state_discrete.time_domain is TimeDomain.DISCRETE
    assert len(state_discrete.A) == 2
    with pytest.raises(ControlValidationError) as error:
        discretize_plant(zoh, sample_time=0.1, method="zoh")
    assert error.value.code == "dominio_continuo_requerido"
    with pytest.raises(ControlValidationError) as error:
        discretize_plant(first_order, sample_time=0.1, method="desconocido")
    assert error.value.code == "metodo_discretizacion_desconocido"
    with pytest.raises(ControlValidationError) as error:
        discretize_plant(first_order, sample_time=0.0, method="zoh")
    assert error.value.code == "tiempo_muestreo_invalido"


def test_api_state_space_delay_and_discretization(client: TestClient) -> None:
    project = client.post("/api/v1/projects", json={"name": "Espacio de estados"}).json()
    project_id = project["id"]
    created = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "SS",
            "representation": "state_space",
            "time_domain": "continuous",
            "a": [[0.0, 1.0], [-4.0, -2.0]],
            "b": [[0.0], [1.0]],
            "c": [[1.0, 0.0]],
            "d": [[0.0]],
            "delay_seconds": 0.2,
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["representation"] == "state_space"
    assert body["a"] == [[0.0, 1.0], [-4.0, -2.0]]
    assert body["delay_seconds"] == pytest.approx(0.2)
    plant_id = body["id"]

    frequency = client.get(
        f"/api/v1/plants/{plant_id}/analysis/frequency",
        params={"min_frequency": 0.1, "max_frequency": 10.0, "points": 30},
    )
    assert frequency.status_code == 200, frequency.text
    margins = client.get(f"/api/v1/plants/{plant_id}/analysis/margins")
    assert margins.status_code == 200, margins.text
    poles = client.get(
        f"/api/v1/plants/{plant_id}/analysis/poles-zeros",
        params={"pade_order": 3},
    )
    assert poles.status_code == 200, poles.text
    assert len(poles.json()["poles"]) == 5
    locus = client.get(f"/api/v1/plants/{plant_id}/analysis/root-locus")
    assert locus.status_code == 200, locus.text
    step = client.post(
        f"/api/v1/plants/{plant_id}/analysis/step",
        json={"horizon": 0.5, "step": 0.1},
    )
    assert step.status_code == 200, step.text
    assert step.json()["output"][0] == pytest.approx(0.0)

    updated = client.patch(
        f"/api/v1/plants/{plant_id}",
        json={"delay_seconds": 0.0, "name": "SS renombrada"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "SS renombrada"
    assert updated.json()["delay_seconds"] == pytest.approx(0.0)

    discretized = client.post(
        f"/api/v1/plants/{plant_id}/discretize",
        json={"name": "SS discreta", "sample_time": 0.1, "method": "zoh"},
    )
    assert discretized.status_code == 201, discretized.text
    discrete_body = discretized.json()
    assert discrete_body["time_domain"] == "discrete"
    assert discrete_body["representation"] == "state_space"
    assert discrete_body["sample_time"] == pytest.approx(0.1)
    discrete_analysis = client.post(
        f"/api/v1/plants/{discrete_body['id']}/analysis/step",
        json={"horizon": 0.3, "step": 0.1},
    )
    assert discrete_analysis.status_code == 200, discrete_analysis.text

    invalid = client.post(
        f"/api/v1/plants/{plant_id}/discretize",
        json={"name": "Mala", "sample_time": 0.1, "method": "inventado"},
    )
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "metodo_discretizacion_desconocido"
    already_discrete = client.post(
        f"/api/v1/plants/{discrete_body['id']}/discretize",
        json={"name": "Mala 2", "sample_time": 0.1, "method": "zoh"},
    )
    assert already_discrete.status_code == 422
    assert already_discrete.json()["code"] == "dominio_continuo_requerido"
