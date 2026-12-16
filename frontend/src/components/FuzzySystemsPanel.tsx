import { useEffect, useMemo, useState, type ChangeEvent, type FormEvent } from "react";
import {
  ApiError,
  api,
  type EvaluationResponse,
  type FuzzyExportPreview,
  type FuzzyImportResult,
  type FuzzySystem,
  type FuzzySystemSummary,
  type SurfaceResponse,
} from "../api";

type Props = {
  projectId: string;
  fuzzySystems: FuzzySystemSummary[];
  onChanged: () => Promise<void>;
};

type TermForm = { label: string; kind: string; parameters: string };
type RuleForm = {
  label: string;
  inputTerm: string;
  outputTerm: string;
  constant: string;
  coefficient: string;
  weight: string;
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

function mamdaniExample() {
  return {
    inputTerms: [
      { label: "negative", kind: "trimf", parameters: "-10, -10, 0" },
      { label: "positive", kind: "trimf", parameters: "0, 10, 10" },
    ],
    outputTerms: [
      { label: "negative", kind: "trimf", parameters: "-10, -10, 0" },
      { label: "positive", kind: "trimf", parameters: "0, 10, 10" },
    ],
    rules: [
      {
        label: "Si error es negativo, control negativo",
        inputTerm: "negative",
        outputTerm: "negative",
        constant: "0",
        coefficient: "0",
        weight: "1",
      },
      {
        label: "Si error es positivo, control positivo",
        inputTerm: "positive",
        outputTerm: "positive",
        constant: "0",
        coefficient: "0",
        weight: "1",
      },
    ],
    defuzz: "centroid",
  };
}

function tskExample() {
  return {
    inputTerms: [
      { label: "all", kind: "trapmf", parameters: "-10, -5, 5, 10" },
    ],
    outputTerms: [],
    rules: [
      {
        label: "Control proporcional difuso",
        inputTerm: "all",
        outputTerm: "",
        constant: "0",
        coefficient: "2",
        weight: "1",
      },
    ],
    defuzz: "centroid",
  };
}

export default function FuzzySystemsPanel({
  projectId,
  fuzzySystems,
  onChanged,
}: Props) {
  const [name, setName] = useState("Controlador Mamdani");
  const [inferenceType, setInferenceType] = useState<"mamdani" | "tsk">("mamdani");
  const [inputMin, setInputMin] = useState("-10");
  const [inputMax, setInputMax] = useState("10");
  const [outputMin, setOutputMin] = useState("-10");
  const [outputMax, setOutputMax] = useState("10");
  const [defuzz, setDefuzz] = useState("centroid");
  const example = useMemo(mamdaniExample, []);
  const [inputTerms, setInputTerms] = useState<TermForm[]>(example.inputTerms);
  const [outputTerms, setOutputTerms] = useState<TermForm[]>(example.outputTerms);
  const [rules, setRules] = useState<RuleForm[]>(example.rules);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [evaluateId, setEvaluateId] = useState("");
  const [evaluateErrorValue, setEvaluateErrorValue] = useState("1");
  const [evaluation, setEvaluation] = useState<EvaluationResponse | null>(null);
  const [evaluateError, setEvaluateError] = useState<string | null>(null);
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
  const [surfaceResolution, setSurfaceResolution] = useState("11");
  const [surfaceResult, setSurfaceResult] = useState<SurfaceResponse | null>(null);
  const [surfaceOutput, setSurfaceOutput] = useState("");
  const [surfaceError, setSurfaceError] = useState<string | null>(null);
  const [surfaceBusy, setSurfaceBusy] = useState(false);

  useEffect(() => {
    if (!evaluateId && fuzzySystems.length > 0) {
      setEvaluateId(fuzzySystems[0].id);
    }
  }, [evaluateId, fuzzySystems]);

  useEffect(() => {
    if (!surfaceSystemId && fuzzySystems.length > 0) {
      setSurfaceSystemId(fuzzySystems[0].id);
    }
  }, [surfaceSystemId, fuzzySystems]);

  useEffect(() => {
    if (!surfaceSystemId) {
      setSurfaceSystem(null);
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
        if (first && second) {
          setSurfaceX(first.name);
          setSurfaceY(second.name);
          setSurfaceXMin(String(first.universe_min));
          setSurfaceXMax(String(first.universe_max));
          setSurfaceYMin(String(second.universe_min));
          setSurfaceYMax(String(second.universe_max));
          setSurfaceOutput(system.outputs[0]?.name ?? "");
        }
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
  }, [surfaceSystemId]);

  function loadExample(type: "mamdani" | "tsk") {
    const selected = type === "mamdani" ? mamdaniExample() : tskExample();
    setInferenceType(type);
    setName(type === "mamdani" ? "Controlador Mamdani" : "Controlador TSK");
    setInputTerms(selected.inputTerms);
    setOutputTerms(selected.outputTerms);
    setRules(selected.rules);
    setDefuzz(selected.defuzz);
    setError(null);
  }

  function updateTerm(
    list: TermForm[],
    setList: (terms: TermForm[]) => void,
    index: number,
    field: keyof TermForm,
    value: string,
  ) {
    setList(list.map((term, position) => (position === index ? { ...term, [field]: value } : term)));
  }

  function updateRule(index: number, field: keyof RuleForm, value: string) {
    setRules(rules.map((rule, position) => (position === index ? { ...rule, [field]: value } : rule)));
  }

  async function create(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const inputTermsPayload = inputTerms.map((term) => ({
        label: term.label,
        kind: term.kind,
        parameters: parseNumbers(term.parameters, `Parámetros de ${term.label || "término"}`),
      }));
      const outputTermsPayload = outputTerms.map((term) => ({
        label: term.label,
        kind: term.kind,
        parameters: parseNumbers(term.parameters, `Parámetros de ${term.label || "término"}`),
      }));
      if (inferenceType === "mamdani" && outputTermsPayload.length === 0) {
        throw new Error("Un sistema Mamdani necesita al menos un término de salida.");
      }
      const payload = {
        name,
        description: null,
        inference_type: inferenceType,
        config: inferenceType === "mamdani" ? {} : {},
        inputs: [
          {
            name: "error",
            universe_min: Number(inputMin),
            universe_max: Number(inputMax),
            terms: inputTermsPayload,
          },
        ],
        outputs:
          inferenceType === "mamdani"
            ? [
                {
                  name: "control",
                  universe_min: Number(outputMin),
                  universe_max: Number(outputMax),
                  defuzz_method: defuzz,
                  terms: outputTermsPayload,
                },
              ]
            : [
                {
                  name: "control",
                  universe_min: Number(outputMin),
                  universe_max: Number(outputMax),
                },
              ],
        rules: rules.map((rule) => ({
          label: rule.label || null,
          connector: "and",
          enabled: true,
          antecedents: [
            { variable: "error", term: rule.inputTerm, negated: false },
          ],
          consequents:
            inferenceType === "mamdani"
              ? [
                  {
                    variable: "control",
                    term: rule.outputTerm,
                    weight: Number(rule.weight),
                  },
                ]
              : [
                  {
                    variable: "control",
                    kind: "linear",
                    constant: Number(rule.constant),
                    coefficients: { error: Number(rule.coefficient) },
                    weight: Number(rule.weight),
                  },
                ],
        })),
      };
      await api.createFuzzySystem(projectId, payload);
      await onChanged();
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  async function runEvaluate(event: FormEvent) {
    event.preventDefault();
    setEvaluateError(null);
    setEvaluation(null);
    try {
      const response = await api.evaluateFuzzySystem(evaluateId, {
        error: Number(evaluateErrorValue),
      });
      setEvaluation(response);
    } catch (caught) {
      setEvaluateError(
        caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.",
      );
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
      setImportNotice(
        `Sistema importado: ${result.fuzzy_system?.name ?? result.name}.`,
      );
      await onChanged();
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
    setSurfaceBusy(true);
    try {
      const result = await api.getFuzzySurface(surfaceSystemId, {
        x_variable: surfaceX,
        y_variable: surfaceY,
        x_min: Number(surfaceXMin),
        x_max: Number(surfaceXMax),
        y_min: Number(surfaceYMin),
        y_max: Number(surfaceYMax),
        resolution: Number(surfaceResolution),
      });
      setSurfaceResult(result);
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

  return (
    <section aria-labelledby="fuzzy-title" className="panel">
      <h2 id="fuzzy-title">Sistemas difusos</h2>
      <ul>
        {fuzzySystems.map((system) => (
          <li key={system.id}>
            <strong>{system.name}</strong> — {system.inference_type} (v
            {system.definition_version})
          </li>
        ))}
      </ul>
      <h3>Intercambio FIS / JSON</h3>
      <ul>
        {fuzzySystems.map((system) => (
          <li key={`exchange-${system.id}`}>
            <strong>{system.name}</strong>{" "}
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
      {exportError && (
        <p role="alert" className="error">
          {exportError}
        </p>
      )}
      {exportPreview && (
        <div className="result-box" aria-live="polite">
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
          <option value="json">JSON (intercambio del laboratorio)</option>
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
        <div className="result-box" aria-live="polite">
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
      <form
        onSubmit={calculateSurface}
        className="grid-form"
        aria-labelledby="fuzzy-surface-title"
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
        {surfaceSystem && surfaceSystem.inputs.length !== 2 && (
          <p role="status" className="hint">
            La superficie de esta etapa requiere exactamente dos entradas; este sistema
            tiene {surfaceSystem.inputs.length}.
          </p>
        )}
        {surfaceSystem && surfaceSystem.inputs.length === 2 && (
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
        <div className="result-box">
          <h3>Superficie de respuesta · {surfaceResult.system_name}</h3>
          <p>
            {surfaceResult.x_variable} × {surfaceResult.y_variable} ·{" "}
            {surfaceResult.x_values.length}×{surfaceResult.y_values.length} puntos ·
            motor {surfaceResult.inference_type} {surfaceResult.engine_version}
          </p>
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
          <div
            className="table-wrap"
            role="region"
            aria-labelledby="surface-table-caption"
            tabIndex={0}
          >
            <table>
              <caption id="surface-table-caption">
                Superficie de {surfaceOutput}: filas {surfaceResult.x_variable}, columnas{" "}
                {surfaceResult.y_variable}
              </caption>
              <thead>
                <tr>
                  <th scope="col">{surfaceResult.x_variable} \\ {surfaceResult.y_variable}</th>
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
                    {(surfaceResult.outputs[surfaceOutput]?.[xIndex] ?? []).map(
                      (value, yIndex) => (
                        <td key={yIndex}>{value.toFixed(4)}</td>
                      ),
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      <div className="button-row">
        <button type="button" onClick={() => loadExample("mamdani")}>
          Ejemplo Mamdani
        </button>
        <button type="button" onClick={() => loadExample("tsk")}>
          Ejemplo TSK
        </button>
      </div>
      <form onSubmit={create} className="stack-form" aria-labelledby="fuzzy-title">
        <label htmlFor="fuzzy-name">Nombre</label>
        <input
          id="fuzzy-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <label htmlFor="fuzzy-type">Tipo de inferencia</label>
        <select
          id="fuzzy-type"
          value={inferenceType}
          onChange={(event) => setInferenceType(event.target.value as "mamdani" | "tsk")}
        >
          <option value="mamdani">Mamdani</option>
          <option value="tsk">TSK</option>
        </select>
        <fieldset>
          <legend>Entrada «error»</legend>
          <label htmlFor="input-min">Universo mínimo</label>
          <input
            id="input-min"
            type="number"
            step="any"
            value={inputMin}
            onChange={(event) => setInputMin(event.target.value)}
          />
          <label htmlFor="input-max">Universo máximo</label>
          <input
            id="input-max"
            type="number"
            step="any"
            value={inputMax}
            onChange={(event) => setInputMax(event.target.value)}
          />
          <TermRows
            prefix="input"
            title="Términos de entrada"
            terms={inputTerms}
            onChange={setInputTerms}
            onField={(index, field, value) =>
              updateTerm(inputTerms, setInputTerms, index, field, value)
            }
          />
        </fieldset>
        <fieldset>
          <legend>Salida «control»</legend>
          <label htmlFor="output-min">Universo mínimo</label>
          <input
            id="output-min"
            type="number"
            step="any"
            value={outputMin}
            onChange={(event) => setOutputMin(event.target.value)}
          />
          <label htmlFor="output-max">Universo máximo</label>
          <input
            id="output-max"
            type="number"
            step="any"
            value={outputMax}
            onChange={(event) => setOutputMax(event.target.value)}
          />
          {inferenceType === "mamdani" && (
            <>
              <label htmlFor="fuzzy-defuzz">Defuzzificación</label>
              <select
                id="fuzzy-defuzz"
                value={defuzz}
                onChange={(event) => setDefuzz(event.target.value)}
              >
                <option value="centroid">centroid</option>
                <option value="bisector">bisector</option>
                <option value="mom">mom</option>
                <option value="som">som</option>
                <option value="lom">lom</option>
              </select>
              <TermRows
                prefix="output"
                title="Términos de salida"
                terms={outputTerms}
                onChange={setOutputTerms}
                onField={(index, field, value) =>
                  updateTerm(outputTerms, setOutputTerms, index, field, value)
                }
              />
            </>
          )}
        </fieldset>
        <fieldset>
          <legend>Reglas</legend>
          {rules.map((rule, index) => (
            <div key={`rule-${index}`} className="rule-card">
              <label htmlFor={`rule-label-${index}`}>Etiqueta</label>
              <input
                id={`rule-label-${index}`}
                value={rule.label}
                onChange={(event) => updateRule(index, "label", event.target.value)}
              />
              <label htmlFor={`rule-input-${index}`}>Antecedente (término de error)</label>
              <select
                id={`rule-input-${index}`}
                value={rule.inputTerm}
                onChange={(event) => updateRule(index, "inputTerm", event.target.value)}
              >
                {inputTerms.map((term) => (
                  <option key={term.label} value={term.label}>
                    {term.label}
                  </option>
                ))}
              </select>
              {inferenceType === "mamdani" ? (
                <>
                  <label htmlFor={`rule-output-${index}`}>Consecuente (término de salida)</label>
                  <select
                    id={`rule-output-${index}`}
                    value={rule.outputTerm}
                    onChange={(event) => updateRule(index, "outputTerm", event.target.value)}
                  >
                    {outputTerms.map((term) => (
                      <option key={term.label} value={term.label}>
                        {term.label}
                      </option>
                    ))}
                  </select>
                </>
              ) : (
                <>
                  <label htmlFor={`rule-constant-${index}`}>Constante TSK</label>
                  <input
                    id={`rule-constant-${index}`}
                    type="number"
                    step="any"
                    value={rule.constant}
                    onChange={(event) => updateRule(index, "constant", event.target.value)}
                  />
                  <label htmlFor={`rule-coefficient-${index}`}>Coeficiente de error</label>
                  <input
                    id={`rule-coefficient-${index}`}
                    type="number"
                    step="any"
                    value={rule.coefficient}
                    onChange={(event) => updateRule(index, "coefficient", event.target.value)}
                  />
                </>
              )}
              <label htmlFor={`rule-weight-${index}`}>Peso</label>
              <input
                id={`rule-weight-${index}`}
                type="number"
                step="any"
                min="0"
                max="1"
                value={rule.weight}
                onChange={(event) => updateRule(index, "weight", event.target.value)}
              />
              <button
                type="button"
                onClick={() => setRules(rules.filter((_, position) => position !== index))}
              >
                Quitar regla
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() =>
              setRules([
                ...rules,
                {
                  label: `Regla ${rules.length + 1}`,
                  inputTerm: inputTerms[0]?.label ?? "",
                  outputTerm: outputTerms[0]?.label ?? "",
                  constant: "0",
                  coefficient: "0",
                  weight: "1",
                },
              ])
            }
          >
            Añadir regla
          </button>
        </fieldset>
        <button type="submit" disabled={busy}>
          {busy ? "Guardando…" : "Crear sistema difuso"}
        </button>
      </form>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}

      <form
        onSubmit={runEvaluate}
        className="inline-form"
        aria-labelledby="evaluate-title"
      >
        <h3 id="evaluate-title">Probar inferencia en el servidor</h3>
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
        <label htmlFor="evaluate-error">Error</label>
        <input
          id="evaluate-error"
          type="number"
          step="any"
          value={evaluateErrorValue}
          onChange={(event) => setEvaluateErrorValue(event.target.value)}
        />
        <button type="submit" disabled={!evaluateId}>
          Evaluar
        </button>
      </form>
      {evaluateError && (
        <p role="alert" className="error">
          {evaluateError}
        </p>
      )}
      {evaluation && (
        <div className="result-box" aria-live="polite">
          <p>
            Motor {evaluation.inference_type} · versión {evaluation.engine_version}
          </p>
          <p>
            Salidas:{" "}
            {Object.entries(evaluation.outputs)
              .map(([key, value]) => `${key} = ${value.toFixed(6)}`)
              .join(", ")}
          </p>
          {evaluation.trace && (
            <p>
              Traza disponible con{" "}
              {Array.isArray(evaluation.trace.rules) ? evaluation.trace.rules.length : 0} reglas.
            </p>
          )}
        </div>
      )}
    </section>
  );
}

function TermRows({
  prefix,
  title,
  terms,
  onChange,
  onField,
}: {
  prefix: string;
  title: string;
  terms: TermForm[];
  onChange: (terms: TermForm[]) => void;
  onField: (index: number, field: keyof TermForm, value: string) => void;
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
          <button
            type="button"
            onClick={() => onChange(terms.filter((_, position) => position !== index))}
          >
            Quitar término
          </button>
        </div>
      ))}
      <button
        type="button"
        onClick={() =>
          onChange([
            ...terms,
            { label: `term_${terms.length + 1}`, kind: "trimf", parameters: "0, 1, 2" },
          ])
        }
      >
        Añadir término
      </button>
    </div>
  );
}
