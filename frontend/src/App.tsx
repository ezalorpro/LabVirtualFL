import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  api,
  type Controller,
  type FuzzySystemSummary,
  type Plant,
  type Project,
  type Simulation,
} from "./api";
import ControllersPanel from "./components/ControllersPanel";
import ClassicToolsPanel from "./components/ClassicToolsPanel";
import ComparisonPanel from "./components/ComparisonPanel";
import ExamplesPanel from "./components/ExamplesPanel";
import FuzzySystemsPanel from "./components/FuzzySystemsPanel";
import PlantsPanel from "./components/PlantsPanel";
import ProjectBar from "./components/ProjectBar";
import SimulationsPanel from "./components/SimulationsPanel";

export default function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [plants, setPlants] = useState<Plant[]>([]);
  const [fuzzySystems, setFuzzySystems] = useState<FuzzySystemSummary[]>([]);
  const [controllers, setControllers] = useState<Controller[]>([]);
  const [simulations, setSimulations] = useState<Simulation[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadProjects = useCallback(async () => {
    try {
      const loaded = await api.listProjects();
      setProjects(loaded);
      setSelectedProjectId((current) => current || loaded[0]?.id || "");
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "No se pudieron cargar los proyectos.");
    }
  }, []);

  const loadProjectData = useCallback(async () => {
    if (!selectedProjectId) {
      setPlants([]);
      setFuzzySystems([]);
      setControllers([]);
      setSimulations([]);
      return;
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
      setError(null);
    } catch (caught) {
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudieron cargar los datos del proyecto.",
      );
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

  const handleExampleCreated = useCallback(
    async (projectId: string) => {
      await loadProjects();
      setSelectedProjectId(projectId);
    },
    [loadProjects],
  );

  return (
    <main className="app">
      <header>
        <h1>Laboratorio Virtual de Control con Lógica Difusa</h1>
        <p>
          Flujo inicial de la Fase 2: proyecto → planta y controlador → prueba de inferencia →
          simulación en el trabajador → resultado y exportación. Todos los cálculos se ejecutan
          en el servidor.
        </p>
      </header>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <ProjectBar
        projects={projects}
        selectedId={selectedProjectId}
        onSelect={setSelectedProjectId}
        onChanged={loadProjects}
      />
      <ExamplesPanel onCreated={handleExampleCreated} />
      {selectedProjectId ? (
        <>
          <PlantsPanel
            projectId={selectedProjectId}
            plants={plants}
            onChanged={loadProjectData}
          />
          <FuzzySystemsPanel
            projectId={selectedProjectId}
            fuzzySystems={fuzzySystems}
            onChanged={loadProjectData}
          />
          <ControllersPanel
            projectId={selectedProjectId}
            controllers={controllers}
            fuzzySystems={fuzzySystems}
            onChanged={loadProjectData}
          />
          <SimulationsPanel
            projectId={selectedProjectId}
            plants={plants}
            controllers={controllers}
            simulations={simulations}
            onChanged={loadProjectData}
          />
          <ComparisonPanel projectId={selectedProjectId} simulations={simulations} />
          <ClassicToolsPanel projectId={selectedProjectId} plants={plants} />
        </>
      ) : (
        <p>Crea o selecciona un proyecto para comenzar.</p>
      )}
    </main>
  );
}
