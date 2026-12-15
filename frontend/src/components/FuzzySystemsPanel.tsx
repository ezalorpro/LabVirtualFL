import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ApiError,
  api,
  type EvaluationResponse,
  type FuzzySystemSummary,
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

  useEffect(() => {
    if (!evaluateId && fuzzySystems.length > 0) {
      setEvaluateId(fuzzySystems[0].id);
    }
  }, [evaluateId, fuzzySystems]);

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
