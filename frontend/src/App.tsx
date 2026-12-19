import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  api,
  type Controller,
  type FuzzySystemSummary,
  type Plant,
  type Project,
  type Simulation,
  type SimulationResultResponse,
} from "./api";
import ClassicToolsPanel from "./components/ClassicToolsPanel";
import ComparisonPanel from "./components/ComparisonPanel";
import ControllersPanel from "./components/ControllersPanel";
import ExamplesPanel from "./components/ExamplesPanel";
import { ErrorBanner, LoadingState } from "./components/Feedback";
import FuzzySystemsPanel from "./components/FuzzySystemsPanel";
import LoopCanvas, { type LoopTarget } from "./components/LoopCanvas";
import PlantsPanel from "./components/PlantsPanel";
import ProjectBar from "./components/ProjectBar";
import ProjectOverview from "./components/ProjectOverview";
import SimulationsPanel from "./components/SimulationsPanel";
import WorkbenchDock from "./components/WorkbenchDock";
import WorkbenchInspector from "./components/WorkbenchInspector";
import { NAV_SECTIONS, isSectionId, type SectionId } from "./navigation";
import { useWorkbenchTheme } from "./theme";

function initialSection(): SectionId {
  const fromHash = window.location.hash.replace(/^#/, "");
  return isSectionId(fromHash) ? fromHash : "resumen";
}

export default function App() {
  const { theme, toggleTheme } = useWorkbenchTheme();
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

  // Workbench IDE state
  const [explorerOpen, setExplorerOpen] = useState(true);
  const [inspectorOpen, setInspectorOpen] = useState(true);
  const [dockOpen, setDockOpen] = useState(true);
  const [splitView, setSplitView] = useState(false);

  // Loop canvas & drill-down state
  const [loopPlantId, setLoopPlantId] = useState("");
  const [loopControllerId, setLoopControllerId] = useState("");
  const [loopTarget, setLoopTarget] = useState<LoopTarget>({
    level: "loop",
    block: "controller",
  });
  const [drillDown, setDrillDown] = useState(false);

  // Dock oscilloscope result
  const [dockSimulationId, setDockSimulationId] = useState("");
  const [dockResult, setDockResult] = useState<SimulationResultResponse | null>(null);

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

  // Keep loop canvas defaults synchronized with active project entities
  useEffect(() => {
    setLoopPlantId((current) =>
      plants.some((item) => item.id === current) ? current : (plants[0]?.id ?? ""),
    );
  }, [plants]);

  useEffect(() => {
    setLoopControllerId((current) =>
      controllers.some((item) => item.id === current)
        ? current
        : (controllers[0]?.id ?? ""),
    );
  }, [controllers]);

  // Reset drill-down when switching project or controller becomes invalid
  useEffect(() => {
    setDrillDown(false);
    setLoopTarget({ level: "loop", block: "controller" });
  }, [selectedProjectId, loopControllerId]);

  // Sync dock oscilloscope simulation with latest succeeded simulation
  useEffect(() => {
    const succeeded = simulations.filter((sim) => sim.status === "succeeded");
    if (succeeded.length === 0) {
      setDockSimulationId("");
      setDockResult(null);
      return;
    }
    setDockSimulationId((current) =>
      succeeded.some((sim) => sim.id === current) ? current : succeeded[0].id,
    );
  }, [simulations]);

  useEffect(() => {
    if (!dockSimulationId) {
      setDockResult(null);
      return;
    }
    let active = true;
    async function fetchDockResult() {
      try {
        const fetched = await api.getSimulationResult(dockSimulationId);
        if (active) {
          setDockResult(fetched);
        }
      } catch {
        if (active) {
          setDockResult(null);
        }
      }
    }
    void fetchDockResult();
    return () => {
      active = false;
    };
  }, [dockSimulationId]);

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

  const handleCancelSimulation = useCallback(
    async (simulationId: string) => {
      setError(null);
      try {
        await api.cancelSimulation(simulationId);
        await loadProjectData();
      } catch (caught) {
        setError(
          caught instanceof ApiError || caught instanceof Error
            ? caught.message
            : "No se pudo cancelar la simulación.",
        );
      }
    },
    [loadProjectData],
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

  const showSplitCanvas =
    splitView && Boolean(selectedProjectId) && activeSection !== "lazo";

  const editorTabs: { id: SectionId; label: string }[] = [
    { id: "resumen", label: "Resumen" },
    { id: "lazo", label: "Lazo" },
    { id: "plantas", label: "Plantas" },
    { id: "sistemas", label: "Difuso" },
    { id: "controladores", label: "Controladores" },
    { id: "simulaciones", label: "Simulaciones" },
    { id: "comparacion", label: "Comparación" },
    { id: "clasicas", label: "Clásicas" },
    { id: "ejemplos", label: "Ejemplos" },
  ];

  return (
    <div className="workbench-root">
      <a className="skip-link" href="#contenido-principal">
        Saltar al contenido principal
      </a>

      <ProjectBar
        projects={projects}
        selectedId={selectedProjectId}
        loading={projectsLoading}
        onSelect={handleSelectProject}
        onChanged={loadProjects}
        theme={theme}
        onToggleTheme={toggleTheme}
        splitView={splitView}
        onToggleSplit={() => setSplitView((current) => !current)}
        onQuickSimulate={() => navigate("simulaciones")}
      />

      <main id="contenido-principal" className="workbench-shell" tabIndex={-1}>
        <div
          className={`workbench-body${explorerOpen ? "" : " no-explorer"}${
            inspectorOpen && selectedProjectId ? "" : " no-inspector"
          }`}
        >
          {/* Activity Bar */}
          <div className="activity-bar" role="toolbar" aria-label="Barra de herramientas del entorno">
            <button
              type="button"
              className={`activity-btn${explorerOpen ? " activity-active" : ""}`}
              aria-label="Alternar explorador"
              aria-pressed={explorerOpen}
              title="Explorador del proyecto"
              onClick={() => setExplorerOpen((current) => !current)}
            >
              <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
                <path
                  d="M4 5h6l2 2h8v12H4z"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinejoin="round"
                />
              </svg>
            </button>
            <button
              type="button"
              className={`activity-btn${inspectorOpen ? " activity-active" : ""}`}
              aria-label="Alternar inspector"
              aria-pressed={inspectorOpen}
              title="Inspector del bloque"
              onClick={() => setInspectorOpen((current) => !current)}
            >
              <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
                <rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="currentColor" strokeWidth="1.8" />
                <path d="M15 4v16" stroke="currentColor" strokeWidth="1.8" />
              </svg>
            </button>
            <button
              type="button"
              className={`activity-btn${dockOpen ? " activity-active" : ""}`}
              aria-label="Alternar dock"
              aria-pressed={dockOpen}
              title="Dock de resultados"
              onClick={() => setDockOpen((current) => !current)}
            >
              <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
                <rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="currentColor" strokeWidth="1.8" />
                <path d="M3 15h18" stroke="currentColor" strokeWidth="1.8" />
              </svg>
            </button>
          </div>

          {/* Explorer Pane */}
          {explorerOpen ? (
            <aside className="explorer-pane" aria-label="Explorador del proyecto">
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

              {selectedProjectId ? (
                <div className="explorer-tree" aria-label="Entidades del proyecto activo">
                  <p className="nav-group-title">Entidades</p>
                  <details open={plants.length > 0}>
                    <summary>Plantas ({plants.length})</summary>
                    {plants.length === 0 ? (
                      <p className="tree-empty">Sin plantas</p>
                    ) : (
                      <ul>
                        {plants.map((plant) => (
                          <li key={plant.id}>
                            <button
                              type="button"
                              className={`tree-item${
                                loopPlantId === plant.id ? " tree-item-active" : ""
                              }`}
                              onClick={() => {
                                setLoopPlantId(plant.id);
                                setLoopTarget({ level: "loop", block: "plant" });
                                setDrillDown(false);
                              }}
                            >
                              {plant.name}
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </details>
                  <details open={controllers.length > 0}>
                    <summary>Controladores ({controllers.length})</summary>
                    {controllers.length === 0 ? (
                      <p className="tree-empty">Sin controladores</p>
                    ) : (
                      <ul>
                        {controllers.map((controller) => (
                          <li key={controller.id}>
                            <button
                              type="button"
                              className={`tree-item${
                                loopControllerId === controller.id ? " tree-item-active" : ""
                              }`}
                              onClick={() => {
                                setLoopControllerId(controller.id);
                                setLoopTarget({ level: "loop", block: "controller" });
                                setDrillDown(false);
                              }}
                            >
                              {controller.name}
                              <span className="tree-kind">{controller.kind}</span>
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </details>
                  <details>
                    <summary>Sistemas difusos ({fuzzySystems.length})</summary>
                    {fuzzySystems.length === 0 ? (
                      <p className="tree-empty">Sin sistemas</p>
                    ) : (
                      <ul>
                        {fuzzySystems.map((system) => (
                          <li key={system.id}>
                            <button
                              type="button"
                              className="tree-item"
                              onClick={() => navigate("sistemas")}
                            >
                              {system.name}
                              <span className="tree-kind">{system.inference_type}</span>
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </details>
                </div>
              ) : null}
            </aside>
          ) : null}

          {/* Center Editor Pane */}
          <div className="workbench-center" aria-busy={projectDataLoading}>
            {!explorerOpen ? (
              <div className="editor-tabs" role="tablist" aria-label="Pestañas del área de trabajo">
                {editorTabs.map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    className="editor-tab"
                    aria-selected={activeSection === tab.id}
                    onClick={() => navigate(tab.id)}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            ) : null}

            <div className="workspace-main">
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

              <div className={showSplitCanvas ? "split-grid" : undefined}>
                {showSplitCanvas ? (
                  <div className="split-canvas-col">
                    <LoopCanvas
                      plants={plants}
                      controllers={controllers}
                      fuzzySystems={fuzzySystems}
                      selectedPlantId={loopPlantId}
                      selectedControllerId={loopControllerId}
                      onSelectPlant={setLoopPlantId}
                      onSelectController={setLoopControllerId}
                      selectedTarget={loopTarget}
                      onSelectTarget={setLoopTarget}
                      drillDown={drillDown}
                      onToggleDrillDown={setDrillDown}
                      onNavigate={navigate}
                      compact
                    />
                  </div>
                ) : null}

                <div className="split-panel-col">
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
                        onProjectChanged={loadProjects}
                        onProjectArchived={async () => {
                          setSelectedProjectId("");
                          await loadProjects();
                        }}
                      />
                    ) : (
                      <section className="panel overview" aria-labelledby="welcome-title">
                        <p className="eyebrow">Bienvenida</p>
                        <h2 id="welcome-title">Empieza creando un proyecto</h2>
                        <p className="panel-lead">
                          Un proyecto agrupa la planta, los sistemas difusos, los
                          controladores, las simulaciones y los análisis. Crea uno en la
                          barra superior o explora un ejemplo listo para usar.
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
                        id="panel-lazo"
                        className="workspace-panel"
                        hidden={activeSection !== "lazo"}
                      >
                        <section className="panel" aria-labelledby="loop-title">
                          <div className="panel-head">
                            <div>
                              <p className="eyebrow">Banco esquemático</p>
                              <h2 id="loop-title">Canvas del Lazo</h2>
                            </div>
                            <p className="panel-meta">
                              {drillDown ? "Interior del controlador" : "Nivel 1 · Lazo principal"}
                            </p>
                          </div>
                          <LoopCanvas
                            plants={plants}
                            controllers={controllers}
                            fuzzySystems={fuzzySystems}
                            selectedPlantId={loopPlantId}
                            selectedControllerId={loopControllerId}
                            onSelectPlant={setLoopPlantId}
                            onSelectController={setLoopControllerId}
                            selectedTarget={loopTarget}
                            onSelectTarget={setLoopTarget}
                            drillDown={drillDown}
                            onToggleDrillDown={setDrillDown}
                            onNavigate={navigate}
                          />
                        </section>
                      </div>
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
                        <ComparisonPanel
                          projectId={selectedProjectId}
                          simulations={simulations}
                        />
                      </div>
                      <div
                        id="panel-clasicas"
                        className="workspace-panel"
                        hidden={activeSection !== "clasicas"}
                      >
                        <ClassicToolsPanel
                          projectId={selectedProjectId}
                          plants={plants}
                          onControllerCreated={loadProjectData}
                        />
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
            </div>
          </div>

          {/* Right Inspector */}
          {inspectorOpen && selectedProjectId ? (
            <WorkbenchInspector
              plants={plants}
              controllers={controllers}
              fuzzySystems={fuzzySystems}
              selectedPlantId={loopPlantId}
              selectedControllerId={loopControllerId}
              selectedTarget={loopTarget}
              latestResult={dockResult}
              onNavigate={navigate}
              onOpenDrillDown={() => {
                setDrillDown(true);
                navigate("lazo");
              }}
            />
          ) : null}
        </div>

        {/* Bottom Dock */}
        {selectedProjectId ? (
          <WorkbenchDock
            open={dockOpen}
            onToggleOpen={() => setDockOpen((current) => !current)}
            simulations={simulations}
            selectedSimulationId={dockSimulationId}
            onSelectSimulation={setDockSimulationId}
            result={dockResult}
            onCancelSimulation={handleCancelSimulation}
            onNavigate={navigate}
          />
        ) : null}
      </main>
    </div>
  );
}
