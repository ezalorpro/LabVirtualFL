import type { Plant } from "../api";
import BlockFlow, { type FlowBlock } from "./BlockFlow";

const SUPERSCRIPTS: Record<string, string> = {
  "0": "⁰",
  "1": "¹",
  "2": "²",
  "3": "³",
  "4": "⁴",
  "5": "⁵",
  "6": "⁶",
  "7": "⁷",
  "8": "⁸",
  "9": "⁹",
};

function superscript(value: number): string {
  return String(value)
    .split("")
    .map((character) => SUPERSCRIPTS[character] ?? character)
    .join("");
}

function formatNumber(value: number): string {
  if (!Number.isFinite(value)) {
    return "—";
  }
  return Number(value.toPrecision(6)).toString().replace("-", "−");
}

export function formatPolynomial(coefficients: number[], variable: string): string {
  const terms: { negative: boolean; text: string }[] = [];
  const count = coefficients.length;
  coefficients.forEach((value, index) => {
    if (!Number.isFinite(value) || Math.abs(value) < 1e-12) {
      return;
    }
    const degree = count - 1 - index;
    const magnitude = Math.abs(value);
    const magnitudeText = formatNumber(magnitude);
    let text: string;
    if (degree === 0) {
      text = magnitudeText;
    } else {
      const variableText = degree === 1 ? variable : `${variable}${superscript(degree)}`;
      text =
        Math.abs(magnitude - 1) < 1e-12 ? variableText : `${magnitudeText}${variableText}`;
    }
    terms.push({ negative: value < 0, text });
  });
  if (terms.length === 0) {
    return "0";
  }
  return terms
    .map((term, index) => {
      if (index === 0) {
        return `${term.negative ? "−" : ""}${term.text}`;
      }
      return ` ${term.negative ? "−" : "+"} ${term.text}`;
    })
    .join("");
}

function MatrixCard({ label, matrix }: { label: string; matrix: number[][] | null }) {
  return (
    <div className="matrix-card">
      <strong>{label}</strong>
      {matrix && matrix.length > 0 ? (
        matrix.map((row, index) => (
          <span key={index} className="matrix-row">
            [{row.map(formatNumber).join(", ")}]
          </span>
        ))
      ) : (
        <span className="matrix-row">—</span>
      )}
    </div>
  );
}

export default function PlantVisual({ plant }: { plant: Plant }) {
  const isDiscrete = plant.time_domain === "discrete";
  const variable = isDiscrete ? "z" : "s";
  const signalIn = isDiscrete ? "u[k]" : "u(t)";
  const signalOut = isDiscrete ? "y[k]" : "y(t)";
  const isStateSpace = plant.representation === "state_space";
  const states = plant.a?.[0]?.length ?? 0;
  const delayActive =
    (isDiscrete && plant.delay_samples > 0) ||
    (!isDiscrete && plant.delay_seconds > 0);
  const delayDetail = isDiscrete
    ? `d = ${plant.delay_samples} muestras`
    : `τ = ${formatNumber(plant.delay_seconds)} s`;

  const blocks: FlowBlock[] = [];
  if (delayActive) {
    blocks.push({
      id: "delay",
      title: "Retardo",
      detail: delayDetail,
      tone: "delay",
    });
  }
  blocks.push({
    id: "plant",
    title: isStateSpace ? "Planta en espacio de estados" : "Planta",
    detail: isStateSpace ? `${states} estado(s)` : `G(${variable})`,
    tone: "plant",
  });

  const description = `Diagrama de bloques: entrada ${signalIn} → ${
    delayActive ? `retardo ${delayDetail} → ` : ""
  }${isStateSpace ? `planta en espacio de estados con ${states} estado(s)` : `planta G(${variable})`} → salida ${signalOut}.`;

  const facts: string[] = [
    isDiscrete ? "Dominio discreto" : "Dominio continuo",
    isStateSpace ? "Espacio de estados" : "Función de transferencia",
  ];
  if (isDiscrete && plant.sample_time !== null) {
    facts.push(`Tiempo de muestreo T = ${formatNumber(plant.sample_time)} s`);
  }
  if (delayActive) {
    facts.push(`Retardo ${delayDetail}`);
  }
  if (isStateSpace) {
    facts.push(`${states} estado(s)`);
  }

  return (
    <div className="plant-visual">
      <BlockFlow
        caption={`Diagrama de bloques · ${plant.name}`}
        description={description}
        inputLabel={signalIn}
        outputLabel={signalOut}
        blocks={blocks}
      />
      <div className="plant-equation">
        {isStateSpace ? (
          <div className="state-space-view">
            <p>
              {isDiscrete
                ? "x[k+1] = A x[k] + B u[k]"
                : "ẋ(t) = A x(t) + B u(t)"}
            </p>
            <p>
              {isDiscrete ? "y[k] = C x[k] + D u[k]" : "y(t) = C x(t) + D u(t)"}
            </p>
          </div>
        ) : (
          <div className="tf-view">
            <span className="tf-prefix">G({variable}) =</span>
            <span className="tf-fraction">
              <span className="tf-num">
                {formatPolynomial(plant.numerator ?? [], variable)}
              </span>
              <span className="tf-den">
                {formatPolynomial(plant.denominator ?? [], variable)}
              </span>
            </span>
          </div>
        )}
      </div>
      <ul className="plant-facts" aria-label="Características de la planta">
        {facts.map((fact) => (
          <li key={fact}>{fact}</li>
        ))}
      </ul>
      {isStateSpace ? (
        <details className="matrix-details">
          <summary>Matrices de la realización</summary>
          <div className="matrix-grid">
            <MatrixCard label="A" matrix={plant.a} />
            <MatrixCard label="B" matrix={plant.b} />
            <MatrixCard label="C" matrix={plant.c} />
            <MatrixCard label="D" matrix={plant.d} />
          </div>
        </details>
      ) : null}
    </div>
  );
}
