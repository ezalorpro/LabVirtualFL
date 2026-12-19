"""Generación de informes técnicos reproducibles del proyecto en Markdown."""

from __future__ import annotations

import re

from labvirtual.application import services
from labvirtual.application.ports import Repository


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-")
    return cleaned or "proyecto"


def _fmt_poly(coeffs: list[float] | None, variable: str) -> str:
    if not coeffs:
        return "0"
    degree = len(coeffs) - 1
    terms: list[str] = []
    for index, raw in enumerate(coeffs):
        power = degree - index
        if abs(raw) < 1e-12:
            continue
        if power == 0:
            terms.append(f"{raw:g}")
        elif power == 1:
            terms.append(f"{raw:g}·{variable}")
        else:
            terms.append(f"{raw:g}·{variable}^{power}")
    return " + ".join(terms) if terms else "0"


def render_project_markdown_report(repository: Repository, project_id: str) -> tuple[str, str]:
    """Compila un informe Markdown reproducible con plantas, difusos, control y métricas."""

    project = services.get_project(repository, project_id)
    plants = services.list_plants(repository, project_id)
    fuzzy_systems = services.list_fuzzy_systems(repository, project_id)
    controllers = services.list_controllers(repository, project_id)
    simulations = services.list_simulations(repository, project_id)

    lines: list[str] = [
        f"# Informe técnico · {project.name}",
        "",
        f"- **Proyecto ID:** `{project.id}`",
        f"- **Descripción:** {project.description or 'Sin descripción.'}",
        f"- **Plantas:** {len(plants)}",
        f"- **Sistemas difusos:** {len(fuzzy_systems)}",
        f"- **Controladores:** {len(controllers)}",
        f"- **Simulaciones:** {len(simulations)}",
        "",
        "## 1. Plantas",
        "",
    ]

    if not plants:
        lines.append("_Sin plantas registradas en el proyecto._")
        lines.append("")
    else:
        lines.extend(
            [
                "| Nombre | Representación | Dominio | Modelo / Detalle | Retardo |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for plant in plants:
            defn = plant.definition
            if plant.representation == "state_space":
                a_mat = defn.get("a") or []
                model_text = f"Espacio de estados ({len(a_mat)} estado(s))"
            else:
                var = "z" if plant.time_domain == "discrete" else "s"
                num = _fmt_poly(defn.get("numerator"), var)
                den = _fmt_poly(defn.get("denominator"), var)
                model_text = f"({num}) / ({den})"
            if plant.time_domain == "discrete":
                delay_text = f"{plant.delay} muestras"
            else:
                delay_text = f"{defn.get('delay_seconds', 0.0)} s"
            lines.append(
                f"| {plant.name} | `{plant.representation}` | `{plant.time_domain}` | "
                f"`{model_text}` | {delay_text} |"
            )
        lines.append("")

    lines.extend(["## 2. Sistemas difusos", ""])
    if not fuzzy_systems:
        lines.append("_Sin sistemas difusos registrados._")
        lines.append("")
    else:
        for summary in fuzzy_systems:
            full = services.get_fuzzy_system(repository, summary.id)
            system = full.system
            lines.append(f"### {full.name} (`{full.inference_type}`)")
            lines.append("")
            if system is not None:
                in_names = ", ".join(f"`{item.name}`" for item in system.inputs)
                out_names = ", ".join(f"`{item.name}`" for item in system.outputs)
                lines.append(f"- **Entradas:** {in_names}")
                lines.append(f"- **Salidas:** {out_names}")
                lines.append(f"- **Reglas:** {len(system.rules)}")
                lines.append(f"- **Versión de definición:** `{full.definition_version}`")
            lines.append("")

    lines.extend(["## 3. Controladores", ""])
    if not controllers:
        lines.append("_Sin controladores registrados._")
        lines.append("")
    else:
        lines.extend(
            [
                "| Nombre | Tipo | Detalle |",
                "| --- | --- | --- |",
            ]
        )
        for controller in controllers:
            defn = controller.definition
            if controller.kind == "pid":
                detail = f"Kp={defn.get('kp', 0)}, Ki={defn.get('ki', 0)}, Kd={defn.get('kd', 0)}"
            elif controller.kind == "fuzzy":
                detail = f"output={defn.get('output_variable', '—')}"
            else:
                blocks = defn.get("blocks")
                count = len(blocks) if isinstance(blocks, list) else 0
                detail = f"{count} bloque(s) interno(s)"
            lines.append(f"| {controller.name} | `{controller.kind}` | {detail} |")
        lines.append("")

    lines.extend(["## 4. Simulaciones completadas", ""])
    succeeded = [sim for sim in simulations if sim.status == "succeeded"]
    if not succeeded:
        lines.append("_Todavía no hay simulaciones completadas._")
        lines.append("")
    else:
        metric_keys = [
            "overshoot_percent",
            "rise_time",
            "settling_time_2pct",
            "steady_state_error",
            "iae",
            "ise",
            "itae",
            "control_tv",
        ]
        header = (
            "| Simulación | Motor | Mp (%) | tr (s) | ts 2% (s) | e_ss | IAE | ISE | ITAE | TV |"
        )
        lines.extend(
            [
                header,
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for sim in succeeded:
            record, _artifacts = repository.get_simulation_result(sim.id)
            raw_metrics = record.summary.get("metrics") if record is not None else None
            metrics = raw_metrics if isinstance(raw_metrics, dict) else {}
            cells: list[str] = []
            for key in metric_keys:
                val = metrics.get(key)
                if isinstance(val, (int, float)):
                    cells.append(f"{float(val):.4f}")
                else:
                    cells.append("—")
            name = sim.name or sim.id[:8]
            lines.append(f"| {name} | `{sim.engine_version}` | " + " | ".join(cells) + " |")
        lines.append("")

    filename = f"informe-{_slugify(project.name)}.md"
    return filename, "\n".join(lines)
