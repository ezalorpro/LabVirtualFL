import { useMemo } from "react";

type Props = {
  title: string;
  description: string;
  xLabel: string;
  yLabel: string;
  xValues: number[];
  yValues: number[];
  matrix: number[][];
};

const CELL = 18;
const LEFT = 64;
const TOP = 20;
const RIGHT = 24;
const BOTTOM = 48;

function formatValue(value: number): string {
  if (!Number.isFinite(value)) {
    return "—";
  }
  return Math.abs(value) >= 1000 || (Math.abs(value) < 0.001 && value !== 0)
    ? value.toExponential(2)
    : Number(value.toPrecision(4)).toString();
}

function colorFor(fraction: number): string {
  const clamped = Math.min(1, Math.max(0, fraction));
  const hue = 220 - 220 * clamped;
  const lightness = 82 - 38 * clamped;
  return `hsl(${hue} 72% ${lightness}%)`;
}

export default function HeatmapPlot({
  title,
  description,
  xLabel,
  yLabel,
  xValues,
  yValues,
  matrix,
}: Props) {
  const geometry = useMemo(() => {
    const values = matrix.flat().filter((value) => Number.isFinite(value));
    const min = values.length > 0 ? Math.min(...values) : 0;
    const max = values.length > 0 ? Math.max(...values) : 1;
    const span = max - min || 1;
    const width = LEFT + xValues.length * CELL + RIGHT;
    const height = TOP + yValues.length * CELL + BOTTOM;
    return { min, max, span, width, height };
  }, [matrix, xValues.length, yValues.length]);
  const titleId = `heatmap-title-${title.replace(/\W+/g, "-").toLowerCase()}`;

  return (
    <figure className="plot">
      <figcaption>{title}</figcaption>
      <div className="heatmap-scroll">
        <svg
          role="img"
          aria-labelledby={titleId}
          viewBox={`0 0 ${geometry.width} ${geometry.height}`}
          width={geometry.width}
          height={geometry.height}
          className="heatmap-svg"
        >
          <title id={titleId}>{title}</title>
          <desc>{description}</desc>
          {yValues
            .map((yValue, yIndex) => ({ yValue, yIndex }))
            .reverse()
            .map(({ yValue, yIndex }) => {
              const drawRow = yValues.length - 1 - yIndex;
              return (
                <g key={`row-${yIndex}`}>
                  <text
                    x={LEFT - 6}
                    y={TOP + drawRow * CELL + CELL / 2}
                    textAnchor="end"
                    dominantBaseline="middle"
                    className="heatmap-tick"
                  >
                    {formatValue(yValue)}
                  </text>
                  {xValues.map((_xValue, xIndex) => {
                    const value = matrix[xIndex]?.[yIndex] ?? 0;
                    const fraction = (value - geometry.min) / geometry.span;
                    return (
                      <rect
                        key={`cell-${xIndex}-${yIndex}`}
                        x={LEFT + xIndex * CELL}
                        y={TOP + drawRow * CELL}
                        width={CELL + 0.5}
                        height={CELL + 0.5}
                        fill={colorFor(fraction)}
                      >
                        <title>
                          {xLabel} {formatValue(xValues[xIndex])}, {yLabel}{" "}
                          {formatValue(yValue)}: {formatValue(value)}
                        </title>
                      </rect>
                    );
                  })}
                </g>
              );
            })}
          <text
            x={LEFT + (xValues.length * CELL) / 2}
            y={geometry.height - 10}
            textAnchor="middle"
            className="plot-label"
          >
            {xLabel}
          </text>
          <text
            x={12}
            y={TOP + (yValues.length * CELL) / 2}
            textAnchor="middle"
            transform={`rotate(-90 12 ${TOP + (yValues.length * CELL) / 2})`}
            className="plot-label"
          >
            {yLabel}
          </text>
          <text
            x={LEFT}
            y={geometry.height - BOTTOM + 14}
            textAnchor="middle"
            className="heatmap-tick"
          >
            {formatValue(xValues[0] ?? 0)}
          </text>
          <text
            x={LEFT + xValues.length * CELL}
            y={geometry.height - BOTTOM + 14}
            textAnchor="middle"
            className="heatmap-tick"
          >
            {formatValue(xValues[xValues.length - 1] ?? 0)}
          </text>
        </svg>
      </div>
      <div className="heatmap-legend" aria-label="Leyenda de color">
        <span>Mínimo {formatValue(geometry.min)}</span>
        <span className="heatmap-gradient" aria-hidden="true" />
        <span>Máximo {formatValue(geometry.max)}</span>
      </div>
    </figure>
  );
}
