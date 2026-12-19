import { useEffect, useMemo, useState } from "react";
import {
  ApiError,
  api,
  downloadJson,
  type ComparisonResponse,
  type Simulation,
} from "../api";
import { useResultFocus } from "../hooks/useResultFocus";
import { EmptyState, LoadingState } from "./Feedback";
import SimplePlot, { type PlotSeries } from "./SimplePlot";

type Props = {
  projectId: string;
  simulations: Simulation[];
};

const COLORS = ["#1f5f99", "#8a4b08", "#2f7d32", "#8e3b8e"];
const SIGNALS = [
  { value: "output", label: "Salida" },
  { value: "control", label: "Control" },
  { value: "applied_control", label: "Control aplicado" },
  { value: "reference", label: "Referencia" },
] as const;

type SignalKey = (typeof SIGNALS)[number]["value"];

const METRIC_LABELS: Record<string, string> = {
  iae: "IAE (Error absoluto integral)",
  ise: "ISE (Error cuadrático integral)",
  itae: "ITAE (Error absoluto × tiempo)",
  max_abs_error: "Error absoluto máximo",
  final_output: "Salida final",
  steady_state_error: "Error en estado estacionario",
  control_tv: "Variación total del control (TV)",
  overshoot_percent: "Sobreimpulso (%)",
  peak_time: "Tiempo de pico (s)",
  rise_time: "Tiempo de subida 10–90 % (s)",
  settling_time_2pct: "Tiempo de establecimiento 2 % (s)",
};

const LOWER_IS_BETTER_METRICS = new Set([
  "iae",
  "ise",
  "itae",
  "max_abs_error",
  "steady_state_error",
  "control_tv",
  "overshoot_percent",
  "rise_time",
  "settling_time_2pct",
]);

function formatValue(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(6);
}

function sampledIndices(length: number, count = 6): number[] {
  if (length <= 0) {
    return [];
  }
  const indices = new Set<number>();
  for (let step = 0; step < count; step += 1) {
    indices.add(Math.round((step * (length - 1)) / Math.max(count - 1, 1)));
  }
  return [...indices].sort((first, second) => first - second);
}

