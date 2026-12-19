import { useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  api,
  type Controller,
  type FuzzySystemSummary,
  type Plant,
  type Project,
  type Simulation,
} from "../api";
import type { SectionId } from "../navigation";
import ConfirmArchiveButton from "./ConfirmArchiveButton";

type Props = {
  project: Project;
  plants: Plant[];
  fuzzySystems: FuzzySystemSummary[];
  controllers: Controller[];
  simulations: Simulation[];
  onNavigate: (section: SectionId) => void;
  onProjectChanged: () => Promise<void>;
  onProjectArchived: () => Promise<void>;
};

const QUICK_LINKS: {
  id: SectionId;
  title: string;
  description: string;
}[] = [
  {
    id: "plantas",
    title: "Plantas",
    description: "Modelos continuos o discretos, espacio de estados y discretización.",
  },
  {
    id: "sistemas",
    title: "Sistemas difusos",
    description: "Editor Mamdani/TSK, intercambio FIS/JSON y superficies de respuesta.",
  },
  {
    id: "controladores",
    title: "Controladores",
    description: "Bloques PID, difusos e híbridos con plantillas de composición.",
  },
  {
    id: "simulaciones",
    title: "Simulaciones",
    description: "Configura el lazo, ejecuta en el servidor y revisa el resultado.",
  },
  {
    id: "comparacion",
    title: "Comparación",
    description: "Superpone de dos a cuatro ejecuciones y exporta el conjunto.",
  },
  {
    id: "clasicas",
    title: "Herramientas clásicas",
    description: "Bode, Nyquist, Nichols, lugar de raíces y sintonización PID.",
  },
];

type NextStep = {
  message: string;
  target: SectionId;
  actionLabel: string;
};

function nextStepFor(
  plants: Plant[],
  fuzzySystems: FuzzySystemSummary[],
  controllers: Controller[],
  simulations: Simulation[],
): NextStep {
  const active = simulations.filter(
    (simulation) => simulation.status === "queued" || simulation.status === "running",
  ).length;
  const succeeded = simulations.filter(
    (simulation) => simulation.status === "succeeded",
  ).length;
  if (plants.length === 0) {
    return {
      message: "Define al menos una planta para poder simular o analizar el lazo.",
      target: "plantas",
      actionLabel: "Ir a Plantas",
    };
  }
  if (fuzzySystems.length === 0 && controllers.length === 0) {
    return {
      message:
        "Crea un sistema difuso o un controlador clásico para empezar a controlar la planta.",
      target: "sistemas",
      actionLabel: "Ir a Sistemas difusos",
    };
  }
  if (controllers.length === 0) {
    return {
      message:
        "Ya hay sistemas difusos; crea un controlador que los use o un bloque PID.",
      target: "controladores",
      actionLabel: "Ir a Controladores",
    };
  }
  if (simulations.length === 0) {
    return {
      message: "Configura y ejecuta una simulación en lazo cerrado.",
      target: "simulaciones",
      actionLabel: "Ir a Simulaciones",
    };
  }
  if (active > 0) {
    return {
      message: `Hay ${active} simulación(es) en curso. Sigue su estado en el historial.`,
      target: "simulaciones",
      actionLabel: "Ver Simulaciones",
    };
  }
  if (succeeded >= 2) {
    return {
      message:
        "Compara las ejecuciones terminadas o revisa la planta en Herramientas clásicas.",
      target: "comparacion",
      actionLabel: "Ir a Comparación",
    };
  }
  return {
    message:
      "Revisa el resultado de la simulación o ejecuta otra para poder comparar.",
    target: "simulaciones",
    actionLabel: "Ir a Simulaciones",
  };
}

