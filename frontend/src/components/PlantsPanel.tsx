import { useState, type FormEvent } from "react";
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

export default function PlantsPanel({ projectId, plants, onChanged }: Props) {
  const [name, setName] = useState("Planta de primer orden");
  const [timeDomain, setTimeDomain] = useState<"continuous" | "discrete">("continuous");
  const [numerator, setNumerator] = useState("1");
  const [denominator, setDenominator] = useState("1, 1");
  const [sampleTime, setSampleTime] = useState("0.1");
  const [delaySamples, setDelaySamples] = useState("0");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await api.createPlant(projectId, {
        name,
        description: null,
        representation: "transfer_function",
        time_domain: timeDomain,
        numerator: parseList(numerator, "Numerador"),
        denominator: parseList(denominator, "Denominador"),
        sample_time: timeDomain === "discrete" ? Number(sampleTime) : null,
        delay_samples: Number(delaySamples),
      });
      await onChanged();
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="plants-title" className="panel">
      <h2 id="plants-title">Plantas</h2>
      <ul>
        {plants.map((plant) => (
          <li key={plant.id}>
            <strong>{plant.name}</strong> — {plant.time_domain}, G(s) =
            [{plant.numerator.join(", ")}] / [{plant.denominator.join(", ")}]
            {plant.sample_time ? `, T=${plant.sample_time}` : ""}
            {plant.delay_samples ? `, retardo=${plant.delay_samples}` : ""}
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
        <label htmlFor="plant-domain">Dominio temporal</label>
        <select
          id="plant-domain"
          value={timeDomain}
          onChange={(event) => setTimeDomain(event.target.value as "continuous" | "discrete")}
        >
          <option value="continuous">Continuo</option>
          <option value="discrete">Discreto</option>
        </select>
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
        {timeDomain === "discrete" && (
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
    </section>
  );
}
