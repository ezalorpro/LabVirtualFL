export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export type Project = {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  archived_at: string | null;
};

export type Plant = {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  representation: "transfer_function" | "state_space";
  time_domain: "continuous" | "discrete";
  numerator: number[] | null;
  denominator: number[] | null;
  a: number[][] | null;
  b: number[][] | null;
  c: number[][] | null;
  d: number[][] | null;
  sample_time: number | null;
  delay_samples: number;
  delay_seconds: number;
};

export type Term = {
  label: string;
  kind: string;
  parameters: number[];
};

export type VariableDefinition = {
  name: string;
  universe_min: number;
  universe_max: number;
  unit: string | null;
  terms: Term[];
  defuzz_method?: string | null;
};

export type FuzzyRule = {
  label: string | null;
  connector: string;
  enabled: boolean;
  antecedents: { variable: string; term: string; negated: boolean }[];
  consequents: Record<string, unknown>[];
};

export type FuzzySystem = {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  inference_type: "mamdani" | "tsk";
  definition_version: string;
  config: Record<string, unknown>;
  inputs: VariableDefinition[];
  outputs: VariableDefinition[];
  rules: FuzzyRule[];
  created_at: string;
  updated_at: string;
};

export type FuzzySystemSummary = {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  inference_type: "mamdani" | "tsk";
  definition_version: string;
  created_at: string;
  updated_at: string;
};

export type Controller = {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  kind: "pid" | "fuzzy" | "hybrid";
  definition: Record<string, unknown>;
  fuzzy_system_id: string | null;
  created_at: string;
  updated_at: string;
};

export type Simulation = {
  id: string;
  project_id: string;
  plant_id: string | null;
  controller_id: string | null;
  name: string | null;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  progress: number;
  engine_version: string;
  solver: Record<string, unknown>;
  scenario: Record<string, unknown>;
  cancel_requested: boolean;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  error_code: string | null;
  error_message: string | null;
  resolved_snapshot?: Record<string, unknown>;
};

export type SignalConditioner = {
  gain: number;
  bias: number;
  minimum: number | null;
  maximum: number | null;
  filter_time_constant: number | null;
};

export type Artifact = {
  id: string;
  result_id: string;
  kind: string;
  format: string;
  relative_path: string;
  sha256: string;
  size_bytes: number;
  created_at: string;
};

export type SimulationResultPayload = {
  simulation_id: string;
  simulation_version: string;
  time_domain: string;
  horizon: number;
  step: number;
  engine_versions: [string, string][];
  metrics: Record<string, number | null>;
  diagnostics: string[];
  time: number[];
  reference: number[];
  output: number[];
  control: number[];
  applied_control: number[];
  state: number[][];
};

export type SimulationResultResponse = {
  simulation: Simulation;
  summary: { id: string; summary: Record<string, unknown>; sample_count: number };
  result: SimulationResultPayload;
  artifacts: Artifact[];
};

export type OutputAggregateTrace = {
  variable: string;
  x_values: number[];
  aggregated: number[];
  crisp_value: number;
  defuzz_method: string;
};

export type AntecedentTrace = {
  variable: string;
  term: string;
  negated: boolean;
  raw_grade: number;
  grade: number;
};

export type ConsequentTrace = {
  variable: string;
  term: string | null;
  weight: number;
  activation: number;
  value?: number | null;
};

export type RuleTrace = {
  rule_index: number;
  label: string | null;
  enabled: boolean;
  firing_strength: number;
  antecedents: AntecedentTrace[];
  consequents: ConsequentTrace[];
};

export type EvaluationResponse = {
  inference_type: string;
  engine_version: string;
  config: Record<string, unknown>;
  outputs: Record<string, number>;
  input_values: Record<string, number>;
  clipped_inputs: [string, number, number][];
  output_resolution: number | null;
  trace: {
    fuzzification?: unknown[];
    rules?: RuleTrace[];
    clipped_inputs?: [string, number, number][];
    output_aggregates?: OutputAggregateTrace[];
    [key: string]: unknown;
  } | null;
};

export type MembershipPreviewTerm = {
  label: string;
  kind: string;
  values: number[];
};

export type MembershipPreviewResponse = {
  x_values: number[];
  points: number;
  terms: MembershipPreviewTerm[];
};

export type FrequencyAnalysisResponse = {
  plant_id: string;
  time_domain: string;
  frequencies: number[];
  magnitude: number[];
  magnitude_db: (number | null)[];
  phase_degrees: number[];
  real: number[];
  imag: number[];
};

