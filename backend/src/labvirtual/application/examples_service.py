"""Catálogo de proyectos de ejemplo propios del laboratorio."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from labvirtual.application import services
from labvirtual.application.errors import NotFoundError
from labvirtual.application.models import (
    ControllerRecord,
    FuzzySystemRecord,
    PlantRecord,
    ProjectRecord,
)
from labvirtual.application.ports import Repository


@dataclass(frozen=True)
class ExampleInstantiation:
    project: ProjectRecord
    plants: tuple[PlantRecord, ...]
    fuzzy_systems: tuple[FuzzySystemRecord, ...]
    controllers: tuple[ControllerRecord, ...]


_EXAMPLES: tuple[dict[str, Any], ...] = (
    {
        "id": "pid-first-order",
        "name": "PID para planta de primer orden",
        "description": (
            "Proyecto clásico con una planta continua 1/(s+1) y un PID para "
            "comparar seguimiento, sobreimpulso y esfuerzo de control."
        ),
        "tags": ("PID", "clásico", "primer orden"),
        "plants": (
            {
                "name": "Planta de primer orden",
                "description": "Modelo continuo G(s) = 1/(s+1).",
                "representation": "transfer_function",
                "time_domain": "continuous",
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "sample_time": None,
                "delay_samples": 0,
            },
        ),
        "fuzzy_systems": (),
        "controllers": (
            {
                "name": "PID de ejemplo",
                "description": "Ganancias iniciales para probar el lazo cerrado.",
                "kind": "pid",
                "definition": {
                    "kp": 1.0,
                    "ki": 0.5,
                    "kd": 0.1,
                    "output_min": -10.0,
                    "output_max": 10.0,
                },
            },
        ),
    },
    {
        "id": "mamdani-basic",
        "name": "Control Mamdani básico",
        "description": (
            "Proyecto con planta de primer orden, un sistema Mamdani de tres "
            "términos y un controlador difuso conectado a la señal de error."
        ),
        "tags": ("Mamdani", "difuso", "primer orden"),
        "plants": (
            {
                "name": "Planta de primer orden",
                "description": "Modelo continuo G(s) = 1/(s+1).",
                "representation": "transfer_function",
                "time_domain": "continuous",
                "numerator": (1.0,),
                "denominator": (1.0, 1.0),
                "sample_time": None,
                "delay_samples": 0,
            },
        ),
        "fuzzy_systems": (
            {
                "name": "Mamdani error-control",
                "description": "Tres términos simétricos para el error y la salida.",
                "definition": {
                    "inference_type": "mamdani",
                    "config": {"output_resolution": 501},
                    "inputs": [
                        {
                            "name": "error",
                            "universe_min": -10.0,
                            "universe_max": 10.0,
                            "terms": [
                                {
                                    "label": "negative",
                                    "kind": "trimf",
                                    "parameters": (-10.0, -10.0, 0.0),
                                },
                                {
                                    "label": "zero",
                                    "kind": "trimf",
                                    "parameters": (-5.0, 0.0, 5.0),
                                },
                                {
                                    "label": "positive",
                                    "kind": "trimf",
                                    "parameters": (0.0, 10.0, 10.0),
                                },
                            ],
                        }
                    ],
                    "outputs": [
                        {
                            "name": "control",
                            "universe_min": -10.0,
                            "universe_max": 10.0,
                            "defuzz_method": "centroid",
                            "terms": [
                                {
                                    "label": "negative",
                                    "kind": "trimf",
                                    "parameters": (-10.0, -10.0, 0.0),
                                },
                                {
                                    "label": "zero",
                                    "kind": "trimf",
                                    "parameters": (-5.0, 0.0, 5.0),
                                },
                                {
                                    "label": "positive",
                                    "kind": "trimf",
                                    "parameters": (0.0, 10.0, 10.0),
                                },
                            ],
                        }
                    ],
                    "rules": [
                        {
                            "label": "Error negativo",
                            "connector": "and",
                            "antecedents": [{"variable": "error", "term": "negative"}],
                            "consequents": [
                                {
                                    "variable": "control",
                                    "term": "negative",
                                    "weight": 1.0,
                                }
                            ],
                        },
                        {
                            "label": "Error nulo",
                            "connector": "and",
                            "antecedents": [{"variable": "error", "term": "zero"}],
                            "consequents": [
                                {
                                    "variable": "control",
                                    "term": "zero",
                                    "weight": 1.0,
                                }
                            ],
                        },
                        {
                            "label": "Error positivo",
                            "connector": "and",
                            "antecedents": [{"variable": "error", "term": "positive"}],
                            "consequents": [
                                {
                                    "variable": "control",
                                    "term": "positive",
                                    "weight": 1.0,
                                }
                            ],
                        },
                    ],
                },
            },
        ),
        "controllers": (
            {
                "name": "Controlador Mamdani",
                "description": "Conecta el error de la simulación con la entrada difusa.",
                "kind": "fuzzy",
                "fuzzy_system_name": "Mamdani error-control",
                "definition": {
                    "input_map": {"error": "error"},
                    "output_variable": "control",
                },
            },
        ),
    },
    {
        "id": "tsk-basic",
        "name": "Control TSK básico",
        "description": (
            "Proyecto con planta de segundo orden y un sistema TSK lineal de una "
            "entrada y una salida para practicar el promedio ponderado."
        ),
        "tags": ("TSK", "difuso", "segundo orden"),
        "plants": (
            {
                "name": "Planta de segundo orden",
                "description": "Modelo continuo G(s) = 1/(s²+1.5s+1).",
                "representation": "transfer_function",
                "time_domain": "continuous",
                "numerator": (1.0,),
                "denominator": (1.0, 1.5, 1.0),
                "sample_time": None,
                "delay_samples": 0,
            },
        ),
        "fuzzy_systems": (
            {
                "name": "TSK ganancia proporcional",
                "description": "Consecuente lineal control = 2·error.",
                "definition": {
                    "inference_type": "tsk",
                    "inputs": [
                        {
                            "name": "error",
                            "universe_min": -10.0,
                            "universe_max": 10.0,
                            "terms": [
                                {
                                    "label": "all",
                                    "kind": "trapmf",
                                    "parameters": (-10.0, -5.0, 5.0, 10.0),
                                }
                            ],
                        }
                    ],
                    "outputs": [
                        {
                            "name": "control",
                            "universe_min": -100.0,
                            "universe_max": 100.0,
                        }
                    ],
                    "rules": [
                        {
                            "label": "Proporcional lineal",
                            "connector": "and",
                            "antecedents": [{"variable": "error", "term": "all"}],
                            "consequents": [
                                {
                                    "variable": "control",
                                    "kind": "linear",
                                    "constant": 0.0,
                                    "coefficients": {"error": 2.0},
                                    "weight": 1.0,
                                }
                            ],
                        }
                    ],
                },
            },
        ),
        "controllers": (
            {
                "name": "Controlador TSK",
                "description": "Conecta el error con la entrada del sistema TSK.",
                "kind": "fuzzy",
                "fuzzy_system_name": "TSK ganancia proporcional",
                "definition": {
                    "input_map": {"error": "error"},
                    "output_variable": "control",
                },
            },
        ),
    },
)


def _example_or_missing(example_id: str) -> dict[str, Any]:
    for example in _EXAMPLES:
        if example["id"] == example_id:
            return example
    raise NotFoundError(
        f"Ejemplo no encontrado: {example_id}.",
        code="ejemplo_no_encontrado",
    )


def list_examples() -> list[dict[str, Any]]:
    return [
        {
            "id": example["id"],
            "name": example["name"],
            "description": example["description"],
            "tags": list(example["tags"]),
            "resource_counts": {
                "plants": len(example["plants"]),
                "fuzzy_systems": len(example["fuzzy_systems"]),
                "controllers": len(example["controllers"]),
            },
        }
        for example in _EXAMPLES
    ]


def instantiate_example(
    repository: Repository,
    example_id: str,
    *,
    name: str | None = None,
) -> ExampleInstantiation:
    example = _example_or_missing(example_id)
    project = services.create_project(
        repository,
        name=name.strip() if name and name.strip() else example["name"],
        description=example["description"],
    )
    plants: list[PlantRecord] = []
    for template in example["plants"]:
        plants.append(
            services.create_plant(
                repository,
                project_id=project.id,
                name=template["name"],
                description=template.get("description"),
                representation=template["representation"],
                time_domain=template["time_domain"],
                numerator=template["numerator"],
                denominator=template["denominator"],
                sample_time=template["sample_time"],
                delay_samples=template["delay_samples"],
            )
        )
    fuzzy_systems: list[FuzzySystemRecord] = []
    fuzzy_by_name: dict[str, FuzzySystemRecord] = {}
    for template in example["fuzzy_systems"]:
        record = services.create_fuzzy_system(
            repository,
            project_id=project.id,
            name=template["name"],
            description=template.get("description"),
            definition=template["definition"],
        )
        fuzzy_systems.append(record)
        fuzzy_by_name[record.name] = record
    controllers: list[ControllerRecord] = []
    for template in example["controllers"]:
        definition = dict(template["definition"])
        if template["kind"] == "fuzzy":
            fuzzy_name = template["fuzzy_system_name"]
            if fuzzy_name not in fuzzy_by_name:
                raise NotFoundError(
                    f"El ejemplo referencia un sistema difuso inexistente: {fuzzy_name}.",
                    code="ejemplo_invalido",
                )
            definition["fuzzy_system_id"] = fuzzy_by_name[fuzzy_name].id
        controllers.append(
            services.create_controller(
                repository,
                project_id=project.id,
                name=template["name"],
                description=template.get("description"),
                kind=template["kind"],
                definition=definition,
            )
        )
    return ExampleInstantiation(
        project=project,
        plants=tuple(plants),
        fuzzy_systems=tuple(fuzzy_systems),
        controllers=tuple(controllers),
    )
