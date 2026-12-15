import { useEffect, useState, type FormEvent } from "react";
import { ApiError, api, type Controller, type FuzzySystemSummary } from "../api";

type Props = {
  projectId: string;
  controllers: Controller[];
  fuzzySystems: FuzzySystemSummary[];
  onChanged: () => Promise<void>;
};

export default function ControllersPanel({
  projectId,
  controllers,
  fuzzySystems,
  onChanged,
}: Props) {
  const [name, setName] = useState("Controlador");
  const [kind, setKind] = useState<"pid" | "fuzzy">("fuzzy");
  const [kp, setKp] = useState("1");
  const [ki, setKi] = useState("0");
  const [kd, setKd] = useState("0");
  const [outputMin, setOutputMin] = useState("");
  const [outputMax, setOutputMax] = useState("");
  const [fuzzySystemId, setFuzzySystemId] = useState("");
  const [outputVariable, setOutputVariable] = useState("control");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!fuzzySystemId && fuzzySystems.length > 0) {
      setFuzzySystemId(fuzzySystems[0].id);
    }
  }, [fuzzySystemId, fuzzySystems]);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const definition =
        kind === "pid"
          ? {
              kp: Number(kp),
              ki: Number(ki),
              kd: Number(kd),
              output_min: outputMin === "" ? null : Number(outputMin),
              output_max: outputMax === "" ? null : Number(outputMax),
            }
          : {
              fuzzy_system_id: fuzzySystemId,
              input_map: { error: "error" },
              output_variable: outputVariable,
            };
      await api.createController(projectId, {
        name,
        description: null,
        kind,
        definition,
      });
      await onChanged();
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="controllers-title" className="panel">
      <h2 id="controllers-title">Controladores</h2>
      <ul>
        {controllers.map((controller) => (
          <li key={controller.id}>
            <strong>{controller.name}</strong> — {controller.kind}
            {controller.fuzzy_system_id
              ? ` (sistema difuso ${controller.fuzzy_system_id.slice(0, 8)}…)`
              : ""}
          </li>
        ))}
      </ul>
      <form
        onSubmit={create}
        className="grid-form"
        aria-labelledby="controllers-title"
      >
        <label htmlFor="controller-name">Nombre</label>
        <input
          id="controller-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <label htmlFor="controller-kind">Tipo</label>
        <select
          id="controller-kind"
          value={kind}
          onChange={(event) => setKind(event.target.value as "pid" | "fuzzy")}
        >
          <option value="fuzzy">Bloque difuso</option>
          <option value="pid">PID clásico</option>
        </select>
        {kind === "pid" ? (
          <>
            <label htmlFor="controller-kp">kp</label>
            <input
              id="controller-kp"
              type="number"
              step="any"
              value={kp}
              onChange={(event) => setKp(event.target.value)}
            />
            <label htmlFor="controller-ki">ki</label>
            <input
              id="controller-ki"
              type="number"
              step="any"
              value={ki}
              onChange={(event) => setKi(event.target.value)}
            />
            <label htmlFor="controller-kd">kd</label>
            <input
              id="controller-kd"
              type="number"
              step="any"
              value={kd}
              onChange={(event) => setKd(event.target.value)}
            />
            <label htmlFor="controller-out-min">Límite inferior (opcional)</label>
            <input
              id="controller-out-min"
              type="number"
              step="any"
              value={outputMin}
              onChange={(event) => setOutputMin(event.target.value)}
            />
            <label htmlFor="controller-out-max">Límite superior (opcional)</label>
            <input
              id="controller-out-max"
              type="number"
              step="any"
              value={outputMax}
              onChange={(event) => setOutputMax(event.target.value)}
            />
          </>
        ) : (
          <>
            <label htmlFor="controller-fuzzy">Sistema difuso</label>
            <select
              id="controller-fuzzy"
              value={fuzzySystemId}
              onChange={(event) => setFuzzySystemId(event.target.value)}
              required
            >
              <option value="">Selecciona</option>
              {fuzzySystems.map((system) => (
                <option key={system.id} value={system.id}>
                  {system.name} ({system.inference_type})
                </option>
              ))}
            </select>
            <label htmlFor="controller-output-var">Variable de salida</label>
            <input
              id="controller-output-var"
              value={outputVariable}
              onChange={(event) => setOutputVariable(event.target.value)}
              required
            />
          </>
        )}
        <button type="submit" disabled={busy}>
          {busy ? "Guardando…" : "Crear controlador"}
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
