import { useCallback, useEffect, useState } from "react";
import { ApiError, api, type ExampleSummary } from "../api";
import { EmptyState, ErrorBanner, LoadingState } from "./Feedback";

type Props = {
  onCreated: (projectId: string) => void | Promise<void>;
};

export default function ExamplesPanel({ onCreated }: Props) {
  const [examples, setExamples] = useState<ExampleSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadExamples = useCallback(async () => {
    setLoading(true);
    try {
      const loaded = await api.listExamples();
      setExamples(loaded);
      setError(null);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo cargar el catálogo de ejemplos.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadExamples();
  }, [loadExamples]);

  async function createFromExample(example: ExampleSummary) {
    setBusyId(example.id);
    setError(null);
    setNotice(null);
    try {
      const result = await api.instantiateExample(example.id);
      await onCreated(result.project.id);
      const simulationCount = result.simulations?.length ?? 0;
      setNotice(
        `Proyecto creado: ${result.project.name}${
          simulationCount > 0
            ? ` · ${simulationCount} simulación(es) en cola de ejecución`
            : ""
        }.`,
      );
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
      <div className="panel-head">
        <div>
          <p className="eyebrow">Apoyo</p>
          <h2 id="examples-title">Catálogo de ejemplos</h2>
        </div>
        {!loading ? (
          <p className="panel-meta">{examples.length} ejemplo(s)</p>
        ) : null}
      </div>
      <p className="panel-lead">
        Ejemplos propios listos para crear un proyecto nuevo con planta, sistema difuso y
        controlador. Están pensados para explorar el flujo sin partir de una hoja vacía.
      </p>
      {error && <ErrorBanner message={error} onRetry={() => void loadExamples()} />}
      {notice && (
        <p role="status" className="hint">
          {notice}
        </p>
      )}
      {loading ? (
        <LoadingState label="Cargando catálogo de ejemplos…" />
      ) : examples.length === 0 ? (
        <EmptyState title="El catálogo de ejemplos está vacío">
          Todavía no hay ejemplos disponibles en esta instalación.
        </EmptyState>
      ) : (
        <ul className="example-grid" aria-label="Ejemplos disponibles">
          {examples.map((example) => (
            <li key={example.id} className="example-card">
              <div>
                <strong>{example.name}</strong>
                <p>{example.description}</p>
              </div>
              <p className="tag-row">
                {example.tags.map((tag) => (
                  <span key={tag} className="tag">
                    {tag}
                  </span>
                ))}
              </p>
              <p className="hint">
                {example.resource_counts.plants} planta(s) ·{" "}
                {example.resource_counts.fuzzy_systems} sistema(s) difuso(s) ·{" "}
                {example.resource_counts.controllers} controlador(es)
                {example.resource_counts.simulations > 0
                  ? ` · ${example.resource_counts.simulations} simulación(es) lista(s)`
                  : ""}
              </p>
              {example.resource_counts.simulations > 0 && (
                <p className="hint">
                  Al crear el proyecto, las simulaciones se encolan y ejecutan
                  automáticamente en el servidor.
                </p>
              )}
              <button
                type="button"
                className="button-primary"
                onClick={() => void createFromExample(example)}
                disabled={busyId !== null}
              >
                {busyId === example.id ? "Creando proyecto…" : "Crear proyecto de ejemplo"}
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