export type MarginsAnalysisResponse = {
  plant_id: string;
  gain_margin_db: number | null;
  phase_margin_degrees: number | null;
  gain_crossover_frequency: number | null;
  phase_crossover_frequency: number | null;
  phase_crossover_magnitude: number | null;
};

export type ComplexPair = { real: number; imag: number };

export type PolesZerosResponse = {
  plant_id: string;
  zeros: ComplexPair[];
  poles: ComplexPair[];
};

export type StepAnalysisResponse = {
  plant_id: string;
  time_domain: string;
  horizon: number;
  step: number;
  time: number[];
  input: number[];
  output: number[];
  state: number[][];
  diagnostics: string[];
  simulation_version: string;
};

export type TuningResponse = {
  plant_id: string;
  method: string;
  controller_type: string;
  gains: { kp: number; ki: number; kd: number };
  ultimate_gain: number | null;
  ultimate_period: number | null;
  fopdt: {
    gain: number;
    time_constant: number;
    delay: number;
  } | null;
  fit: {
    samples: number;
    step_amplitude: number;
    rmse: number;
    relative_rmse: number;
  } | null;
};

export type ManualTuningResponse = {
  plant_id: string;
  method: "manual";
  controller_type: "pid";
  gains: { kp: number; ki: number; kd: number };
  output_min: number | null;
  output_max: number | null;
  time_domain: string;
  horizon: number;
  step: number;
  time: number[];
  reference: number[];
  output: number[];
  control: number[];
  applied_control: number[];
  state: number[][];
  metrics: Record<string, number | null>;
  diagnostics: string[];
  engine_versions: string[][];
  simulation_version: string;
};

export type RootLocusResponse = {
  plant_id: string;
  time_domain: string;
  gains: number[];
  roots: ComplexPair[][];
  branches?: ComplexPair[][];
  branch_points?: { gain: number; root: ComplexPair }[];
  zeros?: ComplexPair[];
};

export type PartitionGenerateResponse = {
  terms: Term[];
};

export type MembershipConvertResponse = {
  target_kind: string;
  parameters: number[];
  note: string;
};

export type CoverageAuditResponse = {
  system_id: string;
  total_points: number;
  covered_points: number;
  uncovered_points: number;
  coverage_percent: number;
  requested_samples_per_input: number;
  effective_samples_per_input: number;
  uncovered_samples: Record<string, number>[];
};

export type ClosedLoopResponse = {
  plant_id: string;
  time_domain: string;
  frequencies: number[];
  sensitivity_db: (number | null)[];
  complementary_db: (number | null)[];
  control_sensitivity_db: (number | null)[];
  load_sensitivity_db: (number | null)[];
  ms_peak: number | null;
  mt_peak: number | null;
  kp: number;
  ki: number;
  kd: number;
  saved_analysis?: SavedAnalysisSummary;
};

export type ParametricSweepRun = {
  value: number;
  time: number[];
  output: number[];
  applied_control: number[];
  metrics: Record<string, number | null>;
};

export type ParametricSweepResponse = {
  plant_id: string;
  parameter: "kp" | "ki" | "kd";
  values: number[];
  runs: ParametricSweepRun[];
  saved_analysis?: SavedAnalysisSummary;
};

export type FuzzyExportPreview = {
  system_id: string;
  format: "json" | "fis";
  filename: string;
  losses: string[];
};

export type FuzzyImportResult = {
  preview: boolean;
  format: "json" | "fis";
  name: string;
  inference_type: "mamdani" | "tsk";
  losses: string[];
  system?: Record<string, unknown>;
  fuzzy_system?: FuzzySystem;
};

export type SurfaceResponse = {
  system_id: string;
  system_name: string;
  inference_type: string;
  engine_version: string;
  x_variable: string;
  y_variable: string | null;
  dimension: number;
  fixed_inputs: Record<string, number>;
  x_values: number[];
  y_values: number[];
  outputs: Record<string, number[][]>;
};

export type ComparisonSimulation = {
  id: string;
  name: string | null;
  plant_id: string | null;
  controller_id: string | null;
  status: string;
  engine_version: string;
  created_at: string;
  controller_kind: string | null;
  inference_type: string | null;
  solver: Record<string, unknown>;
  scenario: Record<string, unknown>;
  sample_count: number;
  metrics: Record<string, number | null>;
  series: {
    time: number[];
    reference: number[];
    output: number[];
    control: number[];
    applied_control: number[];
  };
  artifacts: Artifact[];
};

