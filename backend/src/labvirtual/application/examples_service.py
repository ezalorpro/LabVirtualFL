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
    SimulationRecord,
)
from labvirtual.application.ports import Repository
from labvirtual.application.simulations import PlantRealizer


@dataclass(frozen=True)
class ExampleInstantiation:
    project: ProjectRecord
    plants: tuple[PlantRecord, ...]
    fuzzy_systems: tuple[FuzzySystemRecord, ...]
    controllers: tuple[ControllerRecord, ...]
    simulations: tuple[SimulationRecord, ...]


_PD_TERMS = ("NB", "NS", "Z", "PS", "PB")
_PD_RULE_TABLE = (
    ("NB", "NB", "NB", "NS", "Z"),
    ("NB", "NB", "NS", "Z", "PS"),
    ("NB", "NS", "Z", "PS", "PB"),
    ("NS", "Z", "PS", "PB", "PB"),
    ("Z", "PS", "PB", "PB", "PB"),
)


def _five_terms(universe_min: float, universe_max: float) -> list[dict[str, Any]]:
    """Cinco términos solapados con hombros en los extremos del universo."""

    span = universe_max - universe_min
    centers = [
        universe_min + span / 8.0,
        universe_min + span / 4.0,
        universe_min + span / 2.0,
        universe_min + 3.0 * span / 4.0,
        universe_min + 7.0 * span / 8.0,
    ]
    return [
        {
            "label": _PD_TERMS[0],
            "kind": "trapmf",
            "parameters": (
                universe_min,
                universe_min,
                centers[0],
                centers[1],
            ),
        },
        {
            "label": _PD_TERMS[1],
            "kind": "trimf",
            "parameters": (centers[0], centers[1], centers[2]),
        },
        {
            "label": _PD_TERMS[2],
            "kind": "trimf",
            "parameters": (centers[1], centers[2], centers[3]),
        },
        {
            "label": _PD_TERMS[3],
            "kind": "trimf",
            "parameters": (centers[2], centers[3], centers[4]),
        },
        {
            "label": _PD_TERMS[4],
            "kind": "trapmf",
            "parameters": (
                centers[3],
                centers[4],
                universe_max,
                universe_max,
            ),
        },
    ]


