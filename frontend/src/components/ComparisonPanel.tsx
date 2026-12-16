import { useEffect, useMemo, useState } from "react";
import { ApiError, api, type ComparisonResponse, type Simulation } from "../api";

type Props = {
  projectId: string;
  simulations: Simulation[];
};

function formatValue(value: number | undefined): string {
  if (value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(6);
}

export default function ComparisonPanel({ projectId, simulations }: Props) {
  const finished = useMemo(
    () => simulations.filter((simulation) => simulation.status === "succeeded"),
    [simulations],
  );
  const [firstId, setFirstId] = useState("");
  const [secondId, setSecondId] = useState("");
  const [result, setResult] = useState<ComparisonResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!finished.some((item) => item.id === firstId)) {
      setFirstId(finished[0]?.id ?? "");
    }
    if (!finished.some((item) => item.id === secondId)) {
      setSecondId(finished[1]?.id ?? finished[0]?.id ?? "");
    }
  }, [finished, firstId, secondId]);

  async function compare() {
    setError(null);
    setResult(null);
    if (!firstId || !secondId) {
      setError("Selecciona dos simulaciones terminadas para comparar.");
      return;
    }
    if (firstId === secondId) {
      setError("Selecciona dos simulaciones distintas.");
      return;
    }
    setBusy(true);
    try {
      setResult(await api.compareSimulations(projectId, [firstId, secondId]));
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="comparison-title" className="panel">
      <h2 id="comparison-title">Comparación de ejecuciones</h2>
      <p>
        Compara métricas, configuración y número de muestras de dos simulaciones
        terminadas del proyecto. La superposición gráfica quedará en la cobertura de UI
        posterior.
      </p>
      {finished.length < 2 ? (
        <p className="hint">
          Se necesitan al menos dos simulaciones terminadas para comparar.
        </p>
      ) : (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void compare();
          }}
          className="grid-form"
          aria-labelledby="comparison-title"
        >
          <label htmlFor="comparison-first">Simulación A</label>
          <select
            id="comparison-first"
            value={firstId}
            onChange={(event) => setFirstId(event.target.value)}
          >
            {finished.map((simulation) => (
              <option key={simulation.id} value={simulation.id}>
                {simulation.name || simulation.id.slice(0, 8)} ({simulation.engine_version})
              </option>
            ))}
          </select>
          <label htmlFor="comparison-second">Simulación B</label>
          <select
            id="comparison-second"
            value={secondId}
            onChange={(event) => setSecondId(event.target.value)}
          >
            {finished.map((simulation) => (
              <option key={simulation.id} value={simulation.id}>
                {simulation.name || simulation.id.slice(0, 8)} ({simulation.engine_version})
              </option>
            ))}
          </select>
          <div className="button-row">
            <button type="submit" disabled={busy}>
              {busy ? "Comparando…" : "Comparar seleccionadas"}
            </button>
          </div>
        </form>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {result && (
        <div className="result-box" aria-live="polite">
          <h3>Resultado de la comparación</h3>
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
                {result.metrics.map((metric) => (
                  <tr key={metric}>
                    <th scope="row">{metric}</th>
                    {result.simulations.map((simulation) => (
                      <td key={simulation.id}>
                        {formatValue(simulation.metrics[metric])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
