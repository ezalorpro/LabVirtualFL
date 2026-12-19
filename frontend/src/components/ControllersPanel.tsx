import { Fragment, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ApiError,
  api,
  type Controller,
  type FuzzySystem,
  type FuzzySystemSummary,
} from "../api";
import BlockFlow, { type FlowBlock } from "./BlockFlow";
import ConfirmArchiveButton from "./ConfirmArchiveButton";
import { EmptyState } from "./Feedback";

type Props = {
  projectId: string;
  controllers: Controller[];
  fuzzySystems: FuzzySystemSummary[];
  onChanged: () => Promise<void>;
};

type BlockType =
  | "pid"
  | "fuzzy"
  | "gain"
  | "saturation"
  | "filter"
  | "integrator"
  | "derivative"
  | "sum"
  | "multiply";

type BlockForm = {
  key: string;
  id: string;
  type: BlockType;
  source: string;
  kp: string;
  ki: string;
  kd: string;
  outputMin: string;
  outputMax: string;
  fuzzySystemId: string;
  outputVariable: string;
  inputMap: Record<string, string>;
  gain: string;
  bias: string;
  minimum: string;
  maximum: string;
  timeConstant: string;
  filterTimeConstant: string;
  left: string;
  right: string;
  sumInputs: { source: string; weight: string }[];
};

const BASE_SOURCES = ["error", "reference", "output", "plant_output"];
const BLOCK_TYPES: BlockType[] = [
  "pid",
  "fuzzy",
  "gain",
  "saturation",
  "filter",
  "integrator",
  "derivative",
  "sum",
  "multiply",
];

let blockSequence = 0;
function nextBlockKey(): string {
  blockSequence += 1;
  return `block-${blockSequence}`;
}

function newBlock(type: BlockType, id: string): BlockForm {
  return {
    key: nextBlockKey(),
    id,
    type,
    source: "error",
    kp: "1",
    ki: "0",
    kd: "0",
    outputMin: "",
    outputMax: "",
    fuzzySystemId: "",
    outputVariable: "control",
    inputMap: {},
    gain: "1",
    bias: "0",
    minimum: "-5",
    maximum: "5",
    timeConstant: "0.1",
    filterTimeConstant: "",
    left: "error",
    right: "",
    sumInputs: [{ source: "error", weight: "1" }],
  };
}

function defaultSourceForInput(inputName: string): string {
  if (inputName === "reference" || inputName === "output" || inputName === "error") {
    return inputName;
  }
  return "error";
}

function blockFromDefinition(raw: Record<string, unknown>): BlockForm {
  const type = String(raw.type ?? "gain") as BlockType;
  const inputMapRaw =
    raw.input_map && typeof raw.input_map === "object"
      ? (raw.input_map as Record<string, unknown>)
      : {};
  const inputMap: Record<string, string> = {};
  for (const [key, value] of Object.entries(inputMapRaw)) {
    inputMap[key] = String(value);
  }
  const sumInputsRaw = Array.isArray(raw.inputs) ? raw.inputs : [];
  const sumInputs = sumInputsRaw
    .filter((item): item is Record<string, unknown> => typeof item === "object")
    .map((item) => ({
      source: String(item.source ?? "error"),
      weight: String(item.weight ?? "1"),
    }));
  return {
    ...newBlock(type, String(raw.id ?? "")),
    source: String(raw.input ?? "error"),
    kp: String(raw.kp ?? "0"),
    ki: String(raw.ki ?? "0"),
    kd: String(raw.kd ?? "0"),
    outputMin: raw.output_min === null || raw.output_min === undefined ? "" : String(raw.output_min),
    outputMax: raw.output_max === null || raw.output_max === undefined ? "" : String(raw.output_max),
    fuzzySystemId: String(raw.fuzzy_system_id ?? ""),
    outputVariable: String(raw.output_variable ?? "control"),
    inputMap,
    gain: String(raw.gain ?? "1"),
    bias: String(raw.bias ?? "0"),
    minimum: String(raw.minimum ?? "-5"),
    maximum: String(raw.maximum ?? "5"),
    timeConstant: String(raw.time_constant ?? "0.1"),
    filterTimeConstant:
      raw.filter_time_constant === null || raw.filter_time_constant === undefined
        ? ""
        : String(raw.filter_time_constant),
    left: String(raw.left ?? "error"),
    right: String(raw.right ?? ""),
    sumInputs: sumInputs.length > 0 ? sumInputs : [{ source: "error", weight: "1" }],
  };
}

