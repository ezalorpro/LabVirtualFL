import { useId, useMemo } from "react";
import type { RootLocusResponse } from "../api";

type Props = {
  result: RootLocusResponse;
};

const WIDTH = 640;
const HEIGHT = 340;
const MARGINS = { left: 56, right: 20, top: 20, bottom: 48 };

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
  const geometry = useMemo(() => {
    const allRoots = result.roots.flat();
    const realValues = allRoots.map((pair) => pair.real).concat(0);
    const imagValues = allRoots.map((pair) => pair.imag).concat(0);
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
    return { realMin, realMax, imagMax, projectX, projectY };
  }, [result.roots]);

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
      <figcaption>Lugar de las raíces (muestreo de ganancia proporcional)</figcaption>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-labelledby={titleId}
        className="plot-svg"
      >
        <title id={titleId}>Lugar de las raíces en el plano complejo</title>
        <desc>
          Raíces en lazo cerrado para un barrido de ganancia proporcional. Los cuadros
          marcan los polos en lazo abierto y los círculos las raíces con ganancia mayor
          que cero; las líneas siguen las ramas y los rombos marcan puntos de bifurcación.
        </desc>
        <line
          x1={MARGINS.left}
          y1={geometry.projectY(0)}
          x2={WIDTH - MARGINS.right}
          y2={geometry.projectY(0)}
          stroke="#aab8c6"
        />
        <line
          x1={geometry.projectX(0)}
          y1={MARGINS.top}
          x2={geometry.projectX(0)}
          y2={HEIGHT - MARGINS.bottom}
          stroke="#aab8c6"
        />
        <line
          x1={MARGINS.left}
          y1={HEIGHT - MARGINS.bottom}
          x2={WIDTH - MARGINS.right}
          y2={HEIGHT - MARGINS.bottom}
          stroke="#5c6f82"
        />
        <line
          x1={MARGINS.left}
          y1={MARGINS.top}
          x2={MARGINS.left}
          y2={HEIGHT - MARGINS.bottom}
          stroke="#5c6f82"
        />
        <text x={WIDTH / 2} y={HEIGHT - 12} textAnchor="middle" className="plot-label">
          Parte real
        </text>
        <text
          x={14}
          y={HEIGHT / 2}
          textAnchor="middle"
          transform={`rotate(-90 14 ${HEIGHT / 2})`}
          className="plot-label"
        >
          Parte imaginaria
        </text>
        <text x={MARGINS.left} y={HEIGHT - MARGINS.bottom + 18} textAnchor="middle">
          {formatNumber(geometry.realMin, 3)}
        </text>
        <text
          x={WIDTH - MARGINS.right}
          y={HEIGHT - MARGINS.bottom + 18}
          textAnchor="middle"
        >
          {formatNumber(geometry.realMax, 3)}
        </text>
        <text x={MARGINS.left} y={MARGINS.top + 4} textAnchor="middle">
          +j{formatNumber(geometry.imagMax, 3)}
        </text>
        <text
          x={MARGINS.left}
          y={HEIGHT - MARGINS.bottom - 4}
          textAnchor="middle"
        >
          −j{formatNumber(geometry.imagMax, 3)}
        </text>
        {result.roots.map((set, gainIndex) =>
          set.map((pair, rootIndex) => {
            const x = geometry.projectX(pair.real);
            const y = geometry.projectY(pair.imag);
            if (gainIndex === 0) {
              return (
                <rect
                  key={`root-${gainIndex}-${rootIndex}`}
                  x={x - 4}
                  y={y - 4}
                  width={8}
                  height={8}
                  fill="#1f5f99"
                />
              );
            }
            return (
              <circle
                key={`root-${gainIndex}-${rootIndex}`}
                cx={x}
                cy={y}
                r={2}
                fill="#8a4b08"
              />
            );
          }),
        )}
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
            stroke="#8a4b08"
            strokeWidth={1}
          />
        ))}
        {(result.branch_points ?? []).map((point, index) => {
          const x = geometry.projectX(point.root.real);
          const y = geometry.projectY(point.root.imag);
          return (
            <polygon
              key={`break-${index}`}
              points={`${x},${y - 6} ${x + 6},${y} ${x},${y + 6} ${x - 6},${y}`}
              fill="#f0a202"
              stroke="#7a4a00"
            />
          );
        })}
      </svg>
      <ul className="legend" aria-label="Leyenda del lugar de las raíces">
        <li>
          <span className="legend-marker" aria-hidden="true">
            ■
          </span>
          Polos en lazo abierto (K = 0)
        </li>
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
