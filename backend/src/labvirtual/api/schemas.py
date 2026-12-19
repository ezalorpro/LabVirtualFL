"""Esquemas Pydantic de petición de la API REST."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectCreate(RequestModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class ProjectUpdate(RequestModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class PlantCreate(RequestModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    representation: Literal["transfer_function", "state_space"] = "transfer_function"
    time_domain: Literal["continuous", "discrete"]
    numerator: list[float] | None = None
    denominator: list[float] | None = None
    a: list[list[float]] | None = None
    b: list[list[float]] | None = None
    c: list[list[float]] | None = None
    d: list[list[float]] | None = None
    sample_time: float | None = None
    delay_samples: int = Field(default=0, ge=0)
    delay_seconds: float = Field(default=0.0, ge=0)


class PlantUpdate(RequestModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    representation: Literal["transfer_function", "state_space"] | None = None
    time_domain: Literal["continuous", "discrete"] | None = None
    numerator: list[float] | None = None
    denominator: list[float] | None = None
    a: list[list[float]] | None = None
    b: list[list[float]] | None = None
    c: list[list[float]] | None = None
    d: list[list[float]] | None = None
    sample_time: float | None = None
    delay_samples: int | None = Field(default=None, ge=0)
    delay_seconds: float | None = Field(default=None, ge=0)


class TermIn(RequestModel):
    label: str = Field(min_length=1)
    kind: str
    parameters: list[float]


class VariableIn(RequestModel):
    name: str = Field(min_length=1)
    universe_min: float
    universe_max: float
    unit: str | None = None
    terms: list[TermIn] = Field(default_factory=list)
    defuzz_method: str | None = None


class AntecedentIn(RequestModel):
    variable: str
    term: str
    negated: bool = False


class ConsequentIn(RequestModel):
    variable: str
    term: str | None = None
    kind: str | None = None
    constant: float = 0.0
    coefficients: dict[str, float] = Field(default_factory=dict)
    weight: float = 1.0


class RuleIn(RequestModel):
    label: str | None = None
    connector: str = "and"
    enabled: bool = True
    antecedents: list[AntecedentIn]
    consequents: list[ConsequentIn]


class FuzzySystemCreate(RequestModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    inference_type: Literal["mamdani", "tsk"]
    config: dict[str, Any] = Field(default_factory=dict)
    inputs: list[VariableIn]
    outputs: list[VariableIn]
    rules: list[RuleIn] = Field(default_factory=list)


class FuzzySystemUpdate(RequestModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    inference_type: Literal["mamdani", "tsk"] | None = None
    config: dict[str, Any] | None = None
    inputs: list[VariableIn] | None = None
    outputs: list[VariableIn] | None = None
    rules: list[RuleIn] | None = None


class FuzzyEvaluateRequest(RequestModel):
    inputs: dict[str, float]
    include_trace: bool = False


class MembershipTermIn(RequestModel):
    label: str = Field(min_length=1)
    kind: str
    parameters: list[float]


class MembershipPreviewRequest(RequestModel):
    universe_min: float
    universe_max: float
    points: int = Field(default=101, ge=2, le=1001)
    terms: list[MembershipTermIn] = Field(default_factory=list)


class FuzzyImportRequest(RequestModel):
    format: Literal["json", "fis"]
    content: str = Field(min_length=1)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    confirm: bool = False


class FuzzySurfaceRequest(RequestModel):
    x_variable: str
    y_variable: str | None = None
    x_min: float
    x_max: float
    y_min: float | None = None
    y_max: float | None = None
    fixed_inputs: dict[str, float] = Field(default_factory=dict)
    resolution: int = Field(default=21, ge=2, le=101)


class ControllerCreate(RequestModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    kind: Literal["pid", "fuzzy", "hybrid"]
    definition: dict[str, Any]


class ControllerUpdate(RequestModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    kind: Literal["pid", "fuzzy", "hybrid"] | None = None
    definition: dict[str, Any] | None = None


class ReferenceIn(RequestModel):
    kind: Literal["step", "ramp", "sine", "pulse"] = "step"
    initial_value: float = 0.0
    final_value: float | None = None
    step_time: float = 0.0
    slope: float = 1.0
    start_time: float = 0.0
    offset: float = 0.0
    amplitude: float = 1.0
    frequency_hz: float = 0.25
    phase_rad: float = 0.0
    pulse_value: float = 1.0
    duration: float = 1.0
    period: float | None = None

    @model_validator(mode="after")
    def _validate_pulse_window(self) -> ReferenceIn:
        if self.kind == "pulse":
            if self.duration <= 0.0:
                raise ValueError("La duración del pulso debe ser positiva.")
            if self.period is not None and self.period <= self.duration:
                raise ValueError(
                    "El periodo del tren de pulsos debe ser estrictamente mayor que la duración."
                )
        return self


class DisturbanceIn(RequestModel):
    amplitude: float = 0.0
    start_time: float = 0.0
    duration: float | None = None
    target: Literal["plant_input", "plant_output"] = "plant_input"


class NoiseIn(RequestModel):
    std: float = Field(default=0.0, ge=0.0)
    seed: int = Field(default=0, ge=0)

    @field_validator("seed", mode="before")
    @classmethod
    def _reject_bool_seed(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("La semilla del ruido debe ser un entero no negativo.")
        return value


class SolverOptionsIn(RequestModel):
    method: str = "RK45"
    rtol: float = 1e-6
    atol: float = 1e-9
    max_step: float | None = None


class SignalConditionerIn(RequestModel):
    gain: float = 1.0
    bias: float = 0.0
    minimum: float | None = None
    maximum: float | None = None
    filter_time_constant: float | None = None


class SimulationCreate(RequestModel):
    plant_id: str
    controller_id: str
    name: str | None = Field(default=None, max_length=200)
    horizon: float
    step: float
    reference: ReferenceIn = Field(default_factory=ReferenceIn)
    initial_state: list[float] = Field(default_factory=list)
    solver_options: SolverOptionsIn = Field(default_factory=SolverOptionsIn)
    sensor: SignalConditionerIn | None = None
    actuator: SignalConditionerIn | None = None
    disturbance: DisturbanceIn | None = None
    sensor_noise: NoiseIn | None = None


class DiscretizeRequest(RequestModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    sample_time: float
    method: str


class StepAnalysisRequest(RequestModel):
    horizon: float
    step: float
    initial_state: list[float] = Field(default_factory=list)
    solver_options: SolverOptionsIn = Field(default_factory=SolverOptionsIn)


class FopdtModelIn(RequestModel):
    gain: float
    time_constant: float
    delay: float


class TuningRequest(RequestModel):
    method: Literal[
        "ziegler_nichols_ultimate",
        "ziegler_nichols_open_loop",
        "cohen_coon",
        "fopdt_csv",
    ] = "ziegler_nichols_ultimate"
    controller_type: Literal["p", "pi", "pid"] = "pid"
    fopdt: FopdtModelIn | None = None
    csv: str | None = Field(default=None, min_length=1)
    step_amplitude: float = 1.0


class ManualTuningRequest(RequestModel):
    kp: float
    ki: float = 0.0
    kd: float = 0.0
    output_min: float | None = None
    output_max: float | None = None
    horizon: float
    step: float
    reference: ReferenceIn = Field(default_factory=ReferenceIn)
    initial_state: list[float] = Field(default_factory=list)
    solver_options: SolverOptionsIn = Field(default_factory=SolverOptionsIn)


class ComparisonRequest(RequestModel):
    simulation_ids: list[str] = Field(min_length=2, max_length=4)


class ExampleInstantiateRequest(RequestModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)


class PartitionGenerateRequest(RequestModel):
    universe_min: float
    universe_max: float
    count: int = Field(default=5, ge=2, le=9)
    kind: Literal["trimf", "trapmf", "gaussmf"] = "trimf"


class MembershipConvertRequest(RequestModel):
    source_kind: str
    source_parameters: list[float] = Field(default_factory=list)
    target_kind: str
    universe_min: float
    universe_max: float


class CoverageAuditRequest(RequestModel):
    samples_per_input: int = Field(default=11, ge=2, le=51)


class ClosedLoopAnalysisRequest(RequestModel):
    kp: float
    ki: float = 0.0
    kd: float = 0.0
    min_frequency: float | None = None
    max_frequency: float | None = None
    points: int = Field(default=200, ge=2, le=2000)


class ParametricSweepRequest(RequestModel):
    parameter: Literal["kp", "ki", "kd"] = "kp"
    values: list[float] = Field(min_length=2, max_length=6)
    kp: float = 1.0
    ki: float = 0.0
    kd: float = 0.0
    horizon: float = 5.0
    step: float = 0.05
    solver_options: SolverOptionsIn = Field(default_factory=SolverOptionsIn)
