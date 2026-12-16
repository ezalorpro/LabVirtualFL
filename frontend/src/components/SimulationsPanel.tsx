import { useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  api,
  type Controller,
  type Plant,
  type Simulation,
  type SimulationResultResponse,
} from "../api";

type Props = {
  projectId: string;
  plants: Plant[];
  controllers: Controller[];
  simulations: Simulation[];
  onChanged: () => Promise<void>;
};

function parseState(value: string): number[] {
  const trimmed = value.trim();
  if (!trimmed) {
    return [];
  }
  const numbers = trimmed.split(/[,\s]+/).map(Number);
  if (numbers.some((item) => !Number.isFinite(item))) {
    throw new Error("El estado inicial debe contener números separados por comas.");
  }
  return numbers;
}

export default function SimulationsPanel({
  projectId,
  plants,
  controllers,
  simulations,
  onChanged,
}: Props) {
  const [plantId, setPlantId] = useState("");
  const [controllerId, setControllerId] = useState("");
  const [name, setName] = useState("Simulación");
  const [horizon, setHorizon] = useState("1");
  const [step, setStep] = useState("0.1");
  const [initialValue, setInitialValue] = useState("0");
  const [finalValue, setFinalValue] = useState("1");
  const [stepTime, setStepTime] = useState("0");
  const [initialState, setInitialState] = useState("");
  const [sensorEnabled, setSensorEnabled] = useState(false);
  const [sensorGain, setSensorGain] = useState("1");
  const [sensorBias, setSensorBias] = useState("0");
  const [sensorTau, setSensorTau] = useState("");
  const [sensorMin, setSensorMin] = useState("");
  const [sensorMax, setSensorMax] = useState("");
  const [actuatorEnabled, setActuatorEnabled] = useState(false);
  const [actuatorGain, setActuatorGain] = useState("1");
  const [actuatorBias, setActuatorBias] = useState("0");
  const [actuatorTau, setActuatorTau] = useState("");
  const [actuatorMin, setActuatorMin] = useState("");
  const [actuatorMax, setActuatorMax] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedId, setSelectedId] = useState("");
  const [detail, setDetail] = useState<Simulation | null>(null);
  const [result, setResult] = useState<SimulationResultResponse | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);

  useEffect(() => {
    if (!plantId && plants.length > 0) {
      setPlantId(plants[0].id);
    }
  }, [plantId, plants]);

  useEffect(() => {
    if (!controllerId && controllers.length > 0) {
      setControllerId(controllers[0].id);
    }
  }, [controllerId, controllers]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      setResult(null);
      return;
    }
    const listed = simulations.find((item) => item.id === selectedId);
    let active = true;
    setDetailError(null);
    void api
      .getSimulation(selectedId)
      .then((fetched) => {
        if (active) {
          setDetail(fetched);
        }
      })
      .catch((caught) => {
        if (active) {
          setDetailError(caught instanceof Error ? caught.message : "Error al consultar.");
        }
      });
    if (listed?.status === "succeeded") {
      void api
        .getSimulationResult(selectedId)
        .then((fetched) => {
          if (active) {
            setResult(fetched);
          }
        })
        .catch((caught) => {
          if (active) {
            setDetailError(caught instanceof Error ? caught.message : "Error al consultar.");
          }
        });
    } else {
      setResult(null);
    }
    return () => {
      active = false;
    };
  }, [selectedId, simulations]);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const conditioner = (
        enabled: boolean,
        gain: string,
        bias: string,
        tau: string,
        min: string,
        max: string,
      ) =>
        enabled
          ? {
              gain: Number(gain),
              bias: Number(bias),
              minimum: min.trim() === "" ? null : Number(min),
              maximum: max.trim() === "" ? null : Number(max),
              filter_time_constant: tau.trim() === "" ? null : Number(tau),
            }
          : null;
      const created = await api.createSimulation(projectId, {
        name,
        plant_id: plantId,
        controller_id: controllerId,
        horizon: Number(horizon),
        step: Number(step),
        reference: {
          initial_value: Number(initialValue),
          final_value: Number(finalValue),
          step_time: Number(stepTime),
        },
        initial_state: parseState(initialState),
        solver_options: {},
        sensor: conditioner(
          sensorEnabled,
          sensorGain,
          sensorBias,
          sensorTau,
          sensorMin,
          sensorMax,
        ),
        actuator: conditioner(
          actuatorEnabled,
          actuatorGain,
          actuatorBias,
          actuatorTau,
          actuatorMin,
          actuatorMax,
        ),
      });
      setSelectedId(created.id);
      await onChanged();
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  async function cancelSelected() {
    if (!selectedId) {
      return;
    }
    setError(null);
    try {
      await api.cancelSimulation(selectedId);
      await onChanged();
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    }
  }

  return (
    <section aria-labelledby="simulations-title" className="panel">
      <h2 id="simulations-title">Simulaciones</h2>
      <form
        onSubmit={create}
        className="grid-form"
        aria-labelledby="simulations-title"
      >
        <label htmlFor="simulation-name">Nombre</label>
        <input
          id="simulation-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
        <label htmlFor="simulation-plant">Planta</label>
        <select
          id="simulation-plant"
          value={plantId}
          onChange={(event) => setPlantId(event.target.value)}
          required
        >
          <option value="">Selecciona</option>
          {plants.map((plant) => (
            <option key={plant.id} value={plant.id}>
              {plant.name}
            </option>
          ))}
        </select>
        <label htmlFor="simulation-controller">Controlador</label>
        <select
          id="simulation-controller"
          value={controllerId}
          onChange={(event) => setControllerId(event.target.value)}
          required
        >
          <option value="">Selecciona</option>
          {controllers.map((controller) => (
            <option key={controller.id} value={controller.id}>
              {controller.name} ({controller.kind})
            </option>
          ))}
        </select>
        <label htmlFor="simulation-horizon">Horizonte</label>
        <input
          id="simulation-horizon"
          type="number"
          step="any"
          min="0.000001"
          value={horizon}
          onChange={(event) => setHorizon(event.target.value)}
          required
        />
        <label htmlFor="simulation-step">Paso</label>
        <input
          id="simulation-step"
          type="number"
          step="any"
          min="0.000001"
          value={step}
          onChange={(event) => setStep(event.target.value)}
          required
        />
        <label htmlFor="simulation-ref-init">Referencia inicial</label>
        <input
          id="simulation-ref-init"
          type="number"
          step="any"
          value={initialValue}
          onChange={(event) => setInitialValue(event.target.value)}
        />
        <label htmlFor="simulation-ref-final">Referencia final</label>
        <input
          id="simulation-ref-final"
          type="number"
          step="any"
          value={finalValue}
          onChange={(event) => setFinalValue(event.target.value)}
        />
        <label htmlFor="simulation-ref-time">Instante del escalón</label>
        <input
          id="simulation-ref-time"
          type="number"
          step="any"
          value={stepTime}
          onChange={(event) => setStepTime(event.target.value)}
        />
        <label htmlFor="simulation-initial-state">Estado inicial</label>
        <input
          id="simulation-initial-state"
          value={initialState}
          onChange={(event) => setInitialState(event.target.value)}
          placeholder="0"
          aria-describedby="simulation-initial-state-hint"
        />
        <p id="simulation-initial-state-hint" className="hint">
          Números separados por comas; deja vacío para el estado inicial por defecto.
        </p>
        <fieldset>
          <legend>Bloques opcionales de planta</legend>
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={sensorEnabled}
              onChange={(event) => setSensorEnabled(event.target.checked)}
            />{" "}
            Activar bloque de sensor
          </label>
          {sensorEnabled && (
            <>
              <label htmlFor="sensor-gain">Ganancia del sensor</label>
              <input
                id="sensor-gain"
                type="number"
                step="any"
                value={sensorGain}
                onChange={(event) => setSensorGain(event.target.value)}
              />
              <label htmlFor="sensor-bias">Sesgo del sensor</label>
              <input
                id="sensor-bias"
                type="number"
                step="any"
                value={sensorBias}
                onChange={(event) => setSensorBias(event.target.value)}
              />
              <label htmlFor="sensor-tau">Filtro del sensor (constante de tiempo)</label>
              <input
                id="sensor-tau"
                type="number"
                step="any"
                value={sensorTau}
                onChange={(event) => setSensorTau(event.target.value)}
              />
              <label htmlFor="sensor-min">Saturación mínima del sensor</label>
              <input
                id="sensor-min"
                type="number"
                step="any"
                value={sensorMin}
                onChange={(event) => setSensorMin(event.target.value)}
              />
              <label htmlFor="sensor-max">Saturación máxima del sensor</label>
              <input
                id="sensor-max"
                type="number"
                step="any"
                value={sensorMax}
                onChange={(event) => setSensorMax(event.target.value)}
              />
            </>
          )}
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={actuatorEnabled}
              onChange={(event) => setActuatorEnabled(event.target.checked)}
            />{" "}
            Activar bloque de actuador
          </label>
          {actuatorEnabled && (
            <>
              <label htmlFor="actuator-gain">Ganancia del actuador</label>
              <input
                id="actuator-gain"
                type="number"
                step="any"
                value={actuatorGain}
                onChange={(event) => setActuatorGain(event.target.value)}
              />
              <label htmlFor="actuator-bias">Sesgo del actuador</label>
              <input
                id="actuator-bias"
                type="number"
                step="any"
                value={actuatorBias}
                onChange={(event) => setActuatorBias(event.target.value)}
              />
              <label htmlFor="actuator-tau">Filtro del actuador (constante de tiempo)</label>
              <input
                id="actuator-tau"
                type="number"
                step="any"
                value={actuatorTau}
                onChange={(event) => setActuatorTau(event.target.value)}
              />
              <label htmlFor="actuator-min">Saturación mínima del actuador</label>
              <input
                id="actuator-min"
                type="number"
                step="any"
                value={actuatorMin}
                onChange={(event) => setActuatorMin(event.target.value)}
              />
              <label htmlFor="actuator-max">Saturación máxima del actuador</label>
              <input
                id="actuator-max"
                type="number"
                step="any"
                value={actuatorMax}
                onChange={(event) => setActuatorMax(event.target.value)}
              />
            </>
          )}
        </fieldset>
        <button type="submit" disabled={busy}>
          {busy ? "Encolando…" : "Crear y encolar simulación"}
        </button>
      </form>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}

      <h3>Historial</h3>
      <div
        className="table-wrap"
        role="region"
        aria-labelledby="simulations-history-caption"
        tabIndex={0}
      >
        <table>
          <caption id="simulations-history-caption">Historial de simulaciones</caption>
          <thead>
            <tr>
              <th scope="col">Nombre</th>
              <th scope="col">Estado</th>
              <th scope="col">Progreso</th>
              <th scope="col">Acción</th>
            </tr>
          </thead>
          <tbody>
            {simulations.map((simulation) => (
              <tr key={simulation.id}>
                <td data-label="Nombre">{simulation.name || simulation.id.slice(0, 8)}</td>
                <td data-label="Estado">{simulation.status}</td>
                <td data-label="Progreso">{Math.round(simulation.progress * 100)}%</td>
                <td data-label="Acción">
                  <button
                    type="button"
                    aria-label={`Ver simulación ${simulation.name || simulation.id}`}
                    onClick={() => setSelectedId(simulation.id)}
                  >
                    Ver
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {detailError && (
        <p role="alert" className="error">
          {detailError}
        </p>
      )}
      {detail && (
        <div className="result-box" aria-live="polite">
          <h3>Detalle de la simulación</h3>
          <p>
            Estado: <strong>{detail.status}</strong> · Progreso{" "}
            {Math.round(detail.progress * 100)}% · Motor {detail.engine_version}
          </p>
          <progress
            max={1}
            value={detail.progress}
            aria-label="Progreso de la simulación"
          >
            {Math.round(detail.progress * 100)}%
          </progress>
          {detail.error_code && (
            <p role="alert" className="error">
              {detail.error_code}: {detail.error_message}
            </p>
          )}
          {(detail.status === "queued" || detail.status === "running") && (
            <button type="button" onClick={cancelSelected}>
              Cancelar simulación
            </button>
          )}
          {result && (
            <>
              <h4>Resultado</h4>
              <table>
                <tbody>
                  {Object.entries(result.result.metrics).map(([key, value]) => (
                    <tr key={key}>
                      <th scope="row">{key}</th>
                      <td>{value.toFixed(6)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p>Artefactos exportables:</p>
              <ul>
                {result.artifacts.map((artifact) => (
                  <li key={artifact.id}>
                    <a
                      href={`/api/v1/simulations/${selectedId}/artifacts/${artifact.id}`}
                      download
                    >
                      {artifact.kind} ({artifact.format})
                    </a>{" "}
                    — {artifact.size_bytes} bytes
                  </li>
                ))}
              </ul>
              <div
                className="table-wrap"
                role="region"
                aria-labelledby="simulation-samples-caption"
                tabIndex={0}
              >
                <table>
                  <caption id="simulation-samples-caption">
                    Primeras muestras (se muestran hasta 100 de {result.result.time.length})
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Tiempo</th>
                      <th scope="col">Referencia</th>
                      <th scope="col">Salida</th>
                      <th scope="col">Control</th>
                      <th scope="col">Control aplicado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.result.time.slice(0, 100).map((time, index) => (
                      <tr key={index}>
                        <td data-label="Tiempo">{time.toFixed(4)}</td>
                        <td data-label="Referencia">
                          {result.result.reference[index].toFixed(4)}
                        </td>
                        <td data-label="Salida">{result.result.output[index].toFixed(4)}</td>
                        <td data-label="Control">{result.result.control[index].toFixed(4)}</td>
                        <td data-label="Control aplicado">
                          {result.result.applied_control[index].toFixed(4)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {detail.resolved_snapshot && (
            <details>
              <summary>Configuración usada</summary>
              <pre>{JSON.stringify(detail.resolved_snapshot, null, 2)}</pre>
            </details>
          )}
        </div>
      )}
    </section>
  );
}
