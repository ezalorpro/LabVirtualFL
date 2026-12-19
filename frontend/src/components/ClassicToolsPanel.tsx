import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ApiError,
  api,
  downloadJson,
  type ClosedLoopResponse,
  type FrequencyAnalysisResponse,
  type MarginsAnalysisResponse,
  type ManualTuningResponse,
  type ParametricSweepResponse,
  type Plant,
  type PolesZerosResponse,
  type RootLocusResponse,
  type SavedAnalysisSummary,
  type StepAnalysisResponse,
  type TuningResponse,
} from "../api";
import { useResultFocus } from "../hooks/useResultFocus";
import { EmptyState, LoadingState } from "./Feedback";
import RootLocusPlot from "./RootLocusPlot";
import SimplePlot, { type PlotSeries } from "./SimplePlot";

type Props = {
  projectId: string;
  plants: Plant[];
  onControllerCreated?: () => Promise<void>;
};

type ResultKind =
  | "frequency"
  | "margins"
  | "poles_zeros"
  | "root_locus"
  | "step"
  | "impulse"
  | "tuning"
  | "manual"
  | "closed_loop"
  | "sweep";

function formatNumber(value: number | null | undefined, digits = 4): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

function formatComplex(pair: { real: number; imag: number }): string {
  if (Math.abs(pair.imag) < 1e-12) {
    return formatNumber(pair.real, 4);
  }
  const sign = pair.imag >= 0 ? "+" : "−";
  return `${formatNumber(pair.real, 4)} ${sign} j${formatNumber(Math.abs(pair.imag), 4)}`;
}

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

