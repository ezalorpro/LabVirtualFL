"""Constructores reutilizables para las pruebas de dominio."""

from __future__ import annotations

from collections.abc import Iterable

from labvirtual.domain.fuzzy import (
    Antecedent,
    DefuzzMethod,
    InputVariable,
    MamdaniConsequent,
    MamdaniOutputVariable,
    MamdaniRule,
    MembershipKind,
    Term,
    TskConsequent,
    TskOutputVariable,
    TskRule,
)


def triangular(
    label: str,
    a: float,
    b: float,
    c: float,
) -> Term:
    return Term(label=label, kind=MembershipKind.TRIANGULAR, parameters=(a, b, c))


def input_variable(
    name: str,
    low: float,
    high: float,
    terms: Iterable[Term],
) -> InputVariable:
    return InputVariable(
        name=name,
        universe_min=low,
        universe_max=high,
        terms=tuple(terms),
    )


def mamdani_output(
    name: str,
    low: float,
    high: float,
    terms: Iterable[Term],
    method: DefuzzMethod = DefuzzMethod.CENTROID,
) -> MamdaniOutputVariable:
    return MamdaniOutputVariable(
        name=name,
        universe_min=low,
        universe_max=high,
        terms=tuple(terms),
        defuzz_method=method,
    )


def tsk_output(name: str, low: float, high: float) -> TskOutputVariable:
    return TskOutputVariable(name=name, universe_min=low, universe_max=high)


def and_rule(
    variable: str,
    term: str,
    output: str,
    output_term: str,
    *,
    weight: float = 1.0,
) -> MamdaniRule:
    return MamdaniRule(
        antecedents=(antecedent(variable, term),),
        consequents=(MamdaniConsequent(variable=output, term=output_term, weight=weight),),
    )


def tsk_rule(
    variable: str,
    term: str,
    output: str,
    consequent: TskConsequent,
) -> TskRule:
    return TskRule(
        antecedents=(antecedent(variable, term),),
        consequents=(consequent,),
    )


def antecedent(variable: str, term: str, *, negated: bool = False) -> Antecedent:
    return Antecedent(variable=variable, term=term, negated=negated)