function blockPayload(block: BlockForm): Record<string, unknown> {
  const base = { id: block.id, type: block.type };
  switch (block.type) {
    case "pid":
      return {
        ...base,
        input: block.source,
        kp: Number(block.kp),
        ki: Number(block.ki),
        kd: Number(block.kd),
        output_min: block.outputMin.trim() === "" ? null : Number(block.outputMin),
        output_max: block.outputMax.trim() === "" ? null : Number(block.outputMax),
      };
    case "fuzzy":
      return {
        ...base,
        fuzzy_system_id: block.fuzzySystemId,
        input_map: block.inputMap,
        output_variable: block.outputVariable,
      };
    case "gain":
      return {
        ...base,
        input: block.source,
        gain: Number(block.gain),
        bias: Number(block.bias),
      };
    case "saturation":
      return {
        ...base,
        input: block.source,
        minimum: Number(block.minimum),
        maximum: Number(block.maximum),
      };
    case "filter":
      return {
        ...base,
        input: block.source,
        time_constant: Number(block.timeConstant),
        gain: Number(block.gain),
      };
    case "integrator":
      return { ...base, input: block.source, gain: Number(block.gain) };
    case "derivative":
      return {
        ...base,
        input: block.source,
        gain: Number(block.gain),
        filter_time_constant:
          block.filterTimeConstant.trim() === "" ? null : Number(block.filterTimeConstant),
      };
    case "sum":
      return {
        ...base,
        inputs: block.sumInputs.map((item) => ({
          source: item.source,
          weight: Number(item.weight),
        })),
      };
    case "multiply":
      return {
        ...base,
        left: block.left,
        right: block.right,
        gain: Number(block.gain),
      };
  }
}

