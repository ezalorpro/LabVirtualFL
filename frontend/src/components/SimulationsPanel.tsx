import { useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  api,
  type Controller,
  type Plant,
  type Simulation,
  type SimulationResultResponse,
} from "../api";
import { useResultFocus } from "../hooks/useResultFocus";
import BlockFlow, { type FlowBlock } from "./BlockFlow";
import { EmptyState, LoadingState } from "./Feedback";
import SimplePlot from "./SimplePlot";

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

const STATUS_LABELS: Record<Simulation["status"], string> = {
  queued: "En cola",
  running: "Ejecutando",
  succeeded: "Completada",
  failed: "Fallida",
  cancelled: "Cancelada",
};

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

function sampledIndices(length: number, count = 8): number[] {
  if (length <= 0) {
    return [];
  }
  const indices = new Set<number>();
  for (let step = 0; step < count; step += 1) {
    indices.add(Math.round((step * (length - 1)) / Math.max(count - 1, 1)));
  }
  return [...indices].sort((first, second) => first - second);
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
  const [referenceKind, setReferenceKind] = useState<"step" | "ramp" | "sine" | "pulse">("step");
  const [initialValue, setInitialValue] = useState("0");
  const [finalValue, setFinalValue] = useState("1");
  const [stepTime, setStepTime] = useState("0");
  const [slope, setSlope] = useState("1");
  const [startTime, setStartTime] = useState("0");
  const [offset, setOffset] = useState("0");
  const [amplitude, setAmplitude] = useState("1");
  const [frequencyHz, setFrequencyHz] = useState("0.25");
  const [phaseRad, setPhaseRad] = useState("0");
  const [pulseValue, setPulseValue] = useState("1");
  const [pulseDuration, setPulseDuration] = useState("1");
  const [pulsePeriod, setPulsePeriod] = useState("");
  const [disturbanceEnabled, setDisturbanceEnabled] = useState(false);
  const [disturbanceTarget, setDisturbanceTarget] = useState<"plant_input" | "plant_output">(
    "plant_input",
  );
  const [disturbanceAmplitude, setDisturbanceAmplitude] = useState("0.2");
  const [disturbanceStart, setDisturbanceStart] = useState("0.5");
  const [disturbanceDuration, setDisturbanceDuration] = useState("");
  const [noiseEnabled, setNoiseEnabled] = useState(false);
  const [noiseStd, setNoiseStd] = useState("0.01");
  const [noiseSeed, setNoiseSeed] = useState("42");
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
  const [solverMethod, setSolverMethod] = useState("RK45");
  const [solverRtol, setSolverRtol] = useState("1e-6");
  const [solverAtol, setSolverAtol] = useState("1e-9");
  const [solverMaxStep, setSolverMaxStep] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedId, setSelectedId] = useState("");
  const [detail, setDetail] = useState<Simulation | null>(null);
  const [result, setResult] = useState<SimulationResultResponse | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const {
    ref: detailFocusRef,
    focusResult: focusDetail,
  } = useResultFocus<HTMLDivElement>();

  useEffect(() => {
    if (!plants.some((plant) => plant.id === plantId)) {
      setPlantId(plants[0]?.id ?? "");
    }
  }, [plantId, plants]);

  useEffect(() => {
    if (!controllers.some((controller) => controller.id === controllerId)) {
      setControllerId(controllers[0]?.id ?? "");
    }
  }, [controllerId, controllers]);

  useEffect(() => {
    setSelectedId("");
  }, [projectId]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      setResult(null);
      setDetailLoading(false);
      return;
    }
    const listed = simulations.find((item) => item.id === selectedId);
    let active = true;
    const initialLoad = detail?.id !== selectedId;
    setDetailError(null);
    if (initialLoad) {
      setDetailLoading(true);
    }
    async function loadDetail() {
      try {
        const fetched = await api.getSimulation(selectedId);
        if (active) {
          setDetail(fetched);
        }
      } catch (caught) {
        if (active) {
          setDetailError(caught instanceof Error ? caught.message : "Error al consultar.");
        }
      }
      if (listed?.status === "succeeded") {
        try {
          const fetched = await api.getSimulationResult(selectedId);
          if (active) {
            setResult(fetched);
          }
        } catch (caught) {
          if (active) {
            setDetailError(caught instanceof Error ? caught.message : "Error al consultar.");
          }
        }
      } else if (active) {
        setResult(null);
      }
      if (active && initialLoad) {
        setDetailLoading(false);
      }
    }
    void loadDetail();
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
      if (referenceKind === "pulse") {
        const durationValue = Number(pulseDuration);
        if (!Number.isFinite(durationValue) || durationValue <= 0) {
          setError("La duración del pulso debe ser un número positivo.");
          setBusy(false);
          return;
        }
        if (pulsePeriod.trim() !== "") {
          const periodValue = Number(pulsePeriod);
          if (!Number.isFinite(periodValue) || periodValue <= durationValue) {
            setError("El periodo del pulso debe ser estrictamente mayor que la duración.");
            setBusy(false);
            return;
          }
        }
      }
      const referencePayload =
        referenceKind === "step"
          ? {
              kind: "step",
              initial_value: Number(initialValue),
              final_value: Number(finalValue),
              step_time: Number(stepTime),
            }
          : referenceKind === "ramp"
            ? {
                kind: "ramp",
                initial_value: Number(initialValue),
                slope: Number(slope),
                start_time: Number(startTime),
              }
            : referenceKind === "sine"
              ? {
                  kind: "sine",
                  offset: Number(offset),
                  amplitude: Number(amplitude),
                  frequency_hz: Number(frequencyHz),
                  phase_rad: Number(phaseRad),
                }
              : {
                  kind: "pulse",
                  initial_value: Number(initialValue),
                  pulse_value: Number(pulseValue),
                  start_time: Number(startTime),
                  duration: Number(pulseDuration),
                  period: pulsePeriod.trim() === "" ? null : Number(pulsePeriod),
                };
      const disturbancePayload = disturbanceEnabled
        ? {
            amplitude: Number(disturbanceAmplitude),
            start_time: Number(disturbanceStart),
            duration: disturbanceDuration.trim() === "" ? null : Number(disturbanceDuration),
            target: disturbanceTarget,
          }
        : null;
      if (noiseEnabled) {
        const parsedSeed = Number(noiseSeed);
        if (!Number.isInteger(parsedSeed) || parsedSeed < 0) {
          setError("La semilla del ruido debe ser un número entero mayor o igual que 0.");
          setBusy(false);
          return;
        }
      }
      const noisePayload = noiseEnabled
        ? {
            std: Number(noiseStd),
            seed: Number(noiseSeed),
          }
        : null;
      const created = await api.createSimulation(projectId, {
        name,
        plant_id: plantId,
        controller_id: controllerId,
        horizon: Number(horizon),
        step: Number(step),
        reference: referencePayload,
        initial_state: parseState(initialState),
        solver_options: {
          method: solverMethod,
          rtol: Number(solverRtol),
          atol: Number(solverAtol),
          max_step: solverMaxStep.trim() === "" ? null : Number(solverMaxStep),
        },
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
        disturbance: disturbancePayload,
        sensor_noise: noisePayload,
      });
      setSelectedId(created.id);
      focusDetail();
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

  const selectedPlant = plants.find((plant) => plant.id === plantId);
  const selectedController = controllers.find((controller) => controller.id === controllerId);
  const controllerKindLabel =
    selectedController?.kind === "pid"
      ? "PID"
      : selectedController?.kind === "fuzzy"
        ? "difuso"
        : selectedController?.kind === "hybrid"
          ? "híbrido"
          : selectedController?.kind;
  const loopBlocks: FlowBlock[] = [
    {
      id: "controller",
      title: "Controlador",
      detail: selectedController
        ? `${selectedController.name} · ${controllerKindLabel}`
        : "Selecciona un controlador",
      tone: "controller",
    },
  ];
  if (actuatorEnabled) {
    loopBlocks.push({
      id: "actuator",
      title: "Actuador",
      detail: `K=${actuatorGain || "1"} · sesgo=${actuatorBias || "0"}${
        actuatorMax.trim() ? ` · máx=${actuatorMax}` : ""
      }`,
      tone: "delay",
    });
  }
  loopBlocks.push({
    id: "plant",
    title: "Planta",
    detail: selectedPlant
      ? `${selectedPlant.name} · ${
          selectedPlant.time_domain === "discrete" ? "discreto" : "continuo"
        }`
      : "Selecciona una planta",
    tone: "plant",
  });
  const referenceLabel =
    referenceKind === "step"
      ? "escalón"
      : referenceKind === "ramp"
        ? "rampa"
        : referenceKind === "sine"
          ? "senoidal"
          : "pulso";
  const disturbanceSummary = disturbanceEnabled
    ? ` Perturbación en ${
        disturbanceTarget === "plant_input" ? "entrada" : "salida"
      } de planta (A=${disturbanceAmplitude || "0"}, t₀=${disturbanceStart || "0"} s).`
    : "";
  const noiseSummary = noiseEnabled
    ? ` Ruido gaussiano en sensor (σ=${noiseStd || "0"}, semilla=${noiseSeed || "0"}).`
    : "";
  const loopFeedback = `${
    sensorEnabled
      ? `Realimentación con bloque de sensor: K=${sensorGain || "1"}, sesgo=${
          sensorBias || "0"
        }${sensorTau.trim() ? `, filtro τ=${sensorTau}` : ""}${
          sensorMax.trim() ? `, saturación máx=${sensorMax}` : ""
        }.`
      : "Realimentación directa de la salida."
  }${noiseSummary}`;
  const loopDescription = `Diagrama del lazo de control: referencia (${referenceLabel}) → ${loopBlocks
    .map((block) => `${block.title}${block.detail ? ` (${block.detail})` : ""}`)
    .join(" → ")} → salida.${disturbanceSummary} ${loopFeedback}`;

  return (
    <section aria-labelledby="simulations-title" className="panel">
      <p className="eyebrow">Lazo cerrado</p>
      <h2 id="simulations-title">Simulaciones</h2>
      <form
        onSubmit={create}
        className="grid-form"
        aria-labelledby="simulations-title"
        aria-busy={busy}
      >
        <p className="form-title">Nueva simulación</p>
        <div className="form-span">
          <BlockFlow
            caption="Diagrama del lazo de control"
            description={loopDescription}
            inputLabel="Referencia r(t)"
            outputLabel="Salida y(t)"
            blocks={loopBlocks}
            feedback={loopFeedback}
          />
        </div>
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
        <label htmlFor="simulation-ref-kind">Tipo de referencia</label>
        <select
          id="simulation-ref-kind"
          value={referenceKind}
          onChange={(event) =>
            setReferenceKind(event.target.value as "step" | "ramp" | "sine" | "pulse")
          }
        >
          <option value="step">Escalón</option>
          <option value="ramp">Rampa</option>
          <option value="sine">Senoidal</option>
          <option value="pulse">Pulso / tren periódico</option>
        </select>
        {referenceKind === "step" && (
          <>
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
          </>
        )}
        {referenceKind === "ramp" && (
          <>
            <label htmlFor="simulation-ref-init">Referencia inicial</label>
            <input
              id="simulation-ref-init"
              type="number"
              step="any"
              value={initialValue}
              onChange={(event) => setInitialValue(event.target.value)}
            />
            <label htmlFor="simulation-ref-slope">Pendiente</label>
            <input
              id="simulation-ref-slope"
              type="number"
              step="any"
              value={slope}
              onChange={(event) => setSlope(event.target.value)}
            />
            <label htmlFor="simulation-ref-start">Instante de inicio</label>
            <input
              id="simulation-ref-start"
              type="number"
              step="any"
              value={startTime}
              onChange={(event) => setStartTime(event.target.value)}
            />
          </>
        )}
        {referenceKind === "sine" && (
          <>
            <label htmlFor="simulation-ref-offset">Desplazamiento (offset)</label>
            <input
              id="simulation-ref-offset"
              type="number"
              step="any"
              value={offset}
              onChange={(event) => setOffset(event.target.value)}
            />
            <label htmlFor="simulation-ref-amplitude">Amplitud</label>
            <input
              id="simulation-ref-amplitude"
              type="number"
              step="any"
              value={amplitude}
              onChange={(event) => setAmplitude(event.target.value)}
            />
            <label htmlFor="simulation-ref-freq">Frecuencia (Hz)</label>
            <input
              id="simulation-ref-freq"
              type="number"
              step="any"
              min="0"
              value={frequencyHz}
              onChange={(event) => setFrequencyHz(event.target.value)}
            />
            <label htmlFor="simulation-ref-phase">Fase (rad)</label>
            <input
              id="simulation-ref-phase"
              type="number"
              step="any"
              value={phaseRad}
              onChange={(event) => setPhaseRad(event.target.value)}
            />
          </>
        )}
        {referenceKind === "pulse" && (
          <>
            <label htmlFor="simulation-ref-init">Referencia inicial</label>
            <input
              id="simulation-ref-init"
              type="number"
              step="any"
              value={initialValue}
              onChange={(event) => setInitialValue(event.target.value)}
            />
            <label htmlFor="simulation-ref-pulse-val">Valor del pulso</label>
            <input
              id="simulation-ref-pulse-val"
              type="number"
              step="any"
              value={pulseValue}
              onChange={(event) => setPulseValue(event.target.value)}
            />
            <label htmlFor="simulation-ref-start">Instante de inicio</label>
            <input
              id="simulation-ref-start"
              type="number"
              step="any"
              value={startTime}
              onChange={(event) => setStartTime(event.target.value)}
            />
            <label htmlFor="simulation-ref-duration">Duración del pulso (s)</label>
            <input
              id="simulation-ref-duration"
              type="number"
              step="any"
              min="0.000001"
              value={pulseDuration}
              onChange={(event) => setPulseDuration(event.target.value)}
            />
            <label htmlFor="simulation-ref-period">Periodo (opcional, s)</label>
            <input
              id="simulation-ref-period"
              type="number"
              step="any"
              min="0.000001"
              value={pulsePeriod}
              onChange={(event) => setPulsePeriod(event.target.value)}
              placeholder="Pulso único"
            />
          </>
        )}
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
        <fieldset>
          <legend>Perturbación y ruido del sensor</legend>
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={disturbanceEnabled}
              onChange={(event) => setDisturbanceEnabled(event.target.checked)}
            />{" "}
            Activar perturbación
          </label>
          {disturbanceEnabled && (
            <>
              <label htmlFor="disturbance-target">Punto de aplicación</label>
              <select
                id="disturbance-target"
                value={disturbanceTarget}
                onChange={(event) =>
                  setDisturbanceTarget(event.target.value as "plant_input" | "plant_output")
                }
              >
                <option value="plant_input">Entrada de planta</option>
                <option value="plant_output">Salida de planta</option>
              </select>
              <label htmlFor="disturbance-amplitude">Amplitud de perturbación</label>
              <input
                id="disturbance-amplitude"
                type="number"
                step="any"
                value={disturbanceAmplitude}
                onChange={(event) => setDisturbanceAmplitude(event.target.value)}
              />
              <label htmlFor="disturbance-start">Inicio de perturbación (s)</label>
              <input
                id="disturbance-start"
                type="number"
                step="any"
                min="0"
                value={disturbanceStart}
                onChange={(event) => setDisturbanceStart(event.target.value)}
              />
              <label htmlFor="disturbance-duration">
                Duración de perturbación (opcional, s)
              </label>
              <input
                id="disturbance-duration"
                type="number"
                step="any"
                min="0"
                value={disturbanceDuration}
                onChange={(event) => setDisturbanceDuration(event.target.value)}
                placeholder="Sostenida"
              />
            </>
          )}
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={noiseEnabled}
              onChange={(event) => setNoiseEnabled(event.target.checked)}
            />{" "}
            Activar ruido de sensor
          </label>
          {noiseEnabled && (
            <>
              <label htmlFor="noise-std">Desviación estándar (σ)</label>
              <input
                id="noise-std"
                type="number"
                step="any"
                min="0"
                value={noiseStd}
                onChange={(event) => setNoiseStd(event.target.value)}
              />
              <label htmlFor="noise-seed">Semilla aleatoria</label>
              <input
                id="noise-seed"
                type="number"
                step="1"
                min="0"
                value={noiseSeed}
                onChange={(event) => setNoiseSeed(event.target.value)}
              />
            </>
          )}
        </fieldset>
        <fieldset>
          <legend>Solucionador continuo</legend>
          <p className="hint">
            Aplica a plantas continuas; las plantas discretas usan paso fijo.
          </p>
          <label htmlFor="simulation-solver-method">Método</label>
          <select
            id="simulation-solver-method"
            value={solverMethod}
            onChange={(event) => setSolverMethod(event.target.value)}
          >
            <option value="RK45">RK45 · Runge-Kutta explícito adaptativo</option>
            <option value="RK23">RK23 · Runge-Kutta explícito de orden 3(2)</option>
            <option value="DOP853">DOP853 · Runge-Kutta explícito de orden 8</option>
            <option value="Radau">Radau · implícito</option>
            <option value="BDF">BDF · implícito</option>
            <option value="LSODA">LSODA · automático</option>
          </select>
          <label htmlFor="simulation-solver-rtol">Tolerancia relativa (rtol)</label>
          <input
            id="simulation-solver-rtol"
            type="number"
            step="any"
            min="0.000000000001"
            value={solverRtol}
            onChange={(event) => setSolverRtol(event.target.value)}
            required
          />
          <label htmlFor="simulation-solver-atol">Tolerancia absoluta (atol)</label>
          <input
            id="simulation-solver-atol"
            type="number"
            step="any"
            min="0.000000000001"
            value={solverAtol}
            onChange={(event) => setSolverAtol(event.target.value)}
            required
          />
          <label htmlFor="simulation-solver-max-step">Paso máximo (opcional)</label>
          <input
            id="simulation-solver-max-step"
            type="number"
            step="any"
            min="0.000000000001"
            value={solverMaxStep}
            onChange={(event) => setSolverMaxStep(event.target.value)}
            placeholder="Sin límite"
          />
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

      <div className="subpanel">
        <p className="eyebrow">Ejecuciones</p>
        <h3>Historial</h3>
        {simulations.length === 0 ? (
          <EmptyState title="Todavía no hay simulaciones">
            Configura la planta, el controlador y la referencia; el trabajo se encola y
            se ejecuta en el servidor.
          </EmptyState>
        ) : (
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
                    <td data-label="Nombre">
                      {simulation.name || simulation.id.slice(0, 8)}
                    </td>
                    <td data-label="Estado">
                      <span className={`status-badge status-${simulation.status}`}>
                        {STATUS_LABELS[simulation.status]}{" "}
                        <code className="status-code">{simulation.status}</code>
                      </span>
                    </td>
                    <td data-label="Progreso">
                      {Math.round(simulation.progress * 100)}%
                    </td>
                    <td data-label="Acción">
                      <button
                        type="button"
                        aria-label={`Ver simulación ${simulation.name || simulation.id}`}
                        onClick={() => {
                          setSelectedId(simulation.id);
                          focusDetail();
                        }}
                      >
                        Ver
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      {detailError && (
        <p role="alert" className="error">
          {detailError}
        </p>
      )}
      <div
        className="simulation-result result-focus"
        ref={detailFocusRef}
        tabIndex={-1}
        role="group"
        aria-label="Detalle de la simulación"
      >
        {detailLoading && <LoadingState label="Cargando detalle de la simulación…" compact />}
        {!detail && !detailLoading && !detailError && (
          <EmptyState title="Selecciona una simulación del historial">
            El detalle muestra estado, progreso, métricas, gráfica, artefactos y muestras.
          </EmptyState>
        )}
        {detail && (
          <div
            className="result-box"
            aria-live="polite"
            role="region"
            aria-labelledby="simulation-detail-title"
          >
          <h3 id="simulation-detail-title">Detalle de la simulación</h3>
          <p>
            Estado:{" "}
            <strong className={`status-badge status-${detail.status}`}>
              {STATUS_LABELS[detail.status]}{" "}
              <code className="status-code">{detail.status}</code>
            </strong>{" "}
            · Progreso {Math.round(detail.progress * 100)}% · Motor {detail.engine_version}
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
              <SimplePlot
                title="Respuesta temporal de la simulación"
                description="Referencia, salida y control aplicado a lo largo del horizonte simulado."
                xValues={result.result.time}
                xLabel="Tiempo (s)"
                yLabel="Amplitud"
                series={[
                  {
                    label: "Referencia",
                    values: result.result.reference,
                    color: "#55606b",
                    dashed: true,
                  },
                  {
                    label: "Salida",
                    values: result.result.output,
                    color: "#1f5f99",
                  },
                  {
                    label: "Control aplicado",
                    values: result.result.applied_control,
                    color: "#8a4b08",
                  },
                ]}
                tableCaption="Muestras de la respuesta de la simulación"
                tableHeaders={[
                  "Tiempo (s)",
                  "Referencia",
                  "Salida",
                  "Control",
                  "Control aplicado",
                ]}
                tableRows={sampledIndices(result.result.time.length, 8).map((index) => [
                  result.result.time[index].toFixed(4),
                  result.result.reference[index].toFixed(4),
                  result.result.output[index].toFixed(4),
                  result.result.control[index].toFixed(4),
                  result.result.applied_control[index].toFixed(4),
                ])}
              />
              <dl className="metrics-list">
                {Object.entries(result.result.metrics).map(([key, value]) => (
                  <div key={key}>
                    <dt>{METRIC_LABELS[key] ?? key}</dt>
                    <dd>
                      {typeof value === "number" && Number.isFinite(value)
                        ? value.toFixed(6)
                        : "—"}
                    </dd>
                  </div>
                ))}
              </dl>
              <h4>Artefactos exportables</h4>
              <ul className="resource-list">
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
      </div>
    </section>
  );
}