export default function ProjectOverview({
  project,
  plants,
  fuzzySystems,
  controllers,
  simulations,
  onNavigate,
  onProjectChanged,
  onProjectArchived,
}: Props) {
  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState(project.name);
  const [editDescription, setEditDescription] = useState(project.description ?? "");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setEditing(false);
    setNotice(null);
    setError(null);
  }, [project.id]);

  useEffect(() => {
    setEditName(project.name);
    setEditDescription(project.description ?? "");
  }, [project.name, project.description]);

  async function saveProject(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await api.updateProject(project.id, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      });
      await onProjectChanged();
      setEditing(false);
      setNotice("Proyecto actualizado.");
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo actualizar el proyecto.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleExportReport() {
    setError(null);
    setNotice(null);
    try {
      const filename = await api.downloadProjectReport(project.id);
      setNotice(`Informe descargado: ${filename}.`);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo descargar el informe.",
      );
    }
  }

  async function handleArchive() {
    setError(null);
    try {
      await api.archiveProject(project.id);
      await onProjectArchived();
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo archivar el proyecto.",
      );
    }
  }

  const activeSimulations = simulations.filter(
    (simulation) => simulation.status === "queued" || simulation.status === "running",
  ).length;
  const next = nextStepFor(plants, fuzzySystems, controllers, simulations);

  return (
    <section className="panel overview" aria-labelledby="overview-title">
      <div className="panel-head">
        <div>
          <p className="eyebrow">Resumen del proyecto</p>
          <h2 id="overview-title">{project.name}</h2>
        </div>
        <div className="button-row">
          <button
            type="button"
            className="button-xs"
            onClick={() => setEditing((current) => !current)}
          >
            {editing ? "Cancelar edición" : "Renombrar proyecto"}
          </button>
          <button
            type="button"
            className="button-xs"
            onClick={() => void handleExportReport()}
          >
            Exportar informe (.md)
          </button>
          <ConfirmArchiveButton
            label="Archivar proyecto"
            confirmLabel="Confirmar archivado"
            ariaLabel={`Archivar proyecto ${project.name}`}
            onConfirm={handleArchive}
          />
        </div>
      </div>
      <p className="panel-lead">
        {project.description ??
          "Proyecto sin descripción. Usa las secciones laterales para preparar la planta, el controlador y las ejecuciones."}
      </p>
      {editing ? (
        <form className="grid-form subpanel" onSubmit={saveProject} aria-busy={busy}>
          <label htmlFor="overview-project-name">Nombre del proyecto</label>
          <input
            id="overview-project-name"
            value={editName}
            onChange={(event) => setEditName(event.target.value)}
            required
          />
          <label htmlFor="overview-project-description">Descripción</label>
          <input
            id="overview-project-description"
            value={editDescription}
            onChange={(event) => setEditDescription(event.target.value)}
          />
          <button type="submit" disabled={busy}>
            {busy ? "Guardando…" : "Guardar proyecto"}
          </button>
        </form>
      ) : null}
      {notice && (
        <p role="status" className="hint">
          {notice}
        </p>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}

      <section className="overview-section" aria-labelledby="overview-status-title">
        <h3 id="overview-status-title">Estado del proyecto</h3>
        <dl className="metrics-list overview-metrics">
          <div>
            <dt>Plantas</dt>
            <dd>{plants.length}</dd>
          </div>
          <div>
            <dt>Sistemas difusos</dt>
            <dd>{fuzzySystems.length}</dd>
          </div>
          <div>
            <dt>Controladores</dt>
            <dd>{controllers.length}</dd>
          </div>
          <div>
            <dt>Simulaciones</dt>
            <dd>{simulations.length}</dd>
          </div>
          <div>
            <dt>En curso</dt>
            <dd>{activeSimulations}</dd>
          </div>
        </dl>
      </section>

      <section className="overview-next" aria-labelledby="overview-next-title">
        <p className="eyebrow">Siguiente paso sugerido</p>
        <h3 id="overview-next-title">{next.actionLabel}</h3>
        <p>{next.message}</p>
        <button
          type="button"
          className="button-primary"
          onClick={() => onNavigate(next.target)}
        >
          {next.actionLabel}
        </button>
      </section>

      <section className="overview-section" aria-labelledby="overview-links-title">
        <h3 id="overview-links-title">Accesos a los flujos principales</h3>
        <div className="quick-grid">
          {QUICK_LINKS.map((item) => (
            <button
              key={item.id}
              type="button"
              className="quick-card"
              aria-label={`Abrir ${item.title}`}
              onClick={() => onNavigate(item.id)}
            >
              <span className="quick-card-title">{item.title}</span>
              <span className="quick-card-description">{item.description}</span>
              <span className="quick-card-arrow" aria-hidden="true">
                →
              </span>
            </button>
          ))}
        </div>
      </section>
    </section>
  );
}