export type ComparisonResponse = {
  project_id: string;
  metrics: string[];
  simulations: ComparisonSimulation[];
};

export type ExampleSummary = {
  id: string;
  name: string;
  description: string;
  tags: string[];
  resource_counts: {
    plants: number;
    fuzzy_systems: number;
    controllers: number;
    simulations: number;
  };
};

export type ExampleInstantiationResponse = {
  project: Project;
  plants: Plant[];
  fuzzy_systems: FuzzySystemSummary[];
  controllers: Controller[];
  simulations: Simulation[];
};

export type SavedAnalysis = {
  id: string;
  project_id: string;
  plant_id: string | null;
  kind: string;
  name: string | null;
  parameters: Record<string, unknown>;
  engine_version: string;
  artifact: {
    relative_path: string;
    sha256: string | null;
    size_bytes: number | null;
  } | null;
  created_at: string;
  result?: Record<string, unknown>;
};

export type SavedAnalysisSummary = Omit<SavedAnalysis, "result">;

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers ?? {}),
    },
  });
  if (!response.ok) {
    let detail = `Error HTTP ${response.status}`;
    let code = "http_error";
    try {
      const payload = (await response.json()) as { detail?: unknown; code?: string };
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      } else if (payload.detail !== undefined) {
        detail = JSON.stringify(payload.detail);
      }
      code = payload.code ?? code;
    } catch {
      // Respuesta no JSON: se conserva el mensaje HTTP.
    }
    throw new ApiError(detail, response.status, code);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function downloadJson(path: string, body?: unknown): Promise<string> {
  const response = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    let detail = `Error HTTP ${response.status}`;
    let code = "http_error";
    try {
      const payload = (await response.json()) as { detail?: unknown; code?: string };
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      }
      code = payload.code ?? code;
    } catch {
      // Respuesta no JSON.
    }
    throw new ApiError(detail, response.status, code);
  }
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = /filename="([^"]+)"/.exec(disposition);
  const filename = match?.[1] ?? "resultado.json";
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
  return filename;
}

