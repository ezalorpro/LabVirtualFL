import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { ApiError, api, type Plant, type StepAnalysisResponse } from "../api";
import { EmptyState, LoadingState } from "./Feedback";
import ConfirmArchiveButton from "./ConfirmArchiveButton";
import PlantVisual, { formatPolynomial } from "./PlantVisual";
import SimplePlot, { type PlotSeries } from "./SimplePlot";

type Props = {
  projectId: string;
  plants: Plant[];
  onChanged: () => Promise<void>;
};

function parseList(value: string, label: string): number[] {
  const parts = value
    .split(/[,\s]+/)
    .map((item) => item.trim())
    .filter(Boolean);
  if (parts.length === 0) {
    throw new Error(`${label} no puede estar vacío.`);
  }
  const numbers = parts.map(Number);
  if (numbers.some((item) => !Number.isFinite(item))) {
    throw new Error(`${label} debe contener solo números.`);
  }
  return numbers;
}

function parseMatrix(value: string, label: string): number[][] {
  const rows = value
    .split(/[;\n]+/)
    .map((row) => row.trim())
    .filter(Boolean);
  if (rows.length === 0) {
    throw new Error(`${label} no puede estar vacía.`);
  }
  return rows.map((row, index) => parseList(row, `${label}, fila ${index + 1}`));
}

function describePlant(plant: Plant): string {
  if (plant.representation === "state_space") {
    return `espacio de estados, ${plant.a?.[0]?.length ?? 0} estados`;
  }
  const variable = plant.time_domain === "discrete" ? "z" : "s";
  return `G(${variable}) = ${formatPolynomial(plant.numerator ?? [], variable)} / (${formatPolynomial(
    plant.denominator ?? [],
    variable,
  )})`;
}

function matrixToInput(matrix: number[][] | null): string {
  return (matrix ?? []).map((row) => row.join(", ")).join("; ");
}

function defaultPreviewSettings(plant: Plant): { horizon: string; step: string } {
  if (plant.time_domain === "discrete") {
    const sample =
      plant.sample_time !== null && plant.sample_time > 0 ? plant.sample_time : 0.1;
    return {
      horizon: String(Number((sample * 50).toPrecision(6))),
      step: String(sample),
    };
  }
  return { horizon: "5", step: "0.02" };
}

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

function formatValue(value: number, digits = 4): string {
  return Number(value.toFixed(digits)).toString();
}

