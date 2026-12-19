import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent as ReactPointerEvent,
} from "react";
import type { Simulation, SimulationResultResponse } from "../api";
import type { SectionId } from "../navigation";
import SimplePlot from "./SimplePlot";

type DockTab = "scope" | "compare" | "queue";

type Props = {
  open: boolean;
  onToggleOpen: () => void;
  simulations: Simulation[];
  selectedSimulationId: string;
  onSelectSimulation: (id: string) => void;
  result: SimulationResultResponse | null;
  onCancelSimulation: (id: string) => Promise<void>;
  onNavigate: (section: SectionId) => void;
};

const STORAGE_HEIGHT_KEY = "labvirtual-dock-height";
const DEFAULT_HEIGHT = 240;
const MIN_HEIGHT = 160;

const STATUS_LABELS: Record<Simulation["status"], string> = {
  queued: "En cola",
  running: "Ejecutando",
  succeeded: "Completada",
  failed: "Fallida",
  cancelled: "Cancelada",
};

function computeMaxHeight(): number {
  if (typeof window === "undefined") {
    return 640;
  }
  return Math.max(360, Math.round(window.innerHeight * 0.8));
}

function clampHeight(value: number, maxHeight: number): number {
  return Math.max(MIN_HEIGHT, Math.min(maxHeight, Math.round(value)));
}

function readInitialHeight(): number {
  const maxHeight = computeMaxHeight();
  if (typeof window === "undefined") {
    return DEFAULT_HEIGHT;
  }
  try {
    const raw = window.localStorage.getItem(STORAGE_HEIGHT_KEY);
    if (raw !== null) {
      const parsed = Number(raw);
      if (Number.isFinite(parsed)) {
        return clampHeight(parsed, maxHeight);
      }
    }
  } catch {
    // Si el almacenamiento local no está disponible, se usa la altura por defecto.
  }
  return clampHeight(DEFAULT_HEIGHT, maxHeight);
}

function sampledIndices(length: number, count = 6): number[] {
  if (length <= 0) {
    return [];
  }
  const indices = new Set<number>();
  for (let step = 0; step < count; step += 1) {
    indices.add(Math.round((step * (length - 1)) / Math.max(count - 1, 1)));
  }
  return [...indices].sort((a, b) => a - b);
}

