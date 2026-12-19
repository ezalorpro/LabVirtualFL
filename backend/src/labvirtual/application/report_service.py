"""Generación de informes técnicos reproducibles del proyecto en Markdown."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from labvirtual.application import analysis_runs, services
from labvirtual.application.ports import Repository


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-")
    return cleaned or "proyecto"


def _escape_md(value: str) -> str:
    collapsed = re.sub(r"[\r\n]+", " ", value).strip()
    return collapsed.replace("|", r"\|")


def _fmt_num(value: object, digits: int = 4) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "—"
    return f"{float(value):.{digits}f}"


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


def _summarize_parameters(parameters: Mapping[str, Any]) -> str:
    excluded = {"csv", "time", "response", "initial_state"}
    parts: list[str] = []
    for key, value in parameters.items():
        if key in excluded or value is None:
            continue
        if isinstance(value, (bool, int, float, str)):
            parts.append(f"{key}={_escape_md(str(value))}")
        elif isinstance(value, list) and len(value) <= 6:
            joined = ",".join(str(item) for item in value)
            parts.append(f"{key}=[{_escape_md(joined)}]")
        elif isinstance(value, dict):
            nested = ", ".join(
                f"{sub_key}={_escape_md(str(sub_val))}"
                for sub_key, sub_val in value.items()
                if sub_val is not None and isinstance(sub_val, (int, float, str, bool))
            )
            if nested:
                parts.append(f"{key}=({nested})")
    return ", ".join(parts) if parts else "—"


def _summarize_analysis(kind: str, result: Mapping[str, Any]) -> str:
    if kind == "margins":
        gm = _fmt_num(result.get("gain_margin_db"), 3)
        pm = _fmt_num(result.get("phase_margin_degrees"), 3)
        return f"GM={gm} dB, PM={pm}°"
    if kind == "tuning":
        gains = result.get("gains")
        if isinstance(gains, Mapping):
            kp = _fmt_num(gains.get("kp"))
            ki = _fmt_num(gains.get("ki"))
            kd = _fmt_num(gains.get("kd"))
            return f"Kp={kp}, Ki={ki}, Kd={kd}"
        return "—"
    if kind == "closed_loop":
        ms = _fmt_num(result.get("ms_peak"))
        mt = _fmt_num(result.get("mt_peak"))
        return f"Ms={ms}, Mt={mt}"
    if kind == "parametric_sweep":
        param = _escape_md(str(result.get("parameter", "—")))
        values = result.get("values")
        if isinstance(values, list):
            return f"{param}=[{', '.join(str(val) for val in values)}]"
        return f"{param}"
    if kind == "frequency":
        freqs = result.get("frequencies")
        if isinstance(freqs, list) and freqs:
            return f"{len(freqs)} pts ({_fmt_num(freqs[0], 3)}–{_fmt_num(freqs[-1], 3)} rad/s)"
        return "—"
    if kind == "poles_zeros":
        poles = result.get("poles")
        zeros = result.get("zeros")
        p_count = len(poles) if isinstance(poles, list) else 0
        z_count = len(zeros) if isinstance(zeros, list) else 0
        return f"{p_count} polos, {z_count} ceros"
    if kind == "root_locus":
        gains_list = result.get("gains")
        zeros = result.get("zeros")
        g_count = len(gains_list) if isinstance(gains_list, list) else 0
        z_count = len(zeros) if isinstance(zeros, list) else 0
        return f"{g_count} ganancias, {z_count} ceros"
    metrics = result.get("metrics")
    if isinstance(metrics, Mapping):
        mp = _fmt_num(metrics.get("overshoot_percent"), 2)
        ts = _fmt_num(metrics.get("settling_time_2pct"), 3)
        iae = _fmt_num(metrics.get("iae"))
        return f"Mp={mp}%, ts={ts} s, IAE={iae}"
    return "—"


def render_project_markdown_report(repository: Repository, project_id: str) -> tuple[str, str]:
    """Compila un informe Markdown reproducible con plantas, difusos, control y métricas."""

    project = services.get_project(repository, project_id)
    plants = services.list_plants(repository, project_id)
    fuzzy_systems = services.list_fuzzy_systems(repository, project_id)
    controllers = services.list_controllers(repository, project_id)
    simulations = services.list_simulations(repository, project_id)
    saved_analyses = sorted(
        analysis_runs.list_analysis_runs(repository, project_id),
        key=lambda item: (item.created_at, item.id),
    )

    lines: list[str] = [
        f"# Informe técnico · {_escape_md(project.name)}",
        "",
        f"- **Proyecto ID:** `{project.id}`",
        f"- **Descripción:** {_escape_md(project.description or 'Sin descripción.')}",
        f"- **Plantas:** {len(plants)}",
        f"- **Sistemas difusos:** {len(fuzzy_systems)}",
        f"- **Controladores:** {len(controllers)}",
        f"- **Simulaciones:** {len(simulations)}",
        f"- **Análisis guardados:** {len(saved_analyses)}",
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
                f"| {_escape_md(plant.name)} | `{plant.representation}` | `{plant.time_domain}` | "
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
            lines.append(f"### {_escape_md(full.name)} (`{full.inference_type}`)")
            lines.append("")
            if system is not None:
                in_names = ", ".join(f"`{_escape_md(item.name)}`" for item in system.inputs)
                out_names = ", ".join(f"`{_escape_md(item.name)}`" for item in system.outputs)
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
                detail = f"output={_escape_md(str(defn.get('output_variable', '—')))}"
            else:
                blocks = defn.get("blocks")
                count = len(blocks) if isinstance(blocks, list) else 0
                detail = f"{count} bloque(s) interno(s)"
            lines.append(f"| {_escape_md(controller.name)} | `{controller.kind}` | {detail} |")
        lines.append("")

    lines.extend(["## 4. Simulaciones completadas", ""])
    succeeded = [sim for sim in simulations if sim.status == "succeeded"]
    if not succeeded:
        lines.append("_Todavía no hay simulaciones completadas._")
        lines.append("")
    else:
        metric_keys = [
            "overshoot_percent",
            "peak_time",
            "rise_time",
            "settling_time_2pct",
            "steady_state_error",
            "iae",
            "ise",
            "itae",
            "control_tv",
        ]
        header = (
            "| Simulación | Motor | Mp (%) | tp (s) | tr (s) | ts 2% (s) "
            "| e_ss | IAE | ISE | ITAE | TV |"
        )
        lines.extend(
            [
                header,
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for sim in succeeded:
            record, _artifacts = repository.get_simulation_result(sim.id)
            raw_metrics = record.summary.get("metrics") if record is not None else None
            metrics = raw_metrics if isinstance(raw_metrics, dict) else {}
            cells = [_fmt_num(metrics.get(key)) for key in metric_keys]
            name = _escape_md(sim.name or sim.id[:8])
            lines.append(f"| {name} | `{sim.engine_version}` | " + " | ".join(cells) + " |")
        lines.append("")

    lines.extend(["## 5. Análisis y sintonizaciones guardados", ""])
    if not saved_analyses:
        lines.append("_Todavía no hay análisis guardados._")
        lines.append("")
    else:
        lines.extend(
            [
                "| Nombre | Tipo | Motor | Fecha | Parámetros | Resumen | Artefacto |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in saved_analyses:
            display_name = _escape_md(item.name or item.kind)
            created_text = item.created_at.isoformat(timespec="seconds")
            params_text = _summarize_parameters(item.parameters)
            summary_text = _summarize_analysis(item.kind, item.result)
            if item.artifact_sha256:
                size = item.artifact_size_bytes if item.artifact_size_bytes is not None else 0
                artifact_text = f"`{item.id[:8]}` / `{item.artifact_sha256[:12]}` ({size} B)"
            else:
                artifact_text = "—"
            lines.append(
                f"| {display_name} | `{item.kind}` | `{item.engine_version}` | "
                f"{created_text} | {params_text} | {summary_text} | {artifact_text} |"
            )
        lines.append("")

    filename = f"informe-{_slugify(project.name)}.md"
    return filename, "\n".join(lines)
