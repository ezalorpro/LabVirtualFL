import { useId, useMemo } from "react";
import type { RootLocusResponse } from "../api";

type Props = {
  result: RootLocusResponse;
};

const WIDTH = 640;
const HEIGHT = 340;
const MARGINS = { left: 58, right: 20, top: 20, bottom: 48 };

function formatNumber(value: number, digits = 4): string {
  return Number(value.toPrecision(digits)).toString();
}

function formatComplex(pair: { real: number; imag: number }): string {
  if (Math.abs(pair.imag) < 1e-9) {
    return formatNumber(pair.real);
  }
  const sign = pair.imag >= 0 ? "+" : "−";
  return `${formatNumber(pair.real)} ${sign} j${formatNumber(Math.abs(pair.imag))}`;
}

export default function RootLocusPlot({ result }: Props) {
  const titleId = useId();
  const isDiscrete = result.time_domain === "discrete";

  const geometry = useMemo(() => {
    const allRoots = result.roots.flat();
    const allZeros = result.zeros ?? [];
    const combined = allRoots.concat(allZeros);
    const realValues = combined.map((pair) => pair.real).concat(isDiscrete ? [-1, 0, 1] : [0]);
    const imagValues = combined.map((pair) => pair.imag).concat(isDiscrete ? [-1, 0, 1] : [0]);
    let realMin = Math.min(...realValues);
    let realMax = Math.max(...realValues);
    let imagMax = Math.max(...imagValues, Math.abs(Math.min(...imagValues)));
    if (realMin === realMax) {
      realMin -= 1;
      realMax += 1;
    }
    if (imagMax === 0) {
      imagMax = 1;
    }
    const realPad = (realMax - realMin) * 0.08;
    const imagPad = imagMax * 0.1;
    realMin -= realPad;
    realMax += realPad;
    imagMax += imagPad;
    const innerWidth = WIDTH - MARGINS.left - MARGINS.right;
    const innerHeight = HEIGHT - MARGINS.top - MARGINS.bottom;
    const projectX = (real: number) =>
      MARGINS.left + ((real - realMin) / (realMax - realMin)) * innerWidth;
    const projectY = (imag: number) =>
      MARGINS.top + ((imagMax - imag) / (2 * imagMax)) * innerHeight;
    const unitRx = (1 / (realMax - realMin)) * innerWidth;
    const unitRy = (1 / (2 * imagMax)) * innerHeight;
    return { realMin, realMax, imagMax, projectX, projectY, unitRx, unitRy, innerWidth, innerHeight };
  }, [isDiscrete, result.roots, result.zeros]);

  const tableRows = useMemo(() => {
    const total = result.gains.length;
    if (total === 0) {
      return [];
    }
    const indices = [...new Set([0, Math.floor(total / 4), Math.floor(total / 2), total - 1])];
    return indices.map((index) => [
      formatNumber(result.gains[index], 5),
      result.roots[index].map(formatComplex).join(", "),
    ]);
  }, [result]);

  return (
    <figure className="plot">
      <div className="plot-header">
        <figcaption>
          Lugar de las raíces ({isDiscrete ? "plano z" : "plano s"})
        </figcaption>
      </div>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-labelledby={titleId}
        className="plot-svg"
      >
        <title id={titleId}>Lugar de las raíces en el plano complejo</title>
        <desc>
          Raíces en lazo cerrado para un barrido de ganancia proporcional. Las cruces (×)
          marcan los polos en lazo abierto, los círculos huecos los ceros en lazo abierto
          y los puntos las raíces en lazo cerrado con ganancia mayor que cero; las líneas
          siguen las ramas, los rombos marcan puntos de bifurcación
          {isDiscrete ? " y el círculo punteado representa el círculo unitario |z| = 1." : "."}
        </desc>
        <rect
          x={MARGINS.left}
          y={MARGINS.top}
          width={geometry.innerWidth}
          height={geometry.innerHeight}
          className="plot-bg"
        />
        <line
          x1={MARGINS.left}
          y1={geometry.projectY(0)}
          x2={WIDTH - MARGINS.right}
          y2={geometry.projectY(0)}
          className="plot-grid"
        />
        <line
          x1={geometry.projectX(0)}
          y1={MARGINS.top}
          x2={geometry.projectX(0)}
          y2={HEIGHT - MARGINS.bottom}
          className="plot-grid"
        />
        {isDiscrete ? (
          <ellipse
            cx={geometry.projectX(0)}
            cy={geometry.projectY(0)}
            rx={geometry.unitRx}
            ry={geometry.unitRy}
            fill="none"
            stroke="var(--color-accent-alt)"
            strokeWidth={1.3}
            strokeDasharray="5 4"
          />
        ) : null}
        <line
          x1={MARGINS.left}
          y1={HEIGHT - MARGINS.bottom}
          x2={WIDTH - MARGINS.right}
          y2={HEIGHT - MARGINS.bottom}
          className="plot-axis"
        />
        <line
          x1={MARGINS.left}
          y1={MARGINS.top}
          x2={MARGINS.left}
          y2={HEIGHT - MARGINS.bottom}
          className="plot-axis"
        />
        <text
          x={MARGINS.left + geometry.innerWidth / 2}
          y={HEIGHT - 12}
          textAnchor="middle"
          className="plot-label"
        >
          Parte real
        </text>
        <text
          x={14}
          y={MARGINS.top + geometry.innerHeight / 2}
          textAnchor="middle"
          transform={`rotate(-90 14 ${MARGINS.top + geometry.innerHeight / 2})`}
          className="plot-label"
        >
          Parte imaginaria
        </text>
        <text
          x={MARGINS.left}
          y={HEIGHT - MARGINS.bottom + 18}
          textAnchor="middle"
          className="plot-tick"
        >
          {formatNumber(geometry.realMin, 3)}
        </text>
        <text
          x={WIDTH - MARGINS.right}
          y={HEIGHT - MARGINS.bottom + 18}
          textAnchor="middle"
          className="plot-tick"
        >
          {formatNumber(geometry.realMax, 3)}
        </text>
        <text
          x={MARGINS.left - 8}
          y={MARGINS.top + 6}
          textAnchor="end"
          className="plot-tick"
        >
          +j{formatNumber(geometry.imagMax, 3)}
        </text>
        <text
          x={MARGINS.left - 8}
          y={HEIGHT - MARGINS.bottom - 2}
          textAnchor="end"
          className="plot-tick"
        >
          −j{formatNumber(geometry.imagMax, 3)}
        </text>
        {(result.branches ?? []).map((branch, branchIndex) => (
          <polyline
            key={`branch-${branchIndex}`}
            points={branch
              .map(
                (pair) =>
                  `${geometry.projectX(pair.real)},${geometry.projectY(pair.imag)}`,
              )
              .join(" ")}
            fill="none"
            stroke="var(--plot-series-2)"
            strokeWidth={1.6}
          />
        ))}
        {result.roots.map((set, gainIndex) =>
          set.map((pair, rootIndex) => {
            const x = geometry.projectX(pair.real);
            const y = geometry.projectY(pair.imag);
            if (gainIndex === 0) {
              return (
                <g
                  key={`root-${gainIndex}-${rootIndex}`}
                  stroke="var(--plot-series-1)"
                  strokeWidth={2.2}
                >
                  <line x1={x - 5} y1={y - 5} x2={x + 5} y2={y + 5} />
                  <line x1={x - 5} y1={y + 5} x2={x + 5} y2={y - 5} />
                </g>
              );
            }
            return (
              <circle
                key={`root-${gainIndex}-${rootIndex}`}
                cx={x}
                cy={y}
                r={1.8}
                fill="var(--plot-series-2)"
              />
            );
          }),
        )}
        {(result.zeros ?? []).map((pair, index) => (
          <circle
            key={`zero-${index}`}
            cx={geometry.projectX(pair.real)}
            cy={geometry.projectY(pair.imag)}
            r={5.5}
            fill="var(--plot-bg)"
            stroke="var(--plot-series-1)"
            strokeWidth={2}
          />
        ))}
        {(result.branch_points ?? []).map((point, index) => {
          const x = geometry.projectX(point.root.real);
          const y = geometry.projectY(point.root.imag);
          return (
            <polygon
              key={`break-${index}`}
              points={`${x},${y - 6} ${x + 6},${y} ${x},${y + 6} ${x - 6},${y}`}
              fill="#fbbf24"
              stroke="#78350f"
              strokeWidth={1.2}
            />
          );
        })}
      </svg>
      <ul className="legend" aria-label="Leyenda del lugar de las raíces">
        <li>
          <span className="legend-marker" aria-hidden="true">
            ×
          </span>
          Polos en lazo abierto (K = 0)
        </li>
        {(result.zeros ?? []).length > 0 ? (
          <li>
            <span className="legend-marker" aria-hidden="true">
              ○
            </span>
            Ceros en lazo abierto
          </li>
        ) : null}
        <li>
          <span className="legend-marker" aria-hidden="true">
            ●
          </span>
          Raíces en lazo cerrado (K &gt; 0)
        </li>
        <li>
          <span className="legend-marker" aria-hidden="true">
            ◇
          </span>
          Punto de bifurcación
        </li>
        {isDiscrete ? (
          <li>
            <span className="legend-marker" aria-hidden="true">
              ◌
            </span>
            Círculo unitario (|z| = 1)
          </li>
        ) : null}
      </ul>
      <details>
        <summary>Tabla de datos del lugar de las raíces</summary>
        <div
          className="table-wrap"
          role="region"
          aria-labelledby="root-locus-table-caption"
          tabIndex={0}
        >
          <table>
            <caption id="root-locus-table-caption">
              Raíces en lazo cerrado para ganancias muestreadas
            </caption>
            <thead>
              <tr>
                <th scope="col">Ganancia proporcional</th>
                <th scope="col">Raíces</th>
              </tr>
            </thead>
            <tbody>
              {tableRows.map((row, index) => (
                <tr key={index}>
                  <td>{row[0]}</td>
                  <td>{row[1]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}