export default function ComparisonPanel({ projectId, simulations }: Props) {
  const finished = useMemo(
    () => simulations.filter((simulation) => simulation.status === "succeeded"),
    [simulations],
  );
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [result, setResult] = useState<ComparisonResponse | null>(null);
  const [signal, setSignal] = useState<SignalKey>("output");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { ref: resultFocusRef, focusResult } = useResultFocus<HTMLDivElement>();

  useEffect(() => {
    setResult(null);
    setError(null);
    setMessage(null);
  }, [projectId]);

  useEffect(() => {
    setSelectedIds((current) => {
      const valid = current.filter((id) => finished.some((item) => item.id === id));
      if (valid.length > 0) {
        return valid;
      }
      return finished.slice(0, 2).map((item) => item.id);
    });
  }, [finished]);

  function toggle(id: string) {
    setSelectedIds((current) => {
      if (current.includes(id)) {
        return current.filter((item) => item !== id);
      }
      if (current.length >= 4) {
        return current;
      }
      return [...current, id];
    });
  }

  async function compare() {
    setError(null);
    setMessage(null);
    setResult(null);
    if (selectedIds.length < 2 || selectedIds.length > 4) {
      setError("Selecciona entre dos y cuatro simulaciones terminadas para comparar.");
      return;
    }
    setBusy(true);
    try {
      setResult(await api.compareSimulations(projectId, selectedIds));
      focusResult();
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function exportComparison(format: "json" | "csv") {
    setError(null);
    setMessage(null);
    if (selectedIds.length < 2 || selectedIds.length > 4) {
      setError("Selecciona entre dos y cuatro simulaciones para exportar la comparación.");
      return;
    }
    try {
      const filename = await downloadJson(
        `/api/v1/projects/${projectId}/comparisons?download=true&format=${format}`,
        { simulation_ids: selectedIds },
      );
      setMessage(`Archivo exportado: ${filename}.`);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo exportar la comparación.",
      );
    }
  }

  const signalLabel = SIGNALS.find((item) => item.value === signal)?.label ?? signal;
  const plotSeries: PlotSeries[] = useMemo(() => {
    if (!result) {
      return [];
    }
    const series: PlotSeries[] = result.simulations.map((simulation, index) => ({
      label: simulation.name || simulation.id.slice(0, 8),
      values: simulation.series[signal] ?? [],
      xValues: simulation.series.time,
      color: COLORS[index % COLORS.length],
      dashed: index % 2 === 1,
    }));
    const first = result.simulations[0];
    if (first && signal !== "reference") {
      series.push({
        label: "Referencia",
        values: first.series.reference,
        xValues: first.series.time,
        color: "#55606b",
        dashed: true,
      });
    }
    return series;
  }, [result, signal]);

  const plotRows = useMemo(() => {
    if (!result) {
      return [];
    }
    const rows: (string | number)[][] = [];
    for (const simulation of result.simulations) {
      const times = simulation.series.time;
      const values = simulation.series[signal] ?? [];
      for (const index of sampledIndices(times.length, 4)) {
        rows.push([
          simulation.name || simulation.id.slice(0, 8),
          formatValue(times[index]),
          formatValue(values[index]),
        ]);
      }
    }
    return rows;
  }, [result, signal]);

  return (
    <section aria-labelledby="comparison-title" className="panel">
      <p className="eyebrow">Análisis comparativo</p>
      <h2 id="comparison-title">Comparación de ejecuciones</h2>
      <p>
        Compara métricas, configuración, series y número de muestras de dos a cuatro
        simulaciones terminadas del proyecto, con superposición gráfica y exportación
        conjunta.
      </p>
      {finished.length < 2 ? (
        <EmptyState title="Se necesitan al menos dos simulaciones terminadas">
          Ejecuta dos o más simulaciones en la sección «Simulaciones» y vuelve aquí para
          superponer sus señales y comparar sus métricas.
        </EmptyState>
      ) : (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void compare();
          }}
          className="stack-form"
          aria-labelledby="comparison-title"
          aria-busy={busy}
        >
          <fieldset>
            <legend>Simulaciones a comparar (2 a 4)</legend>
            {finished.map((simulation) => (
              <label key={simulation.id} className="checkbox-label">
                <input
                  type="checkbox"
                  checked={selectedIds.includes(simulation.id)}
                  disabled={
                    !selectedIds.includes(simulation.id) && selectedIds.length >= 4
                  }
                  onChange={() => toggle(simulation.id)}
                />{" "}
                {simulation.name || simulation.id.slice(0, 8)} ({simulation.engine_version})
              </label>
            ))}
          </fieldset>
          <div className="button-row">
            <button type="submit" disabled={busy}>
              {busy ? "Comparando…" : "Comparar seleccionadas"}
            </button>
            <button type="button" onClick={() => void exportComparison("json")}>
              Exportar comparación JSON
            </button>
            <button type="button" onClick={() => void exportComparison("csv")}>
              Exportar comparación CSV
            </button>
          </div>
        </form>
      )}
      {busy && <LoadingState label="Comparando ejecuciones…" compact />}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="hint">
          {message}
        </p>
      )}
      {result && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado de la comparación"
          aria-live="polite"
        >
          <h3>Resultado de la comparación</h3>
          <label htmlFor="comparison-signal">Señal superpuesta</label>
          <select
            id="comparison-signal"
            value={signal}
            onChange={(event) => setSignal(event.target.value as SignalKey)}
          >
            {SIGNALS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
          <SimplePlot
            title={`Superposición de ${signalLabel.toLowerCase()}`}
            description={`Curvas de ${signalLabel.toLowerCase()} de las simulaciones comparadas, cada una con su tiempo y patrón.`}
            xValues={result.simulations[0]?.series.time ?? []}
            xLabel="Tiempo (s)"
            yLabel={signalLabel}
            series={plotSeries}
            tableCaption="Muestras superpuestas por simulación"
            tableHeaders={["Simulación", "Tiempo (s)", signalLabel]}
            tableRows={plotRows}
          />
          <div
            className="table-wrap"
            role="region"
            aria-labelledby="comparison-config-caption"
            tabIndex={0}
          >
            <table>
              <caption id="comparison-config-caption">
                Configuración y métricas por simulación
              </caption>
              <thead>
                <tr>
                  <th scope="col">Campo</th>
                  {result.simulations.map((simulation) => (
                    <th key={simulation.id} scope="col">
                      {simulation.name || simulation.id.slice(0, 8)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">Motor</th>
                  {result.simulations.map((simulation) => (
                    <td key={simulation.id}>{simulation.engine_version}</td>
                  ))}
                </tr>
                <tr>
                  <th scope="row">Controlador</th>
                  {result.simulations.map((simulation) => (
                    <td key={simulation.id}>
                      {simulation.controller_kind ?? "—"}
                      {simulation.inference_type
                        ? ` (${simulation.inference_type})`
                        : ""}
                    </td>
                  ))}
                </tr>
                <tr>
                  <th scope="row">Muestras</th>
                  {result.simulations.map((simulation) => (
                    <td key={simulation.id}>{simulation.sample_count}</td>
                  ))}
                </tr>
                {result.metrics.map((metric) => {
                  let bestValue: number | null = null;
                  if (LOWER_IS_BETTER_METRICS.has(metric)) {
                    for (const sim of result.simulations) {
                      const raw = sim.metrics[metric];
                      if (typeof raw === "number" && Number.isFinite(raw)) {
                        const score = metric === "steady_state_error" ? Math.abs(raw) : raw;
                        if (bestValue === null || score < bestValue) {
                          bestValue = score;
                        }
                      }
                    }
                  }
                  return (
                    <tr key={metric}>
                      <th scope="row">{METRIC_LABELS[metric] ?? metric}</th>
                      {result.simulations.map((simulation) => {
                        const raw = simulation.metrics[metric];
                        const score =
                          typeof raw === "number" && Number.isFinite(raw)
                            ? metric === "steady_state_error"
                              ? Math.abs(raw)
                              : raw
                            : null;
                        const isBest =
                          bestValue !== null &&
                          score !== null &&
                          Math.abs(score - bestValue) <= 1e-12;
                        return (
                          <td
                            key={simulation.id}
                            className={isBest ? "metric-best mono-cell" : "mono-cell"}
                            title={isBest ? "Mejor valor en esta métrica" : undefined}
                          >
                            {formatValue(raw)}
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
