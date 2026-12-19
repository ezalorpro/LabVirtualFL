import { useMemo, type KeyboardEvent } from "react";
import type { Controller, FuzzySystemSummary, Plant } from "../api";
import type { SectionId } from "../navigation";
import { formatPolynomial } from "./PlantVisual";

export type LoopBlockKey = "reference" | "controller" | "actuator" | "plant" | "sensor";

export type LoopTarget =
  | { level: "loop"; block: LoopBlockKey }
  | { level: "hybrid"; blockId: string; blockType: string; raw: Record<string, unknown> };

type Props = {
  plants: Plant[];
  controllers: Controller[];
  fuzzySystems: FuzzySystemSummary[];
  selectedPlantId: string;
  selectedControllerId: string;
  onSelectPlant: (id: string) => void;
  onSelectController: (id: string) => void;
  selectedTarget: LoopTarget;
  onSelectTarget: (target: LoopTarget) => void;
  drillDown: boolean;
  onToggleDrillDown: (next: boolean) => void;
  onNavigate: (section: SectionId) => void;
  compact?: boolean;
};

type HybridNode = {
  id: string;
  type: string;
  raw: Record<string, unknown>;
  sources: string[];
  col: number;
  x: number;
  y: number;
};

const NODE_W = 156;
const NODE_H = 66;
const COL_GAP = 54;
const ROW_GAP = 26;
const PAD_X = 96;
const PAD_Y = 34;

function extractSources(raw: Record<string, unknown>): string[] {
  const result: string[] = [];
  if (typeof raw.input === "string" && raw.input.trim()) {
    result.push(raw.input.trim());
  }
  if (typeof raw.left === "string" && raw.left.trim()) {
    result.push(raw.left.trim());
  }
  if (typeof raw.right === "string" && raw.right.trim()) {
    result.push(raw.right.trim());
  }
  if (raw.input_map && typeof raw.input_map === "object") {
    for (const value of Object.values(raw.input_map as Record<string, unknown>)) {
      if (typeof value === "string" && value.trim()) {
        result.push(value.trim());
      }
    }
  }
  if (Array.isArray(raw.inputs)) {
    for (const item of raw.inputs) {
      if (typeof item === "string" && item.trim()) {
        result.push(item.trim());
      } else if (item && typeof item === "object") {
        const src = (item as Record<string, unknown>).source;
        if (typeof src === "string" && src.trim()) {
          result.push(src.trim());
        }
      }
    }
  }
  return [...new Set(result)];
}

function blockDetail(
  raw: Record<string, unknown>,
  fuzzySystems: FuzzySystemSummary[],
): string {
  const type = String(raw.type ?? "bloque");
  if (type === "pid") {
    return `Kp=${raw.kp ?? 0} · Ki=${raw.ki ?? 0} · Kd=${raw.kd ?? 0}`;
  }
  if (type === "fuzzy") {
    const id = typeof raw.fuzzy_system_id === "string" ? raw.fuzzy_system_id : "";
    const found = fuzzySystems.find((item) => item.id === id);
    return found ? found.name : "Sistema difuso";
  }
  if (type === "gain") {
    return `K=${raw.gain ?? 1}${raw.bias ? ` · sesgo=${raw.bias}` : ""}`;
  }
  if (type === "saturation") {
    return `[${raw.minimum ?? "−∞"}, ${raw.maximum ?? "+∞"}]`;
  }
  if (type === "filter") {
    return `τ=${raw.time_constant ?? "?"} s · K=${raw.gain ?? 1}`;
  }
  if (type === "integrator") {
    return `Ki=${raw.gain ?? 1}`;
  }
  if (type === "derivative") {
    return `Kd=${raw.gain ?? 1}${raw.filter_time_constant ? ` · τf=${raw.filter_time_constant}` : ""}`;
  }
  if (type === "sum") {
    const count = Array.isArray(raw.inputs) ? raw.inputs.length : 0;
    return `Suma (${count} entradas)`;
  }
  if (type === "multiply") {
    return `${raw.left ?? "?"} × ${raw.right ?? "?"}`;
  }
  return type;
}

function toneForBlockType(type: string): string {
  if (type === "fuzzy") return "fuzzy";
  if (type === "saturation") return "actuator";
  if (type === "integrator") return "sensor";
  if (type === "derivative" || type === "filter" || type === "pid") return "plant";
  return "neutral";
}

