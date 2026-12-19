import type {
  Controller,
  FuzzySystemSummary,
  Plant,
  SimulationResultResponse,
} from "../api";
import type { SectionId } from "../navigation";
import type { LoopTarget } from "./LoopCanvas";
import { formatPolynomial } from "./PlantVisual";

type Props = {
  plants: Plant[];
  controllers: Controller[];
  fuzzySystems: FuzzySystemSummary[];
  selectedPlantId: string;
  selectedControllerId: string;
  selectedTarget: LoopTarget;
  latestResult: SimulationResultResponse | null;
  onNavigate: (section: SectionId) => void;
  onOpenDrillDown: () => void;
};

const METRIC_LABELS: [string, string, number][] = [
  ["overshoot_percent", "Sobreimpulso", 2],
  ["settling_time_2pct", "ts (2 %)", 3],
  ["rise_time", "tr (10–90 %)", 3],
  ["iae", "IAE", 4],
  ["ise", "ISE", 4],
  ["itae", "ITAE", 4],
  ["control_tv", "TV control", 3],
];

function fmt(value: number | null | undefined, digits = 4): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

export default function WorkbenchInspector({
  plants,
  controllers,
  fuzzySystems,
  selectedPlantId,
  selectedControllerId,
  selectedTarget,
  latestResult,
  onNavigate,
  onOpenDrillDown,
}: Props) {
  const plant = plants.find((item) => item.id === selectedPlantId) ?? plants[0] ?? null;
  const controller =
    controllers.find((item) => item.id === selectedControllerId) ?? controllers[0] ?? null;

  return (
    <aside className="inspector-pane" aria-label="Inspector del bloque">
      <div className="inspector-header">
        <p className="eyebrow">Inspector</p>
        <span className="badge">
          {selectedTarget.level === "hybrid" ? selectedTarget.blockType : selectedTarget.block}
        </span>
      </div>

      {selectedTarget.level === "hybrid" ? (
        <div className="inspector-card">
          <h3>Sub-bloque: {selectedTarget.blockId}</h3>
          <dl className="inspector-kv">
            <div>
              <dt>Tipo</dt>
              <dd>{selectedTarget.blockType}</dd>
            </div>
            {Object.entries(selectedTarget.raw)
              .filter(([key]) => key !== "id" && key !== "type")
              .map(([key, value]) => (
                <div key={key}>
                  <dt>{key}</dt>
                  <dd className="mono-cell">
                    {typeof value === "object" ? JSON.stringify(value) : String(value ?? "—")}
                  </dd>
                </div>
              ))}
          </dl>
          <div className="button-row">
            {selectedTarget.blockType === "fuzzy" ? (
              <button
                type="button"
                className="button-xs button-primary"
                onClick={() => onNavigate("sistemas")}
              >
                Editar en Sistemas difusos
              </button>
            ) : null}
            <button
              type="button"
              className="button-xs"
              onClick={() => onNavigate("controladores")}
            >
              Editar controlador
            </button>
          </div>
        </div>
      ) : selectedTarget.block === "plant" ? (
        <div className="inspector-card">
          <h3>{plant ? plant.name : "Sin planta"}</h3>
          {plant ? (
            <dl className="inspector-kv">
              <div>
                <dt>Dominio</dt>
                <dd>{plant.time_domain === "discrete" ? "Discreto" : "Continuo"}</dd>
              </div>
              <div>
                <dt>Modelo</dt>
                <dd className="mono-cell">
                  {plant.representation === "state_space"
                    ? `Espacio estados (${plant.a?.[0]?.length ?? 0})`
                    : `${formatPolynomial(
                        plant.numerator ?? [],
                        plant.time_domain === "discrete" ? "z" : "s",
                      )} / (${formatPolynomial(
                        plant.denominator ?? [],
                        plant.time_domain === "discrete" ? "z" : "s",
                      )})`}
                </dd>
              </div>
              {plant.sample_time !== null ? (
                <div>
                  <dt>Muestreo T</dt>
                  <dd className="mono-cell">{plant.sample_time} s</dd>
                </div>
              ) : null}
              {plant.delay_seconds > 0 ? (
                <div>
                  <dt>Retardo τ</dt>
                  <dd className="mono-cell">{plant.delay_seconds} s</dd>
                </div>
              ) : null}
              {plant.delay_samples > 0 ? (
                <div>
                  <dt>Retardo</dt>
                  <dd className="mono-cell">{plant.delay_samples} muestras</dd>
                </div>
              ) : null}
            </dl>
          ) : (
            <p className="hint">Crea una planta para inspeccionar su ecuación y respuesta.</p>
          )}
          <div className="button-row">
            <button
              type="button"
              className="button-xs button-primary"
              onClick={() => onNavigate("plantas")}
            >
              Editar planta
            </button>
            <button type="button" className="button-xs" onClick={() => onNavigate("clasicas")}>
              Bode / Raíces
            </button>
          </div>
        </div>
      ) : selectedTarget.block === "controller" ? (
        <div className="inspector-card">
          <h3>{controller ? controller.name : "Sin controlador"}</h3>
          {controller ? (
            <dl className="inspector-kv">
              <div>
                <dt>Tipo</dt>
                <dd>{controller.kind}</dd>
              </div>
              {controller.kind === "pid" ? (
                <>
                  <div>
                    <dt>Kp / Ki / Kd</dt>
                    <dd className="mono-cell">
                      {String(controller.definition.kp ?? 0)} /{" "}
                      {String(controller.definition.ki ?? 0)} /{" "}
                      {String(controller.definition.kd ?? 0)}
                    </dd>
                  </div>
                </>
              ) : controller.kind === "fuzzy" ? (
                <div>
                  <dt>Sistema difuso</dt>
                  <dd>
                    {fuzzySystems.find((item) => item.id === controller.fuzzy_system_id)?.name ??
                      "—"}
                  </dd>
                </div>
              ) : (
                <div>
                  <dt>Bloques</dt>
                  <dd>
                    {Array.isArray(controller.definition.blocks)
                      ? controller.definition.blocks.length
                      : 0}{" "}
                    internos
                  </dd>
                </div>
              )}
            </dl>
          ) : (
            <p className="hint">Crea un controlador PID, difuso o híbrido.</p>
          )}
          <div className="button-row">
            {controller ? (
              <button
                type="button"
                className="button-xs button-primary"
                onClick={onOpenDrillDown}
              >
                Ver interior ↘
              </button>
            ) : null}
            <button
              type="button"
              className="button-xs"
              onClick={() => onNavigate("controladores")}
            >
              Editar
            </button>
            <button type="button" className="button-xs" onClick={() => onNavigate("sistemas")}>
              Difuso
            </button>
          </div>
        </div>
      ) : (
        <div className="inspector-card">
          <h3>
            {selectedTarget.block === "reference"
              ? "Referencia r(t)"
              : selectedTarget.block === "actuator"
                ? "Actuador"
                : "Sensor H(s)"}
          </h3>
          <p className="hint">
            {selectedTarget.block === "reference"
              ? "Señales soportadas por el servidor: escalón, rampa, senoidal y pulso/tren periódico."
              : selectedTarget.block === "actuator"
                ? "Bloque opcional de ganancia, sesgo, filtro de primer orden y saturación antes de la planta."
                : "Bloque opcional de acondicionamiento y ruido gaussiano reproducible en la realimentación."}
          </p>
          <div className="button-row">
            <button
              type="button"
              className="button-xs button-primary"
              onClick={() => onNavigate("simulaciones")}
            >
              Configurar en Simulaciones
            </button>
          </div>
        </div>
      )}

      <div className="inspector-card">
        <div className="inspector-subheader">
          <h4>KPIs de la última simulación</h4>
          {latestResult ? (
            <span className="status-badge status-succeeded">Lista</span>
          ) : null}
        </div>
        {latestResult ? (
          <dl className="inspector-kv">
            {METRIC_LABELS.map(([key, label, digits]) => (
              <div key={key}>
                <dt>{label}</dt>
                <dd className="mono-cell">
                  {fmt(latestResult.result.metrics[key], digits)}
                  {key === "overshoot_percent" &&
                  Number.isFinite(latestResult.result.metrics[key])
                    ? " %"
                    : ""}
                </dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="hint">Ejecuta una simulación para visualizar sobreimpulso, ts, tr e IAE.</p>
        )}
      </div>
    </aside>
  );
}
