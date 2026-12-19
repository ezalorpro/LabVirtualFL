import {
  useId,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type PointerEvent,
  type ReactNode,
} from "react";

export type PlotSeries = {
  label: string;
  values: (number | null)[];
  color: string;
  dashed?: boolean;
  xValues?: number[];
};

export type PlotReferenceLine = {
  value: number;
  label: string;
  color?: string;
};

type Props = {
  title: string;
  description: string;
  xValues: number[];
  xLabel: string;
  yLabel: string;
  series: PlotSeries[];
  logX?: boolean;
  yMin?: number;
  yMax?: number;
  referenceLines?: PlotReferenceLine[];
  verticalMarkers?: PlotReferenceLine[];
  compact?: boolean;
  plotHeight?: number;
  tableCaption: string;
  tableHeaders: string[];
  tableRows: (string | number)[][];
};

const DEFAULT_WIDTH = 640;
const PADDING = { left: 60, right: 20, top: 16, bottom: 42 };

function formatTick(value: number): string {
  if (Math.abs(value) >= 1000 || (Math.abs(value) < 0.001 && value !== 0)) {
    return value.toExponential(1);
  }
  return Number(value.toPrecision(4)).toString();
}

function slugify(value: string): string {
  return (
    value
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "grafica"
  );
}

function nearestIndex(values: number[], target: number): number {
  let best = 0;
  let bestDistance = Infinity;
  for (let index = 0; index < values.length; index += 1) {
    const distance = Math.abs(values[index] - target);
    if (distance < bestDistance) {
      bestDistance = distance;
      best = index;
    }
  }
  return best;
}

function buildTicks(min: number, max: number, count: number): number[] {
  if (count <= 1) {
    return [min];
  }
  return Array.from(
    { length: count },
    (_, index) => min + (index / (count - 1)) * (max - min),
  );
}