function computeHybridLayout(controller: Controller): {
  nodes: HybridNode[];
  edges: { from: string; to: string; x1: number; y1: number; x2: number; y2: number }[];
  width: number;
  height: number;
  outputId: string;
} {
  const definition = controller.definition ?? {};
  const rawBlocks = Array.isArray(definition.blocks)
    ? definition.blocks.filter(
        (item): item is Record<string, unknown> => Boolean(item) && typeof item === "object",
      )
    : [];
  const outputId = typeof definition.output === "string" ? definition.output : "";
  const idSet = new Set(rawBlocks.map((block) => String(block.id ?? "")));
  const colById = new Map<string, number>();

  const preliminary: Omit<HybridNode, "x" | "y">[] = rawBlocks.map((raw) => {
    const id = String(raw.id ?? "bloque");
    const type = String(raw.type ?? "bloque");
    const sources = extractSources(raw);
    let col = 0;
    for (const src of sources) {
      if (idSet.has(src)) {
        col = Math.max(col, (colById.get(src) ?? 0) + 1);
      }
    }
    colById.set(id, col);
    return { id, type, raw, sources, col };
  });

  const maxCol = preliminary.reduce((acc, item) => Math.max(acc, item.col), 0);
  const byCol = new Map<number, Omit<HybridNode, "x" | "y">[]>();
  for (const item of preliminary) {
    const list = byCol.get(item.col) ?? [];
    list.push(item);
    byCol.set(item.col, list);
  }
  const maxRows = [...byCol.values()].reduce((acc, list) => Math.max(acc, list.length), 1);
  const height = Math.max(230, PAD_Y * 2 + maxRows * NODE_H + (maxRows - 1) * ROW_GAP);
  const width = Math.max(660, PAD_X * 2 + (maxCol + 1) * NODE_W + maxCol * COL_GAP + 40);

  const nodes: HybridNode[] = [];
  const nodeMap = new Map<string, HybridNode>();
  for (let col = 0; col <= maxCol; col += 1) {
    const group = byCol.get(col) ?? [];
    const groupHeight = group.length * NODE_H + (group.length - 1) * ROW_GAP;
    const startY = (height - groupHeight) / 2;
    group.forEach((item, rowIndex) => {
      const node: HybridNode = {
        ...item,
        x: PAD_X + col * (NODE_W + COL_GAP),
        y: startY + rowIndex * (NODE_H + ROW_GAP),
      };
      nodes.push(node);
      nodeMap.set(node.id, node);
    });
  }

  const edges: { from: string; to: string; x1: number; y1: number; x2: number; y2: number }[] = [];
  for (const node of nodes) {
    for (const src of node.sources) {
      const upstream = nodeMap.get(src);
      if (upstream) {
        edges.push({
          from: upstream.id,
          to: node.id,
          x1: upstream.x + NODE_W,
          y1: upstream.y + NODE_H / 2,
          x2: node.x,
          y2: node.y + NODE_H / 2,
        });
      } else {
        edges.push({
          from: src,
          to: node.id,
          x1: 66,
          y1: height / 2,
          x2: node.x,
          y2: node.y + NODE_H / 2,
        });
      }
    }
  }

  return { nodes, edges, width, height, outputId };
}

function handleNodeKey(event: KeyboardEvent<SVGGElement>, action: () => void) {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    action();
  }
}

