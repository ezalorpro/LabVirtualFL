"""Pruebas de regresión para bugs detectados en la auditoría integral."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from labvirtual.domain.analysis import (
    AnalysisValidationError,
    FopdtModel,
    closed_loop_sensitivities,
    root_locus,
    ziegler_nichols_open_loop,
)
from labvirtual.domain.control import PidController, TimeDomain, TransferFunctionPlant
from labvirtual.domain.simulation import (
    DisturbanceConfig,
    NoiseConfig,
    PulseReference,
    RampReference,
    SimulationScenario,
    SimulationValidationError,
    SineReference,
    StepReference,
    simulate,
)
from labvirtual.infrastructure.control import SciPyLinearSolver, realize_plant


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


def test_negative_and_boolean_noise_seed_rejected_in_domain_and_api(
    client: TestClient,
) -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    solver = SciPyLinearSolver()
    with pytest.raises(SimulationValidationError) as exc_info:
        simulate(
            SimulationScenario(
                plant=plant,
                controller=PidController(kp=1.0),
                reference=StepReference(0.0, 1.0, 0.0),
                horizon=1.0,
                step=0.1,
                sensor_noise=NoiseConfig(std=0.1, seed=-1),
            ),
            solver,
        )
    assert exc_info.value.code == "ruido_invalido"

    project_id = client.post("/api/v1/projects", json={"name": "Ruido inválido"}).json()["id"]
    plant_id = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "P1",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
    ).json()["id"]
    controller_id = client.post(
        f"/api/v1/projects/{project_id}/controllers",
        json={"name": "PID1", "kind": "pid", "definition": {"kp": 1.0, "ki": 0.0, "kd": 0.0}},
    ).json()["id"]

    for bad_seed in (-1, True):
        response = client.post(
            f"/api/v1/projects/{project_id}/simulations",
            json={
                "name": "Semilla inválida",
                "plant_id": plant_id,
                "controller_id": controller_id,
                "horizon": 1.0,
                "step": 0.1,
                "sensor_noise": {"std": 0.1, "seed": bad_seed},
            },
        )
        assert response.status_code == 422, response.text


def test_step_metrics_null_when_unsettled_or_below_90pct() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    result = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=0.5, ki=0.0, kd=0.0),
            reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
            horizon=5.0,
            step=0.05,
        ),
        SciPyLinearSolver(),
    )
    assert result.metrics["peak_time"] is None
    assert result.metrics["rise_time"] is None
    assert result.metrics["settling_time_2pct"] is None
    assert result.metrics["overshoot_percent"] == pytest.approx(0.0)
    assert result.metrics["steady_state_error"] == pytest.approx(1.0 - result.output[-1])


def test_transient_step_metrics_null_for_non_step_references() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    solver = SciPyLinearSolver()
    references = (
        RampReference(initial_value=0.0, slope=0.5, start_time=0.0, final_value=1.0),
        SineReference(offset=0.0, amplitude=1.0, frequency_hz=0.5, phase_rad=0.0, start_time=0.0),
        PulseReference(initial_value=0.0, pulse_value=1.0, start_time=0.2, duration=0.5),
    )
    for ref in references:
        result = simulate(
            SimulationScenario(
                plant=plant,
                controller=PidController(kp=1.0, ki=0.0, kd=0.0),
                reference=ref,
                horizon=2.0,
                step=0.05,
            ),
            solver,
        )
        for key in ("overshoot_percent", "peak_time", "rise_time", "settling_time_2pct"):
            assert key in result.metrics
            assert result.metrics[key] is None
        for key in ("iae", "ise", "itae", "control_tv"):
            value = result.metrics[key]
            assert value is not None and math.isfinite(value)


def test_control_tv_uses_controller_output_not_input_disturbance() -> None:
    plant = realize_plant(
        TransferFunctionPlant(
            numerator=(1.0,),
            denominator=(1.0, 1.0),
            time_domain=TimeDomain.CONTINUOUS,
        )
    )
    result = simulate(
        SimulationScenario(
            plant=plant,
            controller=PidController(kp=0.0, ki=0.0, kd=0.0),
            reference=StepReference(initial_value=0.0, final_value=1.0, step_time=0.0),
            horizon=2.0,
            step=0.05,
            disturbance=DisturbanceConfig(
                amplitude=2.0,
                start_time=0.5,
                target="plant_input",
            ),
        ),
        SciPyLinearSolver(),
    )
    assert max(abs(value) for value in result.applied_control) > 1.0
    assert all(value == 0.0 for value in result.control)
    assert result.metrics["control_tv"] == pytest.approx(0.0)


def test_pulse_reference_rejects_period_lte_duration_in_domain_and_api(
    client: TestClient,
) -> None:
    for bad_period in (1.0, 0.5):
        with pytest.raises(SimulationValidationError) as exc_info:
            PulseReference(duration=1.0, period=bad_period)
        assert exc_info.value.code == "referencia_invalida"

    with pytest.raises(SimulationValidationError) as exc_info:
        PulseReference(duration="abc")  # type: ignore[arg-type]
    assert exc_info.value.code == "referencia_invalida"

    with pytest.raises(SimulationValidationError) as exc_info:
        PulseReference(duration=1.0, period="abc")  # type: ignore[arg-type]
    assert exc_info.value.code == "referencia_invalida"

    assert PulseReference(duration=1.0, period=None).period is None
    assert PulseReference(duration=1.0, period=2.0).period == pytest.approx(2.0)

    project_id = client.post("/api/v1/projects", json={"name": "Pulso inválido"}).json()["id"]
    plant_id = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "P1",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
    ).json()["id"]
    controller_id = client.post(
        f"/api/v1/projects/{project_id}/controllers",
        json={"name": "PID1", "kind": "pid", "definition": {"kp": 1.0, "ki": 0.0, "kd": 0.0}},
    ).json()["id"]

    for bad_period in (1.0, 0.5):
        response = client.post(
            f"/api/v1/projects/{project_id}/simulations",
            json={
                "name": "Pulso malo",
                "plant_id": plant_id,
                "controller_id": controller_id,
                "horizon": 3.0,
                "step": 0.1,
                "reference": {
                    "kind": "pulse",
                    "initial_value": 0.0,
                    "pulse_value": 1.0,
                    "start_time": 0.0,
                    "duration": 1.0,
                    "period": bad_period,
                },
            },
        )
        assert response.status_code == 422, response.text


def test_markdown_report_includes_saved_analyses_and_escapes_markdown(
    client: TestClient,
) -> None:
    project_id = client.post("/api/v1/projects", json={"name": "Informe completo"}).json()["id"]
    empty_report = client.get(f"/api/v1/projects/{project_id}/report")
    assert empty_report.status_code == 200
    assert "## 5. Análisis y sintonizaciones guardados" in empty_report.text
    assert "_Todavía no hay análisis guardados._" in empty_report.text

    plant_id = client.post(
        f"/api/v1/projects/{project_id}/plants",
        json={
            "name": "P1",
            "time_domain": "continuous",
            "numerator": [1.0],
            "denominator": [1.0, 1.0],
        },
    ).json()["id"]

    cl = client.post(
        f"/api/v1/plants/{plant_id}/analysis/closed-loop",
        params={"save": "true", "name": "GoF | línea 1\nlínea 2"},
        json={"kp": 1.5, "ki": 0.2, "kd": 0.0, "points": 20},
    )
    assert cl.status_code == 200, cl.text
    sha_prefix = cl.json()["saved_analysis"]["artifact"]["sha256"][:12]

    tuning = client.post(
        f"/api/v1/plants/{plant_id}/tuning",
        params={"save": "true", "name": "ZN FOPDT"},
        json={
            "method": "ziegler_nichols_open_loop",
            "controller_type": "pid",
            "fopdt": {"gain": 2.0, "time_constant": 4.0, "delay": 1.0},
        },
    )
    assert tuning.status_code == 200, tuning.text

    report = client.get(f"/api/v1/projects/{project_id}/report")
    assert report.status_code == 200
    assert "## 5. Análisis y sintonizaciones guardados" in report.text
    assert r"GoF \| línea 1 línea 2" in report.text
    assert "`closed_loop`" in report.text
    assert "`tuning`" in report.text
    assert sha_prefix in report.text
    assert "- **Análisis guardados:** 2" in report.text
