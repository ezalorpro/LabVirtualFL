import { useState, type FormEvent } from "react";
import { ApiError, api, type Project } from "../api";

type Props = {
  projects: Project[];
  selectedId: string;
  loading: boolean;
  onSelect: (id: string) => void;
  onChanged: () => Promise<void>;
};

export default function ProjectBar({
  projects,
  selectedId,
  loading,
  onSelect,
  onChanged,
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
    <section aria-labelledby="projects-title" className="panel project-bar">
      <div className="panel-head">
        <div>
          <p className="eyebrow">Espacio de trabajo</p>
          <h2 id="projects-title">Proyectos</h2>
        </div>
        <p className="panel-meta" role={loading ? "status" : undefined}>
          {loading ? "Cargando proyectos…" : `${projects.length} proyecto(s)`}
        </p>
      </div>

      <div className="project-bar-grid">
        <div className="field">
          <label htmlFor="project-select">Proyecto activo</label>
          <select
            id="project-select"
            value={selectedId}
            disabled={loading && projects.length === 0}
            onChange={(event) => onSelect(event.target.value)}
          >
            <option value="">Selecciona un proyecto</option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
          {selectedProject ? (
            <p className="hint">
              {selectedProject.description ?? "Proyecto sin descripción."}
            </p>
          ) : (
            <p className="hint">
              Selecciona un proyecto existente o crea uno nuevo para empezar.
            </p>
          )}
        </div>

        <form
          onSubmit={create}
          className="inline-form project-create"
          aria-labelledby="projects-title"
        >
          <div className="field">
            <label htmlFor="project-name">Nuevo proyecto</label>
            <input
              id="project-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="project-description">Descripción (opcional)</label>
            <input
              id="project-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </div>
          <button type="submit" disabled={busy}>
            {busy ? "Creando…" : "Crear proyecto"}
          </button>
        </form>
      </div>

      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}