export default function ControllersPanel({
  projectId,
  controllers,
  fuzzySystems,
  onChanged,
}: Props) {
  const [name, setName] = useState("Controlador");
  const [kind, setKind] = useState<"pid" | "fuzzy" | "hybrid">("fuzzy");
  const [kp, setKp] = useState("1");
  const [ki, setKi] = useState("0");
  const [kd, setKd] = useState("0");
  const [outputMin, setOutputMin] = useState("");
  const [outputMax, setOutputMax] = useState("");
  const [fuzzySystemId, setFuzzySystemId] = useState("");
  const [fuzzyInputMap, setFuzzyInputMap] = useState<Record<string, string>>({});
  const [outputVariable, setOutputVariable] = useState("control");
  const [blocks, setBlocks] = useState<BlockForm[]>([]);
  const [outputBlock, setOutputBlock] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [fuzzyDetails, setFuzzyDetails] = useState<Record<string, FuzzySystem>>({});
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editBusy, setEditBusy] = useState(false);

  useEffect(() => {
    setEditingId(null);
    setName("Controlador");
    setKind("fuzzy");
    setKp("1");
    setKi("0");
    setKd("0");
    setOutputMin("");
    setOutputMax("");
    setFuzzySystemId("");
    setFuzzyInputMap({});
    setOutputVariable("control");
    setBlocks([]);
    setOutputBlock("");
    setFuzzyDetails({});
    setError(null);
    setNotice(null);
  }, [projectId]);

  useEffect(() => {
    if (fuzzySystems.length === 0) {
      if (fuzzySystemId) {
        setFuzzySystemId("");
      }
      return;
    }
    if (!fuzzySystems.some((system) => system.id === fuzzySystemId)) {
      setFuzzySystemId(fuzzySystems[0].id);
    }
  }, [fuzzySystemId, fuzzySystems]);

  useEffect(() => {
    if (kind !== "fuzzy" || !fuzzySystemId || fuzzyDetails[fuzzySystemId]) {
      return;
    }
    let active = true;
    void api
      .getFuzzySystem(fuzzySystemId)
      .then((system) => {
        if (!active) {
          return;
        }
        setFuzzyDetails((current) => ({ ...current, [system.id]: system }));
        setFuzzyInputMap((current) => {
          if (Object.keys(current).length > 0) {
            return current;
          }
          return Object.fromEntries(
            system.inputs.map((variable) => [
              variable.name,
              defaultSourceForInput(variable.name),
            ]),
          );
        });
        setOutputVariable((current) => {
          if (system.outputs.some((output) => output.name === current)) {
            return current;
          }
          return system.outputs[0]?.name ?? "control";
        });
      })
      .catch(() => {
        if (active) {
          setFuzzyDetails({});
        }
      });
    return () => {
      active = false;
    };
  }, [fuzzyDetails, fuzzySystemId, kind]);

  async function selectFuzzySystem(systemId: string) {
    setFuzzySystemId(systemId);
    if (!systemId) {
      setFuzzyInputMap({});
      return;
    }
    try {
      const system = await api.getFuzzySystem(systemId);
      setFuzzyDetails((current) => ({ ...current, [system.id]: system }));
      setFuzzyInputMap(
        Object.fromEntries(
          system.inputs.map((variable) => [
            variable.name,
            defaultSourceForInput(variable.name),
          ]),
        ),
      );
      setOutputVariable(system.outputs[0]?.name ?? "control");
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    }
  }

  async function ensureFuzzyDetails(systemId: string): Promise<FuzzySystem | null> {
    if (!systemId) {
      return null;
    }
    const cached = fuzzyDetails[systemId];
    if (cached) {
      return cached;
    }
    try {
      const system = await api.getFuzzySystem(systemId);
      setFuzzyDetails((current) => ({ ...current, [system.id]: system }));
      return system;
    } catch {
      return null;
    }
  }

  function resetForm() {
    setEditingId(null);
    setName("Controlador");
    setKind("fuzzy");
    setBlocks([]);
    setOutputBlock("");
    setError(null);
    setNotice(null);
  }

  async function editController(controller: Controller) {
    setError(null);
    setNotice(null);
    setEditBusy(true);
    try {
      setEditingId(controller.id);
      setName(controller.name);
      setKind(controller.kind);
      const definition = controller.definition ?? {};
      if (controller.kind === "pid") {
        setKp(String(definition.kp ?? "0"));
        setKi(String(definition.ki ?? "0"));
        setKd(String(definition.kd ?? "0"));
        setOutputMin(
          definition.output_min === null || definition.output_min === undefined
            ? ""
            : String(definition.output_min),
        );
        setOutputMax(
          definition.output_max === null || definition.output_max === undefined
            ? ""
            : String(definition.output_max),
        );
      } else if (controller.kind === "fuzzy") {
        const systemId = controller.fuzzy_system_id ?? "";
        setFuzzySystemId(systemId);
        const rawMap =
          definition.input_map && typeof definition.input_map === "object"
            ? (definition.input_map as Record<string, unknown>)
            : {};
        setFuzzyInputMap(
          Object.fromEntries(
            Object.entries(rawMap).map(([key, value]) => [key, String(value)]),
          ),
        );
        setOutputVariable(String(definition.output_variable ?? "control"));
        await ensureFuzzyDetails(systemId);
      } else {
        const rawBlocks = Array.isArray(definition.blocks) ? definition.blocks : [];
        const parsedBlocks = rawBlocks
          .filter((item): item is Record<string, unknown> => typeof item === "object")
          .map((item) => blockFromDefinition(item));
        setBlocks(parsedBlocks);
        setOutputBlock(String(definition.output ?? parsedBlocks[0]?.id ?? ""));
        await Promise.all(
          parsedBlocks
            .filter((block) => block.type === "fuzzy")
            .map((block) => ensureFuzzyDetails(block.fuzzySystemId)),
        );
      }
      setNotice(`Editando ${controller.name}.`);
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setEditBusy(false);
    }
  }

  function updateBlock(key: string, patch: Partial<BlockForm>) {
    setBlocks((current) =>
      current.map((block) => (block.key === key ? { ...block, ...patch } : block)),
    );
  }

  async function selectBlockFuzzySystem(block: BlockForm, systemId: string) {
    const system = await ensureFuzzyDetails(systemId);
    updateBlock(block.key, {
      fuzzySystemId: systemId,
      outputVariable: system?.outputs[0]?.name ?? "control",
      inputMap: Object.fromEntries(
        (system?.inputs ?? []).map((variable) => [
          variable.name,
          defaultSourceForInput(variable.name),
        ]),
      ),
    });
  }

  function addBlock() {
    const id = `bloque_${blocks.length + 1}`;
    setBlocks((current) => [...current, newBlock("gain", id)]);
    if (!outputBlock) {
      setOutputBlock(id);
    }
  }

  function moveBlock(index: number, delta: number) {
    setBlocks((current) => {
      const target = index + delta;
      if (target < 0 || target >= current.length) {
        return current;
      }
      const copy = [...current];
      [copy[index], copy[target]] = [copy[target], copy[index]];
      return copy;
    });
  }

  function applyTemplate(template: "pid-fuzzy" | "pid-saturation" | "filter-pi") {
    if (template === "pid-saturation") {
      const pid = newBlock("pid", "pid");
      const saturation = newBlock("saturation", "saturacion");
      saturation.source = "pid";
      setBlocks([pid, saturation]);
      setOutputBlock("saturacion");
      return;
    }
    if (template === "filter-pi") {
      const filter = newBlock("filter", "filtro_error");
      filter.timeConstant = "0.1";
      const pid = newBlock("pid", "pi");
      pid.source = "filtro_error";
      pid.ki = "1";
      setBlocks([filter, pid]);
      setOutputBlock("pi");
      return;
    }
    const firstFuzzy = fuzzySystems[0]?.id ?? "";
    const pid = newBlock("pid", "pid");
    const fuzzy = newBlock("fuzzy", "difuso");
    fuzzy.fuzzySystemId = firstFuzzy;
    const sum = newBlock("sum", "suma");
    sum.sumInputs = [
      { source: "pid", weight: "1" },
      { source: "difuso", weight: "1" },
    ];
    setBlocks([pid, fuzzy, sum]);
    setOutputBlock("suma");
    void ensureFuzzyDetails(firstFuzzy).then((system) => {
      if (system) {
        updateBlock(fuzzy.key, {
          outputVariable: system.outputs[0]?.name ?? "control",
          inputMap: Object.fromEntries(
            system.inputs.map((variable) => [
              variable.name,
              defaultSourceForInput(variable.name),
            ]),
          ),
        });
      }
    });
  }

  function sourcesForBlock(index: number): string[] {
    return [...BASE_SOURCES, ...blocks.slice(0, index).map((block) => block.id)];
  }

  async function saveController(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      let definition: Record<string, unknown>;
      if (kind === "pid") {
        definition = {
          kp: Number(kp),
          ki: Number(ki),
          kd: Number(kd),
          output_min: outputMin === "" ? null : Number(outputMin),
          output_max: outputMax === "" ? null : Number(outputMax),
        };
      } else if (kind === "fuzzy") {
        definition = {
          fuzzy_system_id: fuzzySystemId,
          input_map: fuzzyInputMap,
          output_variable: outputVariable,
        };
      } else {
        if (blocks.length === 0) {
          throw new Error("Añade al menos un bloque al controlador híbrido.");
        }
        if (!blocks.some((block) => block.id === outputBlock)) {
          throw new Error("Selecciona un bloque de salida válido.");
        }
        definition = {
          blocks: blocks.map(blockPayload),
          output: outputBlock,
        };
      }
      const body = {
        name,
        description: null,
        kind,
        definition,
      };
      if (editingId) {
        await api.updateController(editingId, body);
        await onChanged();
        setNotice(`Controlador actualizado: ${name}.`);
      } else {
        await api.createController(projectId, body);
        await onChanged();
        setNotice(`Controlador creado: ${name}.`);
      }
    } catch (caught) {
      setError(caught instanceof ApiError || caught instanceof Error ? caught.message : "Error.");
    } finally {
      setBusy(false);
    }
  }

  const fuzzySystem = fuzzyDetails[fuzzySystemId];
  const blockIds = useMemo(() => blocks.map((block) => block.id), [blocks]);
  const diagramBlocks: FlowBlock[] = [];
  if (kind === "pid") {
    diagramBlocks.push({
      id: "pid",
      title: "PID clásico",
      detail: `Kp ${kp || "0"} · Ki ${ki || "0"} · Kd ${kd || "0"}`,
      tone: "controller",
    });
  } else if (kind === "fuzzy") {
    diagramBlocks.push({
      id: "fuzzy",
      title: "Bloque difuso",
      detail: fuzzySystem ? fuzzySystem.name : "Selecciona un sistema difuso",
      tone: "fuzzy",
    });
  } else {
    blocks.forEach((block, index) => {
      let detail: string = block.type;
      if (block.type === "pid") {
        detail = `PID · Kp ${block.kp || "0"} · Ki ${block.ki || "0"} · Kd ${block.kd || "0"}`;
      } else if (block.type === "fuzzy") {
        detail = fuzzyDetails[block.fuzzySystemId]?.name ?? "Sin sistema difuso";
      } else if (block.type === "gain") {
        detail = `Ganancia ${block.gain || "1"} · sesgo ${block.bias || "0"}`;
      } else if (block.type === "saturation") {
        detail = `[${block.minimum || "−5"}, ${block.maximum || "5"}]`;
      } else if (block.type === "filter") {
        detail = `τ = ${block.timeConstant || "0"}`;
      } else if (block.type === "integrator") {
        detail = `Ganancia ${block.gain || "1"}`;
      } else if (block.type === "derivative") {
        detail = `Ganancia ${block.gain || "1"}${
          block.filterTimeConstant ? ` · filtro τ = ${block.filterTimeConstant}` : ""
        }`;
      } else if (block.type === "sum") {
        detail = `${block.sumInputs.length} entrada(s) ponderada(s)`;
      } else if (block.type === "multiply") {
        detail = `${block.left || "—"} × ${block.right || "—"}`;
      }
      diagramBlocks.push({
        id: block.key,
        title: block.id || `Bloque ${index + 1}`,
        detail,
        tone: block.type === "fuzzy" ? "fuzzy" : "default",
      });
    });
    if (diagramBlocks.length === 0) {
      diagramBlocks.push({
        id: "empty",
        title: "Sin bloques",
        detail: "Añade bloques a la composición",
      });
    }
  }
  const diagramOutput =
    kind === "hybrid"
      ? `Salida${outputBlock ? ` (${outputBlock})` : ""}`
      : kind === "fuzzy"
        ? `Salida (${outputVariable})`
        : "Salida";
  const diagramDescription =
    kind === "hybrid"
      ? `Diagrama de bloques del controlador híbrido: ${diagramBlocks
          .map((block) => `${block.title}${block.detail ? ` (${block.detail})` : ""}`)
          .join(" → ")}.`
      : `Diagrama del controlador: error o referencia → ${diagramBlocks
          .map((block) => `${block.title}${block.detail ? ` (${block.detail})` : ""}`)
          .join(" → ")} → ${diagramOutput}.`;

  return (
    <section aria-labelledby="controllers-title" className="panel">
      <p className="eyebrow">Ley de control</p>
      <h2 id="controllers-title">Controladores</h2>
      {controllers.length === 0 ? (
        <EmptyState title="Aún no hay controladores">
          Crea un bloque PID, un controlador difuso o una composición híbrida por bloques.
        </EmptyState>
      ) : (
        <ul className="resource-list">
          {controllers.map((controller) => (
            <li key={controller.id}>
              <div className="resource-main">
                <strong>{controller.name}</strong>
                <span className="resource-meta">
                  <span className="badge">{controller.kind}</span>
                  {controller.fuzzy_system_id
                    ? ` (sistema difuso ${controller.fuzzy_system_id.slice(0, 8)}…)`
                    : ""}
                </span>
              </div>
              <div className="button-row">
                <button
                  type="button"
                  aria-label={`Editar ${controller.name}`}
                  disabled={editBusy}
                  onClick={() => void editController(controller)}
                >
                  Editar
                </button>
                <ConfirmArchiveButton
                  label="Archivar"
                  ariaLabel={`Archivar ${controller.name}`}
                  disabled={busy || editBusy}
                  onConfirm={async () => {
                    setError(null);
                    try {
                      await api.archiveController(controller.id);
                      await onChanged();
                    } catch (caught) {
                      setError(
                        caught instanceof ApiError || caught instanceof Error
                          ? caught.message
                          : "No se pudo archivar el controlador.",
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
      <form
        onSubmit={saveController}
        className="grid-form"
        aria-labelledby="controllers-title"
        aria-busy={busy || editBusy}
      >
        <p className="form-title">
          {editingId ? `Editar controlador · ${name}` : "Nuevo controlador"}
        </p>
        <div className="form-span">
          <BlockFlow
            caption={`Composición actual · ${name || "controlador"}`}
            description={diagramDescription}
            inputLabel="Error / referencia"
            outputLabel={diagramOutput}
            blocks={diagramBlocks}
          />
        </div>
        <label htmlFor="controller-name">Nombre</label>
        <input
          id="controller-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <label htmlFor="controller-kind">Tipo</label>
        <select
          id="controller-kind"
          value={kind}
          onChange={(event) => setKind(event.target.value as "pid" | "fuzzy" | "hybrid")}
        >
          <option value="fuzzy">Bloque difuso</option>
          <option value="pid">PID clásico</option>
          <option value="hybrid">Híbrido por bloques</option>
        </select>
        {kind === "pid" && (
          <>
            <label htmlFor="controller-kp">kp</label>
            <input
              id="controller-kp"
              type="number"
              step="any"
              value={kp}
              onChange={(event) => setKp(event.target.value)}
            />
            <label htmlFor="controller-ki">ki</label>
            <input
              id="controller-ki"
              type="number"
              step="any"
              value={ki}
              onChange={(event) => setKi(event.target.value)}
            />
            <label htmlFor="controller-kd">kd</label>
            <input
              id="controller-kd"
              type="number"
              step="any"
              value={kd}
              onChange={(event) => setKd(event.target.value)}
            />
            <label htmlFor="controller-out-min">Límite inferior (opcional)</label>
            <input
              id="controller-out-min"
              type="number"
              step="any"
              value={outputMin}
              onChange={(event) => setOutputMin(event.target.value)}
            />
            <label htmlFor="controller-out-max">Límite superior (opcional)</label>
            <input
              id="controller-out-max"
              type="number"
              step="any"
              value={outputMax}
              onChange={(event) => setOutputMax(event.target.value)}
            />
          </>
        )}
        {kind === "fuzzy" && (
          <>
            <label htmlFor="controller-fuzzy">Sistema difuso</label>
            <select
              id="controller-fuzzy"
              value={fuzzySystemId}
              onChange={(event) => void selectFuzzySystem(event.target.value)}
              required
            >
              <option value="">Selecciona</option>
              {fuzzySystems.map((system) => (
                <option key={system.id} value={system.id}>
                  {system.name} ({system.inference_type})
                </option>
              ))}
            </select>
            {fuzzySystem && (
              <>
                {fuzzySystem.inputs.map((variable) => (
                  <Fragment key={variable.name}>
                    <label htmlFor={`controller-map-${variable.name}`}>
                      Señal para la entrada difusa «{variable.name}»
                    </label>
                    <select
                      id={`controller-map-${variable.name}`}
                      value={fuzzyInputMap[variable.name] ?? "error"}
                      onChange={(event) =>
                        setFuzzyInputMap((current) => ({
                          ...current,
                          [variable.name]: event.target.value,
                        }))
                      }
                    >
                      {BASE_SOURCES.map((source) => (
                        <option key={source} value={source}>
                          {source}
                        </option>
                      ))}
                    </select>
                  </Fragment>
                ))}
                <label htmlFor="controller-output-var">Variable de salida</label>
                <select
                  id="controller-output-var"
                  value={outputVariable}
                  onChange={(event) => setOutputVariable(event.target.value)}
                >
                  {fuzzySystem.outputs.map((output) => (
                    <option key={output.name} value={output.name}>
                      {output.name}
                    </option>
                  ))}
                </select>
              </>
            )}
          </>
        )}
        {kind === "hybrid" && (
          <div className="hybrid-editor">
            <p className="hint">
              Composición secuencial de bloques con entradas nombradas. Las fuentes disponibles
              son error, reference, output, plant_output o la salida de un bloque anterior.
            </p>
            <div className="button-row">
              <button type="button" onClick={() => applyTemplate("pid-fuzzy")}>
                Plantilla PID + difuso
              </button>
              <button type="button" onClick={() => applyTemplate("pid-saturation")}>
                Plantilla PID con saturación
              </button>
              <button type="button" onClick={() => applyTemplate("filter-pi")}>
                Plantilla filtro + PI
              </button>
            </div>
            {blocks.map((block, index) => {
              const sources = sourcesForBlock(index);
              const fuzzyDetail = fuzzyDetails[block.fuzzySystemId];
              return (
                <div key={block.key} className="rule-card">
                  <h4>Bloque {index + 1}</h4>
                  <label htmlFor={`block-id-${block.key}`}>Identificador</label>
                  <input
                    id={`block-id-${block.key}`}
                    value={block.id}
                    onChange={(event) => {
                      const nextId = event.target.value;
                      setBlocks((current) =>
                        current.map((item) =>
                          item.key === block.key ? { ...item, id: nextId } : item,
                        ),
                      );
                      if (outputBlock === block.id) {
                        setOutputBlock(nextId);
                      }
                    }}
                    required
                  />
                  <label htmlFor={`block-type-${block.key}`}>Tipo</label>
                  <select
                    id={`block-type-${block.key}`}
                    value={block.type}
                    onChange={(event) =>
                      updateBlock(block.key, { type: event.target.value as BlockType })
                    }
                  >
                    {BLOCK_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {type}
                      </option>
                    ))}
                  </select>
                  {block.type === "pid" && (
                    <>
                      <label htmlFor={`block-source-${block.key}`}>Entrada</label>
                      <select
                        id={`block-source-${block.key}`}
                        value={block.source}
                        onChange={(event) => updateBlock(block.key, { source: event.target.value })}
                      >
                        {sources.map((source) => (
                          <option key={source} value={source}>
                            {source}
                          </option>
                        ))}
                      </select>
                      <label htmlFor={`block-kp-${block.key}`}>kp</label>
                      <input
                        id={`block-kp-${block.key}`}
                        type="number"
                        step="any"
                        value={block.kp}
                        onChange={(event) => updateBlock(block.key, { kp: event.target.value })}
                      />
                      <label htmlFor={`block-ki-${block.key}`}>ki</label>
                      <input
                        id={`block-ki-${block.key}`}
                        type="number"
                        step="any"
                        value={block.ki}
                        onChange={(event) => updateBlock(block.key, { ki: event.target.value })}
                      />
                      <label htmlFor={`block-kd-${block.key}`}>kd</label>
                      <input
                        id={`block-kd-${block.key}`}
                        type="number"
                        step="any"
                        value={block.kd}
                        onChange={(event) => updateBlock(block.key, { kd: event.target.value })}
                      />
                      <label htmlFor={`block-min-${block.key}`}>Salida mínima</label>
                      <input
                        id={`block-min-${block.key}`}
                        type="number"
                        step="any"
                        value={block.outputMin}
                        onChange={(event) =>
                          updateBlock(block.key, { outputMin: event.target.value })
                        }
                      />
                      <label htmlFor={`block-max-${block.key}`}>Salida máxima</label>
                      <input
                        id={`block-max-${block.key}`}
                        type="number"
                        step="any"
                        value={block.outputMax}
                        onChange={(event) =>
                          updateBlock(block.key, { outputMax: event.target.value })
                        }
                      />
                    </>
                  )}
                  {block.type === "fuzzy" && (
                    <>
                      <label htmlFor={`block-fuzzy-${block.key}`}>Sistema difuso</label>
                      <select
                        id={`block-fuzzy-${block.key}`}
                        value={block.fuzzySystemId}
                        onChange={(event) =>
                          void selectBlockFuzzySystem(block, event.target.value)
                        }
                        required
                      >
                        <option value="">Selecciona</option>
                        {fuzzySystems.map((system) => (
                          <option key={system.id} value={system.id}>
                            {system.name}
                          </option>
                        ))}
                      </select>
                      {fuzzyDetail &&
                        fuzzyDetail.inputs.map((variable) => (
                          <div key={variable.name}>
                            <label htmlFor={`block-map-${block.key}-${variable.name}`}>
                              Señal para «{variable.name}»
                            </label>
                            <select
                              id={`block-map-${block.key}-${variable.name}`}
                              value={block.inputMap[variable.name] ?? "error"}
                              onChange={(event) =>
                                updateBlock(block.key, {
                                  inputMap: {
                                    ...block.inputMap,
                                    [variable.name]: event.target.value,
                                  },
                                })
                              }
                            >
                              {sources.map((source) => (
                                <option key={source} value={source}>
                                  {source}
                                </option>
                              ))}
                            </select>
                          </div>
                        ))}
                      <label htmlFor={`block-output-var-${block.key}`}>Salida difusa</label>
                      <select
                        id={`block-output-var-${block.key}`}
                        value={block.outputVariable}
                        onChange={(event) =>
                          updateBlock(block.key, { outputVariable: event.target.value })
                        }
                      >
                        {(fuzzyDetail?.outputs ?? [{ name: block.outputVariable }]).map(
                          (output) => (
                            <option key={output.name} value={output.name}>
                              {output.name}
                            </option>
                          ),
                        )}
                      </select>
                    </>
                  )}
                  {["gain", "saturation", "filter", "integrator", "derivative"].includes(
                    block.type,
                  ) && (
                    <>
                      <label htmlFor={`block-source-${block.key}`}>Entrada</label>
                      <select
                        id={`block-source-${block.key}`}
                        value={block.source}
                        onChange={(event) => updateBlock(block.key, { source: event.target.value })}
                      >
                        {sources.map((source) => (
                          <option key={source} value={source}>
                            {source}
                          </option>
                        ))}
                      </select>
                    </>
                  )}
                  {(block.type === "gain" ||
                    block.type === "filter" ||
                    block.type === "integrator" ||
                    block.type === "derivative" ||
                    block.type === "multiply") && (
                    <>
                      <label htmlFor={`block-gain-${block.key}`}>Ganancia</label>
                      <input
                        id={`block-gain-${block.key}`}
                        type="number"
                        step="any"
                        value={block.gain}
                        onChange={(event) => updateBlock(block.key, { gain: event.target.value })}
                      />
                    </>
                  )}
                  {block.type === "gain" && (
                    <>
                      <label htmlFor={`block-bias-${block.key}`}>Sesgo</label>
                      <input
                        id={`block-bias-${block.key}`}
                        type="number"
                        step="any"
                        value={block.bias}
                        onChange={(event) => updateBlock(block.key, { bias: event.target.value })}
                      />
                    </>
                  )}
                  {block.type === "saturation" && (
                    <>
                      <label htmlFor={`block-min-${block.key}`}>Mínimo</label>
                      <input
                        id={`block-min-${block.key}`}
                        type="number"
                        step="any"
                        value={block.minimum}
                        onChange={(event) =>
                          updateBlock(block.key, { minimum: event.target.value })
                        }
                      />
                      <label htmlFor={`block-max-${block.key}`}>Máximo</label>
                      <input
                        id={`block-max-${block.key}`}
                        type="number"
                        step="any"
                        value={block.maximum}
                        onChange={(event) =>
                          updateBlock(block.key, { maximum: event.target.value })
                        }
                      />
                    </>
                  )}
                  {(block.type === "filter" || block.type === "derivative") && (
                    <label htmlFor={`block-tau-${block.key}`}>
                      Constante de tiempo del filtro
                    </label>
                  )}
                  {block.type === "filter" && (
                    <input
                      id={`block-tau-${block.key}`}
                      type="number"
                      step="any"
                      value={block.timeConstant}
                      onChange={(event) =>
                        updateBlock(block.key, { timeConstant: event.target.value })
                      }
                    />
                  )}
                  {block.type === "derivative" && (
                    <input
                      id={`block-tau-${block.key}`}
                      type="number"
                      step="any"
                      value={block.filterTimeConstant}
                      onChange={(event) =>
                        updateBlock(block.key, { filterTimeConstant: event.target.value })
                      }
                    />
                  )}
                  {block.type === "sum" && (
                    <>
                      <p>Suma ponderada</p>
                      {block.sumInputs.map((item, inputIndex) => (
                        <div key={`sum-${block.key}-${inputIndex}`}>
                          <label htmlFor={`sum-source-${block.key}-${inputIndex}`}>
                            Fuente
                          </label>
                          <select
                            id={`sum-source-${block.key}-${inputIndex}`}
                            value={item.source}
                            onChange={(event) =>
                              updateBlock(block.key, {
                                sumInputs: block.sumInputs.map((current, position) =>
                                  position === inputIndex
                                    ? { ...current, source: event.target.value }
                                    : current,
                                ),
                              })
                            }
                          >
                            {sources.map((source) => (
                              <option key={source} value={source}>
                                {source}
                              </option>
                            ))}
                          </select>
                          <label htmlFor={`sum-weight-${block.key}-${inputIndex}`}>
                            Peso
                          </label>
                          <input
                            id={`sum-weight-${block.key}-${inputIndex}`}
                            type="number"
                            step="any"
                            value={item.weight}
                            onChange={(event) =>
                              updateBlock(block.key, {
                                sumInputs: block.sumInputs.map((current, position) =>
                                  position === inputIndex
                                    ? { ...current, weight: event.target.value }
                                    : current,
                                ),
                              })
                            }
                          />
                        </div>
                      ))}
                      <button
                        type="button"
                        onClick={() =>
                          updateBlock(block.key, {
                            sumInputs: [
                              ...block.sumInputs,
                              { source: sources[0] ?? "error", weight: "1" },
                            ],
                          })
                        }
                      >
                        Añadir término a la suma
                      </button>
                    </>
                  )}
                  {block.type === "multiply" && (
                    <>
                      <label htmlFor={`block-left-${block.key}`}>Entrada izquierda</label>
                      <select
                        id={`block-left-${block.key}`}
                        value={block.left}
                        onChange={(event) => updateBlock(block.key, { left: event.target.value })}
                      >
                        {sources.map((source) => (
                          <option key={source} value={source}>
                            {source}
                          </option>
                        ))}
                      </select>
                      <label htmlFor={`block-right-${block.key}`}>Entrada derecha</label>
                      <select
                        id={`block-right-${block.key}`}
                        value={block.right}
                        onChange={(event) => updateBlock(block.key, { right: event.target.value })}
                      >
                        {sources.map((source) => (
                          <option key={source} value={source}>
                            {source}
                          </option>
                        ))}
                      </select>
                    </>
                  )}
                  <div className="button-row">
                    <button type="button" onClick={() => moveBlock(index, -1)}>
                      Subir
                    </button>
                    <button type="button" onClick={() => moveBlock(index, 1)}>
                      Bajar
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        setBlocks((current) =>
                          current.filter((item) => item.key !== block.key),
                        )
                      }
                    >
                      Quitar bloque
                    </button>
                  </div>
                </div>
              );
            })}
            <div className="button-row">
              <button type="button" onClick={addBlock}>
                Añadir bloque
              </button>
            </div>
            <label htmlFor="controller-hybrid-output">Bloque de salida</label>
            <select
              id="controller-hybrid-output"
              value={outputBlock}
              onChange={(event) => setOutputBlock(event.target.value)}
              required
            >
              <option value="">Selecciona</option>
              {blockIds.map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
            </select>
          </div>
        )}
        <button type="submit" disabled={busy}>
          {busy
            ? "Guardando…"
            : editingId
              ? "Actualizar controlador"
              : "Crear controlador"}
        </button>
      </form>
      {editingId && (
        <div className="button-row">
          <button type="button" onClick={resetForm}>
            Cancelar edición
          </button>
        </div>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}
