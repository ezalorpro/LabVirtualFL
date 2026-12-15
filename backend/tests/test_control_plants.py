from __future__ import annotations

import numpy as np
import pytest

from labvirtual.domain.control import (
    ControlValidationError,
    StateSpaceModel,
    TimeDomain,
    TransferFunctionPlant,
)
from labvirtual.infrastructure.control import realize_plant


def test_realizes_continuous_transfer_function() -> None:
    plant = TransferFunctionPlant(
        numerator=(1.0,),
        denominator=(2.0, 1.0),
        time_domain=TimeDomain.CONTINUOUS,
    )
    model = realize_plant(plant)
    assert model.time_domain is TimeDomain.CONTINUOUS
    assert model.sample_time is None
    assert model.state_count == 1
    np.testing.assert_allclose(np.asarray(model.A), [[-0.5]], atol=1e-12)
    np.testing.assert_allclose(np.asarray(model.B), [[1.0]], atol=1e-12)
    np.testing.assert_allclose(np.asarray(model.C), [[0.5]], atol=1e-12)
    np.testing.assert_allclose(np.asarray(model.D), [[0.0]], atol=1e-12)


def test_realizes_discrete_transfer_function_with_sample_time() -> None:
    plant = TransferFunctionPlant(
        numerator=(0.5,),
        denominator=(1.0, -0.5),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.1,
    )
    model = realize_plant(plant)
    assert model.time_domain is TimeDomain.DISCRETE
    assert model.sample_time == pytest.approx(0.1)
    np.testing.assert_allclose(np.asarray(model.A), [[0.5]], atol=1e-12)
    np.testing.assert_allclose(np.asarray(model.B), [[1.0]], atol=1e-12)
    np.testing.assert_allclose(np.asarray(model.C), [[0.5]], atol=1e-12)
    np.testing.assert_allclose(np.asarray(model.D), [[0.0]], atol=1e-12)


def test_state_space_model_passes_through_and_keeps_delay() -> None:
    model = StateSpaceModel(
        A=((0.0,),),
        B=((1.0,),),
        C=((1.0,),),
        D=((0.0,),),
        time_domain=TimeDomain.DISCRETE,
        sample_time=0.2,
        delay_samples=3,
    )
    assert realize_plant(model) is model
    assert model.delay_samples == 3


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        (
            {
                "numerator": (),
                "denominator": (1.0,),
                "time_domain": TimeDomain.CONTINUOUS,
            },
            "planta_invalida",
        ),
        (
            {
                "numerator": (1.0, 1.0, 1.0),
                "denominator": (1.0, 1.0),
                "time_domain": TimeDomain.CONTINUOUS,
            },
            "planta_impropia",
        ),
        (
            {
                "numerator": (1.0,),
                "denominator": (0.0, 1.0),
                "time_domain": TimeDomain.CONTINUOUS,
            },
            "planta_invalida",
        ),
        (
            {
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "time_domain": TimeDomain.DISCRETE,
            },
            "tiempo_muestreo_invalido",
        ),
        (
            {
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "time_domain": TimeDomain.CONTINUOUS,
                "sample_time": 0.1,
            },
            "tiempo_muestreo_invalido",
        ),
        (
            {
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "time_domain": TimeDomain.DISCRETE,
                "sample_time": 0.0,
            },
            "tiempo_muestreo_invalido",
        ),
        (
            {
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "time_domain": TimeDomain.DISCRETE,
                "sample_time": 0.1,
                "delay_samples": -1,
            },
            "retardo_invalido",
        ),
        (
            {
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "time_domain": "continuous",
            },
            "dominio_temporal_desconocido",
        ),
    ],
)
def test_transfer_function_validation_rejects_invalid_definitions(kwargs, code) -> None:
    with pytest.raises(ControlValidationError) as exc_info:
        TransferFunctionPlant(**kwargs)  # type: ignore[arg-type]
    assert exc_info.value.code == code


@pytest.mark.parametrize(
    "rectangles",
    [
        {
            "A": ((1.0,),),
            "B": (),
            "C": ((1.0,),),
            "D": ((0.0,),),
        },
        {
            "A": ((1.0, 2.0),),
            "B": ((1.0,),),
            "C": ((1.0,),),
            "D": ((0.0,),),
        },
        {
            "A": ((1.0,),),
            "B": ((1.0,), (2.0,)),
            "C": ((1.0,),),
            "D": ((0.0,),),
        },
        {
            "A": ((1.0,),),
            "B": ((1.0,),),
            "C": ((1.0, 2.0),),
            "D": ((0.0,),),
        },
        {
            "A": ((1.0,),),
            "B": ((1.0,),),
            "C": ((1.0,),),
            "D": ((0.0,), (1.0,)),
        },
    ],
)
def test_state_space_validation_rejects_bad_dimensions(rectangles) -> None:
    with pytest.raises(ControlValidationError) as exc_info:
        StateSpaceModel(
            A=rectangles["A"],
            B=rectangles["B"],
            C=rectangles["C"],
            D=rectangles["D"],
            time_domain=TimeDomain.CONTINUOUS,
        )
    assert exc_info.value.code == "planta_invalida"
