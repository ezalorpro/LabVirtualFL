import type {
  Controller,
  FuzzySystemSummary,
  Plant,
  Project,
  Simulation,
} from "../api";
import type { SectionId } from "../navigation";

type Props = {
  project: Project;
  plants: Plant[];
  fuzzySystems: FuzzySystemSummary[];
  controllers: Controller[];
  simulations: Simulation[];
  onNavigate: (section: SectionId) => void;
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
}: Props) {
  const activeSimulations = simulations.filter(
    (simulation) => simulation.status === "queued" || simulation.status === "running",
  ).length;
  const next = nextStepFor(plants, fuzzySystems, controllers, simulations);

  return (
    <section className="panel overview" aria-labelledby="overview-title">
      <p className="eyebrow">Resumen del proyecto</p>
      <h2 id="overview-title">{project.name}</h2>
      <p className="panel-lead">
        {project.description ??
          "Proyecto sin descripción. Usa las secciones laterales para preparar la planta, el controlador y las ejecuciones."}
      </p>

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
