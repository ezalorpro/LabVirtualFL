import { useState, type FormEvent } from "react";
import { ApiError, api, type Project } from "../api";
import type { WorkbenchTheme } from "../theme";

type Props = {
  projects: Project[];
  selectedId: string;
  loading: boolean;
  onSelect: (id: string) => void;
  onChanged: () => Promise<void>;
  theme: WorkbenchTheme;
  onToggleTheme: () => void;
  splitView: boolean;
  onToggleSplit: () => void;
  onQuickSimulate: () => void;
};

export default function ProjectBar({
  projects,
  selectedId,
  loading,
  onSelect,
  onChanged,
  theme,
  onToggleTheme,
  splitView,
  onToggleSplit,
  onQuickSimulate,
}: Props) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const selectedProject = projects.find((project) => project.id === selectedId);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const project = await api.createProject({ name, description: description || null });
      setName("");
      setDescription("");
      await onChanged();
      onSelect(project.id);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "No se pudo crear el proyecto.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <header className="workbench-topbar">
      <div className="topbar-row">
        <div className="topbar-brand">
          <svg
            className="topbar-brand-mark"
            viewBox="0 0 40 40"
            width="28"
            height="28"
            aria-hidden="true"
            focusable="false"
          >
            <rect
              x="1"
              y="1"
              width="38"
              height="38"
              rx="10"
              fill="#0b4a7d"
              stroke="#7dd3fc"
              strokeWidth="1.5"
            />
            <path
              d="M7 29 H33"
              stroke="#7dd3fc"
              strokeWidth="1.2"
              strokeDasharray="2 3"
              opacity="0.6"
            />
            <path
              d="M8 27 C13 27 12 11 18 11 C23 11 21 17 26 17 C29 17 30 19 32 19"
              fill="none"
              stroke="#fbbf24"
              strokeWidth="2.8"
              strokeLinecap="round"
            />
          </svg>
          <div className="topbar-brand-text">
            <h1 className="topbar-title">LabVirtualFL</h1>
            <span className="topbar-subtitle">Control difuso · local</span>
          </div>
        </div>

        <div className="topbar-project-select">
          <label htmlFor="project-select" className="sr-only">
            Proyecto activo
          </label>
          <select
            id="project-select"
            value={selectedId}
            disabled={loading && projects.length === 0}
            title={selectedProject?.description ?? "Proyecto activo"}
            onChange={(event) => onSelect(event.target.value)}
          >
            <option value="">Selecciona un proyecto</option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
          <span className="topbar-status" role={loading ? "status" : undefined}>
            {loading ? "Cargando proyectos…" : `${projects.length} proy.`}
          </span>
        </div>

        <form
          onSubmit={create}
          className="topbar-create-form"
          aria-label="Crear nuevo proyecto"
        >
          <label htmlFor="project-name" className="sr-only">
            Nuevo proyecto
          </label>
          <input
            id="project-name"
            placeholder="Nuevo proyecto…"
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
          />
          <label htmlFor="project-description" className="sr-only">
            Descripción (opcional)
          </label>
          <input
            id="project-description"
            placeholder="Descripción (opcional)"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
          <button type="submit" className="button-xs button-primary" disabled={busy}>
            {busy ? "Creando…" : "Crear proyecto"}
          </button>
        </form>

        <div className="topbar-actions">
          <button
            type="button"
            className="button-xs topbar-toggle"
            aria-pressed={splitView}
            onClick={onToggleSplit}
            title="Mostrar el Canvas del Lazo en paralelo con la vista activa"
          >
            Split 50/50
          </button>
          <button
            type="button"
            className="button-xs topbar-toggle"
            aria-label={
              theme === "dark"
                ? "Oscuro IDE — Cambiar tema visual"
                : "Claro Aula — Cambiar tema visual"
            }
            aria-pressed={theme === "light"}
            onClick={onToggleTheme}
            title={theme === "dark" ? "Cambiar a Claro Aula" : "Cambiar a Oscuro IDE"}
          >
            {theme === "dark" ? "Oscuro IDE" : "Claro Aula"}
          </button>
          <button
            type="button"
            className="button-xs button-run"
            onClick={onQuickSimulate}
            title="Ir a Simulaciones para configurar y ejecutar"
          >
            ▶ Simular
          </button>
        </div>
      </div>

      {error && (
        <p role="alert" className="error topbar-error">
          {error}
        </p>
      )}
    </header>
  );
}