def _mamdani_pd_rules() -> list[dict[str, Any]]:
    rules: list[dict[str, Any]] = []
    for error_index, error_term in enumerate(_PD_TERMS):
        for derivative_index, derivative_term in enumerate(_PD_TERMS):
            control_term = _PD_RULE_TABLE[error_index][derivative_index]
            rules.append(
                {
                    "label": (
                        f"Error {error_term} y derivada {derivative_term} → control {control_term}"
                    ),
                    "connector": "and",
                    "antecedents": [
                        {"variable": "error", "term": error_term},
                        {"variable": "d_error", "term": derivative_term},
                    ],
                    "consequents": [
                        {
                            "variable": "control",
                            "term": control_term,
                            "weight": 1.0,
                        }
                    ],
                }
            )
    return rules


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
    {
        "id": "mamdani-pd-advanced",
        "name": "Mamdani PD avanzado con superficie 3D",
        "description": (
            "Proyecto avanzado con una planta de segundo orden (nominal y con retardo), "
            "un sistema Mamdani de dos entradas (error y derivada) con 25 reglas, un "
            "controlador híbrido PID con derivada filtrada, integrador y saturación, un "
            "PID clásico de referencia y cuatro simulaciones listas para comparar. La "
            "superficie de control se "
            "puede explorar en 3D desde «Sistemas difusos»."
        ),
        "tags": ("Mamdani", "PID difuso", "superficie 3D", "simulaciones", "comparación"),
        "plants": (
            {
                "name": "Planta de segundo orden",
                "description": "Modelo continuo G(s) = 1/(s² + 1.4s + 1).",
                "representation": "transfer_function",
                "time_domain": "continuous",
                "numerator": (1.0,),
                "denominator": (1.0, 1.4, 1.0),
                "sample_time": None,
                "delay_samples": 0,
            },
            {
                "name": "Planta de segundo orden con retardo",
                "description": "Mismo modelo con un retardo de 0.2 s.",
                "representation": "transfer_function",
                "time_domain": "continuous",
                "numerator": (1.0,),
                "denominator": (1.0, 1.4, 1.0),
                "sample_time": None,
                "delay_samples": 0,
                "delay_seconds": 0.2,
            },
        ),
        "fuzzy_systems": (
            {
                "name": "Mamdani PD error-derivada",
                "description": (
                    "Cinco términos para el error y la derivada, con tabla de reglas "
                    "5×5 de tipo PD difuso y salida de control en [-4, 4]."
                ),
                "definition": {
                    "inference_type": "mamdani",
                    "config": {
                        "output_resolution": 501,
                        "out_of_range_policy": "clip",
                    },
                    "inputs": [
                        {
                            "name": "error",
                            "universe_min": -2.0,
                            "universe_max": 2.0,
                            "terms": _five_terms(-2.0, 2.0),
                        },
                        {
                            "name": "d_error",
                            "universe_min": -2.0,
                            "universe_max": 2.0,
                            "terms": _five_terms(-2.0, 2.0),
                        },
                    ],
                    "outputs": [
                        {
                            "name": "control",
                            "universe_min": -4.0,
                            "universe_max": 4.0,
                            "defuzz_method": "centroid",
                            "terms": _five_terms(-4.0, 4.0),
                        }
                    ],
                    "rules": _mamdani_pd_rules(),
                },
            },
        ),
        "controllers": (
            {
                "name": "Difuso PID con derivada, integrador y saturación",
                "description": (
                    "Bloques derivativo filtrado e integrador sobre el error, Mamdani "
                    "de dos entradas, suma de acciones y saturación a ±3."
                ),
                "kind": "hybrid",
                "definition": {
                    "blocks": [
                        {
                            "id": "derivada",
                            "type": "derivative",
                            "input": "error",
                            "gain": 1.0,
                            "filter_time_constant": 0.05,
                        },
                        {
                            "id": "fuzzy_pd",
                            "type": "fuzzy",
                            "fuzzy_system_name": "Mamdani PD error-derivada",
                            "input_map": {
                                "error": "error",
                                "d_error": "derivada",
                            },
                            "output_variable": "control",
                        },
                        {
                            "id": "integral",
                            "type": "integrator",
                            "input": "error",
                            "gain": 0.8,
                        },
                        {
                            "id": "suma",
                            "type": "sum",
                            "inputs": [
                                {"source": "fuzzy_pd", "weight": 1.0},
                                {"source": "integral", "weight": 1.0},
                            ],
                        },
                        {
                            "id": "saturacion",
                            "type": "saturation",
                            "input": "suma",
                            "minimum": -3.0,
                            "maximum": 3.0,
                        },
                    ],
                    "output": "saturacion",
                },
            },
            {
                "name": "PID de referencia",
                "description": "Controlador PID clásico con saturación, para comparar.",
                "kind": "pid",
                "definition": {
                    "kp": 2.0,
                    "ki": 0.6,
                    "kd": 1.0,
                    "output_min": -3.0,
                    "output_max": 3.0,
                },
            },
        ),
        "simulations": (
            {
                "name": "Difuso PID · escalón unitario",
                "plant_name": "Planta de segundo orden",
                "controller_name": "Difuso PID con derivada, integrador y saturación",
                "horizon": 5.0,
                "step": 0.025,
                "reference": {
                    "initial_value": 0.0,
                    "final_value": 1.0,
                    "step_time": 0.0,
                },
                "solver_options": {
                    "method": "RK45",
                    "rtol": 1e-6,
                    "atol": 1e-9,
                    "max_step": None,
                },
            },
            {
                "name": "PID de referencia · escalón unitario",
                "plant_name": "Planta de segundo orden",
                "controller_name": "PID de referencia",
                "horizon": 5.0,
                "step": 0.025,
                "reference": {
                    "initial_value": 0.0,
                    "final_value": 1.0,
                    "step_time": 0.0,
                },
                "solver_options": {
                    "method": "RK45",
                    "rtol": 1e-6,
                    "atol": 1e-9,
                    "max_step": None,
                },
            },
            {
                "name": "Difuso PID · planta con retardo",
                "plant_name": "Planta de segundo orden con retardo",
                "controller_name": "Difuso PID con derivada, integrador y saturación",
                "horizon": 6.0,
                "step": 0.025,
                "reference": {
                    "initial_value": 0.0,
                    "final_value": 1.0,
                    "step_time": 0.0,
                },
                "solver_options": {
                    "method": "RK45",
                    "rtol": 1e-6,
                    "atol": 1e-9,
                    "max_step": None,
                },
            },
            {
                "name": "Difuso PID · referencia en t = 1.5 s",
                "plant_name": "Planta de segundo orden",
                "controller_name": "Difuso PID con derivada, integrador y saturación",
                "horizon": 6.0,
                "step": 0.025,
                "reference": {
                    "initial_value": 0.0,
                    "final_value": 1.0,
                    "step_time": 1.5,
                },
                "solver_options": {
                    "method": "RK45",
                    "rtol": 1e-6,
                    "atol": 1e-9,
                    "max_step": None,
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
                "simulations": len(example.get("simulations", ())),
            },
        }
        for example in _EXAMPLES
    ]


def instantiate_example(
    repository: Repository,
    example_id: str,
    *,
    plant_realizer: PlantRealizer,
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
                delay_seconds=template.get("delay_seconds", 0.0),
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
        elif template["kind"] == "hybrid":
            blocks = definition.get("blocks")
            if isinstance(blocks, list):
                resolved_blocks: list[Any] = []
                for block in blocks:
                    if isinstance(block, dict):
                        resolved_block = dict(block)
                        fuzzy_name = resolved_block.pop("fuzzy_system_name", None)
                        if fuzzy_name is not None:
                            if fuzzy_name not in fuzzy_by_name:
                                raise NotFoundError(
                                    "El ejemplo referencia un sistema difuso inexistente: "
                                    f"{fuzzy_name}.",
                                    code="ejemplo_invalido",
                                )
                            resolved_block["fuzzy_system_id"] = fuzzy_by_name[fuzzy_name].id
                        resolved_blocks.append(resolved_block)
                    else:
                        resolved_blocks.append(block)
                definition["blocks"] = resolved_blocks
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
    simulations: list[SimulationRecord] = []
    plants_by_name = {record.name: record for record in plants}
    controllers_by_name = {record.name: record for record in controllers}
    for template in example.get("simulations", ()):
        plant = plants_by_name.get(template["plant_name"])
        controller = controllers_by_name.get(template["controller_name"])
        if plant is None or controller is None:
            raise NotFoundError(
                "El ejemplo referencia una planta o un controlador inexistente.",
                code="ejemplo_invalido",
            )
        simulations.append(
            services.create_simulation(
                repository,
                project_id=project.id,
                plant_id=plant.id,
                controller_id=controller.id,
                name=template["name"],
                horizon=float(template["horizon"]),
                step=float(template["step"]),
                reference=template["reference"],
                initial_state=template.get("initial_state", ()),
                solver_options=template.get("solver_options"),
                plant_realizer=plant_realizer,
                sensor=template.get("sensor"),
                actuator=template.get("actuator"),
            )
        )
    return ExampleInstantiation(
        project=project,
        plants=tuple(plants),
        fuzzy_systems=tuple(fuzzy_systems),
        controllers=tuple(controllers),
        simulations=tuple(simulations),
    )
