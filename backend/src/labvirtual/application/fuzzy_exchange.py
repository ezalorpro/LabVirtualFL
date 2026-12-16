"""Intercambio JSON nativo y FIS (Mamdani/TSK) con reporte de pérdidas."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, replace
from typing import Any, cast

from labvirtual.application.fuzzy_codec import system_from_dict, system_to_dict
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

SUPPORTED_FORMATS = ("json", "fis")
_MF_LINE_RE = re.compile(r"^'((?:[^']|'')*)'\s*:\s*'([^']*)'\s*,\s*\[([^\]]*)\]\s*$")
_RULE_OUTPUT_RE = re.compile(r"(-?\d+)\s*(?:\(\s*([^)]*)\s*\))?")


@dataclass(frozen=True)
class ExchangeImport:
    """Resultado de parsear un archivo de intercambio."""

    format: str
    system: MamdaniSystem | TskSystem
    losses: tuple[str, ...]


@dataclass(frozen=True)
class ExchangeExport:
    """Contenido listo para descargar y pérdidas del formato elegido."""

    format: str
    content: str
    filename: str
    media_type: str
    losses: tuple[str, ...]


def _format_check(format_name: str) -> str:
    normalized = format_name.lower()
    if normalized not in SUPPORTED_FORMATS:
        raise ValidationError(
            "Formato de intercambio no soportado; use json o fis.",
            code="formato_no_soportado",
            context={"format": format_name},
        )
    return normalized


def _slug(name: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return value or "sistema"


def _fmt(value: float) -> str:
    return f"{float(value):.15g}"


def _quote(value: str) -> str:
    return value.replace("'", "''")


def _unquote(value: str) -> str:
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == "'" and stripped[-1] == "'":
        return stripped[1:-1].replace("''", "'")
    return stripped


def _numbers(value: str, *, name: str) -> list[float]:
    raw = value.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    parts = [item for item in re.split(r"[,\s]+", raw.strip()) if item]
    try:
        numbers = [float(item) for item in parts]
    except ValueError as exc:
        raise ValidationError(
            f"El valor de {name} no contiene solo números.",
            code="fis_invalido",
            context={"name": name, "value": value},
        ) from exc
    if any(not math.isfinite(item) for item in numbers):
        raise ValidationError(
            f"El valor de {name} contiene un número no finito.",
            code="fis_invalido",
            context={"name": name, "value": value},
        )
    return numbers


def _range(value: str, *, name: str) -> tuple[float, float]:
    numbers = _numbers(value, name=name)
    if len(numbers) != 2:
        raise ValidationError(
            f"Range de {name} debe tener dos números.",
            code="fis_invalido",
            context={"name": name, "value": value},
        )
    return numbers[0], numbers[1]


def _parse_sections(
    text: str,
) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    sections: dict[str, list[tuple[str, str]]] = {}
    rules: list[str] = []
    current: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("%"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            continue
        if current is None:
            raise ValidationError(
                "El archivo FIS contiene contenido fuera de una sección.",
                code="fis_invalido",
            )
        if current.lower() == "rules":
            rules.append(line)
            continue
        if "=" not in line:
            raise ValidationError(
                f"Línea FIS inválida en [{current}]: {line!r}.",
                code="fis_invalido",
            )
        key, value = line.split("=", 1)
        sections.setdefault(current, []).append((key.strip(), value.strip()))
    return sections, rules


def _section_map(sections: dict[str, list[tuple[str, str]]], name: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for key, value in sections.get(name, []):
        values[key] = value
    return values


def _member_functions(
    pairs: list[tuple[str, str]],
    *,
    section: str,
) -> list[Term]:
    found: list[tuple[int, Term]] = []
    for key, value in pairs:
        match_key = re.fullmatch(r"MF(\d+)", key)
        if match_key is None:
            continue
        match = _MF_LINE_RE.match(value)
        if match is None:
            raise ValidationError(
                f"Función de membresía inválida en [{section}]: {key}={value}.",
                code="fis_invalido",
                context={"section": section, "mf": key},
            )
        label = match.group(1).replace("''", "'")
        kind_raw = match.group(2).strip().lower()
        try:
            kind = MembershipKind(kind_raw)
        except ValueError as exc:
            raise ValidationError(
                f"Función de membresía no soportada: {kind_raw!r}.",
                code="funcion_membresia_no_soportada",
                context={"kind": kind_raw},
            ) from exc
        terms = _numbers(match.group(3), name=f"{section}.{key}")
        found.append(
            (int(match_key.group(1)), Term(label=label, kind=kind, parameters=tuple(terms)))
        )
    found.sort(key=lambda item: item[0])
    return [term for _, term in found]


def _and_method(raw: str) -> AndMethod:
    value = raw.lower()
    if value in {"min"}:
        return AndMethod.MIN
    if value in {"prod", "product"}:
        return AndMethod.PRODUCT
    raise ValidationError(
        f"Método AND de FIS no soportado: {raw!r}.",
        code="metodo_fis_no_soportado",
    )


def _or_method(raw: str) -> OrMethod:
    value = raw.lower()
    if value == "max":
        return OrMethod.MAX
    raise ValidationError(
        f"Método OR de FIS no soportado: {raw!r}.",
        code="metodo_fis_no_soportado",
    )


def _implication_method(raw: str) -> ImplicationMethod:
    value = raw.lower()
    if value == "min":
        return ImplicationMethod.MIN
    if value in {"prod", "product"}:
        return ImplicationMethod.PRODUCT
    raise ValidationError(
        f"Método de implicación FIS no soportado: {raw!r}.",
        code="metodo_fis_no_soportado",
    )


def _aggregation_method(raw: str) -> AggregationMethod:
    if raw.lower() == "max":
        return AggregationMethod.MAX
    raise ValidationError(
        f"Método de agregación FIS no soportado: {raw!r}.",
        code="metodo_fis_no_soportado",
    )


def _defuzz_method(raw: str, *, tsk: bool) -> DefuzzMethod | None:
    value = raw.lower()
    if tsk:
        if value in {"wtaver", "weighted_average"}:
            return None
        raise ValidationError(
            f"Método de defuzzificación TSK de FIS no soportado: {raw!r}.",
            code="metodo_defuzzificacion_no_soportado",
        )
    try:
        return DefuzzMethod(value)
    except ValueError as exc:
        raise ValidationError(
            f"Método de defuzzificación FIS no soportado: {raw!r}.",
            code="metodo_defuzzificacion_no_soportado",
        ) from exc


def _indexed_sections(sections: dict[str, list[tuple[str, str]]], prefix: str) -> list[str]:
    found: list[tuple[int, str]] = []
    for name in sections:
        match = re.fullmatch(rf"{prefix}(\d+)", name, flags=re.IGNORECASE)
        if match is not None:
            found.append((int(match.group(1)), name))
    found.sort(key=lambda item: item[0])
    return [name for _, name in found]


def export_json(system: MamdaniSystem | TskSystem) -> ExchangeExport:
    """Exporta el diccionario de intercambio nativo sin pérdidas."""

    content = json.dumps(system_to_dict(system), ensure_ascii=False, indent=2) + "\n"
    return ExchangeExport(
        format="json",
        content=content,
        filename=f"{_slug(system.name)}.json",
        media_type="application/json",
        losses=(),
    )


def _legacy_number(value: object, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(
            f"El campo heredado {name} debe ser numérico.",
            code="json_legado_invalido",
        )
    result = float(value)
    if not math.isfinite(result):
        raise ValidationError(
            f"El campo heredado {name} debe ser finito.",
            code="json_legado_invalido",
        )
    return result


def _legacy_term(raw: object, *, variable: str) -> Term:
    if not isinstance(raw, dict):
        raise ValidationError(
            f"La variable heredada '{variable}' contiene una etiqueta inválida.",
            code="json_legado_invalido",
        )
    label = raw.get("nombre")
    if not isinstance(label, str) or not label.strip():
        raise ValidationError(
            f"La variable heredada '{variable}' tiene una etiqueta sin nombre.",
            code="json_legado_invalido",
        )
    kind_raw = raw.get("mf")
    if not isinstance(kind_raw, str):
        raise ValidationError(
            f"La etiqueta heredada '{label}' no declara su función de membresía.",
            code="json_legado_invalido",
        )
    kind_text = kind_raw.strip().lower()
    try:
        kind = MembershipKind(kind_text)
    except ValueError as exc:
        raise ValidationError(
            f"Función de membresía heredada no soportada: {kind_raw!r}.",
            code="funcion_membresia_no_soportada",
            context={"kind": kind_raw, "term": label},
        ) from exc
    definition = raw.get("definicion")
    if not isinstance(definition, list):
        raise ValidationError(
            f"La definición heredada de '{label}' debe ser una lista numérica.",
            code="json_legado_invalido",
        )
    parameters = [
        _legacy_number(item, name=f"{variable}.{label}.definicion") for item in definition
    ]
    if kind is MembershipKind.GAUSSIAN:
        if len(parameters) != 2:
            raise ValidationError(
                f"La definición heredada de '{label}' no tiene dos parámetros.",
                code="json_legado_invalido",
            )
        sigma, mean = parameters
        parameters = [mean, sigma]
    elif kind is MembershipKind.GAUSSIAN2:
        if len(parameters) != 4:
            raise ValidationError(
                f"La definición heredada de '{label}' no tiene cuatro parámetros.",
                code="json_legado_invalido",
            )
        sigma1, mean1, sigma2, mean2 = parameters
        parameters = [mean1, sigma1, mean2, sigma2]
    return Term(label=label.strip(), kind=kind, parameters=tuple(parameters))


def _legacy_universe(raw: object, *, variable: str) -> tuple[float, float]:
    if not isinstance(raw, list) or len(raw) != 2:
        raise ValidationError(
            f"La variable heredada '{variable}' debe declarar un rango [min, max].",
            code="json_legado_invalido",
        )
    low = _legacy_number(raw[0], name=f"{variable}.rango[0]")
    high = _legacy_number(raw[1], name=f"{variable}.rango[1]")
    if high <= low:
        raise ValidationError(
            f"El rango heredado de '{variable}' debe tener máximo mayor que mínimo.",
            code="json_legado_invalido",
        )
    return low, high


def _legacy_variables(
    raw_variables: object,
    *,
    role: str,
) -> list[dict[str, Any]]:
    if not isinstance(raw_variables, list) or not raw_variables:
        raise ValidationError(
            f"El JSON heredado no declara variables de {role}.",
            code="json_legado_invalido",
        )
    parsed: list[dict[str, Any]] = []
    for item in raw_variables:
        if not isinstance(item, dict):
            raise ValidationError(
                "Cada variable heredada debe ser un objeto.",
                code="json_legado_invalido",
            )
        name = item.get("nombre")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError(
                "Cada variable heredada requiere un nombre.",
                code="json_legado_invalido",
            )
        labels_raw = item.get("etiquetas")
        if not isinstance(labels_raw, list) or not labels_raw:
            raise ValidationError(
                f"La variable heredada '{name}' debe declarar al menos una etiqueta.",
                code="json_legado_invalido",
            )
        low, high = _legacy_universe(item.get("rango"), variable=name)
        terms = [_legacy_term(term, variable=name) for term in labels_raw]
        parsed.append(
            {
                "name": name.strip(),
                "low": low,
                "high": high,
                "terms": terms,
                "method": item.get("metodo"),
            }
        )
    return parsed


def _legacy_rule(
    raw: object,
    *,
    inputs: list[dict[str, Any]],
    outputs: list[dict[str, Any]],
    index: int,
) -> MamdaniRule:
    if not isinstance(raw, list) or len(raw) != 3:
        raise ValidationError(
            f"La regla heredada {index} debe tener [antecedentes, consecuentes, lógica].",
            code="json_legado_invalido",
        )
    raw_antecedents, raw_consequents, raw_logic = raw
    if not isinstance(raw_antecedents, list) or not raw_antecedents:
        raise ValidationError(
            f"La regla heredada {index} no tiene antecedentes.",
            code="regla_sin_antecedentes",
        )
    if not isinstance(raw_consequents, list) or not raw_consequents:
        raise ValidationError(
            f"La regla heredada {index} no tiene consecuentes.",
            code="regla_sin_consecuentes",
        )
    if not isinstance(raw_logic, bool):
        raise ValidationError(
            f"La lógica de la regla heredada {index} debe ser booleana.",
            code="json_legado_invalido",
        )
    antecedents: list[Antecedent] = []
    for raw_antecedent in raw_antecedents:
        if not isinstance(raw_antecedent, list) or len(raw_antecedent) != 3:
            raise ValidationError(
                f"Antecedente inválido en la regla heredada {index}.",
                code="json_legado_invalido",
            )
        term_label, variable_index, negated = raw_antecedent
        if (
            not isinstance(term_label, str)
            or isinstance(variable_index, bool)
            or not isinstance(variable_index, int)
            or variable_index < 0
            or variable_index >= len(inputs)
            or not isinstance(negated, bool)
        ):
            raise ValidationError(
                f"Antecedente inválido en la regla heredada {index}.",
                code="json_legado_invalido",
            )
        variable = inputs[variable_index]
        if not any(term.label == term_label for term in variable["terms"]):
            raise ValidationError(
                f"La regla heredada {index} referencia el término inexistente "
                f"'{term_label}' en la entrada '{variable['name']}'.",
                code="termino_inexistente",
            )
        antecedents.append(
            Antecedent(
                variable=variable["name"],
                term=term_label,
                negated=negated,
            )
        )
    consequents: list[MamdaniConsequent] = []
    for raw_consequent in raw_consequents:
        if not isinstance(raw_consequent, list) or len(raw_consequent) != 3:
            raise ValidationError(
                f"Consecuente inválido en la regla heredada {index}.",
                code="json_legado_invalido",
            )
        term_label, output_index, weight_raw = raw_consequent
        if (
            not isinstance(term_label, str)
            or isinstance(output_index, bool)
            or not isinstance(output_index, int)
            or output_index < 0
            or output_index >= len(outputs)
        ):
            raise ValidationError(
                f"Consecuente inválido en la regla heredada {index}.",
                code="json_legado_invalido",
            )
        weight = _legacy_number(weight_raw, name=f"regla[{index}].peso")
        output = outputs[output_index]
        if not any(term.label == term_label for term in output["terms"]):
            raise ValidationError(
                f"La regla heredada {index} referencia el término inexistente "
                f"'{term_label}' en la salida '{output['name']}'.",
                code="termino_inexistente",
            )
        consequents.append(
            MamdaniConsequent(
                variable=output["name"],
                term=term_label,
                weight=weight,
            )
        )
    return MamdaniRule(
        antecedents=tuple(antecedents),
        consequents=tuple(consequents),
        connector=Connector.AND if raw_logic else Connector.OR,
    )


def import_legacy_json(raw: object, *, name: str | None = None) -> ExchangeImport:
    """Importa el JSON heredado ``[entradas, salidas, reglas]`` como Mamdani."""

    if not isinstance(raw, list) or len(raw) != 3:
        raise ValidationError(
            "El JSON heredado debe ser [entradas, salidas, reglas].",
            code="json_legado_invalido",
        )
    raw_inputs, raw_outputs, raw_rules = raw
    parsed_inputs = _legacy_variables(raw_inputs, role="entrada")
    parsed_outputs = _legacy_variables(raw_outputs, role="salida")
    inputs = [
        InputVariable(
            name=item["name"],
            universe_min=item["low"],
            universe_max=item["high"],
            terms=tuple(item["terms"]),
            unit=None,
        )
        for item in parsed_inputs
    ]
    outputs: list[MamdaniOutputVariable] = []
    for item in parsed_outputs:
        method_raw = item["method"] if item["method"] is not None else "centroid"
        if not isinstance(method_raw, str):
            raise ValidationError(
                f"El método de defuzzificación heredado de '{item['name']}' es inválido.",
                code="json_legado_invalido",
            )
        try:
            method = DefuzzMethod(method_raw.strip().lower())
        except ValueError as exc:
            raise ValidationError(
                f"Método de defuzzificación heredado no soportado: {method_raw!r}.",
                code="metodo_defuzzificacion_no_soportado",
            ) from exc
        outputs.append(
            MamdaniOutputVariable(
                name=item["name"],
                universe_min=item["low"],
                universe_max=item["high"],
                terms=tuple(item["terms"]),
                defuzz_method=method,
                unit=None,
            )
        )
    if not isinstance(raw_rules, list):
        raise ValidationError(
            "El JSON heredado debe declarar una lista de reglas.",
            code="json_legado_invalido",
        )
    rules = [
        _legacy_rule(
            rule,
            inputs=parsed_inputs,
            outputs=parsed_outputs,
            index=rule_index,
        )
        for rule_index, rule in enumerate(raw_rules, start=1)
    ]
    system = MamdaniSystem(
        inputs=tuple(inputs),
        outputs=tuple(outputs),
        rules=tuple(rules),
        config=MamdaniConfig(
            and_method=AndMethod.MIN,
            or_method=OrMethod.MAX,
            negation_method=NegationMethod.STANDARD,
            implication_method=ImplicationMethod.MIN,
            aggregation_method=AggregationMethod.MAX,
            output_resolution=501,
            out_of_range_policy=OutOfRangePolicy.CLIP,
        ),
        name=name or "Controlador heredado",
    )
    validate_mamdani_system(system)
    losses = [
        "El JSON heredado se importa con operadores min/max, implicación min, "
        "agregación max, resolución 501 y política de recorte (clip) de entradas.",
    ]
    all_terms = [term for variable in inputs for term in variable.terms] + [
        term for variable in outputs for term in variable.terms
    ]
    if any(term.kind in {MembershipKind.GAUSSIAN, MembershipKind.GAUSSIAN2} for term in all_terms):
        losses.append(
            "Las funciones gaussianas heredadas se convierten del orden "
            "(sigma, media) al orden (media, sigma) del laboratorio."
        )
    return ExchangeImport(format="json", system=system, losses=tuple(losses))


def import_json(text: str, *, name: str | None = None) -> ExchangeImport:
    """Importa el JSON nativo del laboratorio."""

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(
            f"El JSON no es válido: {exc.msg}.",
            code="json_invalido",
            context={"line": exc.lineno, "column": exc.colno},
        ) from exc
    if isinstance(raw, list):
        return import_legacy_json(raw, name=name)
    if not isinstance(raw, dict):
        raise ValidationError(
            "El JSON de intercambio debe ser un objeto.",
            code="json_invalido",
        )
    system = system_from_dict(raw)
    if name is not None:
        system = replace(system, name=name)
    return ExchangeImport(format="json", system=system, losses=())


def _tsk_output_specs(
    pairs: list[tuple[str, str]],
    *,
    section: str,
    inputs: list[InputVariable],
) -> list[tuple[TskConsequentKind, float, tuple[tuple[str, float], ...]]]:
    specs: list[tuple[int, tuple[TskConsequentKind, float, tuple[tuple[str, float], ...]]]] = []
    for key, value in pairs:
        match_key = re.fullmatch(r"MF(\d+)", key)
        if match_key is None:
            continue
        match = _MF_LINE_RE.match(value)
        if match is None:
            raise ValidationError(
                f"Consecuente TSK inválido en [{section}]: {key}={value}.",
                code="fis_invalido",
                context={"section": section, "mf": key},
            )
        kind_raw = match.group(2).strip().lower()
        params = _numbers(match.group(3), name=f"{section}.{key}")
        if kind_raw == "constant":
            if len(params) != 1:
                raise ValidationError(
                    f"Un consecuente constante debe tener un parámetro en [{section}].",
                    code="fis_invalido",
                    context={"section": section, "mf": key},
                )
            specs.append(
                (
                    int(match_key.group(1)),
                    (TskConsequentKind.CONSTANT, params[0], ()),
                )
            )
        elif kind_raw == "linear":
            if len(params) != len(inputs) + 1:
                raise ValidationError(
                    f"Un consecuente lineal de [{section}] debe tener "
                    f"{len(inputs) + 1} parámetros (coeficientes y constante).",
                    code="fis_invalido",
                    context={"section": section, "mf": key},
                )
            specs.append(
                (
                    int(match_key.group(1)),
                    (
                        TskConsequentKind.LINEAR,
                        params[-1],
                        tuple(
                            (variable.name, coefficient)
                            for variable, coefficient in zip(inputs, params[:-1], strict=True)
                        ),
                    ),
                )
            )
        else:
            raise ValidationError(
                f"Tipo de función de salida TSK no soportado: {kind_raw!r}.",
                code="consecuente_invalido",
            )
    specs.sort(key=lambda item: item[0])
    return [spec for _, spec in specs]


def _rule_parts(line: str) -> tuple[list[int], list[tuple[int, float]], float]:
    if "," not in line:
        raise ValidationError(
            f"Regla FIS inválida: {line!r}.",
            code="fis_invalido",
        )
    antecedents_text, rest = line.split(",", 1)
    if ":" in rest:
        outputs_text, weight_text = rest.split(":", 1)
        try:
            rule_weight = float(weight_text.strip())
        except ValueError as exc:
            raise ValidationError(
                f"Peso de regla FIS inválido: {line!r}.",
                code="fis_invalido",
            ) from exc
    else:
        outputs_text = rest
        rule_weight = 1.0
    if not math.isfinite(rule_weight) or rule_weight < 0.0 or rule_weight > 1.0:
        raise ValidationError(
            f"El peso de regla FIS debe estar en [0, 1]: {rule_weight}.",
            code="peso_fuera_de_rango",
        )
    try:
        antecedent_indices = [int(token) for token in antecedents_text.split()]
    except ValueError as exc:
        raise ValidationError(
            f"Antecedentes FIS inválidos: {line!r}.",
            code="fis_invalido",
        ) from exc
    outputs: list[tuple[int, float]] = []
    position = 0
    for match in _RULE_OUTPUT_RE.finditer(outputs_text):
        if outputs_text[position : match.start()].strip():
            raise ValidationError(
                f"Consecuentes FIS inválidos: {line!r}.",
                code="fis_invalido",
            )
        position = match.end()
        weight = 1.0
        if match.group(2) is not None:
            try:
                weight = float(match.group(2))
            except ValueError as exc:
                raise ValidationError(
                    f"Peso de consecuente FIS inválido: {line!r}.",
                    code="fis_invalido",
                ) from exc
        if not math.isfinite(weight) or weight < 0.0 or weight > 1.0:
            raise ValidationError(
                f"El peso de consecuente FIS debe estar en [0, 1]: {weight}.",
                code="peso_fuera_de_rango",
            )
        outputs.append((int(match.group(1)), weight))
    if outputs_text[position:].strip():
        raise ValidationError(
            f"Consecuentes FIS inválidos: {line!r}.",
            code="fis_invalido",
        )
    return antecedent_indices, outputs, rule_weight


def import_fis(text: str, *, name: str | None = None) -> ExchangeImport:
    """Importa un subconjunto documentado de FIS Mamdani y Sugeno."""

    sections, rule_lines = _parse_sections(text)
    system_values = _section_map(sections, "System")
    if not system_values:
        raise ValidationError(
            "El FIS no contiene la sección [System].",
            code="fis_invalido",
        )
    name_value = name or _unquote(system_values.get("Name", "Sistema FIS"))
    type_value = _unquote(system_values.get("Type", "mamdani")).lower()
    is_mamdani = type_value == "mamdani"
    if not is_mamdani and type_value != "sugeno":
        raise ValidationError(
            f"Tipo de sistema FIS no soportado: {type_value!r}.",
            code="tipo_inferencia_incompatible",
        )
    losses: list[str] = []
    try:
        and_method = _and_method(_unquote(system_values.get("AndMethod", "min")))
        or_method = _or_method(_unquote(system_values.get("OrMethod", "max")))
        defuzz = _defuzz_method(
            _unquote(
                system_values.get(
                    "DefuzzMethod",
                    "centroid" if is_mamdani else "wtaver",
                )
            ),
            tsk=not is_mamdani,
        )
    except ValidationError:
        raise
    input_sections = _indexed_sections(sections, "Input")
    output_sections = _indexed_sections(sections, "Output")
    if not input_sections:
        raise ValidationError("El FIS no declara variables de entrada.", code="fis_invalido")
    if not output_sections:
        raise ValidationError("El FIS no declara variables de salida.", code="fis_invalido")
    inputs: list[InputVariable] = []
    for section in input_sections:
        values = _section_map(sections, section)
        if "Name" not in values or "Range" not in values:
            raise ValidationError(
                f"La sección [{section}] debe declarar Name y Range.",
                code="fis_invalido",
            )
        low, high = _range(values["Range"], name=f"{section}.Range")
        terms = tuple(_member_functions(sections[section], section=section))
        inputs.append(
            InputVariable(
                name=_unquote(values["Name"]),
                universe_min=low,
                universe_max=high,
                terms=terms,
                unit=None,
            )
        )
    if is_mamdani:
        assert defuzz is not None
        outputs: list[MamdaniOutputVariable] = []
        for section in output_sections:
            values = _section_map(sections, section)
            if "Name" not in values or "Range" not in values:
                raise ValidationError(
                    f"La sección [{section}] debe declarar Name y Range.",
                    code="fis_invalido",
                )
            low, high = _range(values["Range"], name=f"{section}.Range")
            terms = tuple(_member_functions(sections[section], section=section))
            outputs.append(
                MamdaniOutputVariable(
                    name=_unquote(values["Name"]),
                    universe_min=low,
                    universe_max=high,
                    terms=terms,
                    defuzz_method=defuzz,
                    unit=None,
                )
            )
        rules: list[MamdaniRule] = []
        for line_index, line in enumerate(rule_lines, start=1):
            antecedent_indices, output_indices, rule_weight = _rule_parts(line)
            if len(antecedent_indices) != len(inputs):
                raise ValidationError(
                    f"La regla FIS {line_index} no tiene un antecedente por entrada.",
                    code="fis_invalido",
                )
            if len(output_indices) != len(outputs):
                raise ValidationError(
                    f"La regla FIS {line_index} no tiene un consecuente por salida.",
                    code="fis_invalido",
                )
            antecedents: list[Antecedent] = []
            for input_variable, raw_index in zip(inputs, antecedent_indices, strict=True):
                if raw_index == 0:
                    continue
                term_index = abs(raw_index) - 1
                if term_index < 0 or term_index >= len(input_variable.terms):
                    raise ValidationError(
                        f"La regla FIS {line_index} referencia un término inexistente.",
                        code="termino_inexistente",
                    )
                antecedents.append(
                    Antecedent(
                        variable=input_variable.name,
                        term=input_variable.terms[term_index].label,
                        negated=raw_index < 0,
                    )
                )
            consequents: list[MamdaniConsequent] = []
            for output_variable, (raw_index, weight) in zip(outputs, output_indices, strict=True):
                if raw_index == 0:
                    continue
                term_index = raw_index - 1
                if term_index < 0 or term_index >= len(output_variable.terms):
                    raise ValidationError(
                        f"La regla FIS {line_index} referencia un término de salida inexistente.",
                        code="termino_inexistente",
                    )
                consequents.append(
                    MamdaniConsequent(
                        variable=output_variable.name,
                        term=output_variable.terms[term_index].label,
                        weight=weight * rule_weight,
                    )
                )
            rules.append(
                MamdaniRule(
                    antecedents=tuple(antecedents),
                    consequents=tuple(consequents),
                    connector=Connector.AND,
                )
            )
        mamdani_system = MamdaniSystem(
            inputs=tuple(inputs),
            outputs=tuple(outputs),
            rules=tuple(rules),
            config=MamdaniConfig(
                and_method=and_method,
                or_method=or_method,
                negation_method=NegationMethod.STANDARD,
                implication_method=_implication_method(
                    _unquote(system_values.get("ImpMethod", "min"))
                ),
                aggregation_method=_aggregation_method(
                    _unquote(system_values.get("AggMethod", "max"))
                ),
                output_resolution=1001,
                out_of_range_policy=OutOfRangePolicy.ERROR,
            ),
            name=name_value,
        )
        validate_mamdani_system(mamdani_system)
        parsed_system: MamdaniSystem | TskSystem = mamdani_system
    else:
        output_specs: list[
            list[tuple[TskConsequentKind, float, tuple[tuple[str, float], ...]]]
        ] = []
        outputs_tsk: list[TskOutputVariable] = []
        for section in output_sections:
            values = _section_map(sections, section)
            if "Name" not in values or "Range" not in values:
                raise ValidationError(
                    f"La sección [{section}] debe declarar Name y Range.",
                    code="fis_invalido",
                )
            low, high = _range(values["Range"], name=f"{section}.Range")
            outputs_tsk.append(
                TskOutputVariable(
                    name=_unquote(values["Name"]),
                    universe_min=low,
                    universe_max=high,
                    unit=None,
                )
            )
            output_specs.append(
                _tsk_output_specs(sections[section], section=section, inputs=inputs)
            )
        rules_tsk: list[TskRule] = []
        for line_index, line in enumerate(rule_lines, start=1):
            antecedent_indices, output_indices, rule_weight = _rule_parts(line)
            if len(antecedent_indices) != len(inputs):
                raise ValidationError(
                    f"La regla FIS {line_index} no tiene un antecedente por entrada.",
                    code="fis_invalido",
                )
            if len(output_indices) != len(outputs_tsk):
                raise ValidationError(
                    f"La regla FIS {line_index} no tiene un consecuente por salida.",
                    code="fis_invalido",
                )
            antecedents_tsk: list[Antecedent] = []
            for input_variable, raw_index in zip(inputs, antecedent_indices, strict=True):
                if raw_index == 0:
                    continue
                term_index = abs(raw_index) - 1
                if term_index < 0 or term_index >= len(input_variable.terms):
                    raise ValidationError(
                        f"La regla FIS {line_index} referencia un término inexistente.",
                        code="termino_inexistente",
                    )
                antecedents_tsk.append(
                    Antecedent(
                        variable=input_variable.name,
                        term=input_variable.terms[term_index].label,
                        negated=raw_index < 0,
                    )
                )
            consequents_tsk: list[TskConsequent] = []
            for tsk_output, specs, (raw_index, weight) in zip(
                outputs_tsk, output_specs, output_indices, strict=True
            ):
                if raw_index == 0:
                    continue
                if raw_index < 0 or raw_index > len(specs):
                    raise ValidationError(
                        f"La regla FIS {line_index} referencia una función de salida "
                        "TSK inexistente.",
                        code="consecuente_variable_inexistente",
                    )
                kind, constant, coefficients = specs[raw_index - 1]
                consequents_tsk.append(
                    TskConsequent(
                        variable=tsk_output.name,
                        constant=constant,
                        coefficients=coefficients,
                        weight=weight * rule_weight,
                        kind=kind,
                    )
                )
            rules_tsk.append(
                TskRule(
                    antecedents=tuple(antecedents_tsk),
                    consequents=tuple(consequents_tsk),
                    connector=Connector.AND,
                )
            )
        tsk_system = TskSystem(
            inputs=tuple(inputs),
            outputs=tuple(outputs_tsk),
            rules=tuple(rules_tsk),
            config=TskConfig(
                and_method=and_method,
                or_method=or_method,
                negation_method=NegationMethod.STANDARD,
                tsk_aggregation=TskAggregation.WEIGHTED_AVERAGE,
                out_of_range_policy=OutOfRangePolicy.ERROR,
            ),
            name=name_value,
        )
        validate_tsk_system(tsk_system)
        parsed_system = tsk_system
    if len(output_sections) > 1 and is_mamdani:
        losses.append("El método de defuzzificación del FIS se aplica a todas las salidas Mamdani.")
    return ExchangeImport(format="fis", system=parsed_system, losses=tuple(losses))


def _fis_mf_lines(terms: tuple[Term, ...]) -> list[str]:
    lines: list[str] = []
    for index, term in enumerate(terms, start=1):
        parameters = ",".join(_fmt(value) for value in term.parameters)
        lines.append(f"MF{index}='{_quote(term.label)}':'{term.kind.value}',[{parameters}]")
    return lines


def _tsk_rules_and_outputs(
    system: TskSystem,
) -> tuple[list[list[str]], list[list[int]]]:
    output_lines: list[list[str]] = []
    rule_output_indices: list[list[int]] = []
    consequent_maps: list[dict[tuple[Any, ...], int]] = []
    for output_index, output in enumerate(system.outputs):
        specs: dict[tuple[Any, ...], int] = {}
        lines: list[str] = []
        for rule in system.rules:
            relevant = [
                consequent for consequent in rule.consequents if consequent.variable == output.name
            ]
            if not relevant:
                continue
            consequent = relevant[0]
            coefficient_map = dict(consequent.coefficients)
            coefficients = tuple(
                float(coefficient_map.get(variable.name, 0.0)) for variable in system.inputs
            )
            key = (
                consequent.kind,
                float(consequent.constant),
                coefficients,
            )
            if key in specs:
                continue
            specs[key] = len(specs) + 1
            if consequent.kind is TskConsequentKind.CONSTANT:
                lines.append(
                    f"MF{len(specs)}='out{output_index + 1}_{len(specs)}':'constant',"
                    f"[{_fmt(consequent.constant)}]"
                )
            else:
                params = [*coefficients, float(consequent.constant)]
                lines.append(
                    f"MF{len(specs)}='out{output_index + 1}_{len(specs)}':'linear',"
                    f"[{','.join(_fmt(value) for value in params)}]"
                )
        output_lines.append(lines)
        consequent_maps.append(specs)
    for rule in system.rules:
        indices: list[int] = []
        for output, specs in zip(system.outputs, consequent_maps, strict=True):
            relevant = [
                consequent for consequent in rule.consequents if consequent.variable == output.name
            ]
            if not relevant:
                indices.append(0)
                continue
            consequent = relevant[0]
            coefficient_map = dict(consequent.coefficients)
            coefficients = tuple(
                float(coefficient_map.get(variable.name, 0.0)) for variable in system.inputs
            )
            key = (
                consequent.kind,
                float(consequent.constant),
                coefficients,
            )
            indices.append(specs[key])
        rule_output_indices.append(indices)
    return output_lines, rule_output_indices


def export_fis(system: MamdaniSystem | TskSystem) -> ExchangeExport:
    """Exporta FIS Mamdani o Sugeno y describe las pérdidas de información."""

    losses: list[str] = []
    is_mamdani = isinstance(system, MamdaniSystem)
    rules = cast(tuple[MamdaniRule | TskRule, ...], system.rules)
    if any(variable.unit is not None for variable in (*system.inputs, *system.outputs)):
        losses.append("Las unidades de las variables no se conservan en FIS.")
    if any(rule.label is not None for rule in rules):
        losses.append("Las etiquetas de las reglas no se conservan en FIS.")
    if any(not rule.enabled for rule in rules):
        losses.append("Las reglas deshabilitadas no se exportan a FIS.")
    if any(rule.connector is Connector.OR and len(rule.antecedents) > 1 for rule in rules):
        losses.append("Los conectores OR con varios antecedentes se exportan como AND en FIS.")
    if isinstance(system, MamdaniSystem):
        implication_name = system.config.implication_method.value
        aggregation_name = system.config.aggregation_method.value
    else:
        implication_name = "min"
        aggregation_name = "max"
    if is_mamdani:
        assert isinstance(system, MamdaniSystem)
        methods = {output.defuzz_method for output in system.outputs}
        if len(methods) > 1:
            losses.append(
                "FIS solo admite un DefuzzMethod por sistema; se exporta el de la primera salida."
            )
        if system.config.output_resolution != 1001:
            losses.append(
                "La resolución de malla Mamdani no se conserva en FIS; al importar se usará 1001."
            )
        if system.config.out_of_range_policy is not OutOfRangePolicy.ERROR:
            losses.append(
                "La política de entrada fuera de rango no se conserva en FIS; "
                "al importar será error."
            )
        defuzz_name = system.outputs[0].defuzz_method.value if system.outputs else "centroid"
    else:
        defuzz_name = "wtaver"
    lines = [
        "[System]",
        f"Name='{_quote(system.name)}'",
        f"Type='{'mamdani' if is_mamdani else 'sugeno'}'",
        "Version=2.0",
        f"NumInputs={len(system.inputs)}",
        f"NumOutputs={len(system.outputs)}",
        f"NumRules={sum(1 for rule in rules if rule.enabled)}",
        f"AndMethod='{_and_name(system.config.and_method)}'",
        f"OrMethod='{system.config.or_method.value}'",
        f"ImpMethod='{implication_name}'",
        f"AggMethod='{aggregation_name}'",
        f"DefuzzMethod='{defuzz_name}'",
    ]
    for input_index, input_variable in enumerate(system.inputs, start=1):
        lines.extend(
            [
                "",
                f"[Input{input_index}]",
                f"Name='{_quote(input_variable.name)}'",
                f"Range=[{_fmt(input_variable.universe_min)} {_fmt(input_variable.universe_max)}]",
                f"NumMFs={len(input_variable.terms)}",
                *_fis_mf_lines(input_variable.terms),
            ]
        )
    if isinstance(system, MamdaniSystem):
        for output_index, mamdani_output in enumerate(system.outputs, start=1):
            lines.extend(
                [
                    "",
                    f"[Output{output_index}]",
                    f"Name='{_quote(mamdani_output.name)}'",
                    f"Range=[{_fmt(mamdani_output.universe_min)} "
                    f"{_fmt(mamdani_output.universe_max)}]",
                    f"NumMFs={len(mamdani_output.terms)}",
                    *_fis_mf_lines(mamdani_output.terms),
                ]
            )
        tsk_output_lines: list[list[str]] = []
        tsk_indices: list[list[int]] = []
    else:
        assert isinstance(system, TskSystem)
        tsk_output_lines, tsk_indices = _tsk_rules_and_outputs(system)
        for output_index, (tsk_output, mf_lines) in enumerate(
            zip(system.outputs, tsk_output_lines, strict=True),
            start=1,
        ):
            lines.extend(
                [
                    "",
                    f"[Output{output_index}]",
                    f"Name='{_quote(tsk_output.name)}'",
                    f"Range=[{_fmt(tsk_output.universe_min)} {_fmt(tsk_output.universe_max)}]",
                    f"NumMFs={len(mf_lines)}",
                    *mf_lines,
                ]
            )
    lines.extend(["", "[Rules]"])
    for original_index, rule in enumerate(rules, start=1):
        if not rule.enabled:
            continue
        antecedent_tokens: list[str] = []
        for input_variable in system.inputs:
            relevant = [
                antecedent
                for antecedent in rule.antecedents
                if antecedent.variable == input_variable.name
            ]
            if not relevant:
                antecedent_tokens.append("0")
                continue
            antecedent = relevant[0]
            term_index = next(
                index
                for index, term in enumerate(input_variable.terms, start=1)
                if term.label == antecedent.term
            )
            antecedent_tokens.append(str(-term_index if antecedent.negated else term_index))
        output_tokens: list[str] = []
        if isinstance(system, MamdaniSystem):
            assert isinstance(rule, MamdaniRule)
            for mamdani_output in system.outputs:
                mamdani_relevant = [
                    mamdani_consequent
                    for mamdani_consequent in rule.consequents
                    if mamdani_consequent.variable == mamdani_output.name
                ]
                if not mamdani_relevant:
                    output_tokens.append("0")
                    continue
                mamdani_consequent = mamdani_relevant[0]
                term_index = next(
                    index
                    for index, term in enumerate(mamdani_output.terms, start=1)
                    if term.label == mamdani_consequent.term
                )
                weight = mamdani_consequent.weight
                output_tokens.append(f"{term_index} ({_fmt(weight)})")
        else:
            assert isinstance(rule, TskRule)
            indices = tsk_indices[original_index - 1]
            for output_index, tsk_output in enumerate(system.outputs):
                term_index = indices[output_index]
                if term_index == 0:
                    output_tokens.append("0")
                    continue
                tsk_relevant = [
                    tsk_consequent
                    for tsk_consequent in rule.consequents
                    if tsk_consequent.variable == tsk_output.name
                ]
                weight = tsk_relevant[0].weight
                output_tokens.append(f"{term_index} ({_fmt(weight)})")
        lines.append(f"{' '.join(antecedent_tokens)}, {' '.join(output_tokens)} : 1")
    content = "\n".join(lines) + "\n"
    return ExchangeExport(
        format="fis",
        content=content,
        filename=f"{_slug(system.name)}.fis",
        media_type="text/plain",
        losses=tuple(losses),
    )


def _and_name(method: AndMethod) -> str:
    return "min" if method is AndMethod.MIN else "prod"


def export_system(
    system: MamdaniSystem | TskSystem,
    format_name: str,
) -> ExchangeExport:
    normalized = _format_check(format_name)
    if normalized == "json":
        return export_json(system)
    return export_fis(system)


def import_system(
    format_name: str,
    content: str,
    *,
    name: str | None = None,
) -> ExchangeImport:
    normalized = _format_check(format_name)
    if normalized == "json":
        return import_json(content, name=name)
    return import_fis(content, name=name)
