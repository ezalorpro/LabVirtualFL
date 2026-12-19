"""Motor de inferencia Mamdani con malla configurable e integración trapezoidal."""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np

from .defuzzification import defuzzify
from .engine import evaluate_antecedents, fuzzify_inputs, prepare_inputs
from .errors import (
    DefuzzificationError,
    NonFiniteResultError,
    NoRulesActivatedError,
)
from .membership import FloatArray, membership_array
from .model import (
    ConsequentTrace,
    EvaluationResult,
    InferenceTrace,
    InferenceType,
    MamdaniOutputVariable,
    MamdaniSystem,
    OutputAggregateTrace,
    RuleTrace,
)
from .operators import ImplicationMethod
from .validation import validate_mamdani_system
from .version import MAMDANI_SEMANTICS_VERSION


class MamdaniEngine:
    """Evaluador Mamdani validado y sin estado mutable durante la evaluación."""

    inference_type = InferenceType.MAMDANI
    semantics_version = MAMDANI_SEMANTICS_VERSION

    def __init__(self, system: MamdaniSystem) -> None:
        validate_mamdani_system(system)
        self._system = system
        self._config = system.config
        resolution = system.config.output_resolution
        self._meshes: dict[str, FloatArray] = {}
        self._term_memberships: dict[tuple[str, str], FloatArray] = {}
        for output in system.outputs:
            mesh = np.linspace(
                output.universe_min,
                output.universe_max,
                resolution,
                dtype=np.float64,
            )
            self._meshes[output.name] = mesh
            for term in output.terms:
                self._term_memberships[(output.name, term.label)] = membership_array(
                    term.kind,
                    term.parameters,
                    mesh,
                )
        self._outputs_by_name: dict[str, MamdaniOutputVariable] = {
            output.name: output for output in system.outputs
        }

    @property
    def system(self) -> MamdaniSystem:
        return self._system

    def evaluate(
        self,
        inputs: Mapping[str, float],
        *,
        include_trace: bool = False,
    ) -> EvaluationResult:
        """Evalúa el sistema con fuzzificación singleton y defuzzificación configurada."""

        values, clipped = prepare_inputs(
            inputs,
            self._system.inputs,
            self._config.out_of_range_policy,
        )
        grades, fuzzification = fuzzify_inputs(
            self._system.inputs,
            values,
            collect_trace=include_trace,
        )
        aggregates: dict[str, FloatArray] = {
            output.name: np.zeros(self._meshes[output.name].size, dtype=np.float64)
            for output in self._system.outputs
        }
        activated: set[str] = set()
        any_positive = False
        rule_traces: list[RuleTrace] = []

        for index, rule in enumerate(self._system.rules):
            if not rule.enabled:
                if include_trace:
                    rule_traces.append(
                        RuleTrace(
                            rule_index=index,
                            label=rule.label,
                            enabled=False,
                            firing_strength=0.0,
                            antecedents=(),
                            consequents=(),
                        )
                    )
                continue
            firing, antecedent_traces = evaluate_antecedents(
                rule,
                grades,
                self._config,
                collect_trace=include_trace,
            )
            if firing > 0.0:
                any_positive = True
            consequent_traces: list[ConsequentTrace] = []
            for consequent in rule.consequents:
                activation = firing * float(consequent.weight)
                if activation > 0.0:
                    term_membership = self._term_memberships[(consequent.variable, consequent.term)]
                    if self._config.implication_method is ImplicationMethod.MIN:
                        contribution = np.minimum(activation, term_membership)
                    else:
                        contribution = activation * term_membership
                    aggregate = aggregates[consequent.variable]
                    aggregates[consequent.variable] = np.maximum(aggregate, contribution)
                    activated.add(consequent.variable)
                if include_trace:
                    consequent_traces.append(
                        ConsequentTrace(
                            variable=consequent.variable,
                            term=consequent.term,
                            weight=float(consequent.weight),
                            activation=activation,
                            value=None,
                        )
                    )
            if include_trace:
                rule_traces.append(
                    RuleTrace(
                        rule_index=index,
                        label=rule.label,
                        enabled=True,
                        firing_strength=firing,
                        antecedents=antecedent_traces,
                        consequents=tuple(consequent_traces),
                    )
                )

        if not any_positive:
            raise NoRulesActivatedError(
                "Ninguna regla habilitada alcanzó un grado de disparo positivo.",
                context={
                    "inputs": dict(values),
                    "clipped_inputs": clipped,
                    "rule_count": len(self._system.rules),
                },
            )

        outputs: dict[str, float] = {}
        for output in self._system.outputs:
            if output.name not in activated:
                raise DefuzzificationError(
                    f"La salida '{output.name}' no tiene área activada por ninguna regla.",
                    code="defuzzificacion_sin_area",
                    context={"output": output.name, "resolution": self._config.output_resolution},
                )
            mesh = self._meshes[output.name]
            try:
                value = defuzzify(output.defuzz_method, mesh, aggregates[output.name])
            except DefuzzificationError as exc:
                raise DefuzzificationError(
                    f"No se pudo defuzzificar la salida '{output.name}': {exc.message}",
                    code=exc.code,
                    context={"output": output.name, **exc.context},
                ) from exc
            if not math.isfinite(value):
                raise NonFiniteResultError(
                    f"La salida '{output.name}' produjo un valor no finito.",
                    context={"output": output.name},
                )
            outputs[output.name] = value

        output_aggregates: list[OutputAggregateTrace] = []
        if include_trace:
            for output in self._system.outputs:
                mesh = self._meshes[output.name]
                aggregate = aggregates[output.name]
                if mesh.size > 201:
                    raw_indices = np.round(np.linspace(0, mesh.size - 1, 201)).astype(int)
                    indices = np.unique(raw_indices)
                    sampled_x = mesh[indices]
                    sampled_mu = aggregate[indices]
                else:
                    sampled_x = mesh
                    sampled_mu = aggregate
                output_aggregates.append(
                    OutputAggregateTrace(
                        variable=output.name,
                        x_values=tuple(float(item) for item in sampled_x),
                        aggregated=tuple(float(item) for item in sampled_mu),
                        crisp_value=outputs[output.name],
                        defuzz_method=output.defuzz_method.value,
                    )
                )

        trace = (
            InferenceTrace(
                fuzzification=fuzzification,
                rules=tuple(rule_traces),
                clipped_inputs=clipped,
                output_aggregates=tuple(output_aggregates),
            )
            if include_trace
            else None
        )
        return EvaluationResult(
            inference_type=InferenceType.MAMDANI,
            engine_version=self.semantics_version,
            config=self._config,
            outputs=outputs,
            input_values=values,
            clipped_inputs=clipped,
            output_resolution=self._config.output_resolution,
            trace=trace,
        )
