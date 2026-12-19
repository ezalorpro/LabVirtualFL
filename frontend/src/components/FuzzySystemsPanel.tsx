import { useEffect, useMemo, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import {
  ApiError,
  api,
  type CoverageAuditResponse,
  type EvaluationResponse,
  type FuzzyExportPreview,
  type FuzzyImportResult,
  type FuzzySystem,
  type FuzzySystemSummary,
  type SurfaceResponse,
  type VariableDefinition,
} from "../api";
import { useResultFocus } from "../hooks/useResultFocus";
import HeatmapPlot from "./HeatmapPlot";
import SurfacePlot3D from "./SurfacePlot3D";
import SimplePlot from "./SimplePlot";
import { EmptyState, LoadingState } from "./Feedback";
import ConfirmArchiveButton from "./ConfirmArchiveButton";
import FamMatrixEditor from "./FamMatrixEditor";
import MembershipPreview from "./MembershipPreview";
import RuleViewer from "./RuleViewer";

type Props = {
  projectId: string;
  fuzzySystems: FuzzySystemSummary[];
  onChanged: () => Promise<void>;
};

type TermForm = { label: string; kind: string; parameters: string };
type VariableForm = {
  key: string;
  name: string;
  unit: string;
  universeMin: string;
  universeMax: string;
  terms: TermForm[];
  defuzzMethod: string;
};
type AntecedentForm = { variable: string; term: string; negated: boolean };
type ConsequentForm = {
  variable: string;
  kind: "mamdani" | "constant" | "linear";
  term: string;
  constant: string;
  coefficients: Record<string, string>;
  weight: string;
};
type RuleForm = {
  label: string;
  connector: "and" | "or";
  enabled: boolean;
  antecedents: AntecedentForm[];
  consequents: ConsequentForm[];
};
type EditorState = {
  name: string;
  inferenceType: "mamdani" | "tsk";
  andMethod: string;
  orMethod: string;
  negationMethod: string;
  implicationMethod: string;
  aggregationMethod: string;
  outputResolution: string;
  tskAggregation: string;
  outOfRangePolicy: string;
  inputs: VariableForm[];
  outputs: VariableForm[];
  rules: RuleForm[];
};

const TERM_KINDS = [
  "trimf",
  "trapmf",
  "gaussmf",
  "gauss2mf",
  "sigmf",
  "dsigmf",
  "psigmf",
  "smf",
  "zmf",
  "pimf",
  "gbellmf",
];

let variableSequence = 0;
function nextVariableKey(): string {
  variableSequence += 1;
  return `variable-${variableSequence}`;
}

function parseNumbers(value: string, label: string): number[] {
  const parts = value
    .split(/[,\s]+/)
    .map((item) => item.trim())
    .filter(Boolean);
  const numbers = parts.map(Number);
  if (parts.length === 0 || numbers.some((item) => !Number.isFinite(item))) {
    throw new Error(`${label} debe contener números separados por comas.`);
  }
  return numbers;
}

function newVariable(role: "input" | "output"): VariableForm {
  return {
    key: nextVariableKey(),
    name: role === "input" ? "entrada" : "salida",
    unit: "",
    universeMin: "-10",
    universeMax: "10",
    terms:
      role === "input"
        ? [{ label: "all", kind: "trapmf", parameters: "-10, -5, 5, 10" }]
        : [
            { label: "negative", kind: "trimf", parameters: "-10, -10, 0" },
            { label: "positive", kind: "trimf", parameters: "0, 10, 10" },
          ],
    defuzzMethod: "centroid",
  };
}

function defaultEditor(type: "mamdani" | "tsk"): EditorState {
  const input: VariableForm = {
    key: nextVariableKey(),
    name: "error",
    unit: "",
    universeMin: "-10",
    universeMax: "10",
    terms:
      type === "mamdani"
        ? [
            { label: "negative", kind: "trimf", parameters: "-10, -10, 0" },
            { label: "positive", kind: "trimf", parameters: "0, 10, 10" },
          ]
        : [{ label: "all", kind: "trapmf", parameters: "-10, -5, 5, 10" }],
    defuzzMethod: "centroid",
  };
  const output: VariableForm = {
    key: nextVariableKey(),
    name: "control",
    unit: "",
    universeMin: "-10",
    universeMax: "10",
    terms:
      type === "mamdani"
        ? [
            { label: "negative", kind: "trimf", parameters: "-10, -10, 0" },
            { label: "positive", kind: "trimf", parameters: "0, 10, 10" },
          ]
        : [],
    defuzzMethod: "centroid",
  };
  const rules: RuleForm[] =
    type === "mamdani"
      ? [
          {
            label: "Si error es negativo, control negativo",
            connector: "and",
            enabled: true,
            antecedents: [{ variable: "error", term: "negative", negated: false }],
            consequents: [
              {
                variable: "control",
                kind: "mamdani",
                term: "negative",
                constant: "0",
                coefficients: {},
                weight: "1",
              },
            ],
          },
          {
            label: "Si error es positivo, control positivo",
            connector: "and",
            enabled: true,
            antecedents: [{ variable: "error", term: "positive", negated: false }],
            consequents: [
              {
                variable: "control",
                kind: "mamdani",
                term: "positive",
                constant: "0",
                coefficients: {},
                weight: "1",
              },
            ],
          },
        ]
      : [
          {
            label: "Control proporcional difuso",
            connector: "and",
            enabled: true,
            antecedents: [{ variable: "error", term: "all", negated: false }],
            consequents: [
              {
                variable: "control",
                kind: "linear",
                term: "",
                constant: "0",
                coefficients: { error: "2" },
                weight: "1",
              },
            ],
          },
        ];
  return {
    name: type === "mamdani" ? "Controlador Mamdani" : "Controlador TSK",
    inferenceType: type,
    andMethod: "min",
    orMethod: "max",
    negationMethod: "standard",
    implicationMethod: "min",
    aggregationMethod: "max",
    outputResolution: "1001",
    tskAggregation: "weighted_average",
    outOfRangePolicy: "error",
    inputs: [input],
    outputs: [output],
    rules,
  };
}

function variableToForm(variable: VariableDefinition, key: string): VariableForm {
  return {
    key,
    name: variable.name,
    unit: variable.unit ?? "",
    universeMin: String(variable.universe_min),
    universeMax: String(variable.universe_max),
    terms: (variable.terms ?? []).map((term) => ({
      label: term.label,
      kind: term.kind,
      parameters: term.parameters.join(", "),
    })),
    defuzzMethod: variable.defuzz_method ?? "centroid",
  };
}

function editorFromSystem(system: FuzzySystem): EditorState {
  const config = system.config ?? {};
  const inputs = system.inputs.map((variable) => variableToForm(variable, nextVariableKey()));
  const outputs = system.outputs.map((variable) => variableToForm(variable, nextVariableKey()));
  const rules: RuleForm[] = system.rules.map((rule) => ({
    label: rule.label ?? "",
    connector: rule.connector === "or" ? "or" : "and",
    enabled: rule.enabled !== false,
    antecedents: rule.antecedents.map((antecedent) => ({
      variable: antecedent.variable,
      term: antecedent.term,
      negated: antecedent.negated === true,
    })),
    consequents: rule.consequents.map((consequent) => {
      const raw = consequent as Record<string, unknown>;
      const variable = String(raw.variable ?? "");
      const coefficientsRaw =
        raw.coefficients && typeof raw.coefficients === "object"
          ? (raw.coefficients as Record<string, unknown>)
          : {};
      const coefficients: Record<string, string> = {};
      for (const [name, value] of Object.entries(coefficientsRaw)) {
        coefficients[name] = String(value);
      }
      return {
        variable,
        kind:
          system.inference_type === "mamdani"
            ? "mamdani"
            : raw.kind === "linear"
              ? "linear"
              : "constant",
        term: String(raw.term ?? ""),
        constant: String(raw.constant ?? "0"),
        coefficients,
        weight: String(raw.weight ?? "1"),
      };
    }),
  }));
  return {
    name: system.name,
    inferenceType: system.inference_type,
    andMethod: String(config.and_method ?? "min"),
    orMethod: String(config.or_method ?? "max"),
    negationMethod: String(config.negation_method ?? "standard"),
    implicationMethod: String(config.implication_method ?? "min"),
    aggregationMethod: String(config.aggregation_method ?? "max"),
    outputResolution: String(config.output_resolution ?? "1001"),
    tskAggregation: String(config.tsk_aggregation ?? "weighted_average"),
    outOfRangePolicy: String(config.out_of_range_policy ?? "error"),
    inputs,
    outputs,
    rules,
  };
}

function buildPayload(editor: EditorState): Record<string, unknown> {
  const termsOf = (variable: VariableForm) =>
    variable.terms.map((term) => ({
      label: term.label,
      kind: term.kind,
      parameters: parseNumbers(term.parameters, `Parámetros de ${term.label || "término"}`),
    }));
  const inputs = editor.inputs.map((variable) => ({
    name: variable.name,
    unit: variable.unit.trim() || null,
    universe_min: Number(variable.universeMin),
    universe_max: Number(variable.universeMax),
    terms: termsOf(variable),
  }));
  const outputs = editor.outputs.map((variable) =>
    editor.inferenceType === "mamdani"
      ? {
          name: variable.name,
          unit: variable.unit.trim() || null,
          universe_min: Number(variable.universeMin),
          universe_max: Number(variable.universeMax),
          defuzz_method: variable.defuzzMethod,
          terms: termsOf(variable),
        }
      : {
          name: variable.name,
          unit: variable.unit.trim() || null,
          universe_min: Number(variable.universeMin),
          universe_max: Number(variable.universeMax),
        },
  );
  const rules = editor.rules.map((rule) => ({
    label: rule.label.trim() || null,
    connector: rule.connector,
    enabled: rule.enabled,
    antecedents: rule.antecedents.map((antecedent) => ({
      variable: antecedent.variable,
      term: antecedent.term,
      negated: antecedent.negated,
    })),
    consequents:
      editor.inferenceType === "mamdani"
        ? rule.consequents.map((consequent) => ({
            variable: consequent.variable,
            term: consequent.term,
            weight: Number(consequent.weight),
          }))
        : rule.consequents.map((consequent) => {
            const coefficients: Record<string, number> = {};
            if (consequent.kind === "linear") {
              for (const input of editor.inputs) {
                const raw = consequent.coefficients[input.name] ?? "0";
                const numeric = Number(raw);
                if (!Number.isFinite(numeric)) {
                  throw new Error(`Coeficiente no numérico para ${input.name}.`);
                }
                coefficients[input.name] = numeric;
              }
            }
            return {
              variable: consequent.variable,
              kind: consequent.kind === "linear" ? "linear" : "constant",
              constant: Number(consequent.constant),
              coefficients,
              weight: Number(consequent.weight),
            };
          }),
  }));
  const config =
    editor.inferenceType === "mamdani"
      ? {
          and_method: editor.andMethod,
          or_method: editor.orMethod,
          negation_method: editor.negationMethod,
          implication_method: editor.implicationMethod,
          aggregation_method: editor.aggregationMethod,
          output_resolution: Number(editor.outputResolution),
          out_of_range_policy: editor.outOfRangePolicy,
        }
      : {
          and_method: editor.andMethod,
          or_method: editor.orMethod,
          negation_method: editor.negationMethod,
          tsk_aggregation: editor.tskAggregation,
          out_of_range_policy: editor.outOfRangePolicy,
        };
  return {
    name: editor.name,
    description: null,
    inference_type: editor.inferenceType,
    config,
    inputs,
    outputs,
    rules,
  };
}

export default function FuzzySystemsPanel({
  projectId,
  fuzzySystems,
  onChanged,
}: Props) {
  const [editor, setEditor] = useState<EditorState>(() => defaultEditor("mamdani"));
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editBusyId, setEditBusyId] = useState<string | null>(null);
  const [evaluateId, setEvaluateId] = useState("");
  const [evaluateSystem, setEvaluateSystem] = useState<FuzzySystem | null>(null);
  const [evaluateInputs, setEvaluateInputs] = useState<Record<string, string>>({});
  const [evaluation, setEvaluation] = useState<EvaluationResponse | null>(null);
  const [evaluateError, setEvaluateError] = useState<string | null>(null);
  const [evaluateBusy, setEvaluateBusy] = useState(false);
  const [exportPreview, setExportPreview] = useState<FuzzyExportPreview | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [exportBusy, setExportBusy] = useState(false);
  const [importFormat, setImportFormat] = useState<"json" | "fis">("json");
  const [importContent, setImportContent] = useState("");
  const [importFileName, setImportFileName] = useState("");
  const [importName, setImportName] = useState("");
  const [importPreview, setImportPreview] = useState<FuzzyImportResult | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const [importNotice, setImportNotice] = useState<string | null>(null);
  const [importBusy, setImportBusy] = useState(false);
  const [surfaceSystemId, setSurfaceSystemId] = useState("");
  const [surfaceSystem, setSurfaceSystem] = useState<FuzzySystem | null>(null);
  const [surfaceX, setSurfaceX] = useState("");
  const [surfaceY, setSurfaceY] = useState("");
  const [surfaceXMin, setSurfaceXMin] = useState("-10");
  const [surfaceXMax, setSurfaceXMax] = useState("10");
  const [surfaceYMin, setSurfaceYMin] = useState("-10");
  const [surfaceYMax, setSurfaceYMax] = useState("10");
  const [surfaceFixed, setSurfaceFixed] = useState<Record<string, string>>({});
  const [surfaceResolution, setSurfaceResolution] = useState("11");
  const [surfaceResult, setSurfaceResult] = useState<SurfaceResponse | null>(null);
  const [surfaceOutput, setSurfaceOutput] = useState("");
  const [surfaceError, setSurfaceError] = useState<string | null>(null);
  const [surfaceBusy, setSurfaceBusy] = useState(false);
  const [surfaceView, setSurfaceView] = useState<"3d" | "heatmap">("3d");
  const [rulesView, setRulesView] = useState<"list" | "fam">("list");
  const [coverageAudit, setCoverageAudit] = useState<CoverageAuditResponse | null>(null);
  const [coverageBusy, setCoverageBusy] = useState(false);
  const [coverageError, setCoverageError] = useState<string | null>(null);
  const [mfHint, setMfHint] = useState<string | null>(null);
  const [systemRevision, setSystemRevision] = useState(0);
  const activeProjectIdRef = useRef(projectId);
  activeProjectIdRef.current = projectId;
  const {
    ref: exportFocusRef,
    focusResult: focusExportResult,
  } = useResultFocus<HTMLDivElement>();
  const {
    ref: importFocusRef,
    focusResult: focusImportResult,
  } = useResultFocus<HTMLDivElement>();
  const {
    ref: surfaceFocusRef,
    focusResult: focusSurfaceResult,
  } = useResultFocus<HTMLDivElement>();
  const {
    ref: evaluationFocusRef,
    focusResult: focusEvaluationResult,
  } = useResultFocus<HTMLDivElement>();

  const projectFuzzySystems = useMemo(
    () => fuzzySystems.filter((system) => system.project_id === projectId),
    [fuzzySystems, projectId],
  );

  useEffect(() => {
    setEditingId(null);
    setEditor(defaultEditor("mamdani"));
    setEvaluateId("");
    setEvaluateSystem(null);
    setEvaluateInputs({});
    setEvaluation(null);
    setEvaluateError(null);
    setCoverageAudit(null);
    setCoverageError(null);
    setSurfaceSystemId("");
    setSurfaceSystem(null);
    setSurfaceResult(null);
    setSurfaceError(null);
    setExportPreview(null);
    setExportError(null);
    setImportContent("");
    setImportFileName("");
    setImportName("");
    setImportPreview(null);
    setImportError(null);
    setImportNotice(null);
    setError(null);
    setNotice(null);
    setMfHint(null);
  }, [projectId]);

  useEffect(() => {
    if (projectFuzzySystems.length === 0) {
      if (evaluateId) {
        setEvaluateId("");
      }
      return;
    }
    if (!projectFuzzySystems.some((system) => system.id === evaluateId)) {
      setEvaluateId(projectFuzzySystems[0].id);
    }
  }, [evaluateId, projectFuzzySystems]);

  useEffect(() => {
    if (projectFuzzySystems.length === 0) {
      if (surfaceSystemId) {
        setSurfaceSystemId("");
      }
      return;
    }
    if (!projectFuzzySystems.some((system) => system.id === surfaceSystemId)) {
      setSurfaceSystemId(projectFuzzySystems[0].id);
    }
  }, [surfaceSystemId, projectFuzzySystems]);

  useEffect(() => {
    if (!evaluateId) {
      setEvaluateSystem(null);
      setEvaluateInputs({});
      return;
    }
    let active = true;
    setEvaluateError(null);
    setEvaluation(null);
    void api
      .getFuzzySystem(evaluateId)
      .then((system) => {
        if (!active) {
          return;
        }
        setEvaluateSystem(system);
        const initial: Record<string, string> = {};
        for (const variable of system.inputs) {
          initial[variable.name] = String((variable.universe_min + variable.universe_max) / 2);
        }
        setEvaluateInputs(initial);
      })
      .catch((caught) => {
        if (active) {
          setEvaluateError(
            caught instanceof ApiError || caught instanceof Error
              ? caught.message
              : "No se pudo consultar el sistema.",
          );
        }
      });
    return () => {
      active = false;
    };
  }, [evaluateId, systemRevision]);

  useEffect(() => {
    if (!surfaceSystemId) {
      setSurfaceSystem(null);
      setSurfaceResult(null);
      return;
    }
    let active = true;
    setSurfaceError(null);
    setSurfaceResult(null);
    void api
      .getFuzzySystem(surfaceSystemId)
      .then((system) => {
        if (!active) {
          return;
        }
        setSurfaceSystem(system);
        const first = system.inputs[0];
        const second = system.inputs[1];
        setSurfaceX(first?.name ?? "");
        setSurfaceY(second?.name ?? "");
        if (first) {
          setSurfaceXMin(String(first.universe_min));
          setSurfaceXMax(String(first.universe_max));
        }
        if (second) {
          setSurfaceYMin(String(second.universe_min));
          setSurfaceYMax(String(second.universe_max));
        }
        setSurfaceOutput(system.outputs[0]?.name ?? "");
        const fixed: Record<string, string> = {};
        for (const variable of system.inputs.slice(2)) {
          fixed[variable.name] = String((variable.universe_min + variable.universe_max) / 2);
        }
        setSurfaceFixed(fixed);
      })
      .catch((caught) => {
        if (active) {
          setSurfaceSystem(null);
          setSurfaceError(
            caught instanceof ApiError || caught instanceof Error
              ? caught.message
              : "No se pudo consultar el sistema.",
          );
        }
      });
    return () => {
      active = false;
    };
  }, [surfaceSystemId, systemRevision]);

  useEffect(() => {
    if (!surfaceSystem || surfaceSystem.inputs.length < 2) {
      setSurfaceFixed((current) => (surfaceSystem ? {} : current));
      return;
    }
    const extra = surfaceSystem.inputs.filter(
      (variable) => variable.name !== surfaceX && variable.name !== surfaceY,
    );
    setSurfaceFixed((current) => {
      const next: Record<string, string> = {};
      for (const variable of extra) {
        next[variable.name] =
          current[variable.name] ??
          String((variable.universe_min + variable.universe_max) / 2);
      }
      return next;
    });
  }, [surfaceSystem, surfaceX, surfaceY]);

  const canUseFam =
    editor.inferenceType === "mamdani" &&
    editor.inputs.length >= 2 &&
    editor.outputs.length >= 1;

  useEffect(() => {
    if (!canUseFam && rulesView === "fam") {
      setRulesView("list");
    }
  }, [canUseFam, rulesView]);

  function updateEditor(patch: Partial<EditorState>) {
    setEditor((current) => ({ ...current, ...patch }));
  }

  async function applyUniformPartition(
    role: "inputs" | "outputs",
    variableIndex: number,
    count: 3 | 5 | 7,
  ) {
    const variable = editor[role][variableIndex];
    if (!variable) {
      return;
    }
    const requestProjectId = projectId;
    setError(null);
    setMfHint(null);
    try {
      const generated = await api.generatePartition({
        universe_min: Number(variable.universeMin),
        universe_max: Number(variable.universeMax),
        count,
        kind: "trimf",
      });
      if (activeProjectIdRef.current !== requestProjectId) {
        return;
      }
      const nextTerms: TermForm[] = generated.terms.map((term) => ({
        label: term.label,
        kind: term.kind,
        parameters: term.parameters.join(", "),
      }));
      const validNewLabels = new Set(nextTerms.map((term) => term.label));
      const fallbackLabel = nextTerms[0]?.label ?? "";
      const previewMap = new Map<string, string>();
      variable.terms.forEach((oldTerm, idx) => {
        const targetIdx =
          variable.terms.length <= 1
            ? Math.floor(nextTerms.length / 2)
            : Math.round((idx / (variable.terms.length - 1)) * (nextTerms.length - 1));
        previewMap.set(oldTerm.label, nextTerms[targetIdx]?.label ?? fallbackLabel);
      });
      const remappedCount = editor.rules.reduce((count, rule) => {
        if (role === "inputs") {
          return (
            count +
            rule.antecedents.filter(
              (ant) => ant.variable === variable.name && !validNewLabels.has(ant.term),
            ).length
          );
        }
        return (
          count +
          rule.consequents.filter(
            (cons) =>
              cons.variable === variable.name &&
              cons.kind === "mamdani" &&
              !validNewLabels.has(cons.term),
          ).length
        );
      }, 0);
      setEditor((current) => {
        const currentVar = current[role][variableIndex];
        if (!currentVar) {
          return current;
        }
        const labelMap = new Map<string, string>();
        currentVar.terms.forEach((oldTerm, idx) => {
          const targetIdx =
            currentVar.terms.length <= 1
              ? Math.floor(nextTerms.length / 2)
              : Math.round((idx / (currentVar.terms.length - 1)) * (nextTerms.length - 1));
          labelMap.set(
            oldTerm.label,
            nextTerms[targetIdx]?.label ?? fallbackLabel,
          );
        });
        const nextVariables = current[role].map((item, idx) =>
          idx === variableIndex ? { ...item, terms: nextTerms } : item,
        );
        const nextRules = current.rules.map((rule) => {
          if (role === "inputs") {
            return {
              ...rule,
              antecedents: rule.antecedents.map((ant) => {
                if (ant.variable !== currentVar.name || validNewLabels.has(ant.term)) {
                  return ant;
                }
                return { ...ant, term: labelMap.get(ant.term) ?? previewMap.get(ant.term) ?? fallbackLabel };
              }),
            };
          }
          return {
            ...rule,
            consequents: rule.consequents.map((cons) => {
              if (
                cons.variable !== currentVar.name ||
                cons.kind !== "mamdani" ||
                validNewLabels.has(cons.term)
              ) {
                return cons;
              }
              return { ...cons, term: labelMap.get(cons.term) ?? previewMap.get(cons.term) ?? fallbackLabel };
            }),
          };
        });
        return {
          ...current,
          [role]: nextVariables,
          rules: nextRules,
        };
      });
      setMfHint(
        remappedCount > 0
          ? `Partición uniforme de ${count} términos generada para «${variable.name}» (${remappedCount} referencia(s) de reglas remapeada(s)).`
          : `Partición uniforme de ${count} términos generada para «${variable.name}».`,
      );
    } catch (caught) {
      if (activeProjectIdRef.current !== requestProjectId) {
        return;
      }
      setError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo generar la partición.",
      );
    }
  }

  async function handleTermKindChange(
    role: "inputs" | "outputs",
    variableIndex: number,
    termIndex: number,
    nextKind: string,
  ) {
    const variable = editor[role][variableIndex];
    const term = variable?.terms[termIndex];
    if (!variable || !term) {
      return;
    }
    const requestProjectId = projectId;
    let parsedParams: number[] = [];
    try {
      parsedParams = parseNumbers(term.parameters, "Parámetros");
    } catch {
      parsedParams = [];
    }
    try {
      const converted = await api.convertMembership({
        source_kind: term.kind,
        source_parameters: parsedParams,
        target_kind: nextKind,
        universe_min: Number(variable.universeMin),
        universe_max: Number(variable.universeMax),
      });
      if (activeProjectIdRef.current !== requestProjectId) {
        return;
      }
      setEditor((current) => ({
        ...current,
        [role]: current[role].map((item, position) =>
          position === variableIndex
            ? {
                ...item,
                terms: item.terms.map((entry, entryPosition) =>
                  entryPosition === termIndex
                    ? {
                        ...entry,
                        kind: converted.target_kind,
                        parameters: converted.parameters.join(", "),
                      }
                    : entry,
                ),
              }
            : item,
        ),
      }));
      setMfHint(converted.note);
    } catch (caught) {
      if (activeProjectIdRef.current !== requestProjectId) {
        return;
      }
      updateTerm(role, variableIndex, termIndex, "kind", nextKind);
      setMfHint(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudieron convertir los parámetros automáticamente.",
      );
    }
  }

  async function runCoverageAudit() {
    if (!evaluateId) {
      return;
    }
    setCoverageBusy(true);
    setCoverageError(null);
    try {
      setCoverageAudit(await api.auditRuleCoverage(evaluateId, 11));
    } catch (caught) {
      setCoverageError(
        caught instanceof ApiError || caught instanceof Error
          ? caught.message
          : "No se pudo auditar la cobertura.",
      );
    } finally {
      setCoverageBusy(false);
    }
  }

  function replaceVariable(role: "inputs" | "outputs", index: number, next: VariableForm) {
    setEditor((current) => ({
      ...current,
      [role]: current[role].map((variable, position) =>
        position === index ? next : variable,
      ),
    }));
  }

  function addVariable(role: "inputs" | "outputs") {
    setEditor((current) => ({
      ...current,
      [role]: [...current[role], newVariable(role === "inputs" ? "input" : "output")],
    }));
  }

  function removeVariable(role: "inputs" | "outputs", index: number) {
    setEditor((current) => {
      const removed = current[role][index];
      const remaining = current[role].filter((_, position) => position !== index);
      const rules = current.rules
        .map((rule) => ({
          ...rule,
          antecedents:
            role === "inputs"
              ? rule.antecedents.filter((item) => item.variable !== removed.name)
              : rule.antecedents,
          consequents:
            role === "outputs"
              ? rule.consequents.filter((item) => item.variable !== removed.name)
              : rule.consequents,
        }))
        .filter((rule) => rule.antecedents.length > 0 && rule.consequents.length > 0);
      return { ...current, [role]: remaining, rules };
    });
  }

  function updateTerm(
    role: "inputs" | "outputs",
    variableIndex: number,
    termIndex: number,
    field: keyof TermForm,
    value: string,
  ) {
    setEditor((current) => ({
      ...current,
      [role]: current[role].map((variable, position) =>
        position === variableIndex
          ? {
              ...variable,
              terms: variable.terms.map((term, termPosition) =>
                termPosition === termIndex ? { ...term, [field]: value } : term,
              ),
            }
          : variable,
      ),
    }));
  }

  function addTerm(role: "inputs" | "outputs", variableIndex: number) {
    setEditor((current) => ({
      ...current,
      [role]: current[role].map((variable, position) =>
        position === variableIndex
          ? {
              ...variable,
              terms: [
                ...variable.terms,
                {
                  label: `term_${variable.terms.length + 1}`,
                  kind: "trimf",
                  parameters: "0, 1, 2",
                },
              ],
            }
          : variable,
      ),
    }));
  }

  function removeTerm(role: "inputs" | "outputs", variableIndex: number, termIndex: number) {
    setEditor((current) => ({
      ...current,
      [role]: current[role].map((variable, position) =>
        position === variableIndex
          ? {
              ...variable,
              terms: variable.terms.filter((_, termPosition) => termPosition !== termIndex),
            }
          : variable,
      ),
    }));
  }

  function newRule(): RuleForm {
    const firstInput = editor.inputs[0];
    const firstOutput = editor.outputs[0];
    return {
      label: "",
      connector: "and",
      enabled: true,
      antecedents: firstInput
        ? [
            {
              variable: firstInput.name,
              term: firstInput.terms[0]?.label ?? "",
              negated: false,
            },
          ]
        : [],
      consequents: firstOutput
        ? [
            {
              variable: firstOutput.name,
              kind: editor.inferenceType === "mamdani" ? "mamdani" : "constant",
              term: firstOutput.terms[0]?.label ?? "",
              constant: "0",
              coefficients: Object.fromEntries(
                editor.inputs.map((input) => [input.name, "0"]),
              ),
              weight: "1",
            },
          ]
        : [],
    };
  }

  function updateRule(index: number, patch: Partial<RuleForm>) {
    setEditor((current) => ({
      ...current,
      rules: current.rules.map((rule, position) =>
        position === index ? { ...rule, ...patch } : rule,
      ),
    }));
  }

  function updateAntecedent(
    ruleIndex: number,
    index: number,
    patch: Partial<AntecedentForm>,
  ) {
    setEditor((current) => ({
      ...current,
      rules: current.rules.map((rule, position) =>
        position === ruleIndex
          ? {
              ...rule,
              antecedents: rule.antecedents.map((item, itemPosition) =>
                itemPosition === index ? { ...item, ...patch } : item,
              ),
            }
          : rule,
      ),
    }));
  }

  function updateConsequent(
    ruleIndex: number,
    index: number,
    patch: Partial<ConsequentForm>,
  ) {
    setEditor((current) => ({
      ...current,
      rules: current.rules.map((rule, position) =>
        position === ruleIndex
          ? {
              ...rule,
              consequents: rule.consequents.map((item, itemPosition) =>
                itemPosition === index ? { ...item, ...patch } : item,
              ),
            }
          : rule,
      ),
    }));
  }

  async function saveSystem(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const payload = buildPayload(editor);
      if (editingId) {
        await api.updateFuzzySystem(editingId, payload);
        await onChanged();
        setSystemRevision((current) => current + 1);
        setNotice(`Sistema actualizado: ${editor.name}.`);
      } else {
        await api.createFuzzySystem(projectId, payload);
        await onChanged();
        setNotice(`Sistema creado: ${editor.name}.`);
      }
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  async function startEditing(systemId: string) {
    const requestProjectId = projectId;
    setError(null);
    setNotice(null);
    setEditBusyId(systemId);
    try {
      const system = await api.getFuzzySystem(systemId);
      if (activeProjectIdRef.current !== requestProjectId) {
        return;
      }
      setEditor(editorFromSystem(system));
      setEditingId(systemId);
      setNotice(`Editando ${system.name}.`);
    } catch (caught) {
      if (activeProjectIdRef.current !== requestProjectId) {
        return;
      }
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setEditBusyId((current) => (current === systemId ? null : current));
    }
  }

  function startNew(type?: "mamdani" | "tsk") {
    setEditingId(null);
    setEditor(defaultEditor(type ?? editor.inferenceType));
    setError(null);
    setNotice(null);
  }

  async function runEvaluate(event: FormEvent) {
    event.preventDefault();
    setEvaluateError(null);
    setEvaluation(null);
    setEvaluateBusy(true);
    try {
      const inputs = Object.fromEntries(
        Object.entries(evaluateInputs).map(([name, value]) => [name, Number(value)]),
      );
      const response = await api.evaluateFuzzySystem(evaluateId, inputs);
      setEvaluation(response);
      focusEvaluationResult();
    } catch (caught) {
      setEvaluateError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setEvaluateBusy(false);
    }
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    setImportError(null);
    setImportPreview(null);
    setExportPreview(null);
    setImportFileName(file.name);
    const lower = file.name.toLowerCase();
    if (lower.endsWith(".fis")) {
      setImportFormat("fis");
    } else if (lower.endsWith(".json")) {
      setImportFormat("json");
    }
    try {
      setImportContent(await file.text());
    } catch {
      setImportError("No se pudo leer el archivo seleccionado.");
    }
  }

  async function previewImport(event: FormEvent) {
    event.preventDefault();
    setImportError(null);
    setImportNotice(null);
    setImportPreview(null);
    if (!importContent.trim()) {
      setImportError("Selecciona un archivo .json o .fis para importar.");
      return;
    }
    setImportBusy(true);
    try {
      const result = await api.importFuzzySystem(projectId, {
        format: importFormat,
        content: importContent,
        name: importName.trim() || null,
        confirm: false,
      });
      setImportPreview(result);
      focusImportResult();
    } catch (caught) {
      setImportError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setImportBusy(false);
    }
  }

  async function confirmImport() {
    setImportError(null);
    setImportNotice(null);
    setImportBusy(true);
    try {
      const result = await api.importFuzzySystem(projectId, {
        format: importFormat,
        content: importContent,
        name: importName.trim() || null,
        confirm: true,
      });
      setImportPreview(null);
      setImportContent("");
      setImportFileName("");
      setImportName("");
      await onChanged();
      setImportNotice(
        `Sistema importado: ${result.fuzzy_system?.name ?? result.name}.`,
      );
    } catch (caught) {
      setImportError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setImportBusy(false);
    }
  }

  async function previewExport(systemId: string, format: "json" | "fis") {
    setExportError(null);
    setExportPreview(null);
    setExportBusy(true);
    try {
      setExportPreview(await api.previewFuzzyExport(systemId, format));
      focusExportResult();
    } catch (caught) {
      setExportError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setExportBusy(false);
    }
  }

  async function calculateSurface(event: FormEvent) {
    event.preventDefault();
    setSurfaceError(null);
    setSurfaceResult(null);
    if (!surfaceSystem || !surfaceSystemId) {
      setSurfaceError("Selecciona un sistema difuso.");
      return;
    }
    setSurfaceBusy(true);
    try {
      const body: Record<string, unknown> = {
        x_variable: surfaceX,
        x_min: Number(surfaceXMin),
        x_max: Number(surfaceXMax),
        resolution: Number(surfaceResolution),
        fixed_inputs:
          surfaceSystem.inputs.length >= 2
            ? Object.fromEntries(
                Object.entries(surfaceFixed).map(([name, value]) => [name, Number(value)]),
              )
            : {},
      };
      if (surfaceSystem.inputs.length >= 2) {
        body.y_variable = surfaceY;
        body.y_min = Number(surfaceYMin);
        body.y_max = Number(surfaceYMax);
      }
      const result = await api.getFuzzySurface(surfaceSystemId, body);
      setSurfaceResult(result);
      focusSurfaceResult();
      if (!result.outputs[surfaceOutput]) {
        setSurfaceOutput(Object.keys(result.outputs)[0] ?? "");
      }
    } catch (caught) {
      setSurfaceError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
    } finally {
      setSurfaceBusy(false);
    }
  }

  const surfaceMatrix = useMemo(() => {
    if (!surfaceResult) {
      return [];
    }
    return surfaceResult.outputs[surfaceOutput] ?? [];
  }, [surfaceOutput, surfaceResult]);

  const surfaceExtraInputs = useMemo(() => {
    if (!surfaceSystem) {
      return [];
    }
    return surfaceSystem.inputs.filter(
      (variable) => variable.name !== surfaceX && variable.name !== surfaceY,
    );
  }, [surfaceSystem, surfaceX, surfaceY]);

  const surfaceIsOneDimensional = surfaceSystem?.inputs.length === 1;

  return (
    <section aria-labelledby="fuzzy-title" className="panel">
      <p className="eyebrow">Inferencia difusa</p>
      <h2 id="fuzzy-title">Sistemas difusos</h2>
      {fuzzySystems.length === 0 ? (
        <EmptyState title="Aún no hay sistemas difusos">
          Crea un sistema Mamdani o TSK, importa un archivo FIS/JSON o usa una plantilla
          del editor inferior.
        </EmptyState>
      ) : (
        <ul className="resource-list">
          {fuzzySystems.map((system) => (
            <li key={system.id}>
              <div className="resource-main">
                <strong>{system.name}</strong>
                <span className="resource-meta">
                  <span className="badge">{system.inference_type}</span> (v
                  {system.definition_version})
                </span>
              </div>
              <div className="button-row">
                <button
                  type="button"
                  aria-label={`Editar ${system.name}`}
                  disabled={editBusyId !== null}
                  onClick={() => void startEditing(system.id)}
                >
                  {editBusyId === system.id ? "Cargando…" : "Editar"}
                </button>
                <ConfirmArchiveButton
                  label="Archivar"
                  ariaLabel={`Archivar ${system.name}`}
                  disabled={editBusyId !== null}
                  onConfirm={async () => {
                    setError(null);
                    try {
                      await api.archiveFuzzySystem(system.id);
                      await onChanged();
                    } catch (caught) {
                      setError(
                        caught instanceof ApiError || caught instanceof Error
                          ? caught.message
                          : "No se pudo archivar el sistema difuso.",
                      );
                    }
                  }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
      {notice && (
        <p role="status" className="hint">
          {notice}
        </p>
      )}
      {editBusyId !== null && <LoadingState label="Cargando sistema difuso…" compact />}
      <div className="subpanel">
        <p className="eyebrow">Interoperabilidad</p>
        <h3>Intercambio FIS / JSON</h3>
        {fuzzySystems.length === 0 ? (
          <p className="hint">
            Cuando exista un sistema difuso podrás exportarlo o consultar el informe de
            pérdidas de cada formato.
          </p>
        ) : (
          <ul className="resource-list">
            {fuzzySystems.map((system) => (
              <li key={`exchange-${system.id}`}>
                <div className="resource-main">
                  <strong>{system.name}</strong>
                </div>
                <div className="button-row">
                  <a
                    href={api.fuzzyExportUrl(system.id, "json")}
                    download
                    className="button-link"
                  >
                    Exportar JSON
                  </a>
                  <a
                    href={api.fuzzyExportUrl(system.id, "fis")}
                    download
                    className="button-link"
                  >
                    Exportar FIS
                  </a>
                  <button
                    type="button"
                    onClick={() => void previewExport(system.id, "fis")}
                    disabled={exportBusy}
                  >
                    Informe FIS
                  </button>
                  <button
                    type="button"
                    onClick={() => void previewExport(system.id, "json")}
                    disabled={exportBusy}
                  >
                    Informe JSON
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
        {exportError && (
          <p role="alert" className="error">
            {exportError}
          </p>
        )}
        {exportPreview && (
          <div
            className="result-box result-focus"
            ref={exportFocusRef}
            tabIndex={-1}
            role="region"
            aria-label="Resultado: informe de exportación"
            aria-live="polite"
          >
            <p>
              Informe de exportación {exportPreview.format.toUpperCase()} ·{" "}
              {exportPreview.filename}
            </p>
            {exportPreview.losses.length === 0 ? (
              <p>Sin pérdidas declaradas para este formato.</p>
            ) : (
              <>
                <p>Pérdidas declaradas:</p>
                <ul>
                  {exportPreview.losses.map((loss, index) => (
                    <li key={index}>{loss}</li>
                  ))}
                </ul>
              </>
            )}
          </div>
        )}
      </div>
      <div className="subpanel">
        <p className="eyebrow">Importación</p>
        <form
          onSubmit={previewImport}
          className="stack-form"
          aria-labelledby="fuzzy-import-title"
        >
          <h3 id="fuzzy-import-title">Importar sistema difuso</h3>
        <label htmlFor="fuzzy-import-file">Archivo .json o .fis</label>
        <input
          id="fuzzy-import-file"
          type="file"
          accept=".json,.fis,application/json,text/plain"
          onChange={(event) => void handleFileChange(event)}
        />
        {importFileName && <p className="hint">Archivo seleccionado: {importFileName}</p>}
        <label htmlFor="fuzzy-import-format">Formato</label>
        <select
          id="fuzzy-import-format"
          value={importFormat}
          onChange={(event) => {
            setImportFormat(event.target.value as "json" | "fis");
            setImportPreview(null);
          }}
        >
          <option value="json">JSON (intercambio del laboratorio o JSON heredado)</option>
          <option value="fis">FIS (Mamdani/Sugeno)</option>
        </select>
        <label htmlFor="fuzzy-import-name">Nombre nuevo (opcional)</label>
        <input
          id="fuzzy-import-name"
          value={importName}
          onChange={(event) => {
            setImportName(event.target.value);
            setImportPreview(null);
          }}
          placeholder="Nombre del archivo si se deja vacío"
        />
          <button type="submit" disabled={importBusy || !importContent}>
            {importBusy ? "Validando…" : "Previsualizar importación"}
          </button>
        </form>
        {importError && (
          <p role="alert" className="error">
            {importError}
          </p>
        )}
        {importNotice && (
          <p role="status" className="hint">
            {importNotice}
          </p>
        )}
        {importPreview && (
          <div
            className="result-box result-focus"
            ref={importFocusRef}
            tabIndex={-1}
            role="region"
            aria-label="Resultado: vista previa de importación"
            aria-live="polite"
          >
            <p>
              Vista previa · {importPreview.name} ({importPreview.inference_type}) ·{" "}
              {importPreview.format.toUpperCase()}
            </p>
            {importPreview.losses.length === 0 ? (
              <p>Sin pérdidas declaradas durante la importación.</p>
            ) : (
              <>
                <p>Pérdidas declaradas durante la importación:</p>
                <ul>
                  {importPreview.losses.map((loss, index) => (
                    <li key={index}>{loss}</li>
                  ))}
                </ul>
              </>
            )}
            <button type="button" onClick={() => void confirmImport()} disabled={importBusy}>
              {importBusy ? "Importando…" : "Importar como sistema nuevo"}
            </button>
          </div>
        )}
      </div>
      <div className="subpanel">
        <p className="eyebrow">Exploración</p>
        <form
          onSubmit={calculateSurface}
          className="grid-form"
          aria-labelledby="fuzzy-surface-title"
          aria-busy={surfaceBusy}
        >
          <h3 id="fuzzy-surface-title">Superficie de respuesta</h3>
        <label htmlFor="surface-system">Sistema</label>
        <select
          id="surface-system"
          value={surfaceSystemId}
          onChange={(event) => setSurfaceSystemId(event.target.value)}
        >
          <option value="">Selecciona</option>
          {fuzzySystems.map((system) => (
            <option key={system.id} value={system.id}>
              {system.name} ({system.inference_type})
            </option>
          ))}
        </select>
        {surfaceSystem && (
          <>
            <label htmlFor="surface-x">Variable X</label>
            <select
              id="surface-x"
              value={surfaceX}
              onChange={(event) => setSurfaceX(event.target.value)}
            >
              {surfaceSystem.inputs.map((variable) => (
                <option key={variable.name} value={variable.name}>
                  {variable.name}
                </option>
              ))}
            </select>
            {!surfaceIsOneDimensional && (
              <>
                <label htmlFor="surface-y">Variable Y</label>
                <select
                  id="surface-y"
                  value={surfaceY}
                  onChange={(event) => setSurfaceY(event.target.value)}
                >
                  {surfaceSystem.inputs.map((variable) => (
                    <option key={variable.name} value={variable.name}>
                      {variable.name}
                    </option>
                  ))}
                </select>
              </>
            )}
            <label htmlFor="surface-x-min">X mínimo</label>
            <input
              id="surface-x-min"
              type="number"
              step="any"
              value={surfaceXMin}
              onChange={(event) => setSurfaceXMin(event.target.value)}
              required
            />
            <label htmlFor="surface-x-max">X máximo</label>
            <input
              id="surface-x-max"
              type="number"
              step="any"
              value={surfaceXMax}
              onChange={(event) => setSurfaceXMax(event.target.value)}
              required
            />
            {!surfaceIsOneDimensional && (
              <>
                <label htmlFor="surface-y-min">Y mínimo</label>
                <input
                  id="surface-y-min"
                  type="number"
                  step="any"
                  value={surfaceYMin}
                  onChange={(event) => setSurfaceYMin(event.target.value)}
                  required
                />
                <label htmlFor="surface-y-max">Y máximo</label>
                <input
                  id="surface-y-max"
                  type="number"
                  step="any"
                  value={surfaceYMax}
                  onChange={(event) => setSurfaceYMax(event.target.value)}
                  required
                />
              </>
            )}
            {surfaceExtraInputs.map((variable) => (
              <label key={variable.name} htmlFor={`surface-fixed-${variable.name}`}>
                Valor fijo de {variable.name}
              </label>
            ))}
            {surfaceExtraInputs.map((variable) => (
              <input
                key={variable.name}
                id={`surface-fixed-${variable.name}`}
                type="number"
                step="any"
                value={surfaceFixed[variable.name] ?? ""}
                onChange={(event) =>
                  setSurfaceFixed((current) => ({
                    ...current,
                    [variable.name]: event.target.value,
                  }))
                }
                required
              />
            ))}
            <label htmlFor="surface-resolution">Resolución</label>
            <input
              id="surface-resolution"
              type="number"
              min="2"
              max="101"
              step="1"
              value={surfaceResolution}
              onChange={(event) => setSurfaceResolution(event.target.value)}
              required
            />
            <div className="button-row">
              <button type="submit" disabled={surfaceBusy || !surfaceSystemId}>
                {surfaceBusy ? "Calculando…" : "Calcular superficie"}
              </button>
            </div>
          </>
        )}
        </form>
        {surfaceError && (
          <p role="alert" className="error">
            {surfaceError}
          </p>
        )}
        {surfaceResult && surfaceSystem && (
          <div
            className="result-box result-focus"
            ref={surfaceFocusRef}
            tabIndex={-1}
            role="region"
            aria-label="Resultado: superficie de respuesta"
          >
            <h3>Superficie de respuesta · {surfaceResult.system_name}</h3>
          <p>
            {surfaceResult.dimension === 1
              ? `${surfaceResult.x_variable} · ${surfaceResult.x_values.length} puntos`
              : `${surfaceResult.x_variable} × ${surfaceResult.y_variable} · ${surfaceResult.x_values.length}×${surfaceResult.y_values.length} puntos`}{" "}
            · motor {surfaceResult.inference_type} {surfaceResult.engine_version}
          </p>
          {Object.keys(surfaceResult.fixed_inputs).length > 0 && (
            <p className="hint">
              Entradas fijas:{" "}
              {Object.entries(surfaceResult.fixed_inputs)
                .map(([name, value]) => `${name}=${value.toFixed(4)}`)
                .join(", ")}
            </p>
          )}
          <label htmlFor="surface-output">Salida</label>
          <select
            id="surface-output"
            value={surfaceOutput}
            onChange={(event) => setSurfaceOutput(event.target.value)}
          >
            {Object.keys(surfaceResult.outputs).map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
          {surfaceResult.dimension === 1 ? (
            <SimplePlot
              title={`Superficie de ${surfaceOutput}`}
              description={`Valor de ${surfaceOutput} frente a ${surfaceResult.x_variable}.`}
              xValues={surfaceResult.x_values}
              xLabel={surfaceResult.x_variable}
              yLabel={surfaceOutput}
              series={[
                {
                  label: surfaceOutput,
                  values: surfaceMatrix.map((row) => row[0] ?? 0),
                  color: "#1f5f99",
                },
              ]}
              tableCaption={`Respuesta de ${surfaceOutput} por ${surfaceResult.x_variable}`}
              tableHeaders={[surfaceResult.x_variable, surfaceOutput]}
              tableRows={surfaceResult.x_values.map((value, index) => [
                value.toFixed(4),
                (surfaceMatrix[index]?.[0] ?? 0).toFixed(4),
              ])}
            />
          ) : (
            <>
              <div
                className="button-row surface-view-switcher"
                role="group"
                aria-label="Vista de la superficie"
              >
                <button
                  type="button"
                  aria-pressed={surfaceView === "3d"}
                  onClick={() => setSurfaceView("3d")}
                >
                  Superficie 3D
                </button>
                <button
                  type="button"
                  aria-pressed={surfaceView === "heatmap"}
                  onClick={() => setSurfaceView("heatmap")}
                >
                  Mapa de calor
                </button>
              </div>
              {surfaceView === "3d" ? (
                <SurfacePlot3D
                  title={`Superficie 3D de ${surfaceOutput}`}
                  description={`Superficie tridimensional de ${surfaceOutput} frente a ${surfaceResult.x_variable} y ${surfaceResult.y_variable ?? "Y"}.`}
                  xLabel={surfaceResult.x_variable}
                  yLabel={surfaceResult.y_variable ?? "Y"}
                  zLabel={surfaceOutput}
                  xValues={surfaceResult.x_values}
                  yValues={surfaceResult.y_values}
                  matrix={surfaceMatrix}
                />
              ) : (
                <HeatmapPlot
                  title={`Mapa de calor de ${surfaceOutput}`}
                  description={`Color y tabla de valores de ${surfaceOutput} frente a ${surfaceResult.x_variable} y ${surfaceResult.y_variable ?? "Y"}.`}
                  xLabel={surfaceResult.x_variable}
                  yLabel={surfaceResult.y_variable ?? "Y"}
                  xValues={surfaceResult.x_values}
                  yValues={surfaceResult.y_values}
                  matrix={surfaceMatrix}
                />
              )}
              <div
                className="table-wrap"
                role="region"
                aria-labelledby="surface-table-caption"
                tabIndex={0}
              >
                <table>
                  <caption id="surface-table-caption">
                    Superficie de {surfaceOutput}: filas {surfaceResult.x_variable},
                    columnas {surfaceResult.y_variable}
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">
                        {surfaceResult.x_variable} \\ {surfaceResult.y_variable}
                      </th>
                      {surfaceResult.y_values.map((value, index) => (
                        <th key={index} scope="col">
                          {value.toFixed(3)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {surfaceResult.x_values.map((xValue, xIndex) => (
                      <tr key={xIndex}>
                        <th scope="row">{xValue.toFixed(3)}</th>
                        {(surfaceMatrix[xIndex] ?? []).map((value, yIndex) => (
                          <td key={yIndex}>{value.toFixed(4)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          </div>
        )}
      </div>
      <div className="subpanel">
        <p className="eyebrow">Editor estructurado</p>
        <h3>{editingId ? "Editar sistema difuso" : "Crear sistema difuso"}</h3>
        <div className="button-row">
        <button type="button" onClick={() => startNew("mamdani")}>
          Ejemplo Mamdani
        </button>
        <button type="button" onClick={() => startNew("tsk")}>
          Ejemplo TSK
        </button>
        <button type="button" onClick={() => startNew()}>
          Nuevo sistema
        </button>
        {editingId && (
          <button
            type="button"
            onClick={() => {
              setEditingId(null);
              setEditor(defaultEditor(editor.inferenceType));
            }}
          >
            Cancelar edición
          </button>
        )}
        </div>
        <form
          onSubmit={saveSystem}
          className="stack-form"
          aria-labelledby="fuzzy-title"
          aria-busy={busy}
        >
        <label htmlFor="fuzzy-name">Nombre</label>
        <input
          id="fuzzy-name"
          value={editor.name}
          onChange={(event) => updateEditor({ name: event.target.value })}
          required
        />
        <label htmlFor="fuzzy-type">Tipo de inferencia</label>
        <select
          id="fuzzy-type"
          value={editor.inferenceType}
          disabled={editingId !== null}
          onChange={(event) => {
            const type = event.target.value as "mamdani" | "tsk";
            if (editingId) {
              return;
            }
            setEditor(defaultEditor(type));
          }}
        >
          <option value="mamdani">Mamdani</option>
          <option value="tsk">TSK</option>
        </select>
        <details>
          <summary>Configuración de inferencia</summary>
          <label htmlFor="fuzzy-and">Conjunción (AND)</label>
          <select
            id="fuzzy-and"
            value={editor.andMethod}
            onChange={(event) => updateEditor({ andMethod: event.target.value })}
          >
            <option value="min">min</option>
            <option value="product">product</option>
          </select>
          <label htmlFor="fuzzy-or">Disyunción (OR)</label>
          <select
            id="fuzzy-or"
            value={editor.orMethod}
            onChange={(event) => updateEditor({ orMethod: event.target.value })}
          >
            <option value="max">max</option>
          </select>
          <label htmlFor="fuzzy-negation">Negación</label>
          <select
            id="fuzzy-negation"
            value={editor.negationMethod}
            onChange={(event) => updateEditor({ negationMethod: event.target.value })}
          >
            <option value="standard">standard</option>
          </select>
          {editor.inferenceType === "mamdani" ? (
            <>
              <label htmlFor="fuzzy-implication">Implicación</label>
              <select
                id="fuzzy-implication"
                value={editor.implicationMethod}
                onChange={(event) => updateEditor({ implicationMethod: event.target.value })}
              >
                <option value="min">min</option>
                <option value="product">product</option>
              </select>
              <label htmlFor="fuzzy-aggregation">Agregación</label>
              <select
                id="fuzzy-aggregation"
                value={editor.aggregationMethod}
                onChange={(event) => updateEditor({ aggregationMethod: event.target.value })}
              >
                <option value="max">max</option>
              </select>
              <label htmlFor="fuzzy-resolution">Resolución de salida</label>
              <input
                id="fuzzy-resolution"
                type="number"
                min="2"
                step="1"
                value={editor.outputResolution}
                onChange={(event) => updateEditor({ outputResolution: event.target.value })}
              />
            </>
          ) : (
            <>
              <label htmlFor="fuzzy-tsk-aggregation">Agregación TSK</label>
              <select
                id="fuzzy-tsk-aggregation"
                value={editor.tskAggregation}
                onChange={(event) => updateEditor({ tskAggregation: event.target.value })}
              >
                <option value="weighted_average">weighted_average</option>
              </select>
            </>
          )}
          <label htmlFor="fuzzy-out-of-range">Entrada fuera de rango</label>
          <select
            id="fuzzy-out-of-range"
            value={editor.outOfRangePolicy}
            onChange={(event) => updateEditor({ outOfRangePolicy: event.target.value })}
          >
            <option value="error">error</option>
            <option value="clip">clip</option>
          </select>
        </details>
        <fieldset>
          <legend>Entradas ({editor.inputs.length})</legend>
          {editor.inputs.map((variable, index) => (
            <div key={variable.key} className="variable-card">
              <label htmlFor={`input-name-${index}`}>Nombre</label>
              <input
                id={`input-name-${index}`}
                value={variable.name}
                onChange={(event) =>
                  replaceVariable("inputs", index, {
                    ...variable,
                    name: event.target.value,
                  })
                }
                required
              />
              <label htmlFor={`input-unit-${index}`}>Unidad (opcional)</label>
              <input
                id={`input-unit-${index}`}
                value={variable.unit}
                onChange={(event) =>
                  replaceVariable("inputs", index, {
                    ...variable,
                    unit: event.target.value,
                  })
                }
              />
              <label htmlFor={`input-min-${index}`}>Universo mínimo</label>
              <input
                id={`input-min-${index}`}
                type="number"
                step="any"
                value={variable.universeMin}
                onChange={(event) =>
                  replaceVariable("inputs", index, {
                    ...variable,
                    universeMin: event.target.value,
                  })
                }
              />
              <label htmlFor={`input-max-${index}`}>Universo máximo</label>
              <input
                id={`input-max-${index}`}
                type="number"
                step="any"
                value={variable.universeMax}
                onChange={(event) =>
                  replaceVariable("inputs", index, {
                    ...variable,
                    universeMax: event.target.value,
                  })
                }
              />
              <div className="button-row" role="group" aria-label={`Partición uniforme para ${variable.name}`}>
                <button
                  type="button"
                  className="button-xs"
                  onClick={() => void applyUniformPartition("inputs", index, 3)}
                >
                  Partición 3
                </button>
                <button
                  type="button"
                  className="button-xs"
                  onClick={() => void applyUniformPartition("inputs", index, 5)}
                >
                  Partición 5
                </button>
                <button
                  type="button"
                  className="button-xs"
                  onClick={() => void applyUniformPartition("inputs", index, 7)}
                >
                  Partición 7
                </button>
              </div>
              <TermRows
                prefix={`input-${index}`}
                title="Términos de entrada"
                terms={variable.terms}
                onField={(termIndex, field, value) => {
                  if (field === "kind") {
                    void handleTermKindChange("inputs", index, termIndex, value);
                  } else {
                    updateTerm("inputs", index, termIndex, field, value);
                  }
                }}
                onAdd={() => addTerm("inputs", index)}
                onRemove={(termIndex) => removeTerm("inputs", index, termIndex)}
              />
              <MembershipPreview
                variableName={variable.name}
                unit={variable.unit}
                universeMin={variable.universeMin}
                universeMax={variable.universeMax}
                terms={variable.terms}
              />
              <button type="button" onClick={() => removeVariable("inputs", index)}>
                Quitar entrada
              </button>
            </div>
          ))}
          <button type="button" onClick={() => addVariable("inputs")}>
            Añadir entrada
          </button>
        </fieldset>
        <fieldset>
          <legend>Salidas ({editor.outputs.length})</legend>
          {editor.outputs.map((variable, index) => (
            <div key={variable.key} className="variable-card">
              <label htmlFor={`output-name-${index}`}>Nombre</label>
              <input
                id={`output-name-${index}`}
                value={variable.name}
                onChange={(event) =>
                  replaceVariable("outputs", index, {
                    ...variable,
                    name: event.target.value,
                  })
                }
                required
              />
              <label htmlFor={`output-unit-${index}`}>Unidad (opcional)</label>
              <input
                id={`output-unit-${index}`}
                value={variable.unit}
                onChange={(event) =>
                  replaceVariable("outputs", index, {
                    ...variable,
                    unit: event.target.value,
                  })
                }
              />
              <label htmlFor={`output-min-${index}`}>Universo mínimo</label>
              <input
                id={`output-min-${index}`}
                type="number"
                step="any"
                value={variable.universeMin}
                onChange={(event) =>
                  replaceVariable("outputs", index, {
                    ...variable,
                    universeMin: event.target.value,
                  })
                }
              />
              <label htmlFor={`output-max-${index}`}>Universo máximo</label>
              <input
                id={`output-max-${index}`}
                type="number"
                step="any"
                value={variable.universeMax}
                onChange={(event) =>
                  replaceVariable("outputs", index, {
                    ...variable,
                    universeMax: event.target.value,
                  })
                }
              />
              {editor.inferenceType === "mamdani" ? (
                <>
                  <label htmlFor={`output-defuzz-${index}`}>Defuzzificación</label>
                  <select
                    id={`output-defuzz-${index}`}
                    value={variable.defuzzMethod}
                    onChange={(event) =>
                      replaceVariable("outputs", index, {
                        ...variable,
                        defuzzMethod: event.target.value,
                      })
                    }
                  >
                    <option value="centroid">centroid</option>
                    <option value="bisector">bisector</option>
                    <option value="mom">mom</option>
                    <option value="som">som</option>
                    <option value="lom">lom</option>
                  </select>
                  <div className="button-row" role="group" aria-label={`Partición uniforme para ${variable.name}`}>
                    <button
                      type="button"
                      className="button-xs"
                      onClick={() => void applyUniformPartition("outputs", index, 3)}
                    >
                      Partición 3
                    </button>
                    <button
                      type="button"
                      className="button-xs"
                      onClick={() => void applyUniformPartition("outputs", index, 5)}
                    >
                      Partición 5
                    </button>
                    <button
                      type="button"
                      className="button-xs"
                      onClick={() => void applyUniformPartition("outputs", index, 7)}
                    >
                      Partición 7
                    </button>
                  </div>
                  <TermRows
                    prefix={`output-${index}`}
                    title="Términos de salida"
                    terms={variable.terms}
                    onField={(termIndex, field, value) => {
                      if (field === "kind") {
                        void handleTermKindChange("outputs", index, termIndex, value);
                      } else {
                        updateTerm("outputs", index, termIndex, field, value);
                      }
                    }}
                    onAdd={() => addTerm("outputs", index)}
                    onRemove={(termIndex) => removeTerm("outputs", index, termIndex)}
                  />
                  <MembershipPreview
                    variableName={variable.name}
                    unit={variable.unit}
                    universeMin={variable.universeMin}
                    universeMax={variable.universeMax}
                    terms={variable.terms}
                  />
                </>
              ) : (
                <p className="hint">
                  Las salidas TSK no tienen términos ni defuzzificación; se combinan por
                  promedio ponderado de los consecuentes.
                </p>
              )}
              <button type="button" onClick={() => removeVariable("outputs", index)}>
                Quitar salida
              </button>
            </div>
          ))}
          <button type="button" onClick={() => addVariable("outputs")}>
            Añadir salida
          </button>
        </fieldset>
        <fieldset>
          <legend>Reglas ({editor.rules.length})</legend>
          <div className="button-row" role="group" aria-label="Vista del editor de reglas">
            <button
              type="button"
              className="button-xs"
              aria-pressed={rulesView === "list"}
              onClick={() => setRulesView("list")}
            >
              Lista de reglas
            </button>
            <button
              type="button"
              className="button-xs"
              aria-pressed={rulesView === "fam"}
              disabled={!canUseFam}
              onClick={() => setRulesView("fam")}
              title={
                canUseFam
                  ? "Editar reglas en una matriz 2D (FAM)"
                  : "Disponible para sistemas Mamdani con al menos 2 entradas y 1 salida"
              }
            >
              Matriz FAM 2D
            </button>
          </div>
          {rulesView === "fam" && canUseFam ? (
            <FamMatrixEditor
              inputs={editor.inputs}
              outputs={editor.outputs}
              rules={editor.rules}
              onChangeRules={(nextRules) => updateEditor({ rules: nextRules })}
            />
          ) : (
            <>
              {editor.rules.map((rule, ruleIndex) => (
            <div key={`rule-${ruleIndex}`} className="rule-card">
              <label htmlFor={`rule-label-${ruleIndex}`}>Etiqueta</label>
              <input
                id={`rule-label-${ruleIndex}`}
                value={rule.label}
                onChange={(event) => updateRule(ruleIndex, { label: event.target.value })}
              />
              <label htmlFor={`rule-connector-${ruleIndex}`}>Conector</label>
              <select
                id={`rule-connector-${ruleIndex}`}
                value={rule.connector}
                onChange={(event) =>
                  updateRule(ruleIndex, { connector: event.target.value as "and" | "or" })
                }
              >
                <option value="and">AND</option>
                <option value="or">OR</option>
              </select>
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={rule.enabled}
                  onChange={(event) =>
                    updateRule(ruleIndex, { enabled: event.target.checked })
                  }
                />{" "}
                Regla habilitada
              </label>
              <h4>Antecedentes</h4>
              {rule.antecedents.map((antecedent, antecedentIndex) => {
                const inputVariable = editor.inputs.find(
                  (variable) => variable.name === antecedent.variable,
                );
                return (
                  <div key={`antecedent-${ruleIndex}-${antecedentIndex}`}>
                    <label htmlFor={`antecedent-variable-${ruleIndex}-${antecedentIndex}`}>
                      Variable
                    </label>
                    <select
                      id={`antecedent-variable-${ruleIndex}-${antecedentIndex}`}
                      value={antecedent.variable}
                      onChange={(event) => {
                        const nextVariable = event.target.value;
                        const target = editor.inputs.find(
                          (variable) => variable.name === nextVariable,
                        );
                        updateAntecedent(ruleIndex, antecedentIndex, {
                          variable: nextVariable,
                          term: target?.terms[0]?.label ?? "",
                        });
                      }}
                    >
                      {editor.inputs.map((variable) => (
                        <option key={variable.key} value={variable.name}>
                          {variable.name}
                        </option>
                      ))}
                    </select>
                    <label htmlFor={`antecedent-term-${ruleIndex}-${antecedentIndex}`}>
                      Término
                    </label>
                    <select
                      id={`antecedent-term-${ruleIndex}-${antecedentIndex}`}
                      value={antecedent.term}
                      onChange={(event) =>
                        updateAntecedent(ruleIndex, antecedentIndex, {
                          term: event.target.value,
                        })
                      }
                    >
                      {(inputVariable?.terms ?? []).map((term) => (
                        <option key={term.label} value={term.label}>
                          {term.label}
                        </option>
                      ))}
                    </select>
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={antecedent.negated}
                        onChange={(event) =>
                          updateAntecedent(ruleIndex, antecedentIndex, {
                            negated: event.target.checked,
                          })
                        }
                      />{" "}
                      Negado
                    </label>
                    <button
                      type="button"
                      onClick={() =>
                        updateRule(ruleIndex, {
                          antecedents: rule.antecedents.filter(
                            (_, position) => position !== antecedentIndex,
                          ),
                        })
                      }
                    >
                      Quitar antecedente
                    </button>
                  </div>
                );
              })}
              <button
                type="button"
                onClick={() => {
                  const firstInput = editor.inputs[0];
                  if (!firstInput) {
                    return;
                  }
                  updateRule(ruleIndex, {
                    antecedents: [
                      ...rule.antecedents,
                      {
                        variable: firstInput.name,
                        term: firstInput.terms[0]?.label ?? "",
                        negated: false,
                      },
                    ],
                  });
                }}
              >
                Añadir antecedente
              </button>
              <h4>Consecuentes</h4>
              {rule.consequents.map((consequent, consequentIndex) => {
                const outputVariable = editor.outputs.find(
                  (variable) => variable.name === consequent.variable,
                );
                return (
                  <div key={`consequent-${ruleIndex}-${consequentIndex}`}>
                    <label
                      htmlFor={`consequent-variable-${ruleIndex}-${consequentIndex}`}
                    >
                      Variable de salida
                    </label>
                    <select
                      id={`consequent-variable-${ruleIndex}-${consequentIndex}`}
                      value={consequent.variable}
                      onChange={(event) => {
                        const nextVariable = event.target.value;
                        const target = editor.outputs.find(
                          (variable) => variable.name === nextVariable,
                        );
                        updateConsequent(ruleIndex, consequentIndex, {
                          variable: nextVariable,
                          term: target?.terms[0]?.label ?? "",
                        });
                      }}
                    >
                      {editor.outputs.map((variable) => (
                        <option key={variable.key} value={variable.name}>
                          {variable.name}
                        </option>
                      ))}
                    </select>
                    {editor.inferenceType === "mamdani" ? (
                      <>
                        <label
                          htmlFor={`consequent-term-${ruleIndex}-${consequentIndex}`}
                        >
                          Término
                        </label>
                        <select
                          id={`consequent-term-${ruleIndex}-${consequentIndex}`}
                          value={consequent.term}
                          onChange={(event) =>
                            updateConsequent(ruleIndex, consequentIndex, {
                              term: event.target.value,
                            })
                          }
                        >
                          {(outputVariable?.terms ?? []).map((term) => (
                            <option key={term.label} value={term.label}>
                              {term.label}
                            </option>
                          ))}
                        </select>
                      </>
                    ) : (
                      <>
                        <label
                          htmlFor={`consequent-kind-${ruleIndex}-${consequentIndex}`}
                        >
                          Tipo de consecuente
                        </label>
                        <select
                          id={`consequent-kind-${ruleIndex}-${consequentIndex}`}
                          value={consequent.kind}
                          onChange={(event) =>
                            updateConsequent(ruleIndex, consequentIndex, {
                              kind: event.target.value as "constant" | "linear",
                            })
                          }
                        >
                          <option value="constant">Constante</option>
                          <option value="linear">Lineal</option>
                        </select>
                        <label
                          htmlFor={`consequent-constant-${ruleIndex}-${consequentIndex}`}
                        >
                          Constante
                        </label>
                        <input
                          id={`consequent-constant-${ruleIndex}-${consequentIndex}`}
                          type="number"
                          step="any"
                          value={consequent.constant}
                          onChange={(event) =>
                            updateConsequent(ruleIndex, consequentIndex, {
                              constant: event.target.value,
                            })
                          }
                        />
                        {consequent.kind === "linear" &&
                          editor.inputs.map((input) => (
                            <div key={input.key}>
                              <label
                                htmlFor={`consequent-coeff-${ruleIndex}-${consequentIndex}-${input.key}`}
                              >
                                Coeficiente de {input.name}
                              </label>
                              <input
                                id={`consequent-coeff-${ruleIndex}-${consequentIndex}-${input.key}`}
                                type="number"
                                step="any"
                                value={consequent.coefficients[input.name] ?? "0"}
                                onChange={(event) =>
                                  updateConsequent(ruleIndex, consequentIndex, {
                                    coefficients: {
                                      ...consequent.coefficients,
                                      [input.name]: event.target.value,
                                    },
                                  })
                                }
                              />
                            </div>
                          ))}
                      </>
                    )}
                    <label htmlFor={`consequent-weight-${ruleIndex}-${consequentIndex}`}>
                      Peso
                    </label>
                    <input
                      id={`consequent-weight-${ruleIndex}-${consequentIndex}`}
                      type="number"
                      step="any"
                      min="0"
                      max="1"
                      value={consequent.weight}
                      onChange={(event) =>
                        updateConsequent(ruleIndex, consequentIndex, {
                          weight: event.target.value,
                        })
                      }
                    />
                    <button
                      type="button"
                      onClick={() =>
                        updateRule(ruleIndex, {
                          consequents: rule.consequents.filter(
                            (_, position) => position !== consequentIndex,
                          ),
                        })
                      }
                    >
                      Quitar consecuente
                    </button>
                  </div>
                );
              })}
              <button
                type="button"
                onClick={() => {
                  const firstOutput = editor.outputs[0];
                  if (!firstOutput) {
                    return;
                  }
                  updateRule(ruleIndex, {
                    consequents: [
                      ...rule.consequents,
                      {
                        variable: firstOutput.name,
                        kind: editor.inferenceType === "mamdani" ? "mamdani" : "constant",
                        term: firstOutput.terms[0]?.label ?? "",
                        constant: "0",
                        coefficients: Object.fromEntries(
                          editor.inputs.map((input) => [input.name, "0"]),
                        ),
                        weight: "1",
                      },
                    ],
                  });
                }}
              >
                Añadir consecuente
              </button>
              <button
                type="button"
                onClick={() =>
                  setEditor((current) => ({
                    ...current,
                    rules: current.rules.filter((_, position) => position !== ruleIndex),
                  }))
                }
              >
                Quitar regla
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() => setEditor((current) => ({ ...current, rules: [...current.rules, newRule()] }))}
          >
            Añadir regla
          </button>
            </>
          )}
        </fieldset>
        <button type="submit" disabled={busy}>
          {busy
            ? "Guardando…"
            : editingId
              ? "Actualizar sistema difuso"
              : "Crear sistema difuso"}
        </button>
        </form>
        {mfHint && (
          <p role="status" className="hint">
            {mfHint}
          </p>
        )}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
      </div>
      <div className="subpanel">
        <p className="eyebrow">Inspección</p>
        <form
          onSubmit={runEvaluate}
          className="inline-form"
          aria-labelledby="evaluate-title"
          aria-busy={evaluateBusy}
        >
          <h3 id="evaluate-title">Probar inferencia en el servidor</h3>
          {fuzzySystems.length === 0 ? (
            <p className="hint">
              Crea o importa un sistema difuso para evaluar entradas en el servidor.
            </p>
          ) : null}
        <label htmlFor="evaluate-system">Sistema</label>
        <select
          id="evaluate-system"
          value={evaluateId}
          onChange={(event) => setEvaluateId(event.target.value)}
        >
          <option value="">Selecciona</option>
          {fuzzySystems.map((system) => (
            <option key={system.id} value={system.id}>
              {system.name}
            </option>
          ))}
        </select>
        {evaluateSystem &&
          evaluateSystem.inputs.map((variable) => (
            <div key={variable.name}>
              <label htmlFor={`evaluate-${variable.name}`}>{variable.name}</label>
              <input
                id={`evaluate-${variable.name}`}
                type="number"
                step="any"
                value={evaluateInputs[variable.name] ?? "0"}
                onChange={(event) =>
                  setEvaluateInputs((current) => ({
                    ...current,
                    [variable.name]: event.target.value,
                  }))
                }
              />
            </div>
          ))}
          <button type="submit" disabled={!evaluateId || evaluateBusy}>
            {evaluateBusy ? "Evaluando…" : "Evaluar"}
          </button>
          <button
            type="button"
            disabled={!evaluateId || coverageBusy}
            onClick={() => void runCoverageAudit()}
          >
            {coverageBusy ? "Auditando…" : "Auditar cobertura de reglas"}
          </button>
        </form>
        {coverageError && (
          <p role="alert" className="error">
            {coverageError}
          </p>
        )}
        {coverageAudit && (
          <div className="coverage-summary result-box" role="region" aria-label="Auditoría de cobertura">
            <h4>
              Cobertura de reglas: {coverageAudit.coverage_percent.toFixed(1)} %
            </h4>
            <p className="hint">
              {coverageAudit.covered_points} de {coverageAudit.total_points} puntos
              cubiertos ({coverageAudit.uncovered_points} sin regla activa;{" "}
              {coverageAudit.effective_samples_per_input} muestras por entrada).
            </p>
            {coverageAudit.uncovered_samples.length > 0 ? (
              <div className="table-wrap">
                <table>
                  <caption>Ejemplos de entradas sin cobertura</caption>
                  <thead>
                    <tr>
                      {Object.keys(coverageAudit.uncovered_samples[0]).map((key) => (
                        <th key={key} scope="col">
                          {key}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {coverageAudit.uncovered_samples.map((sample, rowIndex) => (
                      <tr key={rowIndex}>
                        {Object.values(sample).map((val, cellIndex) => (
                          <td key={cellIndex} className="mono-cell">
                            {val.toFixed(3)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
          </div>
        )}
        {evaluateBusy && <LoadingState label="Evaluando inferencia…" compact />}
        {evaluateError && (
          <p role="alert" className="error">
            {evaluateError}
          </p>
        )}
        {evaluation && (
          <div
            className="result-box result-focus"
            ref={evaluationFocusRef}
            tabIndex={-1}
            role="region"
            aria-label="Resultado: evaluación de inferencia"
            aria-live="polite"
          >
            <p>
              Motor {evaluation.inference_type} · versión {evaluation.engine_version}
            </p>
            <p>
              Salidas:{" "}
              {Object.entries(evaluation.outputs)
                .map(([key, value]) => `${key} = ${value.toFixed(6)}`)
                .join(", ")}
            </p>
            <RuleViewer evaluation={evaluation} />
            {evaluation.trace && (
              <details>
                <summary>
                  Traza de inferencia (
                  {Array.isArray(evaluation.trace.rules)
                    ? evaluation.trace.rules.length
                    : 0}{" "}
                  reglas)
                </summary>
                <pre>{JSON.stringify(evaluation.trace, null, 2)}</pre>
              </details>
            )}
          </div>
        )}
      </div>
    </section>
  );
}

function TermRows({
  prefix,
  title,
  terms,
  onField,
  onAdd,
  onRemove,
}: {
  prefix: string;
  title: string;
  terms: TermForm[];
  onField: (index: number, field: keyof TermForm, value: string) => void;
  onAdd: () => void;
  onRemove: (index: number) => void;
}) {
  return (
    <div>
      <p>{title}</p>
      {terms.map((term, index) => (
        <div key={`${prefix}-${index}`} className="term-row">
          <label htmlFor={`${prefix}-label-${index}`}>Etiqueta</label>
          <input
            id={`${prefix}-label-${index}`}
            value={term.label}
            onChange={(event) => onField(index, "label", event.target.value)}
          />
          <label htmlFor={`${prefix}-kind-${index}`}>Función</label>
          <select
            id={`${prefix}-kind-${index}`}
            value={term.kind}
            onChange={(event) => onField(index, "kind", event.target.value)}
          >
            {TERM_KINDS.map((kind) => (
              <option key={kind} value={kind}>
                {kind}
              </option>
            ))}
          </select>
          <label htmlFor={`${prefix}-params-${index}`}>Parámetros</label>
          <input
            id={`${prefix}-params-${index}`}
            value={term.parameters}
            onChange={(event) => onField(index, "parameters", event.target.value)}
          />
          <button type="button" onClick={() => onRemove(index)}>
            Quitar término
          </button>
        </div>
      ))}
      <button type="button" onClick={onAdd}>
        Añadir término
      </button>
    </div>
  );
}
