"""Conversión entre el diccionario de intercambio y el modelo de dominio difuso."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from labvirtual.domain.fuzzy import (
    AggregationMethod,
    AndMethod,
    Antecedent,
    Connector,
    DefuzzMethod,
    ImplicationMethod,
    InputVariable,
    MamdaniConfig,
    MamdaniConsequent,
    MamdaniOutputVariable,
    MamdaniRule,
    MamdaniSystem,
    MembershipKind,
    NegationMethod,
    OrMethod,
    OutOfRangePolicy,
    Term,
    TskAggregation,
    TskConfig,
    TskConsequent,
    TskConsequentKind,
    TskOutputVariable,
    TskRule,
    TskSystem,
    ValidationError,
    validate_mamdani_system,
    validate_tsk_system,
)


def _enum(value: object, enum_type: type[Any], *, code: str, name: str) -> Any:
    if isinstance(value, enum_type):
        return value
    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError:
            pass
    raise ValidationError(
        f"{name} desconocido: {value!r}.",
        code=code,
        context={"name": name, "value": value},
    )


def _mapping(value: object, *, name: str, code: str = "definicion_invalida") -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValidationError(
            f"{name} debe ser un objeto.",
            code=code,
            context={"name": name},
        )
    return value


def _sequence(value: object, *, name: str, code: str = "definicion_invalida") -> list[Any]:
    if not isinstance(value, (list, tuple)):
        raise ValidationError(
            f"{name} debe ser una lista.",
            code=code,
            context={"name": name},
        )
    return list(value)


def _config_mamdani(raw: Mapping[str, Any]) -> MamdaniConfig:
    allowed = {
        "and_method",
        "or_method",
        "negation_method",
        "implication_method",
        "aggregation_method",
        "output_resolution",
        "out_of_range_policy",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValidationError(
            f"Claves de configuración no reconocidas: {', '.join(sorted(unknown))}.",
            code="configuracion_invalida",
            context={"keys": sorted(unknown)},
        )
    return MamdaniConfig(
        and_method=_enum(
            raw.get("and_method", "min"),
            AndMethod,
            code="operador_desconocido",
            name="método AND",
        ),
        or_method=_enum(
            raw.get("or_method", "max"),
            OrMethod,
            code="operador_desconocido",
            name="método OR",
        ),
        negation_method=_enum(
            raw.get("negation_method", "standard"),
            NegationMethod,
            code="operador_desconocido",
            name="método de negación",
        ),
        implication_method=_enum(
            raw.get("implication_method", "min"),
            ImplicationMethod,
            code="operador_desconocido",
            name="método de implicación",
        ),
        aggregation_method=_enum(
            raw.get("aggregation_method", "max"),
            AggregationMethod,
            code="operador_desconocido",
            name="método de agregación",
        ),
        output_resolution=raw.get("output_resolution", 1001),
        out_of_range_policy=_enum(
            raw.get("out_of_range_policy", "error"),
            OutOfRangePolicy,
            code="politica_fuera_de_rango_desconocida",
            name="política fuera de rango",
        ),
    )


def _config_tsk(raw: Mapping[str, Any]) -> TskConfig:
    allowed = {
        "and_method",
        "or_method",
        "negation_method",
        "tsk_aggregation",
        "out_of_range_policy",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValidationError(
            f"Claves de configuración no reconocidas: {', '.join(sorted(unknown))}.",
            code="configuracion_invalida",
            context={"keys": sorted(unknown)},
        )
    return TskConfig(
        and_method=_enum(
            raw.get("and_method", "min"),
            AndMethod,
            code="operador_desconocido",
            name="método AND",
        ),
        or_method=_enum(
            raw.get("or_method", "max"),
            OrMethod,
            code="operador_desconocido",
            name="método OR",
        ),
        negation_method=_enum(
            raw.get("negation_method", "standard"),
            NegationMethod,
            code="operador_desconocido",
            name="método de negación",
        ),
        tsk_aggregation=_enum(
            raw.get("tsk_aggregation", "weighted_average"),
            TskAggregation,
            code="operador_desconocido",
            name="agregación TSK",
        ),
        out_of_range_policy=_enum(
            raw.get("out_of_range_policy", "error"),
            OutOfRangePolicy,
            code="politica_fuera_de_rango_desconocida",
            name="política fuera de rango",
        ),
    )


def _term_from_dict(raw: Mapping[str, Any]) -> Term:
    return Term(
        label=str(raw.get("label", "")),
        kind=_enum(
            raw.get("kind"),
            MembershipKind,
            code="funcion_membresia_desconocida",
            name="función de membresía",
        ),
        parameters=tuple(
            float(value) for value in _sequence(raw.get("parameters"), name="parameters")
        ),
    )


def _input_from_dict(raw: Mapping[str, Any]) -> InputVariable:
    terms = tuple(
        _term_from_dict(_mapping(term, name="term"))
        for term in _sequence(raw.get("terms"), name="terms")
    )
    return InputVariable(
        name=str(raw.get("name", "")),
        universe_min=float(raw.get("universe_min", 0.0)),
        universe_max=float(raw.get("universe_max", 0.0)),
        terms=terms,
        unit=raw.get("unit"),
    )


def _mamdani_output_from_dict(raw: Mapping[str, Any]) -> MamdaniOutputVariable:
    terms = tuple(
        _term_from_dict(_mapping(term, name="term"))
        for term in _sequence(raw.get("terms"), name="terms")
    )
    return MamdaniOutputVariable(
        name=str(raw.get("name", "")),
        universe_min=float(raw.get("universe_min", 0.0)),
        universe_max=float(raw.get("universe_max", 0.0)),
        terms=terms,
        defuzz_method=_enum(
            raw.get("defuzz_method"),
            DefuzzMethod,
            code="metodo_defuzzificacion_desconocido",
            name="método de defuzzificación",
        ),
        unit=raw.get("unit"),
    )


def _tsk_output_from_dict(raw: Mapping[str, Any]) -> TskOutputVariable:
    if raw.get("terms") not in (None, []) or raw.get("defuzz_method") is not None:
        raise ValidationError(
            "Una salida TSK no puede declarar términos ni método de defuzzificación.",
            code="tipo_inferencia_incompatible",
        )
    return TskOutputVariable(
        name=str(raw.get("name", "")),
        universe_min=float(raw.get("universe_min", 0.0)),
        universe_max=float(raw.get("universe_max", 0.0)),
        unit=raw.get("unit"),
    )


def _antecedent_from_dict(raw: Mapping[str, Any]) -> Antecedent:
    return Antecedent(
        variable=str(raw.get("variable", "")),
        term=str(raw.get("term", "")),
        negated=bool(raw.get("negated", False)),
    )


def _rule_common(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "label": raw.get("label"),
        "connector": _enum(
            raw.get("connector", "and"),
            Connector,
            code="operador_desconocido",
            name="conector",
        ),
        "enabled": bool(raw.get("enabled", True)),
        "antecedents": tuple(
            _antecedent_from_dict(_mapping(item, name="antecedent"))
            for item in _sequence(raw.get("antecedents"), name="antecedents")
        ),
    }


def _mamdani_rule_from_dict(raw: Mapping[str, Any]) -> MamdaniRule:
    common = _rule_common(raw)
    consequents = []
    for item in _sequence(raw.get("consequents"), name="consequents"):
        consequent = _mapping(item, name="consequent")
        consequents.append(
            MamdaniConsequent(
                variable=str(consequent.get("variable", "")),
                term=str(consequent.get("term", "")),
                weight=float(consequent.get("weight", 1.0)),
            )
        )
    return MamdaniRule(
        antecedents=common["antecedents"],
        consequents=tuple(consequents),
        connector=common["connector"],
        enabled=common["enabled"],
        label=common["label"],
    )


def _tsk_rule_from_dict(raw: Mapping[str, Any]) -> TskRule:
    common = _rule_common(raw)
    consequents = []
    for item in _sequence(raw.get("consequents"), name="consequents"):
        consequent = _mapping(item, name="consequent")
        coefficients_raw = consequent.get("coefficients", {})
        if not isinstance(coefficients_raw, Mapping):
            raise ValidationError(
                "Los coeficientes TSK deben ser un objeto variable -> coeficiente.",
                code="coeficientes_invalidos",
            )
        coefficients = tuple(
            (str(variable), float(coefficient))
            for variable, coefficient in sorted(coefficients_raw.items())
        )
        kind_raw = consequent.get("kind")
        if kind_raw is None:
            kind = TskConsequentKind.LINEAR if coefficients else TskConsequentKind.CONSTANT
        else:
            kind = _enum(
                kind_raw,
                TskConsequentKind,
                code="consecuente_invalido",
                name="tipo de consecuente TSK",
            )
        consequents.append(
            TskConsequent(
                variable=str(consequent.get("variable", "")),
                constant=float(consequent.get("constant", 0.0)),
                coefficients=coefficients,
                weight=float(consequent.get("weight", 1.0)),
                kind=kind,
            )
        )
    return TskRule(
        antecedents=common["antecedents"],
        consequents=tuple(consequents),
        connector=common["connector"],
        enabled=common["enabled"],
        label=common["label"],
    )


def system_from_dict(data: Mapping[str, Any]) -> MamdaniSystem | TskSystem:
    """Construye y valida un sistema difuso a partir del diccionario de intercambio."""

    raw = _mapping(data, name="sistema difuso")
    inference_type = raw.get("inference_type")
    config_raw = _mapping(raw.get("config", {}), name="config")
    inputs = tuple(
        _input_from_dict(_mapping(item, name="input"))
        for item in _sequence(raw.get("inputs"), name="inputs")
    )
    rules_raw = _sequence(raw.get("rules", []), name="rules")
    name = str(raw.get("name", ""))
    if inference_type == "mamdani":
        mamdani_system = MamdaniSystem(
            inputs=inputs,
            outputs=tuple(
                _mamdani_output_from_dict(_mapping(item, name="output"))
                for item in _sequence(raw.get("outputs"), name="outputs")
            ),
            rules=tuple(_mamdani_rule_from_dict(_mapping(item, name="rule")) for item in rules_raw),
            config=_config_mamdani(config_raw),
            name=name,
        )
        validate_mamdani_system(mamdani_system)
        return mamdani_system
    if inference_type == "tsk":
        tsk_system = TskSystem(
            inputs=inputs,
            outputs=tuple(
                _tsk_output_from_dict(_mapping(item, name="output"))
                for item in _sequence(raw.get("outputs"), name="outputs")
            ),
            rules=tuple(_tsk_rule_from_dict(_mapping(item, name="rule")) for item in rules_raw),
            config=_config_tsk(config_raw),
            name=name,
        )
        validate_tsk_system(tsk_system)
        return tsk_system
    raise ValidationError(
        f"Tipo de inferencia desconocido: {inference_type!r}.",
        code="tipo_inferencia_incompatible",
        context={"inference_type": inference_type},
    )


def _term_to_dict(term: Term) -> dict[str, Any]:
    return {
        "label": term.label,
        "kind": term.kind.value,
        "parameters": list(term.parameters),
    }


def _input_to_dict(variable: InputVariable) -> dict[str, Any]:
    return {
        "name": variable.name,
        "universe_min": variable.universe_min,
        "universe_max": variable.universe_max,
        "unit": variable.unit,
        "terms": [_term_to_dict(term) for term in variable.terms],
    }


def _mamdani_output_to_dict(variable: MamdaniOutputVariable) -> dict[str, Any]:
    return {
        "name": variable.name,
        "universe_min": variable.universe_min,
        "universe_max": variable.universe_max,
        "unit": variable.unit,
        "defuzz_method": variable.defuzz_method.value,
        "terms": [_term_to_dict(term) for term in variable.terms],
    }


def _tsk_output_to_dict(variable: TskOutputVariable) -> dict[str, Any]:
    return {
        "name": variable.name,
        "universe_min": variable.universe_min,
        "universe_max": variable.universe_max,
        "unit": variable.unit,
    }


def _antecedent_to_dict(antecedent: Antecedent) -> dict[str, Any]:
    return {
        "variable": antecedent.variable,
        "term": antecedent.term,
        "negated": antecedent.negated,
    }


def _rule_header_to_dict(rule: MamdaniRule | TskRule) -> dict[str, Any]:
    return {
        "label": rule.label,
        "connector": rule.connector.value,
        "enabled": rule.enabled,
        "antecedents": [_antecedent_to_dict(item) for item in rule.antecedents],
    }


def system_to_dict(system: MamdaniSystem | TskSystem) -> dict[str, Any]:
    """Serializa un sistema difuso a un diccionario JSON-compatible."""

    if isinstance(system, MamdaniSystem):
        config = {
            "and_method": system.config.and_method.value,
            "or_method": system.config.or_method.value,
            "negation_method": system.config.negation_method.value,
            "implication_method": system.config.implication_method.value,
            "aggregation_method": system.config.aggregation_method.value,
            "output_resolution": system.config.output_resolution,
            "out_of_range_policy": system.config.out_of_range_policy.value,
        }
        return {
            "name": system.name,
            "inference_type": "mamdani",
            "config": config,
            "inputs": [_input_to_dict(variable) for variable in system.inputs],
            "outputs": [_mamdani_output_to_dict(variable) for variable in system.outputs],
            "rules": [
                {
                    **_rule_header_to_dict(rule),
                    "consequents": [
                        {
                            "variable": consequent.variable,
                            "term": consequent.term,
                            "weight": consequent.weight,
                        }
                        for consequent in rule.consequents
                    ],
                }
                for rule in system.rules
            ],
        }
    if isinstance(system, TskSystem):
        config = {
            "and_method": system.config.and_method.value,
            "or_method": system.config.or_method.value,
            "negation_method": system.config.negation_method.value,
            "tsk_aggregation": system.config.tsk_aggregation.value,
            "out_of_range_policy": system.config.out_of_range_policy.value,
        }
        return {
            "name": system.name,
            "inference_type": "tsk",
            "config": config,
            "inputs": [_input_to_dict(variable) for variable in system.inputs],
            "outputs": [_tsk_output_to_dict(variable) for variable in system.outputs],
            "rules": [
                {
                    **_rule_header_to_dict(rule),
                    "consequents": [
                        {
                            "variable": consequent.variable,
                            "kind": consequent.kind.value,
                            "constant": consequent.constant,
                            "coefficients": dict(consequent.coefficients),
                            "weight": consequent.weight,
                        }
                        for consequent in rule.consequents
                    ],
                }
                for rule in system.rules
            ],
        }
    raise ValidationError(
        "Tipo de sistema difuso no soportado.",
        code="tipo_inferencia_incompatible",
    )
