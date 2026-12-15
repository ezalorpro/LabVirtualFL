import { useState, type FormEvent } from "react";
import { ApiError, api, type Project } from "../api";

type Props = {
  projects: Project[];
  selectedId: string;
  onSelect: (id: string) => void;
  onChanged: () => Promise<void>;
};

export default function ProjectBar({ projects, selectedId, onSelect, onChanged }: Props) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      const project = await api.createProject({ name, description: description || null });
      setName("");
      setDescription("");
      await onChanged();
      onSelect(project.id);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "No se pudo crear el proyecto.");
    }
  }

  return (
    <section aria-labelledby="projects-title" className="panel">
      <h2 id="projects-title">Proyectos</h2>
      <label htmlFor="project-select">Proyecto activo</label>
      <select
        id="project-select"
        value={selectedId}
        onChange={(event) => onSelect(event.target.value)}
      >
        <option value="">Selecciona un proyecto</option>
        {projects.map((project) => (
          <option key={project.id} value={project.id}>
            {project.name}
          </option>
        ))}
      </select>
      <form onSubmit={create} className="inline-form" aria-labelledby="projects-title">
        <label htmlFor="project-name">Nuevo proyecto</label>
        <input
          id="project-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <label htmlFor="project-description">Descripción (opcional)</label>
        <input
          id="project-description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />
        <button type="submit">Crear proyecto</button>
      </form>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}