export default function LoopCanvas({
  plants,
  controllers,
  fuzzySystems,
  selectedPlantId,
  selectedControllerId,
  onSelectPlant,
  onSelectController,
  selectedTarget,
  onSelectTarget,
  drillDown,
  onToggleDrillDown,
  onNavigate,
  compact = false,
}: Props) {
  const plant = plants.find((item) => item.id === selectedPlantId) ?? plants[0] ?? null;
  const controller =
    controllers.find((item) => item.id === selectedControllerId) ?? controllers[0] ?? null;

  const plantEquation = useMemo(() => {
    if (!plant) {
      return "Sin planta seleccionada";
    }
    if (plant.representation === "state_space") {
      return `SS · ${plant.a?.[0]?.length ?? 0} estado(s)`;
    }
    const variable = plant.time_domain === "discrete" ? "z" : "s";
    return `${formatPolynomial(plant.numerator ?? [], variable)} / (${formatPolynomial(
      plant.denominator ?? [],
      variable,
    )})`;
  }, [plant]);

  const plantDelay = useMemo(() => {
    if (!plant) {
      return "";
    }
    if (plant.time_domain === "discrete" && plant.delay_samples > 0) {
      return ` · z⁻${plant.delay_samples}`;
    }
    if (plant.time_domain === "continuous" && plant.delay_seconds > 0) {
      return ` · τ=${plant.delay_seconds}s`;
    }
    return "";
  }, [plant]);

  const hybridLayout = useMemo(() => {
    if (!controller || controller.kind !== "hybrid") {
      return null;
    }
    return computeHybridLayout(controller);
  }, [controller]);

  const isLoopSelected = (block: LoopBlockKey) =>
    selectedTarget.level === "loop" && selectedTarget.block === block;

  const controllerSubtitle = controller
    ? controller.kind === "pid"
      ? `PID · Kp=${controller.definition.kp ?? 0} Ki=${controller.definition.ki ?? 0}`
      : controller.kind === "fuzzy"
        ? `Difuso · ${
            fuzzySystems.find((item) => item.id === controller.fuzzy_system_id)?.name ??
            "Sistema"
          }`
        : `Híbrido · ${
            Array.isArray(controller.definition.blocks)
              ? controller.definition.blocks.length
              : 0
          } bloques`
    : "Selecciona controlador";

  const controllerTitle = controller ? controller.name : "Controlador";

  return (
    <section
      className={`loop-canvas-panel${compact ? " loop-canvas-compact" : ""}`}
      aria-label="Canvas del Lazo de Control"
    >
      <div className="canvas-toolbar">
        <div className="canvas-breadcrumbs" aria-label="Nivel del esquema">
          <button
            type="button"
            className={`crumb-btn${!drillDown ? " crumb-active" : ""}`}
            onClick={() => {
              onToggleDrillDown(false);
              onSelectTarget({ level: "loop", block: "controller" });
            }}
          >
            Lazo Principal
          </button>
          {drillDown && controller ? (
            <>
              <span className="crumb-sep" aria-hidden="true">
                ▸
              </span>
              <span className="crumb-current">{controller.name}</span>
            </>
          ) : null}
        </div>

        <div className="canvas-selectors">
          <label htmlFor={`canvas-plant-${compact ? "split" : "full"}`} className="sr-only">
            Planta en el canvas
          </label>
          <select
            id={`canvas-plant-${compact ? "split" : "full"}`}
            value={plant?.id ?? ""}
            onChange={(event) => onSelectPlant(event.target.value)}
            disabled={plants.length === 0}
          >
            {plants.length === 0 ? <option value="">Sin plantas</option> : null}
            {plants.map((item) => (
              <option key={item.id} value={item.id}>
                Planta: {item.name}
              </option>
            ))}
          </select>

          <label
            htmlFor={`canvas-controller-${compact ? "split" : "full"}`}
            className="sr-only"
          >
            Controlador en el canvas
          </label>
          <select
            id={`canvas-controller-${compact ? "split" : "full"}`}
            value={controller?.id ?? ""}
            onChange={(event) => onSelectController(event.target.value)}
            disabled={controllers.length === 0}
          >
            {controllers.length === 0 ? <option value="">Sin controladores</option> : null}
            {controllers.map((item) => (
              <option key={item.id} value={item.id}>
                Control: {item.name}
              </option>
            ))}
          </select>

          {drillDown ? (
            <button
              type="button"
              className="button-xs"
              onClick={() => {
                onToggleDrillDown(false);
                onSelectTarget({ level: "loop", block: "controller" });
              }}
            >
              ← Volver al lazo
            </button>
          ) : controller ? (
            <button
              type="button"
              className="button-xs"
              onClick={() => {
                onToggleDrillDown(true);
                if (hybridLayout && hybridLayout.nodes.length > 0) {
                  const first = hybridLayout.nodes[0];
                  onSelectTarget({
                    level: "hybrid",
                    blockId: first.id,
                    blockType: first.type,
                    raw: first.raw,
                  });
                } else {
                  onSelectTarget({ level: "loop", block: "controller" });
                }
              }}
            >
              Entrar al controlador ↘
            </button>
          ) : null}
        </div>
      </div>

      <div className="canvas-surface">
        {!drillDown ? (
          <svg
            viewBox="0 0 840 210"
            className="loop-svg"
            role="group"
            aria-label="Diagrama esquemático interactivo del lazo cerrado"
          >
            <defs>
              <marker
                id={`loop-arrow-${compact ? "s" : "f"}`}
                viewBox="0 0 10 10"
                refX="8"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--canvas-wire)" />
              </marker>
            </defs>

            <line
              x1={102}
              y1={76}
              x2={150}
              y2={76}
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <line
              x1={188}
              y1={76}
              x2={230}
              y2={76}
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <line
              x1={414}
              y1={76}
              x2={456}
              y2={76}
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <line
              x1={562}
              y1={76}
              x2={602}
              y2={76}
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <line
              x1={766}
              y1={76}
              x2={816}
              y2={76}
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <path
              d="M 786 76 L 786 164 L 520 164"
              fill="none"
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <path
              d="M 386 164 L 169 164 L 169 98"
              fill="none"
              stroke="var(--canvas-wire)"
              strokeWidth={2}
              markerEnd={`url(#loop-arrow-${compact ? "s" : "f"})`}
            />
            <circle cx={786} cy={76} r={3.5} fill="var(--canvas-wire)" />

            <text x={126} y={64} textAnchor="middle" className="loop-wire-label">
              r(t)
            </text>
            <text x={209} y={64} textAnchor="middle" className="loop-wire-label">
              e(t)
            </text>
            <text x={435} y={64} textAnchor="middle" className="loop-wire-label">
              u(t)
            </text>
            <text x={582} y={64} textAnchor="middle" className="loop-wire-label">
              uₐ(t)
            </text>
            <text x={804} y={62} textAnchor="middle" className="loop-wire-label loop-wire-out">
              y(t)
            </text>
            <text x={274} y={154} textAnchor="middle" className="loop-wire-label">
              yₘ(t)
            </text>

            {/* Reference */}
            <g
              role="button"
              tabIndex={0}
              aria-label="Inspeccionar bloque Referencia"
              aria-pressed={isLoopSelected("reference")}
              className={`loop-node loop-tone-reference${
                isLoopSelected("reference") ? " loop-node-selected" : ""
              }`}
              onClick={() => onSelectTarget({ level: "loop", block: "reference" })}
              onKeyDown={(event) =>
                handleNodeKey(event, () => onSelectTarget({ level: "loop", block: "reference" }))
              }
            >
              <rect x={16} y={48} width={86} height={56} rx={8} className="loop-box" />
              <text x={59} y={72} textAnchor="middle" className="loop-node-title">
                Referencia
              </text>
              <text x={59} y={91} textAnchor="middle" className="loop-node-sub">
                r(t)
              </text>
            </g>

            {/* Sum junction */}
            <g className="loop-sum">
              <circle cx={169} cy={76} r={19} className="loop-sum-circle" />
              <text x={169} y={81} textAnchor="middle" className="loop-sum-glyph">
                Σ
              </text>
              <text x={152} y={66} className="loop-sign-plus">
                +
              </text>
              <text x={176} y={104} className="loop-sign-minus">
                −
              </text>
            </g>

            {/* Controller */}
            <g
              role="button"
              tabIndex={0}
              aria-label="Inspeccionar bloque Controlador"
              aria-pressed={isLoopSelected("controller")}
              className={`loop-node loop-tone-fuzzy${
                isLoopSelected("controller") ? " loop-node-selected" : ""
              }`}
              onClick={() => onSelectTarget({ level: "loop", block: "controller" })}
              onDoubleClick={() => {
                if (controller) {
                  onToggleDrillDown(true);
                }
              }}
              onKeyDown={(event) =>
                handleNodeKey(event, () => onSelectTarget({ level: "loop", block: "controller" }))
              }
            >
              <rect x={232} y={36} width={182} height={80} rx={9} className="loop-box" />
              <text x={323} y={60} textAnchor="middle" className="loop-node-title">
                {controllerTitle.length > 21
                  ? `${controllerTitle.slice(0, 20)}…`
                  : controllerTitle}
              </text>
              <text x={323} y={79} textAnchor="middle" className="loop-node-sub">
                {controllerSubtitle.length > 25
                  ? `${controllerSubtitle.slice(0, 24)}…`
                  : controllerSubtitle}
              </text>
              <text x={323} y={99} textAnchor="middle" className="loop-node-hint">
                {controller ? "Doble clic: abrir interior ↘" : "Crear controlador"}
              </text>
            </g>

            {/* Actuator */}
            <g
              role="button"
              tabIndex={0}
              aria-label="Inspeccionar bloque Actuador"
              aria-pressed={isLoopSelected("actuator")}
              className={`loop-node loop-tone-actuator${
                isLoopSelected("actuator") ? " loop-node-selected" : ""
              }`}
              onClick={() => onSelectTarget({ level: "loop", block: "actuator" })}
              onKeyDown={(event) =>
                handleNodeKey(event, () => onSelectTarget({ level: "loop", block: "actuator" }))
              }
            >
              <rect x={458} y={46} width={104} height={60} rx={8} className="loop-box" />
              <text x={510} y={72} textAnchor="middle" className="loop-node-title">
                Actuador
              </text>
              <text x={510} y={91} textAnchor="middle" className="loop-node-sub">
                Opcional
              </text>
            </g>

            {/* Plant */}
            <g
              role="button"
              tabIndex={0}
              aria-label="Inspeccionar bloque Planta"
              aria-pressed={isLoopSelected("plant")}
              className={`loop-node loop-tone-plant${
                isLoopSelected("plant") ? " loop-node-selected" : ""
              }`}
              onClick={() => onSelectTarget({ level: "loop", block: "plant" })}
              onKeyDown={(event) =>
                handleNodeKey(event, () => onSelectTarget({ level: "loop", block: "plant" }))
              }
            >
              <rect x={604} y={36} width={162} height={80} rx={9} className="loop-box" />
              <text x={685} y={60} textAnchor="middle" className="loop-node-title">
                {plant
                  ? plant.name.length > 19
                    ? `${plant.name.slice(0, 18)}…`
                    : plant.name
                  : "Planta"}
              </text>
              <text x={685} y={79} textAnchor="middle" className="loop-node-sub">
                {plantEquation.length > 22
                  ? `${plantEquation.slice(0, 21)}…`
                  : plantEquation}
              </text>
              <text x={685} y={99} textAnchor="middle" className="loop-node-hint">
                {plant
                  ? `${plant.time_domain === "discrete" ? "Discreta" : "Continua"}${plantDelay}`
                  : "Crear planta"}
              </text>
            </g>

            {/* Sensor */}
            <g
              role="button"
              tabIndex={0}
              aria-label="Inspeccionar bloque Sensor"
              aria-pressed={isLoopSelected("sensor")}
              className={`loop-node loop-tone-sensor${
                isLoopSelected("sensor") ? " loop-node-selected" : ""
              }`}
              onClick={() => onSelectTarget({ level: "loop", block: "sensor" })}
              onKeyDown={(event) =>
                handleNodeKey(event, () => onSelectTarget({ level: "loop", block: "sensor" }))
              }
            >
              <rect x={388} y={138} width={132} height={52} rx={8} className="loop-box" />
              <text x={454} y={160} textAnchor="middle" className="loop-node-title">
                Sensor H(s)
              </text>
              <text x={454} y={178} textAnchor="middle" className="loop-node-sub">
                Realimentación
              </text>
            </g>
          </svg>
        ) : controller && controller.kind === "hybrid" && hybridLayout ? (
          <svg
            viewBox={`0 0 ${hybridLayout.width} ${hybridLayout.height}`}
            className="loop-svg"
            role="group"
            aria-label={`Diagrama interno del controlador híbrido ${controller.name}`}
          >
            <defs>
              <marker
                id={`hybrid-arrow-${compact ? "s" : "f"}`}
                viewBox="0 0 10 10"
                refX="8"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--canvas-wire)" />
              </marker>
            </defs>

            <text
              x={36}
              y={hybridLayout.height / 2 + 4}
              textAnchor="middle"
              className="loop-wire-label"
            >
              e(t)
            </text>

            {hybridLayout.edges.map((edge, index) => {
              const midX = (edge.x1 + edge.x2) / 2;
              return (
                <path
                  key={`edge-${index}`}
                  d={`M ${edge.x1} ${edge.y1} C ${midX} ${edge.y1}, ${midX} ${edge.y2}, ${edge.x2} ${edge.y2}`}
                  fill="none"
                  stroke="var(--canvas-wire)"
                  strokeWidth={1.8}
                  markerEnd={`url(#hybrid-arrow-${compact ? "s" : "f"})`}
                />
              );
            })}

            {hybridLayout.nodes.map((node) => {
              const selected =
                selectedTarget.level === "hybrid" && selectedTarget.blockId === node.id;
              const isOutput = node.id === hybridLayout.outputId;
              const detail = blockDetail(node.raw, fuzzySystems);
              const selectThis = () =>
                onSelectTarget({
                  level: "hybrid",
                  blockId: node.id,
                  blockType: node.type,
                  raw: node.raw,
                });
              return (
                <g key={node.id}>
                  {isOutput ? (
                    <>
                      <line
                        x1={node.x + NODE_W}
                        y1={node.y + NODE_H / 2}
                        x2={node.x + NODE_W + 40}
                        y2={node.y + NODE_H / 2}
                        stroke="var(--canvas-wire)"
                        strokeWidth={2}
                        markerEnd={`url(#hybrid-arrow-${compact ? "s" : "f"})`}
                      />
                      <text
                        x={node.x + NODE_W + 58}
                        y={node.y + NODE_H / 2 + 4}
                        textAnchor="middle"
                        className="loop-wire-label loop-wire-out"
                      >
                        u(t)
                      </text>
                    </>
                  ) : null}
                  <g
                    role="button"
                    tabIndex={0}
                    aria-label={`Sub-bloque ${node.id} (${node.type})`}
                    aria-pressed={selected}
                    className={`loop-node loop-tone-${toneForBlockType(node.type)}${
                      selected ? " loop-node-selected" : ""
                    }`}
                    onClick={selectThis}
                    onKeyDown={(event) => handleNodeKey(event, selectThis)}
                  >
                    <rect
                      x={node.x}
                      y={node.y}
                      width={NODE_W}
                      height={NODE_H}
                      rx={8}
                      className="loop-box"
                    />
                    <text
                      x={node.x + NODE_W / 2}
                      y={node.y + 24}
                      textAnchor="middle"
                      className="loop-node-title"
                    >
                      {node.id}
                    </text>
                    <text
                      x={node.x + NODE_W / 2}
                      y={node.y + 42}
                      textAnchor="middle"
                      className="loop-node-sub"
                    >
                      {detail.length > 21 ? `${detail.slice(0, 20)}…` : detail}
                    </text>
                    <text
                      x={node.x + NODE_W / 2}
                      y={node.y + 57}
                      textAnchor="middle"
                      className="loop-node-hint"
                    >
                      {isOutput ? `${node.type} · salida` : node.type}
                    </text>
                  </g>
                </g>
              );
            })}
          </svg>
        ) : controller ? (
          <div className="drilldown-simple">
            <p className="eyebrow">Interior del controlador</p>
            <h3>{controller.name}</h3>
            <p className="hint">
              Tipo: <strong>{controller.kind}</strong>.{" "}
              {controller.kind === "pid"
                ? `PID clásico con Kp = ${controller.definition.kp ?? 0}, Ki = ${
                    controller.definition.ki ?? 0
                  }, Kd = ${controller.definition.kd ?? 0}.`
                : `Bloque difuso conectado a «${
                    fuzzySystems.find((item) => item.id === controller.fuzzy_system_id)?.name ??
                    "sistema difuso"
                  }».`}
            </p>
            <div className="button-row">
              <button
                type="button"
                className="button-primary"
                onClick={() =>
                  onNavigate(controller.kind === "fuzzy" ? "sistemas" : "controladores")
                }
              >
                {controller.kind === "fuzzy"
                  ? "Abrir en Sistemas difusos"
                  : "Editar en Controladores"}
              </button>
              <button type="button" onClick={() => onToggleDrillDown(false)}>
                ← Volver al Lazo Principal
              </button>
            </div>
          </div>
        ) : null}
      </div>

      <div className="canvas-footer">
        <span className="hint">
          {drillDown
            ? "Clica cualquier sub-bloque interno para revisar sus parámetros en el inspector."
            : "Clica un bloque para inspeccionarlo · doble clic en el controlador para ver su interior."}
        </span>
        <div className="button-row">
          <button type="button" className="button-xs" onClick={() => onNavigate("clasicas")}>
            Análisis clásico
          </button>
          <button type="button" className="button-xs" onClick={() => onNavigate("simulaciones")}>
            Configurar simulación
          </button>
        </div>
      </div>
    </section>
  );
}