export default function SimplePlot({
  title,
  description,
  xValues,
  xLabel,
  yLabel,
  series,
  logX = false,
  yMin: fixedYMin,
  yMax: fixedYMax,
  referenceLines = [],
  verticalMarkers = [],
  compact = false,
  plotHeight,
  tableCaption,
  tableHeaders,
  tableRows,
}: Props) {
  const stageRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const [stageWidth, setStageWidth] = useState<number>(DEFAULT_WIDTH);
  const [hiddenLabels, setHiddenLabels] = useState<Record<string, boolean>>({});
  const [hoverX, setHoverX] = useState<number | null>(null);

  useLayoutEffect(() => {
    const element = stageRef.current;
    if (!element) {
      return;
    }
    const updateWidth = (measured: number) => {
      if (measured > 0) {
        setStageWidth((current) =>
          Math.abs(current - measured) >= 1 ? measured : current,
        );
      }
    };
    updateWidth(element.getBoundingClientRect().width);
    if (typeof ResizeObserver === "undefined") {
      return;
    }
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (entry) {
        updateWidth(entry.contentRect.width);
      }
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const svgWidth = Math.max(360, Math.round(stageWidth));
  const svgHeight = Math.max(120, Math.round(plotHeight ?? (compact ? 185 : 250)));

  const visibleSeries = useMemo(
    () => series.filter((item) => !hiddenLabels[item.label]),
    [hiddenLabels, series],
  );

  const geometry = useMemo(() => {
    const usableWidth = Math.max(1, svgWidth - PADDING.left - PADDING.right);
    const usableHeight = Math.max(1, svgHeight - PADDING.top - PADDING.bottom);
    const activeSeries = visibleSeries;
    const boundsSeries = activeSeries.length > 0 ? activeSeries : series;
    const transform = (value: number) => (logX ? Math.log10(value) : value);
    const transformedX = xValues.map(transform);
    const perSeriesX = activeSeries.map((item) =>
      (item.xValues ?? xValues).map(transform),
    );
    const boundsPerSeriesX = boundsSeries.map((item) =>
      (item.xValues ?? xValues).map(transform),
    );
    const finiteX = [...transformedX, ...boundsPerSeriesX.flat()].filter((value) =>
      Number.isFinite(value),
    );
    const xMin = finiteX.length > 0 ? Math.min(...finiteX) : 0;
    const xMax = finiteX.length > 0 ? Math.max(...finiteX) : 1;
    const finiteY = [
      ...boundsSeries.flatMap((item) =>
        item.values.filter((value): value is number => value !== null && Number.isFinite(value)),
      ),
      ...referenceLines.map((line) => line.value).filter((value) => Number.isFinite(value)),
    ];
    let yMin =
      fixedYMin !== undefined && Number.isFinite(fixedYMin)
        ? fixedYMin
        : finiteY.length > 0
          ? Math.min(...finiteY)
          : 0;
    let yMax =
      fixedYMax !== undefined && Number.isFinite(fixedYMax)
        ? fixedYMax
        : finiteY.length > 0
          ? Math.max(...finiteY)
          : 1;
    if (yMin === yMax) {
      const padding = Math.abs(yMin) > 0 ? Math.abs(yMin) * 0.1 : 1;
      yMin -= padding;
      yMax += padding;
    }
    const xSpan = xMax - xMin || 1;
    const ySpan = yMax - yMin || 1;
    const projectX = (value: number) =>
      PADDING.left + ((value - xMin) / xSpan) * usableWidth;
    const projectY = (value: number) =>
      PADDING.top + ((yMax - value) / ySpan) * usableHeight;
    const paths = activeSeries.map((item, seriesIndex) => {
      const seriesX = perSeriesX[seriesIndex];
      const segments: string[] = [];
      let current: string[] = [];
      const flush = () => {
        if (current.length >= 2) {
          const [first, ...rest] = current;
          segments.push(`M${first} ${rest.map((point) => `L${point}`).join(" ")}`);
        }
        current = [];
      };
      item.values.forEach((value, index) => {
        const xValue = seriesX?.[index];
        if (
          value === null ||
          !Number.isFinite(value) ||
          xValue === undefined ||
          !Number.isFinite(xValue)
        ) {
          flush();
          return;
        }
        current.push(`${projectX(xValue).toFixed(2)},${projectY(value).toFixed(2)}`);
      });
      flush();
      return segments.join(" ");
    });
    const xTickCount = svgWidth >= 900 ? 9 : svgWidth >= 560 ? 7 : 5;
    const yTickCount = svgHeight >= 340 ? 7 : 5;
    const yTicks = buildTicks(yMin, yMax, yTickCount);
    const xTicks = buildTicks(xMin, xMax, xTickCount);
    return {
      activeSeries,
      perSeriesX,
      xMin,
      xMax,
      yMin,
      yMax,
      yTicks,
      xTicks,
      projectX,
      projectY,
      paths,
      usableWidth,
      usableHeight,
    };
  }, [
    fixedYMax,
    fixedYMin,
    logX,
    referenceLines,
    series,
    svgHeight,
    svgWidth,
    visibleSeries,
    xValues,
  ]);

  const titleId = useId();

  function toggleSeries(label: string) {
    setHiddenLabels((current) => ({ ...current, [label]: !current[label] }));
  }

  function handlePointerMove(event: PointerEvent<SVGSVGElement>) {
    const rect = event.currentTarget.getBoundingClientRect();
    if (rect.width <= 0) {
      return;
    }
    const viewX = ((event.clientX - rect.left) / rect.width) * svgWidth;
    const clamped = Math.max(PADDING.left, Math.min(svgWidth - PADDING.right, viewX));
    const fraction = (clamped - PADDING.left) / geometry.usableWidth;
    setHoverX(geometry.xMin + fraction * (geometry.xMax - geometry.xMin));
  }

  function exportSvg() {
    const node = svgRef.current;
    if (!node) {
      return;
    }
    const clone = node.cloneNode(true) as SVGSVGElement;
    const computed = window.getComputedStyle(node);
    const resolveVar = (name: string, fallback: string) =>
      computed.getPropertyValue(name).trim() || fallback;
    const plotBg = resolveVar("--plot-bg", "#ffffff");
    const plotAxis = resolveVar("--plot-axis", "#334155");
    const plotGrid = resolveVar("--plot-grid", "#e2e8f0");
    const plotText = resolveVar("--plot-text", "#0f172a");
    const plotTick = resolveVar("--plot-tick", "#475569");
    const fontSans = resolveVar("--font-sans", "system-ui, sans-serif");
    const linkColor = resolveVar("--color-link", "#1f5f99");
    const styleEl = document.createElementNS("http://www.w3.org/2000/svg", "style");
    styleEl.textContent = [
      `svg { background: ${plotBg}; }`,
      `.plot-bg { fill: ${plotBg}; }`,
      `.plot-axis { stroke: ${plotAxis}; stroke-width: 1.4; }`,
      `.plot-grid { stroke: ${plotGrid}; stroke-width: 1; }`,
      `text { fill: ${plotText}; font-family: ${fontSans}; font-size: 12.5px; }`,
      `.plot-label { fill: ${plotText}; font-size: 13px; font-weight: 600; }`,
      `.plot-tick { fill: ${plotTick}; font-size: 11.5px; }`,
      `.plot-crosshair-line { stroke: ${linkColor}; stroke-width: 1; stroke-dasharray: 3 3; }`,
    ].join("\n");
    const rootBg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rootBg.setAttribute("width", "100%");
    rootBg.setAttribute("height", "100%");
    rootBg.setAttribute("fill", plotBg);
    clone.insertBefore(rootBg, clone.firstChild);
    clone.insertBefore(styleEl, clone.firstChild);
    const serializer = new XMLSerializer();
    const raw = serializer
      .serializeToString(clone)
      .replace(/var\((--[a-zA-Z0-9-]+)\)/g, (match, varName: string) => {
        const resolved = computed.getPropertyValue(varName).trim();
        return resolved || match;
      });
    const blob = new Blob([raw], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${slugify(title)}.svg`;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }

  const hoverReadout = useMemo(() => {
    if (hoverX === null || geometry.activeSeries.length === 0) {
      return null;
    }
    const points = geometry.activeSeries.map((item, idx) => {
      const xs = geometry.perSeriesX[idx] ?? [];
      if (xs.length === 0) {
        return null;
      }
      const index = nearestIndex(xs, hoverX);
      const yValue = item.values[index];
      const xValue = xs[index];
      if (yValue === null || !Number.isFinite(yValue) || !Number.isFinite(xValue)) {
        return null;
      }
      return {
        label: item.label,
        color: item.color,
        xValue,
        yValue,
      };
    });
    const displayX = logX ? 10 ** hoverX : hoverX;
    return { displayX, points: points.filter((p): p is NonNullable<typeof p> => p !== null) };
  }, [geometry.activeSeries, geometry.perSeriesX, hoverX, logX]);

  let content: ReactNode = null;
  if (series.length > 0) {
    content = (
      <>
        <div className="plot-stage" ref={stageRef}>
          <svg
            ref={svgRef}
            width={svgWidth}
            height={svgHeight}
            viewBox={`0 0 ${svgWidth} ${svgHeight}`}
            style={{ height: `${svgHeight}px` }}
            role="img"
            aria-labelledby={titleId}
            className="plot-svg"
            onPointerMove={handlePointerMove}
            onPointerLeave={() => setHoverX(null)}
          >
            <title id={titleId}>{title}</title>
            <desc>{description}</desc>
            <rect
              x={PADDING.left}
              y={PADDING.top}
              width={geometry.usableWidth}
              height={geometry.usableHeight}
              className="plot-bg"
            />
            {geometry.yTicks.map((value, index) => (
              <g key={`y-grid-${index}`}>
                <line
                  x1={PADDING.left}
                  y1={geometry.projectY(value)}
                  x2={svgWidth - PADDING.right}
                  y2={geometry.projectY(value)}
                  className="plot-grid"
                />
                <text
                  x={PADDING.left - 8}
                  y={geometry.projectY(value)}
                  textAnchor="end"
                  dy="0.35em"
                  className="plot-tick"
                >
                  {formatTick(value)}
                </text>
              </g>
            ))}
            {geometry.xTicks.map((value, index) => (
              <g key={`x-grid-${index}`}>
                <line
                  x1={geometry.projectX(value)}
                  y1={PADDING.top}
                  x2={geometry.projectX(value)}
                  y2={svgHeight - PADDING.bottom}
                  className="plot-grid"
                />
                <text
                  x={geometry.projectX(value)}
                  y={svgHeight - PADDING.bottom + 17}
                  textAnchor="middle"
                  className="plot-tick"
                >
                  {formatTick(logX ? 10 ** value : value)}
                </text>
              </g>
            ))}
            {referenceLines.map((line, index) => (
              <g key={`ref-line-${index}`}>
                <line
                  x1={PADDING.left}
                  y1={geometry.projectY(line.value)}
                  x2={svgWidth - PADDING.right}
                  y2={geometry.projectY(line.value)}
                  stroke={line.color ?? "var(--color-danger-ink)"}
                  strokeWidth={1.2}
                  strokeDasharray="5 4"
                />
                <text
                  x={svgWidth - PADDING.right - 4}
                  y={geometry.projectY(line.value) - 4}
                  textAnchor="end"
                  className="plot-tick"
                >
                  {line.label}
                </text>
              </g>
            ))}
            {verticalMarkers.map((marker, index) => {
              const transformed = logX ? Math.log10(marker.value) : marker.value;
              if (
                !Number.isFinite(transformed) ||
                transformed < geometry.xMin ||
                transformed > geometry.xMax
              ) {
                return null;
              }
              const x = geometry.projectX(transformed);
              const alignEnd = x > svgWidth - PADDING.right - 130;
              return (
                <g key={`v-marker-${index}`}>
                  <line
                    x1={x}
                    y1={PADDING.top}
                    x2={x}
                    y2={svgHeight - PADDING.bottom}
                    stroke={marker.color ?? "var(--color-accent-alt)"}
                    strokeWidth={1.6}
                    strokeDasharray="5 3"
                  />
                  <text
                    x={alignEnd ? x - 6 : x + 6}
                    y={PADDING.top + 13}
                    textAnchor={alignEnd ? "end" : "start"}
                    className="plot-tick"
                  >
                    {marker.label}
                  </text>
                </g>
              );
            })}
            <line
              x1={PADDING.left}
              y1={svgHeight - PADDING.bottom}
              x2={svgWidth - PADDING.right}
              y2={svgHeight - PADDING.bottom}
              className="plot-axis"
            />
            <line
              x1={PADDING.left}
              y1={PADDING.top}
              x2={PADDING.left}
              y2={svgHeight - PADDING.bottom}
              className="plot-axis"
            />
            <text
              x={PADDING.left + geometry.usableWidth / 2}
              y={svgHeight - 7}
              textAnchor="middle"
              className="plot-label"
            >
              {xLabel}
            </text>
            <text
              x={14}
              y={PADDING.top + geometry.usableHeight / 2}
              textAnchor="middle"
              transform={`rotate(-90 14 ${PADDING.top + geometry.usableHeight / 2})`}
              className="plot-label"
            >
              {yLabel}
            </text>
            {geometry.activeSeries.map((item, index) => (
              <path
                key={`${item.label}-${index}`}
                className="plot-series"
                d={geometry.paths[index] ?? ""}
                fill="none"
                stroke={item.color}
                strokeWidth={2.1}
                strokeDasharray={item.dashed ? "7 5" : undefined}
              />
            ))}
            {series.length > 0 && geometry.activeSeries.length === 0 ? (
              <text
                x={PADDING.left + geometry.usableWidth / 2}
                y={PADDING.top + geometry.usableHeight / 2}
                textAnchor="middle"
                className="plot-tick"
              >
                Todas las series están ocultas
              </text>
            ) : null}
            {hoverX !== null && hoverReadout ? (
              <g className="plot-crosshair" pointerEvents="none">
                <line
                  x1={geometry.projectX(hoverX)}
                  y1={PADDING.top}
                  x2={geometry.projectX(hoverX)}
                  y2={svgHeight - PADDING.bottom}
                  className="plot-crosshair-line"
                />
                {hoverReadout.points.map((point, index) => (
                  <circle
                    key={`dot-${point.label}-${index}`}
                    cx={geometry.projectX(point.xValue)}
                    cy={geometry.projectY(point.yValue)}
                    r={4}
                    fill={point.color}
                    stroke="var(--color-surface)"
                    strokeWidth={1.5}
                  />
                ))}
              </g>
            ) : null}
          </svg>
        </div>
        <div className="plot-meta-row">
          <ul className="legend" aria-label="Leyenda de la gráfica">
            {series.map((item, index) => {
              const hidden = Boolean(hiddenLabels[item.label]);
              return (
                <li key={`${item.label}-${index}`}>
                  <button
                    type="button"
                    className={`legend-toggle${hidden ? " legend-toggle-off" : ""}`}
                    aria-pressed={!hidden}
                    onClick={() => toggleSeries(item.label)}
                  >
                    <span
                      className="legend-swatch"
                      style={{
                        borderColor: item.color,
                        borderTopStyle: item.dashed ? "dashed" : "solid",
                      }}
                      aria-hidden="true"
                    />
                    {item.label}
                  </button>
                </li>
              );
            })}
          </ul>
          <span className="plot-readout" aria-live="off">
            {hoverReadout
              ? `x = ${formatTick(hoverReadout.displayX)}${hoverReadout.points
                  .map((p) => ` · ${p.label} = ${formatTick(p.yValue)}`)
                  .join("")}`
              : "Pasa el cursor para medir valores"}
          </span>
        </div>
      </>
    );
  }
  return (
    <figure className={`plot${compact ? " plot-compact" : ""}`}>
      <div className="plot-header">
        <figcaption>{title}</figcaption>
        {series.length > 0 ? (
          <button
            type="button"
            className="button-ghost button-xs"
            onClick={exportSvg}
            aria-label={`Exportar ${title} como SVG`}
          >
            Exportar SVG
          </button>
        ) : null}
      </div>
      {content}
      <details>
        <summary>Tabla de datos de {title.toLowerCase()}</summary>
        <div className="table-wrap">
          <table>
            <caption>{tableCaption}</caption>
            <thead>
              <tr>
                {tableHeaders.map((header) => (
                  <th key={header} scope="col">
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableRows.map((row, index) => (
                <tr key={index}>
                  {row.map((cell, cellIndex) => (
                    <td key={cellIndex}>{cell}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}
