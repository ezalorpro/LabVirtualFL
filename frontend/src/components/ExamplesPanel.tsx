import { useEffect, useState } from "react";
import { ApiError, api, type ExampleSummary } from "../api";

type Props = {
  onCreated: (projectId: string) => void | Promise<void>;
};

export default function ExamplesPanel({ onCreated }: Props) {
  const [examples, setExamples] = useState<ExampleSummary[]>([]);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void api
      .listExamples()
      .then((loaded) => {
        if (active) {
          setExamples(loaded);
        }
      })
      .catch((caught) => {
        if (active) {
          setError(
            caught instanceof ApiError || caught instanceof Error
              ? caught.message
              : "No se pudo cargar el catálogo de ejemplos.",
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  async function createFromExample(example: ExampleSummary) {
    setBusyId(example.id);
    setError(null);
    setNotice(null);
    try {
      const result = await api.instantiateExample(example.id);
      setNotice(`Proyecto creado: ${result.project.name}.`);
      await onCreated(result.project.id);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo crear el proyecto de ejemplo.",
      );
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section aria-labelledby="examples-title" className="panel">
      <h2 id="examples-title">Catálogo de ejemplos</h2>
      <p>
        Ejemplos propios listos para crear un proyecto nuevo con planta, sistema difuso
        y controlador. Están pensados para explorar el flujo sin partir de una hoja vacía.
      </p>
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
      <ul>
        {examples.map((example) => (
          <li key={example.id}>
            <strong>{example.name}</strong>
            <p>{example.description}</p>
            <p className="hint">
              {example.tags.join(" · ")} · {example.resource_counts.plants} planta(s) ·{" "}
              {example.resource_counts.fuzzy_systems} sistema(s) difuso(s) ·{" "}
              {example.resource_counts.controllers} controlador(es)
            </p>
            <button
              type="button"
              onClick={() => void createFromExample(example)}
              disabled={busyId !== null}
            >
              {busyId === example.id ? "Creando proyecto…" : "Crear proyecto de ejemplo"}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