export default function ClassicToolsPanel({
  projectId,
  plants,
  onControllerCreated,
}: Props) {
  const [plantId, setPlantId] = useState("");
  const [frequency, setFrequency] = useState<FrequencyAnalysisResponse | null>(null);
  const [margins, setMargins] = useState<MarginsAnalysisResponse | null>(null);
  const [polesZeros, setPolesZeros] = useState<PolesZerosResponse | null>(null);
  const [rootLocus, setRootLocus] = useState<RootLocusResponse | null>(null);
  const [stepResult, setStepResult] = useState<StepAnalysisResponse | null>(null);
  const [impulseResult, setImpulseResult] = useState<StepAnalysisResponse | null>(null);
  const [tuning, setTuning] = useState<TuningResponse | null>(null);
  const [horizon, setHorizon] = useState("2");
  const [stepSize, setStepSize] = useState("0.1");
  const [initialState, setInitialState] = useState("");
  const [controllerType, setControllerType] = useState<"p" | "pi" | "pid">("pid");
  const [tuningMethod, setTuningMethod] = useState<
    | "ziegler_nichols_ultimate"
    | "ziegler_nichols_open_loop"
    | "cohen_coon"
    | "fopdt_csv"
    | "manual"
  >("ziegler_nichols_ultimate");
  const [fopdtGain, setFopdtGain] = useState("2");
  const [fopdtTimeConstant, setFopdtTimeConstant] = useState("4");
  const [fopdtDelay, setFopdtDelay] = useState("1");
  const [tuningCsv, setTuningCsv] = useState("");
  const [tuningCsvName, setTuningCsvName] = useState("");
  const [stepAmplitude, setStepAmplitude] = useState("1");
  const [manualKp, setManualKp] = useState("1");
  const [manualKi, setManualKi] = useState("0");
  const [manualKd, setManualKd] = useState("0");
  const [manualOutputMin, setManualOutputMin] = useState("");
  const [manualOutputMax, setManualOutputMax] = useState("");
  const [manualHorizon, setManualHorizon] = useState("2");
  const [manualStep, setManualStep] = useState("0.05");
  const [manualResult, setManualResult] = useState<ManualTuningResponse | null>(null);
  const [closedLoop, setClosedLoop] = useState<ClosedLoopResponse | null>(null);
  const [sweepResult, setSweepResult] = useState<ParametricSweepResponse | null>(null);
  const [advMinFreq, setAdvMinFreq] = useState("");
  const [advMaxFreq, setAdvMaxFreq] = useState("");
  const [advPoints, setAdvPoints] = useState("200");
  const [advMaxGain, setAdvMaxGain] = useState("100");
  const [advPadeOrder, setAdvPadeOrder] = useState("4");
  const [clKp, setClKp] = useState("2");
  const [clKi, setClKi] = useState("0.5");
  const [clKd, setClKd] = useState("0.1");
  const [sweepParam, setSweepParam] = useState<"kp" | "ki" | "kd">("kp");
  const [sweepValues, setSweepValues] = useState("0.5, 1.5, 3");
  const [sweepHorizon, setSweepHorizon] = useState("4");
  const [sweepStep, setSweepStep] = useState("0.05");
  const [lastStepBody, setLastStepBody] = useState<Record<string, unknown> | null>(null);
  const [lastImpulseBody, setLastImpulseBody] = useState<Record<string, unknown> | null>(null);
  const [lastTuningBody, setLastTuningBody] = useState<Record<string, unknown> | null>(null);
  const [lastManualBody, setLastManualBody] = useState<Record<string, unknown> | null>(null);
  const [lastClosedLoopBody, setLastClosedLoopBody] = useState<Record<string, unknown> | null>(
    null,
  );
  const [lastSweepBody, setLastSweepBody] = useState<Record<string, unknown> | null>(null);
  const [saveName, setSaveName] = useState("");
  const [savedAnalyses, setSavedAnalyses] = useState<SavedAnalysisSummary[]>([]);
  const [savedLoading, setSavedLoading] = useState(false);
  const [savedError, setSavedError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [activeResult, setActiveResult] = useState<ResultKind | null>(null);
  const { ref: resultFocusRef, focusResult } = useResultFocus<HTMLDivElement>();

  useEffect(() => {
    if (!plants.some((plant) => plant.id === plantId)) {
      setPlantId(plants[0]?.id ?? "");
    }
  }, [plantId, plants]);

  useEffect(() => {
    setFrequency(null);
    setMargins(null);
    setPolesZeros(null);
    setRootLocus(null);
    setStepResult(null);
    setImpulseResult(null);
    setTuning(null);
    setManualResult(null);
    setClosedLoop(null);
    setSweepResult(null);
    setLastClosedLoopBody(null);
    setLastSweepBody(null);
    setError(null);
    setMessage(null);
    setActiveResult(null);
  }, [plantId, projectId]);

  const loadSavedAnalyses = useCallback(async () => {
    if (!projectId) {
      setSavedAnalyses([]);
      return;
    }
    setSavedLoading(true);
    try {
      setSavedAnalyses(await api.listSavedAnalyses(projectId));
      setSavedError(null);
    } catch (caught) {
      setSavedError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudieron cargar los análisis guardados.",
      );
    } finally {
      setSavedLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadSavedAnalyses();
  }, [loadSavedAnalyses]);

  const selectedPlant = plants.find((plant) => plant.id === plantId);

  async function run<T>(
    action: () => Promise<T>,
    setter: (value: T) => void,
    label: string,
    kind: ResultKind,
  ) {
    if (!plantId) {
      setError("Selecciona una planta para analizar.");
      return;
    }
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const result = await action();
      setter(result);
      setActiveResult(kind);
      focusResult();
      setMessage(`${label} completado.`);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo completar el análisis.",
      );
    } finally {
      setBusy(false);
    }
  }

  function readInitialState(): number[] | null {
    let initial: number[];
    try {
      initial = parseState(initialState);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Estado inicial inválido.");
      return null;
    }
    return initial;
  }

  async function analyzeStep(event: FormEvent) {
    event.preventDefault();
    const initial = readInitialState();
    if (initial === null) {
      return;
    }
    const body = {
      horizon: Number(horizon),
      step: Number(stepSize),
      initial_state: initial,
      solver_options: {},
    };
    setLastStepBody(body);
    await run(
      () => api.getPlantStep(plantId, body),
      setStepResult,
      "Respuesta al escalón",
      "step",
    );
  }

  async function analyzeImpulse() {
    const initial = readInitialState();
    if (initial === null) {
      return;
    }
    const body = {
      horizon: Number(horizon),
      step: Number(stepSize),
      initial_state: initial,
      solver_options: {},
    };
    setLastImpulseBody(body);
    await run(
      () => api.getPlantImpulse(plantId, body),
      setImpulseResult,
      "Respuesta al impulso",
      "impulse",
    );
  }

  function frequencyParams(): {
    min_frequency?: number;
    max_frequency?: number;
    points?: number;
  } {
    const params: { min_frequency?: number; max_frequency?: number; points?: number } = {};
    if (advMinFreq.trim() !== "") {
      params.min_frequency = Number(advMinFreq);
    }
    if (advMaxFreq.trim() !== "") {
      params.max_frequency = Number(advMaxFreq);
    }
    if (advPoints.trim() !== "") {
      params.points = Math.round(Number(advPoints));
    }
    return params;
  }

  async function analyzeFrequency() {
    await run(
      () => api.getPlantFrequency(plantId, frequencyParams()),
      setFrequency,
      "Respuesta en frecuencia",
      "frequency",
    );
  }

  async function analyzeMargins() {
    await run(
      () => api.getPlantMargins(plantId),
      setMargins,
      "Márgenes de estabilidad",
      "margins",
    );
  }

  async function analyzePolesZeros() {
    await run(
      () => api.getPlantPolesZeros(plantId),
      setPolesZeros,
      "Polos y ceros",
      "poles_zeros",
    );
  }

  async function analyzeRootLocus() {
    const maxGain = advMaxGain.trim() === "" ? 100 : Number(advMaxGain);
    const points = advPoints.trim() === "" ? 200 : Math.round(Number(advPoints));
    const padeOrder = advPadeOrder.trim() === "" ? 4 : Math.round(Number(advPadeOrder));
    await run(
      () =>
        api.getPlantRootLocus(plantId, {
          max_gain: maxGain,
          points,
          pade_order: padeOrder,
        }),
      setRootLocus,
      "Lugar de las raíces",
      "root_locus",
    );
  }

  async function analyzeClosedLoop(event: FormEvent) {
    event.preventDefault();
    const body: Record<string, unknown> = {
      kp: Number(clKp),
      ki: Number(clKi),
      kd: Number(clKd),
      ...frequencyParams(),
    };
    setLastClosedLoopBody(body);
    await run(
      () => api.getPlantClosedLoop(plantId, body),
      setClosedLoop,
      "Sensibilidades en lazo cerrado",
      "closed_loop",
    );
  }

  async function analyzeSweep(event: FormEvent) {
    event.preventDefault();
    const parts = sweepValues
      .split(/[,\s]+/)
      .map((item) => item.trim())
      .filter(Boolean);
    const parsed = parts.map(Number);
    if (parsed.length < 2 || parsed.length > 6 || parsed.some((item) => !Number.isFinite(item))) {
      setError("El barrido requiere entre 2 y 6 valores numéricos separados por comas.");
      return;
    }
    const body: Record<string, unknown> = {
      parameter: sweepParam,
      values: parsed,
      kp: Number(clKp),
      ki: Number(clKi),
      kd: Number(clKd),
      horizon: Number(sweepHorizon),
      step: Number(sweepStep),
    };
    setLastSweepBody(body);
    await run(
      () => api.runPlantSweep(plantId, body),
      setSweepResult,
      "Barrido paramétrico PID",
      "sweep",
    );
  }

  async function createPidControllerFromGains(
    gains: { kp: number; ki: number; kd: number },
    label: string,
    outputMin: number | null = null,
    outputMax: number | null = null,
  ) {
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const controllerName = `${label} · ${selectedPlant?.name ?? "planta"}`;
      await api.createController(projectId, {
        name: controllerName,
        kind: "pid",
        definition: {
          kp: gains.kp,
          ki: gains.ki,
          kd: gains.kd,
          output_min: outputMin,
          output_max: outputMax,
        },
      });
      if (onControllerCreated) {
        await onControllerCreated();
      }
      setMessage(`Controlador PID creado: ${controllerName}.`);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo crear el controlador PID.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function analyzeTuning() {
    const body = buildTuningBody();
    if (body === null) {
      return;
    }
    setLastTuningBody(body);
    await run(() => api.tunePid(plantId, body), setTuning, "Sintonización", "tuning");
  }

  function buildTuningBody(): Record<string, unknown> | null {
    const body: Record<string, unknown> = {
      method: tuningMethod,
      controller_type: controllerType,
    };
    if (tuningMethod === "cohen_coon" || tuningMethod === "ziegler_nichols_open_loop") {
      body.fopdt = {
        gain: Number(fopdtGain),
        time_constant: Number(fopdtTimeConstant),
        delay: Number(fopdtDelay),
      };
    }
    if (tuningMethod === "fopdt_csv") {
      if (!tuningCsv.trim()) {
        setError("Selecciona o pega un CSV con columnas de tiempo y respuesta.");
        return null;
      }
      body.csv = tuningCsv;
      body.step_amplitude = Number(stepAmplitude);
    }
    return body;
  }

  function buildManualTuningBody(): Record<string, unknown> {
    const body: Record<string, unknown> = {
      kp: Number(manualKp),
      ki: Number(manualKi),
      kd: Number(manualKd),
      horizon: Number(manualHorizon),
      step: Number(manualStep),
    };
    if (manualOutputMin.trim() !== "") {
      body.output_min = Number(manualOutputMin);
    }
    if (manualOutputMax.trim() !== "") {
      body.output_max = Number(manualOutputMax);
    }
    return body;
  }

  async function analyzeManualTuning() {
    const body = buildManualTuningBody();
    setLastManualBody(body);
    await run(
      () => api.manualTune(plantId, body),
      setManualResult,
      "Ajuste manual",
      "manual",
    );
  }

  async function saveAnalysis<T>(
    action: (name: string | null) => Promise<T>,
    setter: (value: T) => void,
    label: string,
    kind: ResultKind,
  ) {
    if (!plantId) {
      setError("Selecciona una planta para analizar.");
      return;
    }
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const result = await action(saveName.trim() || null);
      setter(result);
      setActiveResult(kind);
      focusResult();
      await loadSavedAnalyses();
      setMessage(`${label} guardado en el proyecto.`);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo guardar el análisis.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function downloadResult(path: string, body?: unknown) {
    setError(null);
    setMessage(null);
    try {
      const filename = await downloadJson(path, body);
      setMessage(`Archivo exportado: ${filename}.`);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo exportar el resultado.",
      );
    }
  }

  async function downloadTemporal(kind: "step" | "impulse") {
    const initial = readInitialState();
    if (initial === null) {
      return;
    }
    await downloadResult(
      `/api/v1/plants/${plantId}/analysis/${kind}?download=true`,
      {
        horizon: Number(horizon),
        step: Number(stepSize),
        initial_state: initial,
        solver_options: {},
      },
    );
  }

  async function downloadTuning() {
    if (tuningMethod === "manual") {
      await downloadResult(
        `/api/v1/plants/${plantId}/tuning/manual?download=true`,
        buildManualTuningBody(),
      );
      return;
    }
    const body = buildTuningBody();
    if (body !== null) {
      await downloadResult(
        `/api/v1/plants/${plantId}/tuning?download=true`,
        body,
      );
    }
  }

  const frequencyRows = useMemo(() => {
    if (!frequency) {
      return [];
    }
    return sampledIndices(frequency.frequencies.length, 6).map((index) => [
      formatNumber(frequency.frequencies[index], 5),
      formatNumber(frequency.magnitude_db[index], 3),
      formatNumber(frequency.phase_degrees[index], 2),
    ]);
  }, [frequency]);

  const magnitudeSeries: PlotSeries[] = useMemo(
    () =>
      frequency
        ? [
            {
              label: "Magnitud (dB)",
              values: frequency.magnitude_db,
              color: "#1f5f99",
            },
          ]
        : [],
    [frequency],
  );
  const manualSeries: PlotSeries[] = useMemo(
    () =>
      manualResult
        ? [
            {
              label: "Referencia",
              values: manualResult.reference,
              color: "#55606b",
            },
            {
              label: "Salida",
              values: manualResult.output,
              color: "#1f5f99",
            },
            {
              label: "Control aplicado",
              values: manualResult.applied_control,
              color: "#8a4b08",
            },
          ]
        : [],
    [manualResult],
  );
  const manualRows = useMemo(
    () =>
      manualResult
        ? sampledIndices(manualResult.time.length, 6).map((index) => [
            formatNumber(manualResult.time[index], 3),
            formatNumber(manualResult.reference[index], 4),
            formatNumber(manualResult.output[index], 4),
            formatNumber(manualResult.control[index], 4),
          ])
        : [],
    [manualResult],
  );
  const phaseSeries: PlotSeries[] = useMemo(
    () =>
      frequency
        ? [
            {
              label: "Fase (°)",
              values: frequency.phase_degrees,
              color: "#8a4b08",
            },
          ]
        : [],
    [frequency],
  );

  const nyquistRows = useMemo(() => {
    if (!frequency) {
      return [];
    }
    return sampledIndices(frequency.frequencies.length, 6).map((index) => [
      formatNumber(frequency.frequencies[index], 5),
      formatNumber(frequency.real[index], 5),
      formatNumber(frequency.imag[index], 5),
    ]);
  }, [frequency]);

  const nicholsRows = useMemo(() => {
    if (!frequency) {
      return [];
    }
    return sampledIndices(frequency.frequencies.length, 6).map((index) => [
      formatNumber(frequency.frequencies[index], 5),
      formatNumber(frequency.phase_degrees[index], 2),
      formatNumber(frequency.magnitude_db[index], 3),
    ]);
  }, [frequency]);

  const nyquistSeries: PlotSeries[] = useMemo(
    () =>
      frequency
        ? [
            {
              label: "Nyquist",
              values: frequency.imag,
              color: "#1f5f99",
            },
          ]
        : [],
    [frequency],
  );

  const nicholsSeries: PlotSeries[] = useMemo(
    () =>
      frequency
        ? [
            {
              label: "Nichols",
              values: frequency.magnitude_db,
              color: "#8a4b08",
            },
          ]
        : [],
    [frequency],
  );

  const stepRows = useMemo(() => {
    if (!stepResult) {
      return [];
    }
    return sampledIndices(stepResult.time.length, 8).map((index) => [
      formatNumber(stepResult.time[index], 4),
      formatNumber(stepResult.input[index], 4),
      formatNumber(stepResult.output[index], 5),
    ]);
  }, [stepResult]);

  const stepSeries: PlotSeries[] = useMemo(
    () =>
      stepResult
        ? [
            {
              label: "Entrada",
              values: stepResult.input,
              color: "#8a4b08",
              dashed: true,
            },
            {
              label: "Salida de la planta",
              values: stepResult.output,
              color: "#1f5f99",
            },
          ]
        : [],
    [stepResult],
  );

  const impulseRows = useMemo(() => {
    if (!impulseResult) {
      return [];
    }
    return sampledIndices(impulseResult.time.length, 8).map((index) => [
      formatNumber(impulseResult.time[index], 4),
      formatNumber(impulseResult.input[index], 4),
      formatNumber(impulseResult.output[index], 5),
    ]);
  }, [impulseResult]);

  const impulseSeries: PlotSeries[] = useMemo(
    () =>
      impulseResult
        ? [
            {
              label: "Entrada",
              values: impulseResult.input,
              color: "#8a4b08",
              dashed: true,
            },
            {
              label: "Salida de la planta",
              values: impulseResult.output,
              color: "#1f5f99",
            },
          ]
        : [],
    [impulseResult],
  );

  const availableResults: { kind: ResultKind; label: string }[] = [];
  if (frequency) {
    availableResults.push({ kind: "frequency", label: "Respuesta en frecuencia" });
  }
  if (margins) {
    availableResults.push({ kind: "margins", label: "Márgenes de estabilidad" });
  }
  if (polesZeros) {
    availableResults.push({ kind: "poles_zeros", label: "Polos y ceros" });
  }
  if (rootLocus) {
    availableResults.push({ kind: "root_locus", label: "Lugar de las raíces" });
  }
  if (stepResult) {
    availableResults.push({ kind: "step", label: "Respuesta al escalón" });
  }
  if (impulseResult) {
    availableResults.push({ kind: "impulse", label: "Respuesta al impulso" });
  }
  if (tuning) {
    availableResults.push({ kind: "tuning", label: "Sintonización PID" });
  }
  if (manualResult) {
    availableResults.push({ kind: "manual", label: "Ajuste manual" });
  }
  if (closedLoop) {
    availableResults.push({ kind: "closed_loop", label: "Gang of Four (S/T)" });
  }
  if (sweepResult) {
    availableResults.push({ kind: "sweep", label: "Barrido PID" });
  }
  const activeResultKind =
    activeResult && availableResults.some((item) => item.kind === activeResult)
      ? activeResult
      : (availableResults[0]?.kind ?? null);

  return (
    <section aria-labelledby="classic-tools-title" className="panel">
      <p className="eyebrow">Análisis clásico y sintonización</p>
      <h2 id="classic-tools-title">Herramientas clásicas</h2>
      <p>
        Análisis de la planta seleccionada en lazo abierto. Bode, Nyquist, Nichols,
        márgenes, polos/ceros, respuesta al escalón/impulso y lugar de las raíces se
        calculan en el servidor; la UI solo presenta los datos.
      </p>
      <div className="subpanel">
        <p className="eyebrow">Configuración del análisis</p>
        <div className="field">
          <label htmlFor="classic-plant">Planta</label>
          <select
            id="classic-plant"
            value={plantId}
            onChange={(event) => setPlantId(event.target.value)}
          >
            <option value="">Selecciona una planta</option>
            {plants.map((plant) => (
              <option key={plant.id} value={plant.id}>
                {plant.name} ({plant.time_domain})
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="classic-save-name">Nombre para guardar análisis (opcional)</label>
          <input
            id="classic-save-name"
            value={saveName}
            onChange={(event) => setSaveName(event.target.value)}
            placeholder="Se usa el tipo de análisis si se deja vacío"
          />
        </div>
        <details>
          <summary>Parámetros avanzados de análisis</summary>
          <div className="grid-form">
            <label htmlFor="adv-min-freq">Frecuencia mínima (rad/s)</label>
            <input
              id="adv-min-freq"
              type="number"
              step="any"
              min="0"
              value={advMinFreq}
              onChange={(event) => setAdvMinFreq(event.target.value)}
              placeholder="Automático"
            />
            <label htmlFor="adv-max-freq">Frecuencia máxima (rad/s)</label>
            <input
              id="adv-max-freq"
              type="number"
              step="any"
              min="0"
              value={advMaxFreq}
              onChange={(event) => setAdvMaxFreq(event.target.value)}
              placeholder="Automático"
            />
            <label htmlFor="adv-points">Puntos de barrido</label>
            <input
              id="adv-points"
              type="number"
              step="1"
              min="10"
              max="2000"
              value={advPoints}
              onChange={(event) => setAdvPoints(event.target.value)}
            />
            <label htmlFor="adv-max-gain">Ganancia máxima (raíces)</label>
            <input
              id="adv-max-gain"
              type="number"
              step="any"
              min="0.0001"
              value={advMaxGain}
              onChange={(event) => setAdvMaxGain(event.target.value)}
            />
            <label htmlFor="adv-pade-order">Orden Padé (retardo continuo)</label>
            <input
              id="adv-pade-order"
              type="number"
              step="1"
              min="1"
              max="10"
              value={advPadeOrder}
              onChange={(event) => setAdvPadeOrder(event.target.value)}
            />
          </div>
        </details>
        <div className="button-row">
          <button
            type="button"
            onClick={() => void analyzeFrequency()}
            disabled={busy || !plantId}
          >
            Respuesta en frecuencia
          </button>
          <button
            type="button"
            onClick={() => void analyzeMargins()}
            disabled={busy || !plantId}
          >
            Márgenes de estabilidad
          </button>
          <button
            type="button"
            onClick={() => void analyzePolesZeros()}
            disabled={busy || !plantId}
          >
            Polos y ceros
          </button>
          <button
            type="button"
            onClick={() => void analyzeRootLocus()}
            disabled={busy || !plantId}
          >
            Lugar de las raíces
          </button>
        </div>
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
        {busy && <LoadingState label="Calculando en el servidor…" compact />}
      </div>

      {availableResults.length > 0 && (
        <div className="subpanel result-switcher">
          <p className="eyebrow">Resultados</p>
          <div className="button-row" role="group" aria-label="Resultados disponibles">
            {availableResults.map((item) => (
              <button
                key={item.kind}
                type="button"
                aria-label={`Mostrar ${item.label}`}
                aria-pressed={activeResultKind === item.kind}
                onClick={() => {
                  setActiveResult(item.kind);
                  setMessage(null);
                  focusResult();
                }}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {activeResultKind === "frequency" && frequency && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: respuesta en frecuencia"
        >
          <h3>Respuesta en frecuencia · {selectedPlant?.name}</h3>
          <button
            type="button"
            onClick={() =>
              void downloadResult(
                `/api/v1/plants/${plantId}/analysis/frequency?download=true`,
              )
            }
          >
            Descargar JSON de frecuencia
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void saveAnalysis(
                (name) => api.getPlantFrequency(plantId, {}, name),
                setFrequency,
                "Respuesta en frecuencia",
                "frequency",
              )
            }
          >
            Guardar análisis de frecuencia
          </button>
          <p>
            Dominio {frequency.time_domain} · {frequency.frequencies.length} puntos de
            frecuencia (rad/s).
          </p>
          <div className="chart-grid">
            <SimplePlot
              title="Magnitud de Bode"
              description="Magnitud en decibelios frente a la frecuencia en escala logarítmica."
              xValues={frequency.frequencies}
              xLabel="Frecuencia (rad/s, escala logarítmica)"
              yLabel="Magnitud (dB)"
              series={magnitudeSeries}
              logX
              referenceLines={[{ value: 0, label: "0 dB", color: "var(--plot-series-ref)" }]}
              tableCaption={`Muestras de magnitud de Bode para ${selectedPlant?.name ?? "la planta"}`}
              tableHeaders={["Frecuencia (rad/s)", "Magnitud (dB)", "Fase (°)"]}
              tableRows={frequencyRows}
            />
            <SimplePlot
              title="Fase de Bode"
              description="Fase en grados frente a la frecuencia en escala logarítmica."
              xValues={frequency.frequencies}
              xLabel="Frecuencia (rad/s, escala logarítmica)"
              yLabel="Fase (°)"
              series={phaseSeries}
              logX
              referenceLines={[{ value: -180, label: "−180°", color: "var(--color-danger-ink)" }]}
              tableCaption={`Muestras de fase de Bode para ${selectedPlant?.name ?? "la planta"}`}
              tableHeaders={["Frecuencia (rad/s)", "Magnitud (dB)", "Fase (°)"]}
              tableRows={frequencyRows}
            />
          </div>
          <div className="chart-grid">
            <SimplePlot
              title="Diagrama de Nyquist"
              description="Parte imaginaria frente a la parte real de la respuesta en frecuencia."
              xValues={frequency.real}
              xLabel="Parte real"
              yLabel="Parte imaginaria"
              series={nyquistSeries}
              referenceLines={[{ value: 0, label: "Im = 0", color: "var(--plot-series-ref)" }]}
              verticalMarkers={[{ value: -1, label: "Crítico (−1, j0)", color: "var(--color-danger-ink)" }]}
              tableCaption={`Muestras de Nyquist para ${selectedPlant?.name ?? "la planta"}`}
              tableHeaders={["Frecuencia (rad/s)", "Parte real", "Parte imaginaria"]}
              tableRows={nyquistRows}
            />
            <SimplePlot
              title="Diagrama de Nichols"
              description="Magnitud en decibelios frente a la fase en grados."
              xValues={frequency.phase_degrees}
              xLabel="Fase (°)"
              yLabel="Magnitud (dB)"
              series={nicholsSeries}
              tableCaption={`Muestras de Nichols para ${selectedPlant?.name ?? "la planta"}`}
              tableHeaders={["Frecuencia (rad/s)", "Fase (°)", "Magnitud (dB)"]}
              tableRows={nicholsRows}
            />
          </div>
        </div>
      )}

      {activeResultKind === "margins" && margins && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: márgenes de estabilidad"
        >
          <h3>Márgenes de estabilidad</h3>
          <button
            type="button"
            onClick={() =>
              void downloadResult(
                `/api/v1/plants/${plantId}/analysis/margins?download=true`,
              )
            }
          >
            Descargar JSON de márgenes
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void saveAnalysis(
                (name) => api.getPlantMargins(plantId, name),
                setMargins,
                "Márgenes de estabilidad",
                "margins",
              )
            }
          >
            Guardar márgenes
          </button>
          <dl className="metrics-list">
            <div>
              <dt>Margen de ganancia</dt>
              <dd>
                {margins.gain_margin_db === null
                  ? "No hay cruce de fase en el rango"
                  : `${formatNumber(margins.gain_margin_db, 3)} dB`}
              </dd>
            </div>
            <div>
              <dt>Margen de fase</dt>
              <dd>
                {margins.phase_margin_degrees === null
                  ? "No hay cruce de ganancia en el rango"
                  : `${formatNumber(margins.phase_margin_degrees, 3)}°`}
              </dd>
            </div>
            <div>
              <dt>Frecuencia de cruce de ganancia</dt>
              <dd>
                {margins.gain_crossover_frequency === null
                  ? "—"
                  : `${formatNumber(margins.gain_crossover_frequency, 5)} rad/s`}
              </dd>
            </div>
            <div>
              <dt>Frecuencia de cruce de fase</dt>
              <dd>
                {margins.phase_crossover_frequency === null
                  ? "—"
                  : `${formatNumber(margins.phase_crossover_frequency, 5)} rad/s`}
              </dd>
            </div>
          </dl>
        </div>
      )}

      {activeResultKind === "poles_zeros" && polesZeros && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: polos y ceros"
        >
          <h3>Polos y ceros</h3>
          <button
            type="button"
            onClick={() =>
              void downloadResult(
                `/api/v1/plants/${plantId}/analysis/poles-zeros?download=true`,
              )
            }
          >
            Descargar JSON de polos y ceros
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void saveAnalysis(
                (name) => api.getPlantPolesZeros(plantId, name),
                setPolesZeros,
                "Polos y ceros",
                "poles_zeros",
              )
            }
          >
            Guardar polos y ceros
          </button>
          <h4>Polos</h4>
          <ul>
            {polesZeros.poles.length === 0 ? (
              <li>Sin polos finitos.</li>
            ) : (
              polesZeros.poles.map((pole, index) => (
                <li key={`pole-${index}`}>{formatComplex(pole)}</li>
              ))
            )}
          </ul>
          <h4>Ceros</h4>
          <ul>
            {polesZeros.zeros.length === 0 ? (
              <li>Sin ceros finitos.</li>
            ) : (
              polesZeros.zeros.map((zero, index) => (
                <li key={`zero-${index}`}>{formatComplex(zero)}</li>
              ))
            )}
          </ul>
        </div>
      )}

      {activeResultKind === "root_locus" && rootLocus && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: lugar de las raíces"
        >
          <h3>Lugar de las raíces</h3>
          <button
            type="button"
            onClick={() =>
              void downloadResult(
                `/api/v1/plants/${plantId}/analysis/root-locus?download=true`,
              )
            }
          >
            Descargar JSON del lugar de las raíces
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void saveAnalysis(
                (name) =>
                  api.getPlantRootLocus(plantId, { max_gain: 100, points: 200 }, name),
                setRootLocus,
                "Lugar de las raíces",
                "root_locus",
              )
            }
          >
            Guardar lugar de las raíces
          </button>
          <p>
            Dominio {rootLocus.time_domain} · {rootLocus.gains.length} ganancias hasta{" "}
            {formatNumber(rootLocus.gains[rootLocus.gains.length - 1], 4)}. Se dibujan
            las ramas seguidas por proximidad y los puntos de bifurcación reales
            detectados.
          </p>
          {(rootLocus.branch_points ?? []).length > 0 && (
            <p>
              Puntos de bifurcación:{" "}
              {(rootLocus.branch_points ?? [])
                .map(
                  (point) =>
                    `K=${formatNumber(point.gain, 5)} en ${formatComplex(point.root)}`,
                )
                .join("; ")}
            </p>
          )}
          <RootLocusPlot result={rootLocus} />
        </div>
      )}

      <form
        onSubmit={analyzeStep}
        className="grid-form subpanel"
        aria-labelledby="step-analysis-title"
        aria-busy={busy}
      >
        <h3 id="step-analysis-title">Respuesta temporal en lazo abierto</h3>
        <label htmlFor="analysis-horizon">Horizonte</label>
        <input
          id="analysis-horizon"
          type="number"
          step="any"
          min="0.000001"
          value={horizon}
          onChange={(event) => setHorizon(event.target.value)}
          required
        />
        <label htmlFor="analysis-step">Paso</label>
        <input
          id="analysis-step"
          type="number"
          step="any"
          min="0.000001"
          value={stepSize}
          onChange={(event) => setStepSize(event.target.value)}
          required
        />
        <label htmlFor="analysis-initial-state">Estado inicial</label>
        <input
          id="analysis-initial-state"
          value={initialState}
          onChange={(event) => setInitialState(event.target.value)}
          placeholder="0"
          aria-describedby="analysis-initial-state-hint"
        />
        <p id="analysis-initial-state-hint" className="hint">
          Números separados por comas; deja vacío para el estado inicial por defecto.
        </p>
        <div className="button-row">
          <button type="submit" disabled={busy || !plantId}>
            Simular respuesta al escalón
          </button>
          <button
            type="button"
            onClick={() => void analyzeImpulse()}
            disabled={busy || !plantId}
          >
            Simular respuesta al impulso
          </button>
        </div>
      </form>
      {activeResultKind === "step" && stepResult && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: respuesta al escalón"
        >
          <h3>Respuesta al escalón en lazo abierto</h3>
          <button type="button" onClick={() => void downloadTemporal("step")}>
            Descargar JSON del escalón
          </button>
          <button
            type="button"
            disabled={busy || lastStepBody === null}
            onClick={() =>
              void saveAnalysis(
                (name) =>
                  api.getPlantStep(
                    plantId,
                    lastStepBody ?? {
                      horizon: Number(horizon),
                      step: Number(stepSize),
                      initial_state: [],
                      solver_options: {},
                    },
                    name,
                  ),
                setStepResult,
                "Respuesta al escalón",
                "step",
              )
            }
          >
            Guardar respuesta al escalón
          </button>
          <p>
            Dominio {stepResult.time_domain} · horizonte {stepResult.horizon} · paso{" "}
            {stepResult.step} · versión de simulación {stepResult.simulation_version}
          </p>
          {stepResult.diagnostics.length > 0 && (
            <p>Diagnósticos: {stepResult.diagnostics.join("; ")}</p>
          )}
          <SimplePlot
            title="Respuesta al escalón en lazo abierto"
            description="La entrada aplicada es un escalón unitario y la salida es la respuesta de la planta."
            xValues={stepResult.time}
            xLabel="Tiempo (s)"
            yLabel="Amplitud"
            series={stepSeries}
            tableCaption={`Muestras de la respuesta al escalón para ${selectedPlant?.name ?? "la planta"}`}
            tableHeaders={["Tiempo (s)", "Entrada", "Salida"]}
            tableRows={stepRows}
          />
        </div>
      )}

      {activeResultKind === "impulse" && impulseResult && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: respuesta al impulso"
        >
          <h3>Respuesta al impulso en lazo abierto</h3>
          <button type="button" onClick={() => void downloadTemporal("impulse")}>
            Descargar JSON del impulso
          </button>
          <button
            type="button"
            disabled={busy || lastImpulseBody === null}
            onClick={() =>
              void saveAnalysis(
                (name) =>
                  api.getPlantImpulse(
                    plantId,
                    lastImpulseBody ?? {
                      horizon: Number(horizon),
                      step: Number(stepSize),
                      initial_state: [],
                      solver_options: {},
                    },
                    name,
                  ),
                setImpulseResult,
                "Respuesta al impulso",
                "impulse",
              )
            }
          >
            Guardar respuesta al impulso
          </button>
          <p>
            Dominio {impulseResult.time_domain} · horizonte {impulseResult.horizon} · paso{" "}
            {impulseResult.step} · versión de simulación{" "}
            {impulseResult.simulation_version}
          </p>
          <p className="hint">
            En dominio continuo el impulso se aproxima por un pulso de duración igual al
            paso y área unitaria; en dominio discreto vale 1 en la primera muestra.
          </p>
          {impulseResult.diagnostics.length > 0 && (
            <p>Diagnósticos: {impulseResult.diagnostics.join("; ")}</p>
          )}
          <SimplePlot
            title="Respuesta al impulso en lazo abierto"
            description="La entrada es un impulso unitario (o su aproximación de área unitaria) y la salida es la respuesta de la planta."
            xValues={impulseResult.time}
            xLabel="Tiempo (s)"
            yLabel="Amplitud"
            series={impulseSeries}
            tableCaption={`Muestras de la respuesta al impulso para ${selectedPlant?.name ?? "la planta"}`}
            tableHeaders={["Tiempo (s)", "Entrada", "Salida"]}
            tableRows={impulseRows}
          />
        </div>
      )}

      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (tuningMethod === "manual") {
            void analyzeManualTuning();
          } else {
            void analyzeTuning();
          }
        }}
        className="grid-form subpanel"
        aria-labelledby="tuning-analysis-title"
        aria-busy={busy}
      >
        <h3 id="tuning-analysis-title">Sintonización PID</h3>
        <label htmlFor="tuning-method">Método</label>
        <select
          id="tuning-method"
          value={tuningMethod}
          onChange={(event) =>
            setTuningMethod(
              event.target.value as
                | "ziegler_nichols_ultimate"
                | "ziegler_nichols_open_loop"
                | "cohen_coon"
                | "fopdt_csv"
                | "manual",
            )
          }
        >
          <option value="ziegler_nichols_ultimate">Ziegler-Nichols (ciclo límite)</option>
          <option value="ziegler_nichols_open_loop">
            Ziegler-Nichols · lazo abierto (FOPDT)
          </option>
          <option value="cohen_coon">Cohen-Coon (desde FOPDT)</option>
          <option value="fopdt_csv">Ajuste FOPDT desde CSV</option>
          <option value="manual">Ajuste manual (lazo cerrado)</option>
        </select>
        <label htmlFor="tuning-controller-type">Controlador</label>
        <select
          id="tuning-controller-type"
          value={controllerType}
          onChange={(event) =>
            setControllerType(event.target.value as "p" | "pi" | "pid")
          }
        >
          <option value="p">P</option>
          <option value="pi">PI</option>
          <option value="pid">PID</option>
        </select>
        {(tuningMethod === "cohen_coon" || tuningMethod === "ziegler_nichols_open_loop") && (
          <>
            <label htmlFor="fopdt-gain">Ganancia K</label>
            <input
              id="fopdt-gain"
              type="number"
              step="any"
              value={fopdtGain}
              onChange={(event) => setFopdtGain(event.target.value)}
              required
            />
            <label htmlFor="fopdt-tau">Constante de tiempo τ</label>
            <input
              id="fopdt-tau"
              type="number"
              step="any"
              min="0"
              value={fopdtTimeConstant}
              onChange={(event) => setFopdtTimeConstant(event.target.value)}
              required
            />
            <label htmlFor="fopdt-delay">Tiempo muerto θ</label>
            <input
              id="fopdt-delay"
              type="number"
              step="any"
              min="0"
              value={fopdtDelay}
              onChange={(event) => setFopdtDelay(event.target.value)}
              required
            />
          </>
        )}
        {tuningMethod === "fopdt_csv" && (
          <>
            <label htmlFor="tuning-csv-file">Archivo CSV opcional</label>
            <input
              id="tuning-csv-file"
              type="file"
              accept=".csv,text/csv,text/plain"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (!file) {
                  return;
                }
                setTuningCsvName(file.name);
                void file.text().then(setTuningCsv);
              }}
            />
            {tuningCsvName && <p className="hint">Archivo: {tuningCsvName}</p>}
            <label htmlFor="tuning-csv">Contenido CSV (tiempo, respuesta)</label>
            <textarea
              id="tuning-csv"
              rows={5}
              value={tuningCsv}
              onChange={(event) => setTuningCsv(event.target.value)}
              placeholder={"time,response\n0,0\n1,0.5\n2,1.0"}
              required
            />
            <label htmlFor="tuning-step-amplitude">Amplitud del escalón</label>
            <input
              id="tuning-step-amplitude"
              type="number"
              step="any"
              min="0"
              value={stepAmplitude}
              onChange={(event) => setStepAmplitude(event.target.value)}
              required
            />
          </>
        )}
        {tuningMethod === "manual" && (
          <>
            <label htmlFor="manual-kp">Kp</label>
            <input
              id="manual-kp"
              type="number"
              step="any"
              value={manualKp}
              onChange={(event) => setManualKp(event.target.value)}
              required
            />
            <label htmlFor="manual-ki">Ki</label>
            <input
              id="manual-ki"
              type="number"
              step="any"
              value={manualKi}
              onChange={(event) => setManualKi(event.target.value)}
              required
            />
            <label htmlFor="manual-kd">Kd</label>
            <input
              id="manual-kd"
              type="number"
              step="any"
              value={manualKd}
              onChange={(event) => setManualKd(event.target.value)}
              required
            />
            <label htmlFor="manual-output-min">Salida mínima (opcional)</label>
            <input
              id="manual-output-min"
              type="number"
              step="any"
              value={manualOutputMin}
              onChange={(event) => setManualOutputMin(event.target.value)}
            />
            <label htmlFor="manual-output-max">Salida máxima (opcional)</label>
            <input
              id="manual-output-max"
              type="number"
              step="any"
              value={manualOutputMax}
              onChange={(event) => setManualOutputMax(event.target.value)}
            />
            <label htmlFor="manual-horizon">Horizonte</label>
            <input
              id="manual-horizon"
              type="number"
              step="any"
              min="0"
              value={manualHorizon}
              onChange={(event) => setManualHorizon(event.target.value)}
              required
            />
            <label htmlFor="manual-step">Paso</label>
            <input
              id="manual-step"
              type="number"
              step="any"
              min="0"
              value={manualStep}
              onChange={(event) => setManualStep(event.target.value)}
              required
            />
          </>
        )}
        <button type="submit" disabled={busy || !plantId}>
          Calcular ganancias
        </button>
      </form>
      {activeResultKind === "tuning" && tuning && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: sintonización PID"
        >
          <h3>Ganancias · {tuning.method}</h3>
          <button type="button" onClick={() => void downloadTuning()}>
            Descargar JSON de sintonización
          </button>
          <button
            type="button"
            disabled={busy || lastTuningBody === null}
            onClick={() =>
              void saveAnalysis(
                (name) => api.tunePid(plantId, lastTuningBody ?? {}, name),
                setTuning,
                "Sintonización",
                "tuning",
              )
            }
          >
            Guardar sintonización
          </button>
          <button
            type="button"
            className="button-primary"
            disabled={busy}
            onClick={() =>
              void createPidControllerFromGains(
                tuning.gains,
                `PID ${tuning.method}`,
              )
            }
          >
            Crear controlador PID
          </button>
          <p>
            Tipo {tuning.controller_type.toUpperCase()}
            {tuning.ultimate_gain !== null &&
              ` · ganancia última ${formatNumber(tuning.ultimate_gain, 5)} · período último ${formatNumber(tuning.ultimate_period, 5)} s`}
            {tuning.fopdt !== null &&
              ` · FOPDT K=${formatNumber(tuning.fopdt.gain, 5)}, τ=${formatNumber(tuning.fopdt.time_constant, 5)} s, θ=${formatNumber(tuning.fopdt.delay, 5)} s`}
          </p>
          <dl className="metrics-list">
            <div>
              <dt>Kp</dt>
              <dd>{formatNumber(tuning.gains.kp, 6)}</dd>
            </div>
            <div>
              <dt>Ki</dt>
              <dd>{formatNumber(tuning.gains.ki, 6)}</dd>
            </div>
            <div>
              <dt>Kd</dt>
              <dd>{formatNumber(tuning.gains.kd, 6)}</dd>
            </div>
          </dl>
          {tuning.fit !== null && (
            <p className="hint">
              Ajuste: {tuning.fit.samples} muestras · escalón{" "}
              {formatNumber(tuning.fit.step_amplitude, 4)} · RMSE{" "}
              {formatNumber(tuning.fit.rmse, 6)} · RMSE relativo{" "}
              {formatNumber(tuning.fit.relative_rmse, 6)}
            </p>
          )}
          <p className="hint">
            Copia estos valores al crear un bloque PID en «Controladores» o guarda el
            análisis como artefacto del proyecto.
          </p>
        </div>
      )}
      {activeResultKind === "manual" && manualResult && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: ajuste manual en lazo cerrado"
        >
          <h3>Ajuste manual en lazo cerrado</h3>
          <button
            type="button"
            onClick={() =>
              void downloadResult(
                `/api/v1/plants/${plantId}/tuning/manual?download=true`,
                buildManualTuningBody(),
              )
            }
          >
            Descargar JSON del ajuste manual
          </button>
          <button
            type="button"
            disabled={busy || lastManualBody === null}
            onClick={() =>
              void saveAnalysis(
                (name) => api.manualTune(plantId, lastManualBody ?? {}, name),
                setManualResult,
                "Ajuste manual",
                "manual",
              )
            }
          >
            Guardar ajuste manual
          </button>
          <button
            type="button"
            className="button-primary"
            disabled={busy}
            onClick={() =>
              void createPidControllerFromGains(
                manualResult.gains,
                "PID manual",
                manualResult.output_min,
                manualResult.output_max,
              )
            }
          >
            Crear controlador PID
          </button>
          <p>
            PID Kp={formatNumber(manualResult.gains.kp, 6)} · Ki=
            {formatNumber(manualResult.gains.ki, 6)} · Kd=
            {formatNumber(manualResult.gains.kd, 6)} · horizonte{" "}
            {formatNumber(manualResult.horizon, 3)} s · paso{" "}
            {formatNumber(manualResult.step, 3)} s
          </p>
          <dl className="metrics-list">
            {Object.entries(manualResult.metrics).map(([key, value]) => (
              <div key={key}>
                <dt>{key.toUpperCase()}</dt>
                <dd>{formatNumber(value, 6)}</dd>
              </div>
            ))}
          </dl>
          {manualResult.diagnostics.length > 0 && (
            <p>Diagnósticos: {manualResult.diagnostics.join("; ")}</p>
          )}
          <SimplePlot
            title="Respuesta con ajuste manual"
            description="Respuesta al escalón en lazo cerrado con las ganancias PID indicadas y la salida de control aplicada."
            xValues={manualResult.time}
            xLabel="Tiempo (s)"
            yLabel="Amplitud"
            series={manualSeries}
            tableCaption={`Muestras del ajuste manual para ${selectedPlant?.name ?? "la planta"}`}
            tableHeaders={["Tiempo (s)", "Referencia", "Salida", "Control"]}
            tableRows={manualRows}
          />
        </div>
      )}
      <form
        onSubmit={(event) => void analyzeClosedLoop(event)}
        className="grid-form subpanel"
        aria-labelledby="closed-loop-title"
        aria-busy={busy}
      >
        <h3 id="closed-loop-title">Sensibilidades en lazo cerrado (Gang of Four)</h3>
        <label htmlFor="cl-kp">Kp</label>
        <input
          id="cl-kp"
          type="number"
          step="any"
          value={clKp}
          onChange={(event) => setClKp(event.target.value)}
        />
        <label htmlFor="cl-ki">Ki</label>
        <input
          id="cl-ki"
          type="number"
          step="any"
          value={clKi}
          onChange={(event) => setClKi(event.target.value)}
        />
        <label htmlFor="cl-kd">Kd</label>
        <input
          id="cl-kd"
          type="number"
          step="any"
          value={clKd}
          onChange={(event) => setClKd(event.target.value)}
        />
        <button type="submit" disabled={busy || !plantId}>
          Calcular Gang of Four
        </button>
      </form>
      {activeResultKind === "closed_loop" && closedLoop && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: sensibilidades en lazo cerrado"
        >
          <h3>Sensibilidades (S, T, CS, PS)</h3>
          <div className="button-row">
            <button
              type="button"
              disabled={lastClosedLoopBody === null}
              onClick={() =>
                void downloadResult(
                  `/api/v1/plants/${plantId}/analysis/closed-loop?download=true`,
                  lastClosedLoopBody ?? {},
                )
              }
            >
              Descargar JSON Gang of Four
            </button>
            <button
              type="button"
              disabled={busy || lastClosedLoopBody === null}
              onClick={() =>
                void saveAnalysis(
                  (name) => api.getPlantClosedLoop(plantId, lastClosedLoopBody ?? {}, name),
                  setClosedLoop,
                  "Sensibilidades en lazo cerrado",
                  "closed_loop",
                )
              }
            >
              Guardar Gang of Four
            </button>
          </div>
          <dl className="metrics-list">
            <div>
              <dt>Pico Ms = máx |S|</dt>
              <dd>{formatNumber(closedLoop.ms_peak, 4)}</dd>
            </div>
            <div>
              <dt>Pico Mt = máx |T|</dt>
              <dd>{formatNumber(closedLoop.mt_peak, 4)}</dd>
            </div>
          </dl>
          <SimplePlot
            title="Sensibilidades Gang of Four"
            description="Magnitud en dB de S, T, CS y PS frente a la frecuencia."
            xValues={closedLoop.frequencies}
            xLabel="Frecuencia (rad/s, escala logarítmica)"
            yLabel="Magnitud (dB)"
            logX
            referenceLines={[{ value: 0, label: "0 dB", color: "var(--plot-series-ref)" }]}
            series={[
              { label: "S (sensibilidad)", values: closedLoop.sensitivity_db, color: "var(--plot-series-1)" },
              { label: "T (complementaria)", values: closedLoop.complementary_db, color: "var(--plot-series-2)" },
              { label: "CS (esfuerzo)", values: closedLoop.control_sensitivity_db, color: "#34d399", dashed: true },
              { label: "PS (carga)", values: closedLoop.load_sensitivity_db, color: "#a78bfa", dashed: true },
            ]}
            tableCaption="Muestras Gang of Four"
            tableHeaders={["ω (rad/s)", "S (dB)", "T (dB)", "CS (dB)", "PS (dB)"]}
            tableRows={sampledIndices(closedLoop.frequencies.length, 6).map((index) => [
              formatNumber(closedLoop.frequencies[index], 4),
              formatNumber(closedLoop.sensitivity_db[index], 3),
              formatNumber(closedLoop.complementary_db[index], 3),
              formatNumber(closedLoop.control_sensitivity_db[index], 3),
              formatNumber(closedLoop.load_sensitivity_db[index], 3),
            ])}
          />
        </div>
      )}

      <form
        onSubmit={(event) => void analyzeSweep(event)}
        className="grid-form subpanel"
        aria-labelledby="sweep-title"
        aria-busy={busy}
      >
        <h3 id="sweep-title">Barrido paramétrico PID</h3>
        <label htmlFor="sweep-param">Parámetro a barrer</label>
        <select
          id="sweep-param"
          value={sweepParam}
          onChange={(event) => setSweepParam(event.target.value as "kp" | "ki" | "kd")}
        >
          <option value="kp">Kp</option>
          <option value="ki">Ki</option>
          <option value="kd">Kd</option>
        </select>
        <label htmlFor="sweep-values">Valores (2 a 6, comas)</label>
        <input
          id="sweep-values"
          value={sweepValues}
          onChange={(event) => setSweepValues(event.target.value)}
        />
        <label htmlFor="sweep-horizon">Horizonte (s)</label>
        <input
          id="sweep-horizon"
          type="number"
          step="any"
          min="0.0001"
          value={sweepHorizon}
          onChange={(event) => setSweepHorizon(event.target.value)}
        />
        <label htmlFor="sweep-step">Paso (s)</label>
        <input
          id="sweep-step"
          type="number"
          step="any"
          min="0.0001"
          value={sweepStep}
          onChange={(event) => setSweepStep(event.target.value)}
        />
        <button type="submit" disabled={busy || !plantId}>
          Ejecutar barrido
        </button>
      </form>
      {activeResultKind === "sweep" && sweepResult && (
        <div
          className="result-box result-focus"
          ref={resultFocusRef}
          tabIndex={-1}
          role="region"
          aria-label="Resultado: barrido paramétrico PID"
        >
          <h3>Barrido de {sweepResult.parameter}</h3>
          <div className="button-row">
            <button
              type="button"
              disabled={lastSweepBody === null}
              onClick={() =>
                void downloadResult(
                  `/api/v1/plants/${plantId}/analysis/sweep?download=true`,
                  lastSweepBody ?? {},
                )
              }
            >
              Descargar JSON del barrido
            </button>
            <button
              type="button"
              disabled={busy || lastSweepBody === null}
              onClick={() =>
                void saveAnalysis(
                  (name) => api.runPlantSweep(plantId, lastSweepBody ?? {}, name),
                  setSweepResult,
                  "Barrido paramétrico PID",
                  "sweep",
                )
              }
            >
              Guardar barrido paramétrico
            </button>
          </div>
          <SimplePlot
            title={`Barrido paramétrico · ${sweepResult.parameter}`}
            description="Familia de respuestas al escalón variando el parámetro seleccionado."
            xValues={sweepResult.runs[0]?.time ?? []}
            xLabel="Tiempo (s)"
            yLabel="Salida"
            referenceLines={[{ value: 1, label: "Ref = 1", color: "var(--plot-series-ref)" }]}
            series={sweepResult.runs.map((runItem, idx) => ({
              label: `${sweepResult.parameter}=${runItem.value}`,
              values: runItem.output,
              xValues: runItem.time,
              color: ["#38bdf8", "#fbbf24", "#34d399", "#a78bfa", "#f87171", "#94a3b8"][
                idx % 6
              ],
              dashed: idx % 2 === 1,
            }))}
            tableCaption="Resumen del barrido paramétrico"
            tableHeaders={[sweepResult.parameter, "Mp (%)", "ts 2% (s)", "IAE"]}
            tableRows={sweepResult.runs.map((runItem) => [
              runItem.value,
              formatNumber(runItem.metrics.overshoot_percent, 2),
              formatNumber(runItem.metrics.settling_time_2pct, 3),
              formatNumber(runItem.metrics.iae, 4),
            ])}
          />
        </div>
      )}
      <div className="subpanel">
        <p className="eyebrow">Trazabilidad</p>
        <h3>Análisis guardados</h3>
        {savedError && (
          <p role="alert" className="error">
            {savedError}
          </p>
        )}
        {savedLoading ? (
          <LoadingState label="Cargando análisis guardados…" compact />
        ) : savedAnalyses.length === 0 ? (
          <EmptyState title="Aún no hay análisis guardados en este proyecto">
            Usa los botones «Guardar» de cada resultado para conservarlo como artefacto
            del proyecto.
          </EmptyState>
        ) : (
          <ul className="resource-list">
            {savedAnalyses.map((analysis) => (
              <li key={analysis.id}>
                <div className="resource-main">
                  <strong>{analysis.name || analysis.kind}</strong>
                  <span className="resource-meta">
                    {analysis.kind} · motor {analysis.engine_version} ·{" "}
                    {new Date(analysis.created_at).toLocaleString("es-ES")}
                  </span>
                </div>
                {analysis.artifact && (
                  <a href={api.savedAnalysisArtifactUrl(analysis.id)} download>
                    Descargar JSON
                  </a>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
