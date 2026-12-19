import { useState } from "react";
import type { EvaluationResponse, RuleTrace } from "../api";
import SimplePlot from "./SimplePlot";

type Props = {
  evaluation: EvaluationResponse;
};

function sampledIndices(length: number, count = 8): number[] {
  if (length <= 0) {
    return [];
  }
  const indices = new Set<number>();
  for (let step = 0; step < count; step += 1) {
    indices.add(Math.round((step * (length - 1)) / Math.max(count - 1, 1)));
  }
  return [...indices].sort((first, second) => first - second);
}

function summarizeRule(rule: RuleTrace): string {
  const ant = rule.antecedents
    .map((item) => `${item.negated ? "no " : ""}${item.variable}=${item.term}`)
    .join(" · ");
  const cons = rule.consequents
    .map((item) =>
      item.term
        ? `${item.variable}=${item.term}`
        : `${item.variable}=${
            item.value !== null && item.value !== undefined && Number.isFinite(item.value)
              ? item.value.toFixed(3)
              : "?"
          }`,
    )
    .join(", ");
  if (!ant && !cons) {
    return rule.label ?? `Regla ${rule.rule_index + 1}`;
  }
  return `SI ${ant || "—"} → ${cons || "—"}`;
}

export default function RuleViewer({ evaluation }: Props) {
  const aggregates = evaluation.trace?.output_aggregates ?? [];
  const rules = evaluation.trace?.rules ?? [];
  const [onlyActive, setOnlyActive] = useState(rules.length > 12);

  if (aggregates.length === 0 && rules.length === 0) {
    return null;
  }

  const activeCount = rules.filter((rule) => rule.firing_strength > 0).length;
  const visibleRules = onlyActive ? rules.filter((rule) => rule.firing_strength > 0) : rules;

  return (
    <div className="rule-viewer" role="region" aria-label="Visor gráfico de reglas">
      {aggregates.length > 0 ? (
        <div className="rule-viewer-aggregates">
          {aggregates.map((agg) => (
            <SimplePlot
              key={agg.variable}
              title={`Curva agregada · ${agg.variable} (${agg.defuzz_method})`}
              description={`Agregación difusa y valor defuzzificado para ${agg.variable}: ${agg.crisp_value.toFixed(4)}.`}
              xValues={agg.x_values}
              xLabel={agg.variable}
              yLabel="Membresía μ"
              compact
              plotHeight={190}
              yMin={0}
              yMax={1.05}
              series={[
                {
                  label: "Agregado μ",
                  values: agg.aggregated,
                  color: "var(--plot-series-1)",
                },
              ]}
              verticalMarkers={[
                {
                  value: agg.crisp_value,
                  label: `${agg.defuzz_method} = ${agg.crisp_value.toFixed(4)}`,
                  color: "var(--color-accent-alt)",
                },
              ]}
              tableCaption={`Puntos muestreados de la curva agregada de ${agg.variable}`}
              tableHeaders={[agg.variable, "Membresía μ"]}
              tableRows={sampledIndices(agg.x_values.length, 8).map((index) => [
                agg.x_values[index].toFixed(4),
                agg.aggregated[index].toFixed(4),
              ])}
            />
          ))}
        </div>
      ) : null}

      {rules.length > 0 ? (
        <div className="rule-viewer-rules">
          <div className="rule-viewer-head">
            <h4>
              Disparo de reglas ({activeCount} de {rules.length} activadas)
            </h4>
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={onlyActive}
                onChange={(event) => setOnlyActive(event.target.checked)}
              />{" "}
              Solo reglas activadas
            </label>
          </div>

          {visibleRules.length === 0 ? (
            <p className="hint">Ninguna regla se activó con las entradas actuales.</p>
          ) : (
            <ul className="rule-viewer-list">
              {visibleRules.map((rule) => {
                const percent = Math.max(0, Math.min(100, rule.firing_strength * 100));
                const isActive = rule.firing_strength > 0;
                return (
                  <li
                    key={rule.rule_index}
                    className={`rule-bar-row${isActive ? " rule-bar-active" : ""}`}
                  >
                    <div className="rule-bar-label">
                      <strong>
                        R{rule.rule_index + 1}
                        {rule.label ? ` · ${rule.label}` : ""}
                      </strong>
                      <span className="rule-bar-summary">{summarizeRule(rule)}</span>
                    </div>
                    <div
                      className="rule-bar-track"
                      role="meter"
                      aria-label={`Activación regla ${rule.rule_index + 1}`}
                      aria-valuemin={0}
                      aria-valuemax={1}
                      aria-valuenow={Number(rule.firing_strength.toFixed(3))}
                    >
                      <span
                        className="rule-bar-fill"
                        style={{ inlineSize: `${percent}%` }}
                      />
                    </div>
                    <span className="rule-bar-value mono-cell">
                      {rule.firing_strength.toFixed(3)}
                    </span>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}
