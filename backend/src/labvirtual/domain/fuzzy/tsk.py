"""Motor Takagi-Sugeno-Kang de orden 0 y 1 con promedio ponderado."""

from __future__ import annotations

import math
from collections.abc import Mapping

from .engine import evaluate_antecedents, fuzzify_inputs, prepare_inputs
from .errors import (
    NonFiniteResultError,
    NoRulesActivatedError,
    UndefinedTskOutputError,
)
from .model import (
    ConsequentTrace,
    EvaluationResult,
    InferenceTrace,
    InferenceType,
    RuleTrace,
    TskSystem,
)
from .validation import validate_tsk_system
from .version import TSK_SEMANTICS_VERSION


class TskEngine:
    """Evaluador TSK; no defuzzifica ni usa términos de salida."""

    inference_type = InferenceType.TSK
    semantics_version = TSK_SEMANTICS_VERSION

    def __init__(self, system: TskSystem) -> None:
        validate_tsk_system(system)
        self._system = system
        self._config = system.config

    @property
    def system(self) -> TskSystem:
        return self._system

    def evaluate(
        self,
        inputs: Mapping[str, float],
        *,
        include_trace: bool = False,
    ) -> EvaluationResult:
        """Calcula cada salida TSK por promedio ponderado de sus consecuentes."""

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
        numerators: dict[str, float] = {output.name: 0.0 for output in self._system.outputs}
        denominators: dict[str, float] = {output.name: 0.0 for output in self._system.outputs}
        any_positive = False
        rule_traces: list[RuleTrace] = []
        activations: dict[str, list[tuple[int, float]]] = {
            output.name: [] for output in self._system.outputs
        }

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
                value = float(consequent.constant)
                for variable_name, coefficient in consequent.coefficients:
                    value += float(coefficient) * values[variable_name]
                if not math.isfinite(value):
                    raise NonFiniteResultError(
                        f"El consecuente TSK de la regla {index} para "
                        f"'{consequent.variable}' produjo un valor no finito.",
                        context={"rule": index, "output": consequent.variable},
                    )
                if activation > 0.0:
                    numerators[consequent.variable] += activation * value
                    denominators[consequent.variable] += activation
                    activations[consequent.variable].append((index, activation))
                if include_trace:
                    consequent_traces.append(
                        ConsequentTrace(
                            variable=consequent.variable,
                            term=None,
                            weight=float(consequent.weight),
                            activation=activation,
                            value=value,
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
            denominator = denominators[output.name]
            if not math.isfinite(denominator) or denominator <= 0.0:
                raise UndefinedTskOutputError(
                    f"La salida TSK '{output.name}' no tiene activaciones positivas; "
                    "su valor no está definido.",
                    context={
                        "output": output.name,
                        "activation_sum": denominator,
                        "activations": activations[output.name],
                    },
                )
            value = numerators[output.name] / denominator
            if not math.isfinite(value):
                raise NonFiniteResultError(
                    f"La salida TSK '{output.name}' produjo un valor no finito.",
                    context={"output": output.name},
                )
            outputs[output.name] = value

        trace = (
            InferenceTrace(
                fuzzification=fuzzification,
                rules=tuple(rule_traces),
                clipped_inputs=clipped,
            )
            if include_trace
            else None
        )
        return EvaluationResult(
            inference_type=InferenceType.TSK,
            engine_version=self.semantics_version,
            config=self._config,
            outputs=outputs,
            input_values=values,
            clipped_inputs=clipped,
            output_resolution=None,
            trace=trace,
        )