export default function PlantsPanel({ projectId, plants, onChanged }: Props) {
  const [name, setName] = useState("Planta de primer orden");
  const [description, setDescription] = useState("");
  const [representation, setRepresentation] = useState<"transfer_function" | "state_space">(
    "transfer_function",
  );
  const [timeDomain, setTimeDomain] = useState<"continuous" | "discrete">("continuous");
  const [numerator, setNumerator] = useState("1");
  const [denominator, setDenominator] = useState("1, 1");
  const [matrixA, setMatrixA] = useState("0, 1; -1, -2");
  const [matrixB, setMatrixB] = useState("0; 1");
  const [matrixC, setMatrixC] = useState("1, 0");
  const [matrixD, setMatrixD] = useState("0");
  const [sampleTime, setSampleTime] = useState("0.1");
  const [delaySamples, setDelaySamples] = useState("0");
  const [delaySeconds, setDelaySeconds] = useState("0");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editingPlantId, setEditingPlantId] = useState<string | null>(null);
  const [selectedPlantId, setSelectedPlantId] = useState("");
  const [preview, setPreview] = useState<StepAnalysisResponse | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [previewBusy, setPreviewBusy] = useState(false);
  const [previewHorizon, setPreviewHorizon] = useState("5");
  const [previewStep, setPreviewStep] = useState("0.02");
  const previewRequestRef = useRef(0);
  const [discretizePlantId, setDiscretizePlantId] = useState("");
  const [discretizeName, setDiscretizeName] = useState("");
  const [discretizeMethod, setDiscretizeMethod] = useState("zoh");
  const [discretizeSampleTime, setDiscretizeSampleTime] = useState("0.1");
  const [discretizeError, setDiscretizeError] = useState<string | null>(null);
  const [discretizeNotice, setDiscretizeNotice] = useState<string | null>(null);
  const [discretizeBusy, setDiscretizeBusy] = useState(false);

  const continuousPlants = useMemo(
    () => plants.filter((plant) => plant.time_domain === "continuous"),
    [plants],
  );
  const selectedPlant = useMemo(
    () => plants.find((plant) => plant.id === selectedPlantId) ?? null,
    [plants, selectedPlantId],
  );

  useEffect(() => {
    previewRequestRef.current += 1;
    resetForm();
    setSelectedPlantId("");
    setPreview(null);
    setPreviewError(null);
    setPreviewBusy(false);
    setError(null);
    setNotice(null);
    setDiscretizePlantId("");
    setDiscretizeName("");
    setDiscretizeError(null);
    setDiscretizeNotice(null);
  }, [projectId]);

  useEffect(() => {
    if (!continuousPlants.some((plant) => plant.id === discretizePlantId)) {
      const first = continuousPlants[0];
      setDiscretizePlantId(first?.id ?? "");
      setDiscretizeName(first ? `${first.name} discreta` : "");
    }
  }, [continuousPlants, discretizePlantId]);

  useEffect(() => {
    if (plants.length === 0) {
      if (selectedPlantId) {
        setSelectedPlantId("");
      }
      return;
    }
    if (!plants.some((plant) => plant.id === selectedPlantId)) {
      setSelectedPlantId(plants[0].id);
    }
  }, [plants, selectedPlantId]);

  const selectedPlantSignature = selectedPlant
    ? JSON.stringify({
        name: selectedPlant.name,
        description: selectedPlant.description,
        representation: selectedPlant.representation,
        time_domain: selectedPlant.time_domain,
        numerator: selectedPlant.numerator,
        denominator: selectedPlant.denominator,
        a: selectedPlant.a,
        b: selectedPlant.b,
        c: selectedPlant.c,
        d: selectedPlant.d,
        sample_time: selectedPlant.sample_time,
        delay_samples: selectedPlant.delay_samples,
        delay_seconds: selectedPlant.delay_seconds,
      })
    : "";

  async function loadPreview(plant: Plant, horizonValue: string, stepValue: string) {
    const requestId = previewRequestRef.current + 1;
    previewRequestRef.current = requestId;
    const horizon = Number(horizonValue);
    const step = Number(stepValue);
    if (
      !horizonValue.trim() ||
      !stepValue.trim() ||
      !Number.isFinite(horizon) ||
      horizon <= 0 ||
      !Number.isFinite(step) ||
      step <= 0
    ) {
      setPreviewBusy(false);
      setPreviewError("El horizonte y el paso deben ser números positivos.");
      return;
    }
    setPreviewBusy(true);
    setPreviewError(null);
    try {
      const result = await api.getPlantStep(plant.id, {
        horizon,
        step,
        initial_state: [],
        solver_options: {},
      });
      if (requestId === previewRequestRef.current) {
        setPreview(result);
      }
    } catch (caught) {
      if (requestId === previewRequestRef.current) {
        setPreview(null);
        setPreviewError(
          caught instanceof ApiError || caught instanceof Error
            ? caught.message
            : "No se pudo obtener la respuesta al escalón.",
        );
      }
    } finally {
      if (requestId === previewRequestRef.current) {
        setPreviewBusy(false);
      }
    }
  }

  useEffect(() => {
    if (!selectedPlant) {
      setPreview(null);
      setPreviewError(null);
      setPreviewBusy(false);
      return;
    }
    const settings = defaultPreviewSettings(selectedPlant);
    setPreviewHorizon(settings.horizon);
    setPreviewStep(settings.step);
    void loadPreview(selectedPlant, settings.horizon, settings.step);
    // La vista se recalcula solo cuando cambia la planta seleccionada o su definición.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedPlantId, selectedPlantSignature]);

  function resetForm() {
    setName("Planta de primer orden");
    setDescription("");
    setRepresentation("transfer_function");
    setTimeDomain("continuous");
    setNumerator("1");
    setDenominator("1, 1");
    setMatrixA("0, 1; -1, -2");
    setMatrixB("0; 1");
    setMatrixC("1, 0");
    setMatrixD("0");
    setSampleTime("0.1");
    setDelaySamples("0");
    setDelaySeconds("0");
    setEditingPlantId(null);
  }

  function startEditing(plant: Plant) {
    setError(null);
    setNotice(null);
    setEditingPlantId(plant.id);
    setName(plant.name);
    setDescription(plant.description ?? "");
    setRepresentation(plant.representation);
    setTimeDomain(plant.time_domain);
    if (plant.representation === "transfer_function") {
      setNumerator((plant.numerator ?? []).join(", "));
      setDenominator((plant.denominator ?? []).join(", "));
    } else {
      setMatrixA(matrixToInput(plant.a));
      setMatrixB(matrixToInput(plant.b));
      setMatrixC(matrixToInput(plant.c));
      setMatrixD(matrixToInput(plant.d));
    }
    setSampleTime(plant.sample_time === null ? "0.1" : String(plant.sample_time));
    setDelaySamples(String(plant.delay_samples));
    setDelaySeconds(String(plant.delay_seconds));
    setSelectedPlantId(plant.id);
    window.requestAnimationFrame(() => {
      document.getElementById("plant-form-title")?.scrollIntoView({ block: "start" });
    });
  }

  function cancelEditing() {
    setError(null);
    setNotice(null);
    resetForm();
  }

  async function savePlant(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const body: Record<string, unknown> = {
        name,
        description: description.trim() || null,
        representation,
        time_domain: timeDomain,
        sample_time: timeDomain === "discrete" ? Number(sampleTime) : null,
        delay_samples: timeDomain === "discrete" ? Number(delaySamples) : 0,
        delay_seconds: timeDomain === "continuous" ? Number(delaySeconds) : 0,
      };
      if (representation === "transfer_function") {
        body.numerator = parseList(numerator, "Numerador");
        body.denominator = parseList(denominator, "Denominador");
      } else {
        body.a = parseMatrix(matrixA, "Matriz A");
        body.b = parseMatrix(matrixB, "Matriz B");
        body.c = parseMatrix(matrixC, "Matriz C");
        body.d = parseMatrix(matrixD, "Matriz D");
      }
      const saved = editingPlantId
        ? await api.updatePlant(editingPlantId, body)
        : await api.createPlant(projectId, body);
      const wasEditing = editingPlantId !== null;
      await onChanged();
      setSelectedPlantId(saved.id);
      resetForm();
      setNotice(
        wasEditing
          ? `Planta actualizada: ${saved.name}.`
          : `Planta creada: ${saved.name}.`,
      );
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  async function discretize(event: FormEvent) {
    event.preventDefault();
    setDiscretizeError(null);
    setDiscretizeNotice(null);
    if (!discretizePlantId) {
      setDiscretizeError("Selecciona una planta continua para discretizar.");
      return;
    }
    setDiscretizeBusy(true);
    try {
      const created = await api.discretizePlant(discretizePlantId, {
        name: discretizeName,
        description: null,
        sample_time: Number(discretizeSampleTime),
        method: discretizeMethod,
      });
      await onChanged();
      setSelectedPlantId(created.id);
      setDiscretizeNotice(
        `Planta discreta creada: ${created.name} con método ${discretizeMethod}.`,
      );
    } catch (caught) {
      setDiscretizeError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setDiscretizeBusy(false);
    }
  }

  const previewSeries: PlotSeries[] = preview
    ? [
        {
          label: "Entrada",
          values: preview.input,
          color: "#8a4b08",
          dashed: true,
        },
        {
          label: "Salida de la planta",
          values: preview.output,
          color: "#1f5f99",
        },
      ]
    : [];

  return (
    <section aria-labelledby="plants-title" className="panel">
      <p className="eyebrow">Modelos de planta</p>
      <h2 id="plants-title">Plantas</h2>
      {plants.length === 0 ? (
        <EmptyState title="Aún no hay plantas en este proyecto">
          Crea una función de transferencia o un modelo en espacio de estados para
          simular y analizar el lazo.
        </EmptyState>
      ) : (
        <ul className="resource-list">
          {plants.map((plant) => (
            <li key={plant.id}>
              <div className="resource-main">
                <strong>{plant.name}</strong>
                <span className="resource-meta">
                  <span className="badge">{plant.time_domain}</span>{" "}
                  {describePlant(plant)}
                  {plant.sample_time ? `, T=${plant.sample_time}` : ""}
                  {plant.delay_samples ? `, retardo=${plant.delay_samples} muestras` : ""}
                  {plant.delay_seconds ? `, retardo=${plant.delay_seconds} s` : ""}
                </span>
              </div>
              <div className="button-row">
                <button
                  type="button"
                  aria-label={`Ver ${plant.name}`}
                  aria-pressed={selectedPlantId === plant.id}
                  onClick={() => setSelectedPlantId(plant.id)}
                >
                  Ver
                </button>
                <button
                  type="button"
                  aria-label={`Editar ${plant.name}`}
                  disabled={busy}
                  onClick={() => startEditing(plant)}
                >
                  Editar
                </button>
                <ConfirmArchiveButton
                  label="Archivar"
                  ariaLabel={`Archivar ${plant.name}`}
                  disabled={busy}
                  onConfirm={async () => {
                    setError(null);
                    try {
                      await api.archivePlant(plant.id);
                      await onChanged();
                    } catch (caught) {
                      setError(
                        caught instanceof ApiError || caught instanceof Error
                          ? caught.message
                          : "No se pudo archivar la planta.",
                      );
                    }
                  }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}

      {selectedPlant ? (
        <div className="subpanel plant-preview-panel">
          <p className="eyebrow">Vista de la planta</p>
          <div className="panel-head">
            <h3>{selectedPlant.name}</h3>
            <p className="panel-meta">Respuesta calculada en el servidor</p>
          </div>
          <p className="hint">
            Inspecta la estructura, la ecuación y la respuesta al escalón. La gráfica usa
            el mismo análisis clásico que «Herramientas clásicas».
          </p>
          <PlantVisual plant={selectedPlant} />
          <div className="preview-controls">
            <div className="field">
              <label htmlFor="plant-preview-horizon">Horizonte de la vista</label>
              <input
                id="plant-preview-horizon"
                type="number"
                step="any"
                min="0.000001"
                value={previewHorizon}
                onChange={(event) => setPreviewHorizon(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="plant-preview-step">Paso de la vista</label>
              <input
                id="plant-preview-step"
                type="number"
                step="any"
                min="0.000001"
                value={previewStep}
                onChange={(event) => setPreviewStep(event.target.value)}
              />
            </div>
            <button
              type="button"
              onClick={() => void loadPreview(selectedPlant, previewHorizon, previewStep)}
              disabled={previewBusy}
            >
              {previewBusy ? "Calculando…" : "Actualizar vista"}
            </button>
          </div>
          {previewError && (
            <p role="alert" className="error">
              {previewError}
            </p>
          )}
          {previewBusy && (
            <LoadingState label="Calculando respuesta al escalón…" compact />
          )}
          {preview && (
            <SimplePlot
              title={`Respuesta al escalón · ${selectedPlant.name}`}
              description={`Respuesta de salida de ${selectedPlant.name} ante un escalón unitario; la entrada aplicada se muestra con línea discontinua.`}
              xValues={preview.time}
              xLabel="Tiempo (s)"
              yLabel="Amplitud"
              series={previewSeries}
              tableCaption={`Muestras de la respuesta al escalón de ${selectedPlant.name}`}
              tableHeaders={["Tiempo (s)", "Entrada", "Salida"]}
              tableRows={sampledIndices(preview.time.length, 8).map((index) => [
                formatValue(preview.time[index] ?? 0),
                formatValue(preview.input[index] ?? 0),
                formatValue(preview.output[index] ?? 0, 5),
              ])}
            />
          )}
          {preview && preview.diagnostics.length > 0 && (
            <p className="hint">Diagnósticos: {preview.diagnostics.join("; ")}</p>
          )}
        </div>
      ) : null}

      <form
        onSubmit={savePlant}
        className="grid-form"
        aria-labelledby="plant-form-title"
        aria-busy={busy}
      >
        <p className="form-title" id="plant-form-title">
          {editingPlantId ? `Editar planta · ${name}` : "Nueva planta"}
        </p>
        <label htmlFor="plant-name">Nombre</label>
        <input
          id="plant-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <label htmlFor="plant-description">Descripción (opcional)</label>
        <input
          id="plant-description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />
        <label htmlFor="plant-representation">Representación</label>
        <select
          id="plant-representation"
          value={representation}
          onChange={(event) =>
            setRepresentation(event.target.value as "transfer_function" | "state_space")
          }
        >
          <option value="transfer_function">Función de transferencia</option>
          <option value="state_space">Espacio de estados</option>
        </select>
        <label htmlFor="plant-domain">Dominio temporal</label>
        <select
          id="plant-domain"
          value={timeDomain}
          onChange={(event) => setTimeDomain(event.target.value as "continuous" | "discrete")}
        >
          <option value="continuous">Continuo</option>
          <option value="discrete">Discreto</option>
        </select>
        {representation === "transfer_function" ? (
          <>
            <label htmlFor="plant-numerator">Numerador (coeficientes)</label>
            <input
              id="plant-numerator"
              value={numerator}
              onChange={(event) => setNumerator(event.target.value)}
              required
              aria-describedby="plant-coeff-hint"
            />
            <label htmlFor="plant-denominator">Denominador (coeficientes)</label>
            <input
              id="plant-denominator"
              value={denominator}
              onChange={(event) => setDenominator(event.target.value)}
              required
              aria-describedby="plant-coeff-hint"
            />
          </>
        ) : (
          <>
            <label htmlFor="plant-matrix-a">Matriz A (filas separadas por ;)</label>
            <input
              id="plant-matrix-a"
              value={matrixA}
              onChange={(event) => setMatrixA(event.target.value)}
              required
            />
            <label htmlFor="plant-matrix-b">Matriz B</label>
            <input
              id="plant-matrix-b"
              value={matrixB}
              onChange={(event) => setMatrixB(event.target.value)}
              required
            />
            <label htmlFor="plant-matrix-c">Matriz C</label>
            <input
              id="plant-matrix-c"
              value={matrixC}
              onChange={(event) => setMatrixC(event.target.value)}
              required
            />
            <label htmlFor="plant-matrix-d">Matriz D</label>
            <input
              id="plant-matrix-d"
              value={matrixD}
              onChange={(event) => setMatrixD(event.target.value)}
              required
            />
          </>
        )}
        <p id="plant-coeff-hint" className="hint field-span">
          {representation === "transfer_function"
            ? "Coeficientes en orden descendente de potencias, separados por comas o espacios."
            : "Matrices con filas separadas por punto y coma y entradas por comas o espacios."}
        </p>
        {timeDomain === "discrete" ? (
          <>
            <label htmlFor="plant-sample-time">Tiempo de muestreo</label>
            <input
              id="plant-sample-time"
              type="number"
              step="any"
              value={sampleTime}
              onChange={(event) => setSampleTime(event.target.value)}
              required
            />
            <label htmlFor="plant-delay">Retardo en muestras</label>
            <input
              id="plant-delay"
              type="number"
              min="0"
              step="1"
              value={delaySamples}
              onChange={(event) => setDelaySamples(event.target.value)}
            />
          </>
        ) : (
          <>
            <label htmlFor="plant-delay-seconds">Retardo en segundos (opcional)</label>
            <input
              id="plant-delay-seconds"
              type="number"
              step="any"
              min="0"
              value={delaySeconds}
              onChange={(event) => setDelaySeconds(event.target.value)}
            />
          </>
        )}
        <div className="button-row">
          <button type="submit" disabled={busy}>
            {busy
              ? editingPlantId
                ? "Actualizando…"
                : "Guardando…"
              : editingPlantId
                ? "Actualizar planta"
                : "Crear planta"}
          </button>
          {editingPlantId ? (
            <button type="button" onClick={cancelEditing}>
              Cancelar edición
            </button>
          ) : null}
        </div>
      </form>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="hint">
          {notice}
        </p>
      )}
      <div className="subpanel">
        <p className="eyebrow">Conversión de dominio</p>
        <h3 id="discretize-title">Discretizar planta continua</h3>
        {continuousPlants.length === 0 ? (
          <EmptyState title="No hay plantas continuas para discretizar">
            Crea una planta continua para generar una equivalente discreta con los métodos
            del legado.
          </EmptyState>
        ) : (
          <form
            onSubmit={discretize}
            className="grid-form"
            aria-labelledby="discretize-title"
            aria-busy={discretizeBusy}
          >
            <p className="form-title">Parámetros de discretización</p>
            <label htmlFor="discretize-plant">Planta continua</label>
            <select
              id="discretize-plant"
              value={discretizePlantId}
              onChange={(event) => {
                setDiscretizePlantId(event.target.value);
                const selected = continuousPlants.find(
                  (plant) => plant.id === event.target.value,
                );
                setDiscretizeName(selected ? `${selected.name} discreta` : "");
              }}
            >
              {continuousPlants.map((plant) => (
                <option key={plant.id} value={plant.id}>
                  {plant.name}
                </option>
              ))}
            </select>
            <label htmlFor="discretize-name">Nombre de la nueva planta</label>
            <input
              id="discretize-name"
              value={discretizeName}
              onChange={(event) => setDiscretizeName(event.target.value)}
              required
            />
            <label htmlFor="discretize-method">Método de discretización</label>
            <select
              id="discretize-method"
              value={discretizeMethod}
              onChange={(event) => setDiscretizeMethod(event.target.value)}
            >
              <option value="zoh">ZOH (retención de orden cero)</option>
              <option value="foh">FOH (retención de primer orden)</option>
              <option value="backward_diff">Diferencia hacia atrás</option>
              <option value="euler">Euler explícito</option>
              <option value="tustin">Tustin / bilineal</option>
              <option value="matched">Polos y ceros coincidentes</option>
              <option value="impulse">Invarianza al impulso</option>
            </select>
            <label htmlFor="discretize-sample-time">Tiempo de muestreo</label>
            <input
              id="discretize-sample-time"
              type="number"
              step="any"
              min="0.000001"
              value={discretizeSampleTime}
              onChange={(event) => setDiscretizeSampleTime(event.target.value)}
              required
            />
            <button type="submit" disabled={discretizeBusy}>
              {discretizeBusy ? "Discretizando…" : "Crear planta discreta"}
            </button>
          </form>
        )}
        {discretizeError && (
          <p role="alert" className="error">
            {discretizeError}
          </p>
        )}
        {discretizeNotice && (
          <p role="status" className="hint">
            {discretizeNotice}
          </p>
        )}
      </div>
    </section>
  );
}
