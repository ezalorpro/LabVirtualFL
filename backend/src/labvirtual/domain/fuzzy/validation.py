"""Validación autoritativa de sistemas difusos."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import TypeVar

from .defuzzification import DefuzzMethod, validate_defuzz_method
from .errors import ValidationError
from .membership import MembershipKind, validate_membership_parameters
from .model import (
    Antecedent,
    InputVariable,
    MamdaniConfig,
    MamdaniConsequent,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    Term,
    TskConfig,
    TskConsequent,
    TskConsequentKind,
    TskOutputVariable,
    TskRule,
    TskSystem,
)
from .operators import (
    AggregationMethod,
    AndMethod,
    Connector,
    ImplicationMethod,
    NegationMethod,
    OrMethod,
    OutOfRangePolicy,
    TskAggregation,
    validate_aggregation_method,
    validate_and_method,
    validate_implication_method,
    validate_negation_method,
    validate_or_method,
    validate_out_of_range_policy,
    validate_tsk_aggregation,
)

_T = TypeVar("_T")


def _number(value: object, *, code: str, message: str, **context: object) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ):
        raise ValidationError(message, code=code, context=context)
    return float(value)


def _require_name(value: object, *, kind: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"El nombre de {kind} debe ser un texto no vacío.",
            code="nombre_invalido",
            context={"kind": kind, "value": value},
        )
    return value


def _validate_terms(terms: Sequence[Term], *, variable: str, required: bool) -> None:
    if required and not terms:
        raise ValidationError(
            f"La variable '{variable}' debe declarar al menos un término.",
            code="variable_sin_terminos",
            context={"variable": variable},
        )
    labels: set[str] = set()
    for term in terms:
        if not isinstance(term, Term):
            raise ValidationError(
                f"La variable '{variable}' contiene un término inválido.",
                code="termino_invalido",
                context={"variable": variable, "term": term},
            )
        label = _require_name(term.label, kind="término")
        if label in labels:
            raise ValidationError(
                f"Etiqueta de término duplicada '{label}' en la variable '{variable}'.",
                code="termino_duplicado",
                context={"variable": variable, "term": label},
            )
        labels.add(label)
        if not isinstance(term.kind, MembershipKind):
            raise ValidationError(
                f"Función de membresía desconocida en '{variable}.{label}'.",
                code="funcion_membresia_desconocida",
                context={"variable": variable, "term": label, "kind": term.kind},
            )
        try:
            validate_membership_parameters(term.kind, term.parameters)
        except ValidationError as exc:
            raise ValidationError(
                f"Parámetros inválidos en el término '{label}' de '{variable}': {exc.message}",
                code=exc.code,
                context={"variable": variable, "term": label, **exc.context},
            ) from exc


def _validate_variable_name(name: str, *, kind: str) -> None:
    _require_name(name, kind=kind)


def _validate_inputs(inputs: Sequence[InputVariable]) -> dict[str, InputVariable]:
    if not inputs:
        raise ValidationError(
            "El sistema debe declarar al menos una variable de entrada.",
            code="sistema_sin_entradas",
        )
    by_name: dict[str, InputVariable] = {}
    for variable in inputs:
        if not isinstance(variable, InputVariable):
            raise ValidationError(
                "El sistema contiene una variable de entrada inválida.",
                code="variable_invalida",
                context={"variable": variable},
            )
        _validate_variable_name(variable.name, kind="variable de entrada")
        if variable.name in by_name:
            raise ValidationError(
                f"Nombre de variable duplicado: '{variable.name}'.",
                code="nombre_duplicado",
                context={"variable": variable.name},
            )
        low = _number(
            variable.universe_min,
            code="universo_invalido",
            message=f"El mínimo del universo de '{variable.name}' no es finito.",
            variable=variable.name,
        )
        high = _number(
            variable.universe_max,
            code="universo_invalido",
            message=f"El máximo del universo de '{variable.name}' no es finito.",
            variable=variable.name,
        )
        if low >= high:
            raise ValidationError(
                f"El universo de '{variable.name}' debe cumplir mínimo < máximo.",
                code="universo_invalido",
                context={"variable": variable.name, "min": low, "max": high},
            )
        _validate_terms(variable.terms, variable=variable.name, required=True)
        by_name[variable.name] = variable
    return by_name


def _validate_mamdani_outputs(
    outputs: Sequence[MamdaniOutputVariable],
) -> dict[str, MamdaniOutputVariable]:
    if not outputs:
        raise ValidationError(
            "El sistema Mamdani debe declarar al menos una variable de salida.",
            code="sistema_sin_salidas",
        )
    by_name: dict[str, MamdaniOutputVariable] = {}
    for variable in outputs:
        if not isinstance(variable, MamdaniOutputVariable):
            raise ValidationError(
                "El sistema Mamdani contiene una salida inválida.",
                code="tipo_inferencia_incompatible",
                context={"output": variable},
            )
        _validate_variable_name(variable.name, kind="variable de salida")
        if variable.name in by_name:
            raise ValidationError(
                f"Nombre de variable duplicado: '{variable.name}'.",
                code="nombre_duplicado",
                context={"variable": variable.name},
            )
        low = _number(
            variable.universe_min,
            code="universo_invalido",
            message=f"El mínimo del universo de '{variable.name}' no es finito.",
            variable=variable.name,
        )
        high = _number(
            variable.universe_max,
            code="universo_invalido",
            message=f"El máximo del universo de '{variable.name}' no es finito.",
            variable=variable.name,
        )
        if low >= high:
            raise ValidationError(
                f"El universo de '{variable.name}' debe cumplir mínimo < máximo.",
                code="universo_invalido",
                context={"variable": variable.name, "min": low, "max": high},
            )
        _validate_terms(variable.terms, variable=variable.name, required=True)
        try:
            validate_defuzz_method(variable.defuzz_method)
        except ValidationError as exc:
            raise ValidationError(
                f"Método de defuzzificación inválido en '{variable.name}': {exc.message}",
                code=exc.code,
                context={"variable": variable.name, **exc.context},
            ) from exc
        by_name[variable.name] = variable
    return by_name


def _validate_tsk_outputs(
    outputs: Sequence[TskOutputVariable],
) -> dict[str, TskOutputVariable]:
    if not outputs:
        raise ValidationError(
            "El sistema TSK debe declarar al menos una variable de salida.",
            code="sistema_sin_salidas",
        )
    by_name: dict[str, TskOutputVariable] = {}
    for variable in outputs:
        if not isinstance(variable, TskOutputVariable):
            raise ValidationError(
                "El sistema TSK contiene una salida inválida.",
                code="tipo_inferencia_incompatible",
                context={"output": variable},
            )
        _validate_variable_name(variable.name, kind="variable de salida")
        if variable.name in by_name:
            raise ValidationError(
                f"Nombre de variable duplicado: '{variable.name}'.",
                code="nombre_duplicado",
                context={"variable": variable.name},
            )
        low = _number(
            variable.universe_min,
            code="universo_invalido",
            message=f"El mínimo del universo de '{variable.name}' no es finito.",
            variable=variable.name,
        )
        high = _number(
            variable.universe_max,
            code="universo_invalido",
            message=f"El máximo del universo de '{variable.name}' no es finito.",
            variable=variable.name,
        )
        if low >= high:
            raise ValidationError(
                f"El universo de '{variable.name}' debe cumplir mínimo < máximo.",
                code="universo_invalido",
                context={"variable": variable.name, "min": low, "max": high},
            )
        by_name[variable.name] = variable
    return by_name


def _validate_output_input_collisions(
    inputs: dict[str, InputVariable],
    outputs: Mapping[str, object],
) -> None:
    collisions = sorted(set(inputs) & set(outputs))
    if collisions:
        raise ValidationError(
            f"Nombres de variable repetidos entre entradas y salidas: {', '.join(collisions)}.",
            code="nombre_duplicado",
            context={"variables": collisions},
        )


def _validate_config_common(config: object, *, is_mamdani: bool) -> None:
    expected = MamdaniConfig if is_mamdani else TskConfig
    if not isinstance(config, expected):
        raise ValidationError(
            "La configuración no corresponde al tipo de inferencia del sistema.",
            code="tipo_inferencia_incompatible",
            context={"config": config},
        )
    validate_and_method(config.and_method)
    validate_or_method(config.or_method)
    validate_negation_method(config.negation_method)
    validate_out_of_range_policy(config.out_of_range_policy)
    if not isinstance(config.and_method, AndMethod):  # pragma: no cover - defensivo
        raise ValidationError("Método AND desconocido.", code="operador_desconocido")
    if not isinstance(config.or_method, OrMethod):  # pragma: no cover
        raise ValidationError("Método OR desconocido.", code="operador_desconocido")
    if not isinstance(config.negation_method, NegationMethod):  # pragma: no cover
        raise ValidationError("Método de negación desconocido.", code="operador_desconocido")
    if not isinstance(config.out_of_range_policy, OutOfRangePolicy):  # pragma: no cover
        raise ValidationError("Política desconocida.", code="politica_fuera_de_rango_desconocida")
    if is_mamdani:
        assert isinstance(config, MamdaniConfig)
        validate_implication_method(config.implication_method)
        validate_aggregation_method(config.aggregation_method)
        if not isinstance(config.implication_method, ImplicationMethod):  # pragma: no cover
            raise ValidationError("Método de implicación desconocido.", code="operador_desconocido")
        if not isinstance(config.aggregation_method, AggregationMethod):  # pragma: no cover
            raise ValidationError("Método de agregación desconocido.", code="operador_desconocido")
        if (
            isinstance(config.output_resolution, bool)
            or not isinstance(config.output_resolution, int)
            or config.output_resolution < 2
        ):
            raise ValidationError(
                "La resolución de salida Mamdani debe ser un entero mayor o igual que 2.",
                code="resolucion_invalida",
                context={"resolution": config.output_resolution},
            )
    else:
        assert isinstance(config, TskConfig)
        validate_tsk_aggregation(config.tsk_aggregation)
        if not isinstance(config.tsk_aggregation, TskAggregation):  # pragma: no cover
            raise ValidationError("Agregación TSK desconocida.", code="operador_desconocido")


def _validate_antecedent(
    antecedent: Antecedent,
    inputs: dict[str, InputVariable],
    *,
    rule_index: int,
) -> None:
    if not isinstance(antecedent, Antecedent):
        raise ValidationError(
            f"La regla {rule_index} contiene un antecedente inválido.",
            code="regla_invalida",
            context={"rule": rule_index},
        )
    variable = inputs.get(antecedent.variable)
    if variable is None:
        raise ValidationError(
            f"La regla {rule_index} referencia la variable de entrada inexistente "
            f"'{antecedent.variable}'.",
            code="antecedente_variable_inexistente",
            context={"rule": rule_index, "variable": antecedent.variable},
        )
    if not isinstance(antecedent.term, str) or antecedent.term not in {
        term.label for term in variable.terms
    }:
        raise ValidationError(
            f"La regla {rule_index} referencia el término inexistente '{antecedent.term}' "
            f"en '{antecedent.variable}'.",
            code="termino_inexistente",
            context={
                "rule": rule_index,
                "variable": antecedent.variable,
                "term": antecedent.term,
            },
        )
    if not isinstance(antecedent.negated, bool):
        raise ValidationError(
            f"El campo negated de la regla {rule_index} debe ser booleano.",
            code="regla_invalida",
            context={"rule": rule_index},
        )


def _validate_rule_common(
    rule: object,
    inputs: dict[str, InputVariable],
    *,
    rule_index: int,
) -> None:
    if not isinstance(rule, (MamdaniRule, TskRule)):
        raise ValidationError(
            f"La regla {rule_index} no es una regla válida.",
            code="regla_invalida",
            context={"rule": rule_index},
        )
    if not rule.antecedents:
        raise ValidationError(
            f"La regla {rule_index} debe tener al menos un antecedente.",
            code="regla_sin_antecedentes",
            context={"rule": rule_index},
        )
    if not rule.consequents:
        raise ValidationError(
            f"La regla {rule_index} debe tener al menos un consecuente.",
            code="regla_sin_consecuentes",
            context={"rule": rule_index},
        )
    if not isinstance(rule.connector, Connector):
        raise ValidationError(
            f"Conector desconocido en la regla {rule_index}: {rule.connector!r}.",
            code="operador_desconocido",
            context={"rule": rule_index, "connector": rule.connector},
        )
    if not isinstance(rule.enabled, bool):
        raise ValidationError(
            f"El campo enabled de la regla {rule_index} debe ser booleano.",
            code="regla_invalida",
            context={"rule": rule_index},
        )
    if rule.label is not None and not isinstance(rule.label, str):
        raise ValidationError(
            f"La etiqueta de la regla {rule_index} debe ser texto o nulo.",
            code="regla_invalida",
            context={"rule": rule_index},
        )
    for antecedent in rule.antecedents:
        _validate_antecedent(antecedent, inputs, rule_index=rule_index)


def _validate_weight(weight: object, *, rule_index: int, output: str) -> None:
    if isinstance(weight, bool) or not isinstance(weight, (int, float)):
        raise ValidationError(
            f"El peso del consecuente de la regla {rule_index} para '{output}' no es numérico.",
            code="peso_invalido",
            context={"rule": rule_index, "output": output, "weight": weight},
        )
    value = float(weight)
    if not math.isfinite(value) or value < 0.0 or value > 1.0:
        raise ValidationError(
            f"El peso del consecuente de la regla {rule_index} para '{output}' "
            "debe estar en [0, 1].",
            code="peso_fuera_de_rango",
            context={"rule": rule_index, "output": output, "weight": weight},
        )


def _validate_mamdani_rules(
    rules: Sequence[MamdaniRule],
    inputs: dict[str, InputVariable],
    outputs: dict[str, MamdaniOutputVariable],
) -> None:
    for index, rule in enumerate(rules):
        if not isinstance(rule, MamdaniRule):
            raise ValidationError(
                f"La regla {index} no es una regla Mamdani.",
                code="tipo_inferencia_incompatible",
                context={"rule": index},
            )
        _validate_rule_common(rule, inputs, rule_index=index)
        for consequent in rule.consequents:
            if not isinstance(consequent, MamdaniConsequent):
                raise ValidationError(
                    f"La regla {index} contiene un consecuente que no es Mamdani.",
                    code="tipo_inferencia_incompatible",
                    context={"rule": index},
                )
            output = outputs.get(consequent.variable)
            if output is None:
                raise ValidationError(
                    f"La regla {index} referencia la variable de salida inexistente "
                    f"'{consequent.variable}'.",
                    code="consecuente_variable_inexistente",
                    context={"rule": index, "variable": consequent.variable},
                )
            if not isinstance(consequent.term, str) or consequent.term not in {
                term.label for term in output.terms
            }:
                raise ValidationError(
                    f"La regla {index} referencia el término de salida inexistente "
                    f"'{consequent.term}' en '{consequent.variable}'.",
                    code="termino_inexistente",
                    context={
                        "rule": index,
                        "variable": consequent.variable,
                        "term": consequent.term,
                    },
                )
            _validate_weight(consequent.weight, rule_index=index, output=consequent.variable)


def _validate_tsk_rules(
    rules: Sequence[TskRule],
    inputs: dict[str, InputVariable],
    outputs: dict[str, TskOutputVariable],
) -> None:
    for index, rule in enumerate(rules):
        if not isinstance(rule, TskRule):
            raise ValidationError(
                f"La regla {index} no es una regla TSK.",
                code="tipo_inferencia_incompatible",
                context={"rule": index},
            )
        _validate_rule_common(rule, inputs, rule_index=index)
        for consequent in rule.consequents:
            if not isinstance(consequent, TskConsequent):
                raise ValidationError(
                    f"La regla {index} contiene un consecuente que no es TSK.",
                    code="tipo_inferencia_incompatible",
                    context={"rule": index},
                )
            if consequent.variable not in outputs:
                raise ValidationError(
                    f"La regla {index} referencia la variable de salida inexistente "
                    f"'{consequent.variable}'.",
                    code="consecuente_variable_inexistente",
                    context={"rule": index, "variable": consequent.variable},
                )
            if not isinstance(consequent.kind, TskConsequentKind):
                raise ValidationError(
                    f"Orden de consecuente TSK desconocido en la regla {index}.",
                    code="consecuente_invalido",
                    context={"rule": index, "kind": consequent.kind},
                )
            if isinstance(consequent.constant, bool) or not isinstance(
                consequent.constant, (int, float)
            ):
                raise ValidationError(
                    f"El término constante de la regla {index} no es numérico.",
                    code="coeficientes_invalidos",
                    context={"rule": index, "constant": consequent.constant},
                )
            if not math.isfinite(float(consequent.constant)):
                raise ValidationError(
                    f"El término constante de la regla {index} no es finito.",
                    code="coeficientes_invalidos",
                    context={"rule": index, "constant": consequent.constant},
                )
            if not isinstance(consequent.coefficients, (tuple, list)):
                raise ValidationError(
                    f"Los coeficientes de la regla {index} deben ser una secuencia de pares.",
                    code="coeficientes_invalidos",
                    context={"rule": index},
                )
            seen: set[str] = set()
            for pair in consequent.coefficients:
                if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                    raise ValidationError(
                        f"Coeficiente mal formado en la regla {index}.",
                        code="coeficientes_invalidos",
                        context={"rule": index, "pair": pair},
                    )
                variable_name, coefficient = pair
                if not isinstance(variable_name, str) or variable_name not in inputs:
                    raise ValidationError(
                        f"La regla {index} referencia la variable de entrada inexistente "
                        f"'{variable_name}' en sus coeficientes.",
                        code="coeficientes_invalidos",
                        context={"rule": index, "variable": variable_name},
                    )
                if variable_name in seen:
                    raise ValidationError(
                        f"Coeficiente duplicado para '{variable_name}' en la regla {index}.",
                        code="coeficientes_invalidos",
                        context={"rule": index, "variable": variable_name},
                    )
                seen.add(variable_name)
                if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)):
                    raise ValidationError(
                        f"El coeficiente de '{variable_name}' en la regla {index} no es numérico.",
                        code="coeficientes_invalidos",
                        context={
                            "rule": index,
                            "variable": variable_name,
                            "coefficient": coefficient,
                        },
                    )
                if not math.isfinite(float(coefficient)):
                    raise ValidationError(
                        f"El coeficiente de '{variable_name}' en la regla {index} no es finito.",
                        code="coeficientes_invalidos",
                        context={
                            "rule": index,
                            "variable": variable_name,
                            "coefficient": coefficient,
                        },
                    )
            if consequent.kind is TskConsequentKind.CONSTANT and consequent.coefficients:
                raise ValidationError(
                    f"Un consecuente TSK constante no puede tener coeficientes (regla {index}).",
                    code="coeficientes_invalidos",
                    context={"rule": index},
                )
            if consequent.kind is TskConsequentKind.LINEAR and not consequent.coefficients:
                raise ValidationError(
                    f"Un consecuente TSK lineal debe declarar al menos un coeficiente "
                    f"(regla {index}).",
                    code="coeficientes_invalidos",
                    context={"rule": index},
                )
            _validate_weight(consequent.weight, rule_index=index, output=consequent.variable)


def validate_mamdani_system(system: MamdaniSystem) -> None:
    """Valida el agregado Mamdani completo o lanza ``ValidationError``."""

    if not isinstance(system, MamdaniSystem):
        raise ValidationError(
            "El sistema no es un MamdaniSystem.",
            code="tipo_inferencia_incompatible",
        )
    if not isinstance(system.name, str):
        raise ValidationError("El nombre del sistema debe ser texto.", code="nombre_invalido")
    inputs = _validate_inputs(system.inputs)
    outputs = _validate_mamdani_outputs(system.outputs)
    _validate_output_input_collisions(inputs, outputs)
    _validate_config_common(system.config, is_mamdani=True)
    if not isinstance(system.rules, (tuple, list)):
        raise ValidationError("Las reglas deben ser una secuencia.", code="regla_invalida")
    _validate_mamdani_rules(system.rules, inputs, outputs)


def validate_tsk_system(system: TskSystem) -> None:
    """Valida el agregado TSK completo o lanza ``ValidationError``."""

    if not isinstance(system, TskSystem):
        raise ValidationError(
            "El sistema no es un TskSystem.",
            code="tipo_inferencia_incompatible",
        )
    if not isinstance(system.name, str):
        raise ValidationError("El nombre del sistema debe ser texto.", code="nombre_invalido")
    inputs = _validate_inputs(system.inputs)
    outputs = _validate_tsk_outputs(system.outputs)
    _validate_output_input_collisions(inputs, outputs)
    _validate_config_common(system.config, is_mamdani=False)
    if not isinstance(system.rules, (tuple, list)):
        raise ValidationError("Las reglas deben ser una secuencia.", code="regla_invalida")
    _validate_tsk_rules(system.rules, inputs, outputs)


__all__ = [
    "DefuzzMethod",
    "validate_mamdani_system",
    "validate_tsk_system",
]
