import { useEffect, useState } from "react";

export type FamTermForm = { label: string; kind: string; parameters: string };

export type FamVariableForm = {
  key: string;
  name: string;
  unit: string;
  universeMin: string;
  universeMax: string;
  terms: FamTermForm[];
  defuzzMethod: string;
};

export type FamAntecedentForm = { variable: string; term: string; negated: boolean };

export type FamConsequentForm = {
  variable: string;
  kind: "mamdani" | "constant" | "linear";
  term: string;
  constant: string;
  coefficients: Record<string, string>;
  weight: string;
};

export type FamRuleForm = {
  label: string;
  connector: "and" | "or";
  enabled: boolean;
  antecedents: FamAntecedentForm[];
  consequents: FamConsequentForm[];
};

type Props = {
  inputs: FamVariableForm[];
  outputs: FamVariableForm[];
  rules: FamRuleForm[];
  onChangeRules: (next: FamRuleForm[]) => void;
};

function findMatchingRuleIndex(
  rules: FamRuleForm[],
  rowVar: string,
  rowTerm: string,
  colVar: string,
  colTerm: string,
): number {
  return rules.findIndex((rule) => {
    if (!rule.enabled || rule.connector !== "and" || rule.antecedents.length !== 2) {
      return false;
    }
    const [a, b] = rule.antecedents;
    if (a.negated || b.negated) {
      return false;
    }
    return (
      (a.variable === rowVar &&
        a.term === rowTerm &&
        b.variable === colVar &&
        b.term === colTerm) ||
      (a.variable === colVar &&
        a.term === colTerm &&
        b.variable === rowVar &&
        b.term === rowTerm)
    );
  });
}