export const api = {
  listProjects: () => request<Project[]>("/api/v1/projects"),
  createProject: (body: Record<string, unknown>) =>
    request<Project>("/api/v1/projects", { method: "POST", body: JSON.stringify(body) }),
  updateProject: (projectId: string, body: Record<string, unknown>) =>
    request<Project>(`/api/v1/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  archiveProject: (projectId: string) =>
    request<void>(`/api/v1/projects/${projectId}`, { method: "DELETE" }),
  listPlants: (projectId: string) =>
    request<Plant[]>(`/api/v1/projects/${projectId}/plants`),
  createPlant: (projectId: string, body: Record<string, unknown>) =>
    request<Plant>(`/api/v1/projects/${projectId}/plants`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updatePlant: (plantId: string, body: Record<string, unknown>) =>
    request<Plant>(`/api/v1/plants/${plantId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  archivePlant: (plantId: string) =>
    request<void>(`/api/v1/plants/${plantId}`, { method: "DELETE" }),
  discretizePlant: (plantId: string, body: Record<string, unknown>) =>
    request<Plant>(`/api/v1/plants/${plantId}/discretize`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listFuzzySystems: (projectId: string) =>
    request<FuzzySystemSummary[]>(`/api/v1/projects/${projectId}/fuzzy-systems`),
  getFuzzySystem: (fuzzySystemId: string) =>
    request<FuzzySystem>(`/api/v1/fuzzy-systems/${fuzzySystemId}`),
  createFuzzySystem: (projectId: string, body: Record<string, unknown>) =>
    request<FuzzySystem>(`/api/v1/projects/${projectId}/fuzzy-systems`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateFuzzySystem: (fuzzySystemId: string, body: Record<string, unknown>) =>
    request<FuzzySystem>(`/api/v1/fuzzy-systems/${fuzzySystemId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  archiveFuzzySystem: (fuzzySystemId: string) =>
    request<void>(`/api/v1/fuzzy-systems/${fuzzySystemId}`, { method: "DELETE" }),
  fuzzyExportUrl: (fuzzySystemId: string, format: "json" | "fis") =>
    `/api/v1/fuzzy-systems/${fuzzySystemId}/export?format=${format}`,
  previewFuzzyExport: (fuzzySystemId: string, format: "json" | "fis") =>
    request<FuzzyExportPreview>(
      `/api/v1/fuzzy-systems/${fuzzySystemId}/export/preview?format=${format}`,
    ),
  importFuzzySystem: (projectId: string, body: Record<string, unknown>) =>
    request<FuzzyImportResult>(
      `/api/v1/projects/${projectId}/fuzzy-systems/import`,
      { method: "POST", body: JSON.stringify(body) },
    ),
  getFuzzySurface: (fuzzySystemId: string, body: Record<string, unknown>) =>
    request<SurfaceResponse>(`/api/v1/fuzzy-systems/${fuzzySystemId}/surface`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  compareSimulations: (projectId: string, simulationIds: string[]) =>
    request<ComparisonResponse>(`/api/v1/projects/${projectId}/comparisons`, {
      method: "POST",
      body: JSON.stringify({ simulation_ids: simulationIds }),
    }),
  listExamples: () => request<ExampleSummary[]>("/api/v1/examples"),
  instantiateExample: (exampleId: string, name?: string) =>
    request<ExampleInstantiationResponse>(
      `/api/v1/examples/${exampleId}/instantiate`,
      { method: "POST", body: JSON.stringify({ name: name ?? null }) },
    ),
  evaluateFuzzySystem: (fuzzySystemId: string, inputs: Record<string, number>) =>
    request<EvaluationResponse>(`/api/v1/fuzzy-systems/${fuzzySystemId}/evaluate`, {
      method: "POST",
      body: JSON.stringify({ inputs, include_trace: true }),
    }),
  previewMembership: (body: {
    universe_min: number;
    universe_max: number;
    points?: number;
    terms: { label: string; kind: string; parameters: number[] }[];
  }) =>
    request<MembershipPreviewResponse>("/api/v1/fuzzy/membership-preview", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listControllers: (projectId: string) =>
    request<Controller[]>(`/api/v1/projects/${projectId}/controllers`),
  createController: (projectId: string, body: Record<string, unknown>) =>
    request<Controller>(`/api/v1/projects/${projectId}/controllers`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateController: (controllerId: string, body: Record<string, unknown>) =>
    request<Controller>(`/api/v1/controllers/${controllerId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  archiveController: (controllerId: string) =>
    request<void>(`/api/v1/controllers/${controllerId}`, { method: "DELETE" }),
  listSimulations: (projectId: string) =>
    request<Simulation[]>(`/api/v1/projects/${projectId}/simulations`),
  createSimulation: (projectId: string, body: Record<string, unknown>) =>
    request<Simulation>(`/api/v1/projects/${projectId}/simulations`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  getSimulation: (simulationId: string) =>
    request<Simulation>(`/api/v1/simulations/${simulationId}`),
  cancelSimulation: (simulationId: string) =>
    request<Simulation>(`/api/v1/simulations/${simulationId}/cancel`, { method: "POST" }),
  getSimulationResult: (simulationId: string) =>
    request<SimulationResultResponse>(`/api/v1/simulations/${simulationId}/result`),
  getPlantFrequency: (
    plantId: string,
    params: { min_frequency?: number; max_frequency?: number; points?: number } = {},
    saveName?: string | null,
  ) => {
    const query = new URLSearchParams();
    if (params.min_frequency !== undefined) {
      query.set("min_frequency", String(params.min_frequency));
    }
    if (params.max_frequency !== undefined) {
      query.set("max_frequency", String(params.max_frequency));
    }
    if (params.points !== undefined) {
      query.set("points", String(params.points));
    }
    if (saveName !== undefined) {
      query.set("save", "true");
      if (saveName) {
        query.set("name", saveName);
      }
    }
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request<FrequencyAnalysisResponse>(
      `/api/v1/plants/${plantId}/analysis/frequency${suffix}`,
    );
  },
  getPlantMargins: (plantId: string, saveName?: string | null) => {
    const suffix =
      saveName === undefined
        ? ""
        : `?save=true${saveName ? `&name=${encodeURIComponent(saveName)}` : ""}`;
    return request<MarginsAnalysisResponse>(
      `/api/v1/plants/${plantId}/analysis/margins${suffix}`,
    );
  },
  getPlantPolesZeros: (plantId: string, saveName?: string | null) => {
    const suffix =
      saveName === undefined
        ? ""
        : `?save=true${saveName ? `&name=${encodeURIComponent(saveName)}` : ""}`;
    return request<PolesZerosResponse>(
      `/api/v1/plants/${plantId}/analysis/poles-zeros${suffix}`,
    );
  },
  getPlantStep: (
    plantId: string,
    body: Record<string, unknown>,
    saveName?: string | null,
  ) =>
    request<StepAnalysisResponse>(
      `/api/v1/plants/${plantId}/analysis/step${saveSuffix(saveName)}`,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
    ),
  getPlantImpulse: (
    plantId: string,
    body: Record<string, unknown>,
    saveName?: string | null,
  ) =>
    request<StepAnalysisResponse>(
      `/api/v1/plants/${plantId}/analysis/impulse${saveSuffix(saveName)}`,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
    ),
  getPlantRootLocus: (
    plantId: string,
    params: { max_gain?: number; points?: number; pade_order?: number } = {},
    saveName?: string | null,
  ) => {
    const query = new URLSearchParams();
    if (params.max_gain !== undefined) {
      query.set("max_gain", String(params.max_gain));
    }
    if (params.points !== undefined) {
      query.set("points", String(params.points));
    }
    if (params.pade_order !== undefined) {
      query.set("pade_order", String(params.pade_order));
    }
    if (saveName !== undefined) {
      query.set("save", "true");
      if (saveName) {
        query.set("name", saveName);
      }
    }
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request<RootLocusResponse>(
      `/api/v1/plants/${plantId}/analysis/root-locus${suffix}`,
    );
  },
  getPlantClosedLoop: (
    plantId: string,
    body: Record<string, unknown>,
    saveName?: string | null,
  ) =>
    request<ClosedLoopResponse>(
      `/api/v1/plants/${plantId}/analysis/closed-loop${saveSuffix(saveName)}`,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
    ),
  runPlantSweep: (
    plantId: string,
    body: Record<string, unknown>,
    saveName?: string | null,
  ) =>
    request<ParametricSweepResponse>(
      `/api/v1/plants/${plantId}/analysis/sweep${saveSuffix(saveName)}`,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
    ),
  generatePartition: (body: {
    universe_min: number;
    universe_max: number;
    count: number;
    kind: "trimf" | "trapmf" | "gaussmf";
  }) =>
    request<PartitionGenerateResponse>("/api/v1/fuzzy/generate-partition", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  convertMembership: (body: {
    source_kind: string;
    source_parameters: number[];
    target_kind: string;
    universe_min: number;
    universe_max: number;
  }) =>
    request<MembershipConvertResponse>("/api/v1/fuzzy/convert-membership", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  auditRuleCoverage: (fuzzySystemId: string, samplesPerInput = 11) =>
    request<CoverageAuditResponse>(
      `/api/v1/fuzzy-systems/${fuzzySystemId}/coverage-audit`,
      {
        method: "POST",
        body: JSON.stringify({ samples_per_input: samplesPerInput }),
      },
    ),
  downloadProjectReport: async (projectId: string): Promise<string> => {
    const response = await fetch(`/api/v1/projects/${projectId}/report`);
    if (!response.ok) {
      throw new ApiError("No se pudo generar el informe.", response.status, "error");
    }
    const disposition = response.headers.get("content-disposition") ?? "";
    const match = /filename="([^"]+)"/.exec(disposition);
    const filename = match?.[1] ?? `informe-${projectId.slice(0, 8)}.md`;
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    return filename;
  },
  tunePid: (plantId: string, body: Record<string, unknown>, saveName?: string | null) =>
    request<TuningResponse>(
      `/api/v1/plants/${plantId}/tuning${saveSuffix(saveName)}`,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
    ),
  manualTune: (
    plantId: string,
    body: Record<string, unknown>,
    saveName?: string | null,
  ) =>
    request<ManualTuningResponse>(
      `/api/v1/plants/${plantId}/tuning/manual${saveSuffix(saveName)}`,
      {
        method: "POST",
        body: JSON.stringify(body),
      },
    ),
  listSavedAnalyses: (projectId: string) =>
    request<SavedAnalysisSummary[]>(`/api/v1/projects/${projectId}/analyses`),
  getSavedAnalysis: (analysisId: string) =>
    request<SavedAnalysis>(`/api/v1/analyses/${analysisId}`),
  savedAnalysisArtifactUrl: (analysisId: string) =>
    `/api/v1/analyses/${analysisId}/artifact`,
};

function saveSuffix(saveName?: string | null): string {
  if (saveName === undefined) {
    return "";
  }
  return `?save=true${saveName ? `&name=${encodeURIComponent(saveName)}` : ""}`;
}
