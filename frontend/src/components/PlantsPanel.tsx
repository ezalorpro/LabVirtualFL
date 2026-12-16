import { useEffect, useState, type FormEvent } from "react";
import { ApiError, api, type Plant } from "../api";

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
  return `G(s) = [${(plant.numerator ?? []).join(", ")}] / [${(plant.denominator ?? []).join(", ")}]`;
}

export default function PlantsPanel({ projectId, plants, onChanged }: Props) {
  const [name, setName] = useState("Planta de primer orden");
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
  const [busy, setBusy] = useState(false);
  const [discretizePlantId, setDiscretizePlantId] = useState("");
  const [discretizeName, setDiscretizeName] = useState("");
  const [discretizeMethod, setDiscretizeMethod] = useState("zoh");
  const [discretizeSampleTime, setDiscretizeSampleTime] = useState("0.1");
  const [discretizeError, setDiscretizeError] = useState<string | null>(null);
  const [discretizeNotice, setDiscretizeNotice] = useState<string | null>(null);
  const [discretizeBusy, setDiscretizeBusy] = useState(false);

  const continuousPlants = plants.filter((plant) => plant.time_domain === "continuous");

  useEffect(() => {
    if (!continuousPlants.some((plant) => plant.id === discretizePlantId)) {
      const first = continuousPlants[0];
      setDiscretizePlantId(first?.id ?? "");
      setDiscretizeName(first ? `${first.name} discreta` : "");
    }
  }, [continuousPlants, discretizePlantId]);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const body: Record<string, unknown> = {
        name,
        description: null,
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
      await api.createPlant(projectId, body);
      await onChanged();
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
      setDiscretizeNotice(
        `Planta discreta creada: ${created.name} con método ${discretizeMethod}.`,
      );
      await onChanged();
    } catch (caught) {
      setDiscretizeError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setDiscretizeBusy(false);
    }
  }

  return (
    <section aria-labelledby="plants-title" className="panel">
      <h2 id="plants-title">Plantas</h2>
      <ul>
        {plants.map((plant) => (
          <li key={plant.id}>
            <strong>{plant.name}</strong> — {plant.time_domain}, {describePlant(plant)}
            {plant.sample_time ? `, T=${plant.sample_time}` : ""}
            {plant.delay_samples ? `, retardo=${plant.delay_samples} muestras` : ""}
            {plant.delay_seconds ? `, retardo=${plant.delay_seconds} s` : ""}
          </li>
        ))}
      </ul>
      <form onSubmit={create} className="grid-form" aria-labelledby="plants-title">
        <label htmlFor="plant-name">Nombre</label>
        <input
          id="plant-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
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
            />
            <label htmlFor="plant-denominator">Denominador (coeficientes)</label>
            <input
              id="plant-denominator"
              value={denominator}
              onChange={(event) => setDenominator(event.target.value)}
              required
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
        <button type="submit" disabled={busy}>
          {busy ? "Guardando…" : "Crear planta"}
        </button>
      </form>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <h3>Discretizar planta continua</h3>
      {continuousPlants.length === 0 ? (
        <p className="hint">
          Crea una planta continua para generar una equivalente discreta con los métodos del
          legado.
        </p>
      ) : (
        <form
          onSubmit={discretize}
          className="grid-form"
          aria-labelledby="plants-title"
        >
          <label htmlFor="discretize-plant">Planta continua</label>
          <select
            id="discretize-plant"
            value={discretizePlantId}
            onChange={(event) => {
              setDiscretizePlantId(event.target.value);
              const selected = continuousPlants.find((plant) => plant.id === event.target.value);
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
    </section>
  );
}
