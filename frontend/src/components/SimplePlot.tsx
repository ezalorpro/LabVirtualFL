import { useId, useMemo, type ReactNode } from "react";

export type PlotSeries = {
  label: string;
  values: (number | null)[];
  color: string;
  dashed?: boolean;
  xValues?: number[];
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
  tableCaption: string;
  tableHeaders: string[];
  tableRows: (string | number)[][];
};

const WIDTH = 640;
const HEIGHT = 250;
const PADDING = { left: 56, right: 16, top: 16, bottom: 42 };

function formatTick(value: number): string {
  if (Math.abs(value) >= 1000 || (Math.abs(value) < 0.001 && value !== 0)) {
    return value.toExponential(1);
  }
  return Number(value.toPrecision(4)).toString();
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
  tableCaption,
  tableHeaders,
  tableRows,
}: Props) {
  const geometry = useMemo(() => {
    const usableWidth = WIDTH - PADDING.left - PADDING.right;
    const usableHeight = HEIGHT - PADDING.top - PADDING.bottom;
    const transformedX = xValues.map((value) => (logX ? Math.log10(value) : value));
    const perSeriesX = series.map((item) =>
      (item.xValues ?? xValues).map((value) => (logX ? Math.log10(value) : value)),
    );
    const finiteX = [...transformedX, ...perSeriesX.flat()].filter((value) =>
      Number.isFinite(value),
    );
    const xMin = finiteX.length > 0 ? Math.min(...finiteX) : 0;
    const xMax = finiteX.length > 0 ? Math.max(...finiteX) : 1;
    const finiteY = series.flatMap((item) =>
      item.values.filter((value): value is number => value !== null && Number.isFinite(value)),
    );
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
    const paths = series.map((item, seriesIndex) => {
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
    return {
      xMin,
      xMax,
      yMin,
      yMax,
      projectX,
      projectY,
      paths,
      usableWidth,
      usableHeight,
    };
  }, [fixedYMax, fixedYMin, logX, series, xValues]);

  const titleId = useId();
  const yMid = (geometry.yMin + geometry.yMax) / 2;

  let content: ReactNode = null;
  if (geometry.paths.length > 0) {
    content = (
      <>
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-labelledby={titleId}
          className="plot-svg"
        >
          <title id={titleId}>{title}</title>
          <desc>{description}</desc>
          {[geometry.yMin, yMid, geometry.yMax].map((value, index) => (
            <line
              key={`grid-${index}`}
              x1={PADDING.left}
              y1={geometry.projectY(value)}
              x2={WIDTH - PADDING.right}
              y2={geometry.projectY(value)}
              className="plot-grid"
            />
          ))}
          <line
            x1={PADDING.left}
            y1={HEIGHT - PADDING.bottom}
            x2={WIDTH - PADDING.right}
            y2={HEIGHT - PADDING.bottom}
            stroke="#5c6f82"
          />
          <line
            x1={PADDING.left}
            y1={PADDING.top}
            x2={PADDING.left}
            y2={HEIGHT - PADDING.bottom}
            stroke="#5c6f82"
          />
          <text x={WIDTH / 2} y={HEIGHT - 8} textAnchor="middle" className="plot-label">
            {xLabel}
          </text>
          <text
            x={14}
            y={HEIGHT / 2}
            textAnchor="middle"
            transform={`rotate(-90 14 ${HEIGHT / 2})`}
            className="plot-label"
          >
            {yLabel}
          </text>
          <text
            x={PADDING.left}
            y={HEIGHT - PADDING.bottom + 18}
            textAnchor="middle"
            className="plot-tick"
          >
            {formatTick(logX ? 10 ** geometry.xMin : geometry.xMin)}
          </text>
          <text
            x={WIDTH - PADDING.right}
            y={HEIGHT - PADDING.bottom + 18}
            textAnchor="middle"
            className="plot-tick"
          >
            {formatTick(logX ? 10 ** geometry.xMax : geometry.xMax)}
          </text>
          <text
            x={PADDING.left}
            y={PADDING.top - 4}
            textAnchor="middle"
            className="plot-tick"
          >
            {formatTick(geometry.yMax)}
          </text>
          <text
            x={PADDING.left}
            y={HEIGHT - PADDING.bottom}
            textAnchor="end"
            dy="0.35em"
            className="plot-tick"
          >
            {formatTick(geometry.yMin)}
          </text>
          <text
            x={PADDING.left}
            y={HEIGHT - PADDING.bottom}
            textAnchor="end"
            dy="-0.5em"
            className="plot-tick"
          >
            {formatTick(yMid)}
          </text>
          {series.map((item, index) => (
            <path
              key={`${item.label}-${index}`}
              d={geometry.paths[index] ?? ""}
              fill="none"
              stroke={item.color}
              strokeWidth={2}
              strokeDasharray={item.dashed ? "7 5" : undefined}
            />
          ))}
        </svg>
        <ul className="legend" aria-label="Leyenda de la gráfica">
          {series.map((item, index) => (
            <li key={`${item.label}-${index}`}>
              <span
                className="legend-swatch"
                style={{
                  borderColor: item.color,
                  borderTopStyle: item.dashed ? "dashed" : "solid",
                }}
                aria-hidden="true"
              />
              {item.label}
            </li>
          ))}
        </ul>
      </>
    );
  }
  return (
    <figure className="plot">
      <figcaption>{title}</figcaption>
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