export default function FamMatrixEditor({
  inputs,
  outputs,
  rules,
  onChangeRules,
}: Props) {
  const [rowVar, setRowVar] = useState(inputs[0]?.name ?? "");
  const [colVar, setColVar] = useState(inputs[1]?.name ?? inputs[0]?.name ?? "");
  const [outputVar, setOutputVar] = useState(outputs[0]?.name ?? "");

  useEffect(() => {
    if (!inputs.some((item) => item.name === rowVar)) {
      setRowVar(inputs[0]?.name ?? "");
    }
  }, [inputs, rowVar]);

  useEffect(() => {
    if (!inputs.some((item) => item.name === colVar) || colVar === rowVar) {
      const alt = inputs.find((item) => item.name !== rowVar) ?? inputs[1] ?? inputs[0];
      setColVar(alt?.name ?? "");
    }
  }, [colVar, inputs, rowVar]);

  useEffect(() => {
    if (!outputs.some((item) => item.name === outputVar)) {
      setOutputVar(outputs[0]?.name ?? "");
    }
  }, [outputVar, outputs]);

  const rowInput = inputs.find((item) => item.name === rowVar) ?? inputs[0];
  const colInput = inputs.find((item) => item.name === colVar) ?? inputs[1];
  const output = outputs.find((item) => item.name === outputVar) ?? outputs[0];

  if (!rowInput || !colInput || !output || rowInput.name === colInput.name) {
    return (
      <p className="hint">
        Necesitas al menos dos entradas distintas y una salida para editar la matriz FAM 2D.
      </p>
    );
  }

  const totalCells = rowInput.terms.length * colInput.terms.length;
  let filledCells = 0;
  for (const rTerm of rowInput.terms) {
    for (const cTerm of colInput.terms) {
      const idx = findMatchingRuleIndex(
        rules,
        rowInput.name,
        rTerm.label,
        colInput.name,
        cTerm.label,
      );
      if (idx >= 0) {
        const match = rules[idx].consequents.find((cons) => cons.variable === output.name);
        if (match?.term) {
          filledCells += 1;
        }
      }
    }
  }

  function handleCellChange(rowTerm: string, colTerm: string, nextTerm: string) {
    if (!rowInput || !colInput || !output) {
      return;
    }
    const existingIndex = findMatchingRuleIndex(
      rules,
      rowInput.name,
      rowTerm,
      colInput.name,
      colTerm,
    );

    if (!nextTerm) {
      if (existingIndex >= 0) {
        const existing = rules[existingIndex];
        const remainingConsequents = existing.consequents.filter(
          (cons) => cons.variable !== output.name,
        );
        if (remainingConsequents.length === 0) {
          onChangeRules(rules.filter((_, idx) => idx !== existingIndex));
        } else {
          onChangeRules(
            rules.map((rule, idx) =>
              idx === existingIndex
                ? { ...rule, consequents: remainingConsequents }
                : rule,
            ),
          );
        }
      }
      return;
    }

    if (existingIndex >= 0) {
      const existing = rules[existingIndex];
      const hasOutput = existing.consequents.some((cons) => cons.variable === output.name);
      const nextConsequents = hasOutput
        ? existing.consequents.map((cons) =>
            cons.variable === output.name ? { ...cons, term: nextTerm } : cons,
          )
        : [
            ...existing.consequents,
            {
              variable: output.name,
              kind: "mamdani" as const,
              term: nextTerm,
              constant: "0",
              coefficients: {},
              weight: "1",
            },
          ];
      onChangeRules(
        rules.map((rule, idx) =>
          idx === existingIndex ? { ...rule, consequents: nextConsequents } : rule,
        ),
      );
      return;
    }

    onChangeRules([
      ...rules,
      {
        label: `${rowTerm} ∧ ${colTerm} → ${nextTerm}`,
        connector: "and",
        enabled: true,
        antecedents: [
          { variable: rowInput.name, term: rowTerm, negated: false },
          { variable: colInput.name, term: colTerm, negated: false },
        ],
        consequents: [
          {
            variable: output.name,
            kind: "mamdani",
            term: nextTerm,
            constant: "0",
            coefficients: {},
            weight: "1",
          },
        ],
      },
    ]);
  }

  return (
    <div className="fam-editor">
      <div className="fam-controls">
        {inputs.length > 2 ? (
          <>
            <div className="field">
              <label htmlFor="fam-row-input">Entrada en filas</label>
              <select
                id="fam-row-input"
                value={rowInput.name}
                onChange={(event) => setRowVar(event.target.value)}
              >
                {inputs.map((item) => (
                  <option key={item.key} value={item.name}>
                    {item.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="fam-col-input">Entrada en columnas</label>
              <select
                id="fam-col-input"
                value={colInput.name}
                onChange={(event) => setColVar(event.target.value)}
              >
                {inputs
                  .filter((item) => item.name !== rowInput.name)
                  .map((item) => (
                    <option key={item.key} value={item.name}>
                      {item.name}
                    </option>
                  ))}
              </select>
            </div>
          </>
        ) : null}
        {outputs.length > 1 ? (
          <div className="field">
            <label htmlFor="fam-output">Salida objetivo</label>
            <select
              id="fam-output"
              value={output.name}
              onChange={(event) => setOutputVar(event.target.value)}
            >
              {outputs.map((item) => (
                <option key={item.key} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
          </div>
        ) : null}
        <p className="hint fam-coverage">
          Cobertura: <strong>{filledCells} / {totalCells}</strong> celdas con regla ({rowInput.name} × {colInput.name} → {output.name}).
        </p>
      </div>

      <div className="fam-table-wrap">
        <table className="fam-table">
          <caption>
            Matriz FAM 2D: {rowInput.name} (filas) × {colInput.name} (columnas) → {output.name}
          </caption>
          <thead>
            <tr>
              <th scope="col">
                {rowInput.name} \ {colInput.name}
              </th>
              {colInput.terms.map((cTerm) => (
                <th key={cTerm.label} scope="col">
                  {cTerm.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rowInput.terms.map((rTerm) => (
              <tr key={rTerm.label}>
                <th scope="row">{rTerm.label}</th>
                {colInput.terms.map((cTerm) => {
                  const idx = findMatchingRuleIndex(
                    rules,
                    rowInput.name,
                    rTerm.label,
                    colInput.name,
                    cTerm.label,
                  );
                  const matchedTerm =
                    idx >= 0
                      ? (rules[idx].consequents.find(
                          (cons) => cons.variable === output.name,
                        )?.term ?? "")
                      : "";
                  return (
                    <td
                      key={`${rTerm.label}-${cTerm.label}`}
                      className={matchedTerm ? "fam-cell-filled" : undefined}
                    >
                      <select
                        className="fam-select"
                        aria-label={`Si ${rowInput.name} es ${rTerm.label} y ${colInput.name} es ${cTerm.label} entonces ${output.name}`}
                        value={matchedTerm}
                        onChange={(event) =>
                          handleCellChange(rTerm.label, cTerm.label, event.target.value)
                        }
                      >
                        <option value="">—</option>
                        {output.terms.map((oTerm) => (
                          <option key={oTerm.label} value={oTerm.label}>
                            {oTerm.label}
                          </option>
                        ))}
                      </select>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
