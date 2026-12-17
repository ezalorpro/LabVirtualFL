import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  api,
  type Controller,
  type FuzzySystemSummary,
  type Plant,
  type Project,
  type Simulation,
} from "./api";
import ClassicToolsPanel from "./components/ClassicToolsPanel";
import ComparisonPanel from "./components/ComparisonPanel";
import ControllersPanel from "./components/ControllersPanel";
import ExamplesPanel from "./components/ExamplesPanel";
import { ErrorBanner, LoadingState } from "./components/Feedback";
import FuzzySystemsPanel from "./components/FuzzySystemsPanel";
import PlantsPanel from "./components/PlantsPanel";
import ProjectBar from "./components/ProjectBar";
import ProjectOverview from "./components/ProjectOverview";
import SimulationsPanel from "./components/SimulationsPanel";
import { NAV_SECTIONS, isSectionId, type SectionId } from "./navigation";

function initialSection(): SectionId {
  const fromHash = window.location.hash.replace(/^#/, "");
  return isSectionId(fromHash) ? fromHash : "resumen";
}

export default function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [plants, setPlants] = useState<Plant[]>([]);
  const [fuzzySystems, setFuzzySystems] = useState<FuzzySystemSummary[]>([]);
  const [controllers, setControllers] = useState<Controller[]>([]);
  const [simulations, setSimulations] = useState<Simulation[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [projectsLoading, setProjectsLoading] = useState(true);
  const [projectDataLoading, setProjectDataLoading] = useState(false);
  const [activeSection, setActiveSection] = useState<SectionId>(initialSection);
  const loadedProjectRef = useRef<string | null>(null);

  const loadProjects = useCallback(async () => {
    setProjectsLoading(true);
    try {
      const loaded = await api.listProjects();
      setProjects(loaded);
      setSelectedProjectId((current) => current || loaded[0]?.id || "");
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "No se pudieron cargar los proyectos.");
    } finally {
      setProjectsLoading(false);
    }
  }, []);

  const loadProjectData = useCallback(async () => {
    if (!selectedProjectId) {
      setPlants([]);
      setFuzzySystems([]);
      setControllers([]);
      setSimulations([]);
      loadedProjectRef.current = null;
      setProjectDataLoading(false);
      return;
    }
    const switchingProject = loadedProjectRef.current !== selectedProjectId;
    if (switchingProject) {
      setProjectDataLoading(true);
    }
    try {
      const [loadedPlants, loadedFuzzy, loadedControllers, loadedSimulations] =
        await Promise.all([
          api.listPlants(selectedProjectId),
          api.listFuzzySystems(selectedProjectId),
          api.listControllers(selectedProjectId),
          api.listSimulations(selectedProjectId),
        ]);
      setPlants(loadedPlants);
      setFuzzySystems(loadedFuzzy);
      setControllers(loadedControllers);
      setSimulations(loadedSimulations);
      loadedProjectRef.current = selectedProjectId;
      setError(null);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudieron cargar los datos del proyecto.",
      );
    } finally {
      if (switchingProject) {
        setProjectDataLoading(false);
      }
    }
  }, [selectedProjectId]);

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  useEffect(() => {
    void loadProjectData();
  }, [loadProjectData]);

  useEffect(() => {
    const hasActive = simulations.some(
      (simulation) => simulation.status === "queued" || simulation.status === "running",
    );
    if (!selectedProjectId || !hasActive) {
      return;
    }
    const timer = window.setInterval(() => {
      void loadProjectData();
    }, 1200);
    return () => window.clearInterval(timer);
  }, [selectedProjectId, simulations, loadProjectData]);

  useEffect(() => {
    function handleHashChange() {
      const fromHash = window.location.hash.replace(/^#/, "");
      if (isSectionId(fromHash)) {
        setActiveSection(fromHash);
      }
    }
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  const navigate = useCallback((section: SectionId) => {
    setActiveSection(section);
    const nextHash = `#${section}`;
    if (window.location.hash !== nextHash) {
      window.history.replaceState(null, "", nextHash);
    }
  }, []);

  const handleSelectProject = useCallback(
    (projectId: string) => {
      setSelectedProjectId(projectId);
      if (projectId && activeSection === "ejemplos") {
        navigate("resumen");
      }
    },
    [activeSection, navigate],
  );

  const handleExampleCreated = useCallback(
    async (projectId: string) => {
      await loadProjects();
      setSelectedProjectId(projectId);
      navigate("resumen");
    },
    [loadProjects, navigate],
  );

  const selectedProject = useMemo(
    () => projects.find((project) => project.id === selectedProjectId),
    [projects, selectedProjectId],
  );

  const sectionCounts: Partial<Record<SectionId, number>> = useMemo(
    () => ({
      plantas: plants.length,
      sistemas: fuzzySystems.length,
      controladores: controllers.length,
      simulaciones: simulations.length,
      comparacion: simulations.filter((simulation) => simulation.status === "succeeded")
        .length,
    }),
    [plants, fuzzySystems, controllers, simulations],
  );

  const projectSections = NAV_SECTIONS.filter((section) => section.group === "project");
  const supportSections = NAV_SECTIONS.filter((section) => section.group === "support");
  const activeSectionLabel =
    NAV_SECTIONS.find((section) => section.id === activeSection)?.label ?? "Proyecto";

  return (
    <>
      <a className="skip-link" href="#contenido-principal">
        Saltar al contenido principal
      </a>
      <header className="app-header">
        <div className="app-header-inner">
          <div className="brand">
            <svg
              className="brand-mark"
              viewBox="0 0 40 40"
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
                strokeWidth="2.6"
                strokeLinecap="round"
              />
            </svg>
            <div>
              <p className="eyebrow eyebrow-on-dark">LabVirtualFL · Modo local</p>
              <h1>Laboratorio Virtual de Control con Lógica Difusa</h1>
              <p className="app-tagline">
                Simulación en lazo cerrado, análisis clásico y sistemas Mamdani/TSK. Todos
                los cálculos se ejecutan en el servidor.
              </p>
            </div>
          </div>
          <ul className="header-chips" aria-label="Características del entorno">
            <li>Sin cuentas</li>
            <li>Datos locales</li>
            <li>Cálculo en servidor</li>
          </ul>
        </div>
      </header>

      <main id="contenido-principal" className="app-shell" tabIndex={-1}>
        <ProjectBar
          projects={projects}
          selectedId={selectedProjectId}
          loading={projectsLoading}
          onSelect={handleSelectProject}
          onChanged={loadProjects}
        />

        <div className="workspace">
          <nav className="workspace-nav" aria-label="Secciones del proyecto">
            <p className="nav-group-title">Proyecto</p>
            {projectSections.map((section) => (
              <button
                key={section.id}
                type="button"
                className="nav-item"
                aria-current={activeSection === section.id ? "page" : undefined}
                onClick={() => navigate(section.id)}
              >
                <span>{section.label}</span>
                {sectionCounts[section.id] !== undefined ? (
                  <span className="nav-count" aria-hidden="true">
                    {sectionCounts[section.id]}
                  </span>
                ) : null}
              </button>
            ))}
            <p className="nav-group-title">Apoyo</p>
            {supportSections.map((section) => (
              <button
                key={section.id}
                type="button"
                className="nav-item"
                aria-current={activeSection === section.id ? "page" : undefined}
                onClick={() => navigate(section.id)}
              >
                <span>{section.label}</span>
              </button>
            ))}
          </nav>

          <div className="workspace-main" aria-busy={projectDataLoading}>
            {error ? (
              <ErrorBanner
                message={error}
                onRetry={() => {
                  void loadProjects();
                  void loadProjectData();
                }}
              />
            ) : null}
            {projectDataLoading ? (
              <LoadingState label="Cargando datos del proyecto…" compact />
            ) : null}

            <div
              id="panel-resumen"
              className="workspace-panel"
              hidden={activeSection !== "resumen"}
            >
              {selectedProjectId && selectedProject ? (
                <ProjectOverview
                  project={selectedProject}
                  plants={plants}
                  fuzzySystems={fuzzySystems}
                  controllers={controllers}
                  simulations={simulations}
                  onNavigate={navigate}
                />
              ) : (
                <section className="panel overview" aria-labelledby="welcome-title">
                  <p className="eyebrow">Bienvenida</p>
                  <h2 id="welcome-title">Empieza creando un proyecto</h2>
                  <p className="panel-lead">
                    Un proyecto agrupa la planta, los sistemas difusos, los controladores,
                    las simulaciones y los análisis. Crea uno en el panel superior o
                    explora un ejemplo listo para usar.
                  </p>
                  <ol className="welcome-steps">
                    <li>Crea o selecciona un proyecto.</li>
                    <li>Define una planta o parte de un ejemplo.</li>
                    <li>Diseña un controlador difuso, PID o híbrido.</li>
                    <li>Ejecuta, compara y analiza los resultados.</li>
                  </ol>
                  <div className="button-row">
                    <button
                      type="button"
                      className="button-primary"
                      onClick={() => navigate("ejemplos")}
                    >
                      Ver catálogo de ejemplos
                    </button>
                  </div>
                </section>
              )}
            </div>

            {selectedProjectId ? (
              <>
                <div
                  id="panel-plantas"
                  className="workspace-panel"
                  hidden={activeSection !== "plantas"}
                >
                  <PlantsPanel
                    projectId={selectedProjectId}
                    plants={plants}
                    onChanged={loadProjectData}
                  />
                </div>
                <div
                  id="panel-sistemas"
                  className="workspace-panel"
                  hidden={activeSection !== "sistemas"}
                >
                  <FuzzySystemsPanel
                    projectId={selectedProjectId}
                    fuzzySystems={fuzzySystems}
                    onChanged={loadProjectData}
                  />
                </div>
                <div
                  id="panel-controladores"
                  className="workspace-panel"
                  hidden={activeSection !== "controladores"}
                >
                  <ControllersPanel
                    projectId={selectedProjectId}
                    controllers={controllers}
                    fuzzySystems={fuzzySystems}
                    onChanged={loadProjectData}
                  />
                </div>
                <div
                  id="panel-simulaciones"
                  className="workspace-panel"
                  hidden={activeSection !== "simulaciones"}
                >
                  <SimulationsPanel
                    projectId={selectedProjectId}
                    plants={plants}
                    controllers={controllers}
                    simulations={simulations}
                    onChanged={loadProjectData}
                  />
                </div>
                <div
                  id="panel-comparacion"
                  className="workspace-panel"
                  hidden={activeSection !== "comparacion"}
                >
                  <ComparisonPanel projectId={selectedProjectId} simulations={simulations} />
                </div>
                <div
                  id="panel-clasicas"
                  className="workspace-panel"
                  hidden={activeSection !== "clasicas"}
                >
                  <ClassicToolsPanel projectId={selectedProjectId} plants={plants} />
                </div>
              </>
            ) : activeSection !== "resumen" && activeSection !== "ejemplos" ? (
              <section className="panel overview" aria-labelledby="no-project-title">
                <p className="eyebrow">Proyecto requerido</p>
                <h2 id="no-project-title">Selecciona o crea un proyecto</h2>
                <p className="panel-lead">
                  La sección «{activeSectionLabel}» trabaja sobre un proyecto activo.
                  Elige uno en el selector superior o crea uno nuevo.
                </p>
              </section>
            ) : null}

            <div
              id="panel-ejemplos"
              className="workspace-panel"
              hidden={activeSection !== "ejemplos"}
            >
              <ExamplesPanel onCreated={handleExampleCreated} />
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
