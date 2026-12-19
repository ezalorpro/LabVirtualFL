import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
} from "react";

type Props = {
  title: string;
  description: string;
  xLabel: string;
  yLabel: string;
  zLabel: string;
  xValues: number[];
  yValues: number[];
  matrix: number[][];
};

const DEFAULT_AZIMUTH = -35;
const DEFAULT_ELEVATION = 32;

function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(maximum, Math.max(minimum, value));
}

function formatValue(value: number): string {
  if (!Number.isFinite(value)) {
    return "—";
  }
  return Math.abs(value) >= 1000 || (Math.abs(value) < 0.001 && value !== 0)
    ? value.toExponential(2)
    : Number(value.toPrecision(4)).toString();
}

function colorFor(fraction: number): string {
  const clamped = clamp(fraction, 0, 1);
  const hue = 220 - 220 * clamped;
  const lightness = 82 - 38 * clamped;
  return `hsl(${hue} 72% ${lightness}%)`;
}

export default function SurfacePlot3D({
  title,
  description,
  xLabel,
  yLabel,
  zLabel,
  xValues,
  yValues,
  matrix,
}: Props) {
  const controlId = useId();
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const dragRef = useRef<{
    x: number;
    y: number;
    azimuth: number;
    elevation: number;
  } | null>(null);
  const [width, setWidth] = useState(640);
  const [azimuth, setAzimuth] = useState(DEFAULT_AZIMUTH);
  const [elevation, setElevation] = useState(DEFAULT_ELEVATION);
  const [themeVersion, setThemeVersion] = useState(0);

  useEffect(() => {
    if (typeof MutationObserver === "undefined") {
      return;
    }
    const observer = new MutationObserver(() => {
      setThemeVersion((value) => value + 1);
    });
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    return () => observer.disconnect();
  }, []);

  const finiteValues = useMemo(
    () => matrix.flat().filter((value) => Number.isFinite(value)),
    [matrix],
  );
  const min = finiteValues.length > 0 ? Math.min(...finiteValues) : 0;
  const max = finiteValues.length > 0 ? Math.max(...finiteValues) : 1;
  const span = max - min || 1;

  useEffect(() => {
    const element = containerRef.current;
    if (!element) {
      return;
    }
    const updateWidth = () => setWidth(Math.max(260, element.clientWidth));
    updateWidth();
    if (typeof ResizeObserver === "undefined") {
      return;
    }
    const observer = new ResizeObserver(updateWidth);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) {
      return;
    }
    const height = width < 520 ? 340 : 420;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const context = canvas.getContext("2d");
    if (!context) {
      return;
    }
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, width, height);

    const nx = xValues.length;
    const ny = yValues.length;
    if (nx < 2 || ny < 2) {
      context.fillStyle = "#52627a";
      context.font = "13px system-ui, sans-serif";
      context.textAlign = "center";
      context.fillText("La rejilla necesita al menos 2×2 puntos.", width / 2, height / 2);
      return;
    }

    const azimuthRadians = (azimuth * Math.PI) / 180;
    const elevationRadians = (elevation * Math.PI) / 180;
    const scale = Math.min(width, height) * 0.29;
    const centerX = width / 2;
    const centerY = height / 2 + 18;
    const bottomZ = -0.32;
    const surfaceHeight = 0.92;

    const project = (x: number, y: number, z: number) => {
      const x1 = x * Math.cos(azimuthRadians) - y * Math.sin(azimuthRadians);
      const y1 = x * Math.sin(azimuthRadians) + y * Math.cos(azimuthRadians);
      const y2 = y1 * Math.cos(elevationRadians) - z * Math.sin(elevationRadians);
      const z2 = y1 * Math.sin(elevationRadians) + z * Math.cos(elevationRadians);
      return { x: centerX + x1 * scale, y: centerY - z2 * scale, depth: y2 };
    };

    const isDarkTheme = document.documentElement.dataset.theme !== "light";
    const gridColor = isDarkTheme ? "#253142" : "#e2e8f0";
    const axisColor = isDarkTheme ? "#475569" : "#94a3b8";
    const labelColor = isDarkTheme ? "#cbd5e1" : "#31445e";
    const meshColor = isDarkTheme ? "rgba(0, 0, 0, 0.28)" : "rgba(15, 27, 45, 0.2)";

    // Suelo de referencia.
    context.strokeStyle = gridColor;
    context.lineWidth = 1;
    const gridSteps = 4;
    for (let step = 0; step <= gridSteps; step += 1) {
      const t = -1 + (2 * step) / gridSteps;
      const first = project(t, -1, bottomZ);
      const second = project(t, 1, bottomZ);
      context.beginPath();
      context.moveTo(first.x, first.y);
      context.lineTo(second.x, second.y);
      context.stroke();
      const third = project(-1, t, bottomZ);
      const fourth = project(1, t, bottomZ);
      context.beginPath();
      context.moveTo(third.x, third.y);
      context.lineTo(fourth.x, fourth.y);
      context.stroke();
    }

    // Eje vertical de referencia.
    context.strokeStyle = axisColor;
    context.beginPath();
    const axisBottom = project(-1, -1, bottomZ);
    const axisTop = project(-1, -1, bottomZ + surfaceHeight + 0.15);
    context.moveTo(axisBottom.x, axisBottom.y);
    context.lineTo(axisTop.x, axisTop.y);
    context.stroke();

    type Quad = {
      points: { x: number; y: number }[];
      depth: number;
      fraction: number;
    };
    const quads: Quad[] = [];
    for (let xIndex = 0; xIndex < nx - 1; xIndex += 1) {
      for (let yIndex = 0; yIndex < ny - 1; yIndex += 1) {
        const x0 = -1 + (2 * xIndex) / (nx - 1);
        const x1 = -1 + (2 * (xIndex + 1)) / (nx - 1);
        const y0 = -1 + (2 * yIndex) / (ny - 1);
        const y1 = -1 + (2 * (yIndex + 1)) / (ny - 1);
        const value00 = matrix[xIndex]?.[yIndex] ?? min;
        const value10 = matrix[xIndex + 1]?.[yIndex] ?? min;
        const value01 = matrix[xIndex]?.[yIndex + 1] ?? min;
        const value11 = matrix[xIndex + 1]?.[yIndex + 1] ?? min;
        const lift = (value: number) =>
          ((value - min) / span) * surfaceHeight + bottomZ + 0.08;
        const p00 = project(x0, y0, lift(value00));
        const p10 = project(x1, y0, lift(value10));
        const p11 = project(x1, y1, lift(value11));
        const p01 = project(x0, y1, lift(value01));
        const average = (value00 + value10 + value01 + value11) / 4;
        quads.push({
          points: [p00, p10, p11, p01],
          depth: (p00.depth + p10.depth + p11.depth + p01.depth) / 4,
          fraction: (average - min) / span,
        });
      }
    }
    quads.sort((first, second) => second.depth - first.depth);

    const drawMesh = nx * ny <= 2500;
    for (const quad of quads) {
      context.beginPath();
      context.moveTo(quad.points[0].x, quad.points[0].y);
      for (let index = 1; index < quad.points.length; index += 1) {
        context.lineTo(quad.points[index].x, quad.points[index].y);
      }
      context.closePath();
      context.fillStyle = colorFor(quad.fraction);
      context.fill();
      if (drawMesh) {
        context.strokeStyle = meshColor;
        context.lineWidth = 0.6;
        context.stroke();
      }
    }

    // Etiquetas de ejes.
    context.fillStyle = labelColor;
    context.font = "600 12px system-ui, -apple-system, 'Segoe UI', sans-serif";
    context.textAlign = "center";
    const xAnchor = project(0, -1.28, bottomZ);
    context.fillText(xLabel, xAnchor.x, xAnchor.y + 18);
    const yAnchor = project(1.28, 0, bottomZ);
    context.fillText(yLabel, yAnchor.x, yAnchor.y + 4);
    context.save();
    context.translate(Math.max(16, axisTop.x - 14), axisTop.y + 42);
    context.rotate(-Math.PI / 2);
    context.fillText(zLabel, 0, 0);
    context.restore();
  }, [
    azimuth,
    elevation,
    matrix,
    max,
    min,
    span,
    themeVersion,
    width,
    xLabel,
    xValues,
    yLabel,
    yValues,
    zLabel,
  ]);

  function handlePointerDown(event: PointerEvent<HTMLCanvasElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = {
      x: event.clientX,
      y: event.clientY,
      azimuth,
      elevation,
    };
  }

  function handlePointerMove(event: PointerEvent<HTMLCanvasElement>) {
    const drag = dragRef.current;
    if (!drag) {
      return;
    }
    setAzimuth(drag.azimuth + (event.clientX - drag.x) * 0.5);
    setElevation(clamp(drag.elevation + (event.clientY - drag.y) * 0.35, 5, 85));
  }

  function handlePointerUp(event: PointerEvent<HTMLCanvasElement>) {
    dragRef.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLCanvasElement>) {
    if (event.key === "ArrowLeft") {
      setAzimuth((value) => value - 5);
    } else if (event.key === "ArrowRight") {
      setAzimuth((value) => value + 5);
    } else if (event.key === "ArrowUp") {
      setElevation((value) => clamp(value + 3, 5, 85));
    } else if (event.key === "ArrowDown") {
      setElevation((value) => clamp(value - 3, 5, 85));
    } else {
      return;
    }
    event.preventDefault();
  }

  if (finiteValues.length === 0) {
    return <p className="hint">No hay valores finitos para dibujar la superficie 3D.</p>;
  }

  const canvasHeight = width < 520 ? 340 : 420;

  return (
    <figure className="plot surface3d">
      <figcaption>{title}</figcaption>
      <div className="surface3d-canvas-wrap" ref={containerRef}>
        <canvas
          ref={canvasRef}
          className="surface3d-canvas"
          role="img"
          aria-label={`${title}. ${description} Rango de ${zLabel}: ${formatValue(min)} a ${formatValue(max)}.`}
          tabIndex={0}
          style={{ height: canvasHeight }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          onKeyDown={handleKeyDown}
        />
      </div>
      <div className="surface3d-controls">
        <div className="field">
          <label htmlFor={`${controlId}-azimuth`}>Giro horizontal</label>
          <input
            id={`${controlId}-azimuth`}
            type="range"
            min="-180"
            max="180"
            step="1"
            value={azimuth}
            onChange={(event) => setAzimuth(Number(event.target.value))}
          />
        </div>
        <div className="field">
          <label htmlFor={`${controlId}-elevation`}>Inclinación</label>
          <input
            id={`${controlId}-elevation`}
            type="range"
            min="5"
            max="85"
            step="1"
            value={elevation}
            onChange={(event) => setElevation(Number(event.target.value))}
          />
        </div>
        <div className="button-row">
          <button
            type="button"
            onClick={() => {
              setAzimuth(DEFAULT_AZIMUTH);
              setElevation(DEFAULT_ELEVATION);
            }}
          >
            Perspectiva
          </button>
          <button
            type="button"
            onClick={() => {
              setAzimuth(0);
              setElevation(85);
            }}
          >
            Vista superior
          </button>
          <button
            type="button"
            onClick={() => {
              setAzimuth(0);
              setElevation(12);
            }}
          >
            Vista frontal
          </button>
        </div>
      </div>
      <div className="heatmap-legend" role="group" aria-label="Leyenda de color de la superficie">
        <span>Mínimo {formatValue(min)}</span>
        <span className="heatmap-gradient" aria-hidden="true" />
        <span>Máximo {formatValue(max)}</span>
      </div>
      <p className="hint">
        Arrastra la superficie o usa las flechas del teclado cuando el gráfico tiene el
        foco; también puedes ajustar el giro y la inclinación con los controles. La tabla
        equivalente está justo debajo.
      </p>
    </figure>
  );
}