export default function WorkbenchDock({
  open,
  onToggleOpen,
  simulations,
  selectedSimulationId,
  onSelectSimulation,
  result,
  onCancelSimulation,
  onNavigate,
}: Props) {
  const [tab, setTab] = useState<DockTab>("scope");
  const [maxDockHeight, setMaxDockHeight] = useState<number>(computeMaxHeight);
  const [dockHeight, setDockHeight] = useState<number>(readInitialHeight);
  const [resizing, setResizing] = useState(false);

  const dragRef = useRef<{
    pointerId: number;
    startY: number;
    startHeight: number;
    wasOpen: boolean;
    openedDuringDrag: boolean;
  } | null>(null);

  useEffect(() => {
    function handleResize() {
      const nextMax = computeMaxHeight();
      setMaxDockHeight(nextMax);
      setDockHeight((current) => clampHeight(current, nextMax));
    }
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_HEIGHT_KEY, String(dockHeight));
    } catch {
      // Ignora restricciones de almacenamiento local.
    }
  }, [dockHeight]);

  useEffect(() => {
    if (!resizing) {
      return;
    }
    const prevCursor = document.body.style.cursor;
    const prevSelect = document.body.style.userSelect;
    document.body.style.cursor = "ns-resize";
    document.body.style.userSelect = "none";
    return () => {
      document.body.style.cursor = prevCursor;
      document.body.style.userSelect = prevSelect;
    };
  }, [resizing]);

  function finishDrag(target: HTMLDivElement | null, pointerId: number) {
    if (target && target.hasPointerCapture(pointerId)) {
      target.releasePointerCapture(pointerId);
    }
    dragRef.current = null;
    setResizing(false);
  }

  function handlePointerDown(event: ReactPointerEvent<HTMLDivElement>) {
    if (event.button !== 0) {
      return;
    }
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = {
      pointerId: event.pointerId,
      startY: event.clientY,
      startHeight: open ? dockHeight : 0,
      wasOpen: open,
      openedDuringDrag: false,
    };
    setResizing(true);
  }

  function handlePointerMove(event: ReactPointerEvent<HTMLDivElement>) {
    const drag = dragRef.current;
    if (!drag || drag.pointerId !== event.pointerId) {
      return;
    }
    const delta = drag.startY - event.clientY;
    if (!drag.wasOpen && !drag.openedDuringDrag && delta > 8) {
      drag.openedDuringDrag = true;
      onToggleOpen();
    }
    if (drag.wasOpen || drag.openedDuringDrag) {
      setDockHeight(clampHeight(drag.startHeight + delta, maxDockHeight));
    }
  }

  function handlePointerUp(event: ReactPointerEvent<HTMLDivElement>) {
    const drag = dragRef.current;
    if (!drag || drag.pointerId !== event.pointerId) {
      return;
    }
    finishDrag(event.currentTarget, event.pointerId);
  }

  function handleResizerKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) {
        onToggleOpen();
      }
      setDockHeight((current) => clampHeight(current + 24, maxDockHeight));
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      setDockHeight((current) => clampHeight(current - 24, maxDockHeight));
    } else if (event.key === "Home") {
      event.preventDefault();
      setDockHeight(MIN_HEIGHT);
    } else if (event.key === "End") {
      event.preventDefault();
      if (!open) {
        onToggleOpen();
      }
      setDockHeight(maxDockHeight);
    } else if (event.key === "Enter") {
      event.preventDefault();
      setDockHeight(clampHeight(DEFAULT_HEIGHT, maxDockHeight));
    }
  }

  const expandedThreshold = Math.round(maxDockHeight * 0.6);
  const isExpanded = open && dockHeight >= expandedThreshold;

  function handleToggleExpand() {
    if (isExpanded) {
      setDockHeight(clampHeight(DEFAULT_HEIGHT, maxDockHeight));
      return;
    }
    if (!open) {
      onToggleOpen();
    }
    setDockHeight(clampHeight(Math.round(maxDockHeight * 0.72), maxDockHeight));
  }

  const scopePlotHeight = Math.max(120, dockHeight - 136);
  const finished = simulations.filter((item) => item.status === "succeeded");
  const activeCount = simulations.filter(
    (item) => item.status === "queued" || item.status === "running",
  ).length;

  return (
    <section className="workbench-dock" aria-label="Dock de resultados y cola">
      <div
        className={`dock-resizer${resizing ? " dock-resizer-active" : ""}`}
        role="separator"
        aria-orientation="horizontal"
        aria-label="Redimensionar altura del dock"
        aria-valuemin={MIN_HEIGHT}
        aria-valuemax={maxDockHeight}
        aria-valuenow={open ? dockHeight : 0}
        tabIndex={0}
        title="Arrastra para redimensionar el osciloscopio (doble clic para restablecer)"
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
        onDoubleClick={() => setDockHeight(clampHeight(DEFAULT_HEIGHT, maxDockHeight))}
        onKeyDown={handleResizerKeyDown}
      >
        <span className="dock-resizer-grip" aria-hidden="true" />
      </div>

      <div className="dock-bar">
        <div className="dock-tabs" role="tablist" aria-label="Paneles del dock">
          <button
            type="button"
            role="tab"
            className="dock-tab"
            aria-selected={open && tab === "scope"}
            onClick={() => {
              setTab("scope");
              if (!open) onToggleOpen();
            }}
          >
            Osciloscopio
          </button>
          <button
            type="button"
            role="tab"
            className="dock-tab"
            aria-selected={open && tab === "compare"}
            onClick={() => {
              setTab("compare");
              if (!open) onToggleOpen();
            }}
          >
            Comparación rápida ({finished.length})
          </button>
          <button
            type="button"
            role="tab"
            className="dock-tab"
            aria-selected={open && tab === "queue"}
            onClick={() => {
              setTab("queue");
              if (!open) onToggleOpen();
            }}
          >
            Cola del servidor ({activeCount})
          </button>
        </div>

        <div className="dock-actions">
          <span className="dock-worker-status">
            {activeCount > 0 ? `${activeCount} en curso` : "Trabajador listo"}
          </span>
          <button
            type="button"
            className="button-xs"
            onClick={handleToggleExpand}
            title={isExpanded ? "Restaurar altura del dock" : "Expandir altura del dock"}
          >
            {isExpanded ? "Restaurar" : "Expandir"}
          </button>
          <button type="button" className="button-xs" onClick={onToggleOpen}>
            {open ? "Ocultar dock" : "Mostrar dock"}
          </button>
        </div>
      </div>

      {open ? (
        <div className="dock-body" style={{ blockSize: `${dockHeight}px` }}>
          {tab === "scope" ? (
            finished.length === 0 ? (
              <div className="dock-empty">
                <p className="hint">
                  Todavía no hay simulaciones completadas para mostrar en el osciloscopio.
                </p>
                <button
                  type="button"
                  className="button-xs button-primary"
                  onClick={() => onNavigate("simulaciones")}
                >
                  Ir a Simulaciones
                </button>
              </div>
            ) : (
              <div className="dock-scope">
                <div className="dock-scope-head">
                  <label htmlFor="dock-sim-select">Simulación</label>
                  <select
                    id="dock-sim-select"
                    value={selectedSimulationId}
                    onChange={(event) => onSelectSimulation(event.target.value)}
                  >
                    {finished.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name || item.id.slice(0, 8)}
                      </option>
                    ))}
                  </select>
                </div>
                {result ? (
                  <SimplePlot
                    title={`Osciloscopio · ${result.simulation.name || result.simulation.id.slice(0, 8)}`}
                    description="Referencia, salida y control aplicado de la simulación seleccionada."
                    xValues={result.result.time}
                    xLabel="Tiempo (s)"
                    yLabel="Amplitud"
                    compact
                    plotHeight={scopePlotHeight}
                    series={[
                      {
                        label: "Referencia",
                        values: result.result.reference,
                        color: "var(--plot-series-ref)",
                        dashed: true,
                      },
                      {
                        label: "Salida",
                        values: result.result.output,
                        color: "var(--plot-series-1)",
                      },
                      {
                        label: "Control aplicado",
                        values: result.result.applied_control,
                        color: "var(--plot-series-2)",
                      },
                    ]}
                    tableCaption="Muestras del osciloscopio"
                    tableHeaders={["Tiempo (s)", "Referencia", "Salida", "Control aplicado"]}
                    tableRows={sampledIndices(result.result.time.length, 6).map((index) => [
                      result.result.time[index].toFixed(3),
                      result.result.reference[index].toFixed(4),
                      result.result.output[index].toFixed(4),
                      result.result.applied_control[index].toFixed(4),
                    ])}
                  />
                ) : (
                  <p className="hint">Cargando series de la simulación…</p>
                )}
              </div>
            )
          ) : tab === "compare" ? (
            <div className="dock-compare">
              {finished.length === 0 ? (
                <p className="hint">Ejecuta simulaciones para compararlas desde el dock.</p>
              ) : (
                <div className="table-wrap">
                  <table>
                    <caption>Resumen rápido de simulaciones completadas</caption>
                    <thead>
                      <tr>
                        <th scope="col">Nombre</th>
                        <th scope="col">Motor</th>
                        <th scope="col">Estado</th>
                        <th scope="col">Acción</th>
                      </tr>
                    </thead>
                    <tbody>
                      {finished.slice(0, 6).map((item) => (
                        <tr key={item.id}>
                          <td data-label="Nombre">{item.name || item.id.slice(0, 8)}</td>
                          <td data-label="Motor" className="mono-cell">
                            {item.engine_version}
                          </td>
                          <td data-label="Estado">
                            <span className={`status-badge status-${item.status}`}>
                              {STATUS_LABELS[item.status]}
                            </span>
                          </td>
                          <td data-label="Acción">
                            <button
                              type="button"
                              className="button-xs"
                              onClick={() => {
                                onSelectSimulation(item.id);
                                setTab("scope");
                              }}
                            >
                              Ver en osciloscopio
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <div className="button-row">
                <button
                  type="button"
                  className="button-xs button-primary"
                  onClick={() => onNavigate("comparacion")}
                >
                  Abrir comparador completo (2–4)
                </button>
              </div>
            </div>
          ) : (
            <div className="dock-queue">
              {simulations.length === 0 ? (
                <p className="hint">Sin trabajos en la cola del servidor.</p>
              ) : (
                <ul className="dock-queue-list">
                  {simulations.slice(0, 6).map((item) => (
                    <li key={item.id}>
                      <span className={`status-badge status-${item.status}`}>
                        {STATUS_LABELS[item.status]}
                      </span>
                      <span className="dock-queue-name">
                        {item.name || item.id.slice(0, 8)}
                      </span>
                      <span className="mono-cell">
                        {Math.round(item.progress * 100)}%
                      </span>
                      {item.status === "queued" || item.status === "running" ? (
                        <button
                          type="button"
                          className="button-xs"
                          onClick={() => void onCancelSimulation(item.id)}
                        >
                          Cancelar
                        </button>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}
