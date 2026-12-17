import { useEffect, useMemo, useState } from "react";
import { ApiError, api, type MembershipPreviewResponse } from "../api";
import { LoadingState } from "./Feedback";
import SimplePlot, { type PlotSeries } from "./SimplePlot";

const MEMBERSHIP_COLORS = [
  "#1f5f99",
  "#8a4b08",
  "#2f7d32",
  "#8e3b8e",
  "#0f766e",
  "#b91c1c",
  "#4338ca",
  "#a16207",
  "#475569",
  "#9333ea",
];

type TermInput = { label: string; kind: string; parameters: string };
type PreviewRequest = {
  universe_min: number;
  universe_max: number;
  points: number;
  terms: { label: string; kind: string; parameters: number[] }[];
};

type ParsedPreview = { request?: PreviewRequest; hint?: string };

type Props = {
  variableName: string;
  unit: string;
  universeMin: string;
  universeMax: string;
  terms: TermInput[];
};

function parseNumbers(value: string): number[] | null {
  const parts = value
    .split(/[,\s]+/)
    .map((item) => item.trim())
    .filter(Boolean);
  if (parts.length === 0) {
    return null;
  }
  const numbers = parts.map(Number);
  if (numbers.some((item) => !Number.isFinite(item))) {
    return null;
  }
  return numbers;
}

function sampledIndices(length: number, count = 6): number[] {
  if (length <= 0) {
    return [];
  }
  const indices = new Set<number>();
  for (let step = 0; step < count; step += 1) {
    indices.add(Math.round((step * (length - 1)) / Math.max(count - 1, 1)));
  }
  return [...indices].sort((first, second) => first - second);
}

function formatValue(value: number): string {
  return Number(value.toFixed(4)).toString();
}

export default function MembershipPreview({
  variableName,
  unit,
  universeMin,
  universeMax,
  terms,
}: Props) {
  const [preview, setPreview] = useState<MembershipPreviewResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const parsed = useMemo<ParsedPreview>(() => {
    if (!universeMin.trim() || !universeMax.trim()) {
      return {
        hint: "Define el universo de la variable para ver las curvas de pertenencia.",
      };
    }
    const min = Number(universeMin);
    const max = Number(universeMax);
    if (!Number.isFinite(min) || !Number.isFinite(max) || min >= max) {
      return {
        hint: "El universo debe ser numérico y tener mínimo menor que máximo.",
      };
    }
    if (terms.length === 0) {
      return { hint: "Añade al menos un término para ver sus curvas de pertenencia." };
    }
    const parsedTerms: PreviewRequest["terms"] = [];
    for (let index = 0; index < terms.length; index += 1) {
      const term = terms[index];
      const parameters = parseNumbers(term.parameters);
      if (!term.label.trim() || !term.kind || parameters === null) {
        return {
          hint: "Completa la etiqueta y los parámetros numéricos de cada término para ver la vista previa.",
        };
      }
      parsedTerms.push({
        label: term.label.trim(),
        kind: term.kind,
        parameters,
      });
    }
    const request: PreviewRequest = {
      universe_min: min,
      universe_max: max,
      points: 121,
      terms: parsedTerms,
    };
    return { request };
  }, [terms, universeMax, universeMin]);

  const payloadKey = parsed.request ? JSON.stringify(parsed.request) : "";

  useEffect(() => {
    if (!payloadKey) {
      setLoading(false);
      setError(null);
      setPreview(null);
      return;
    }
    const body = JSON.parse(payloadKey) as PreviewRequest;
    let active = true;
    setLoading(true);
    setError(null);
    const timer = window.setTimeout(() => {
      void api
        .previewMembership(body)
        .then((result) => {
          if (active) {
            setPreview(result);
            setError(null);
          }
        })
        .catch((caught) => {
          if (active) {
            setPreview(null);
            setError(
              caught instanceof ApiError || caught instanceof Error
                ? caught.message
                : "No se pudo actualizar la vista previa de pertenencia.",
            );
          }
        })
        .finally(() => {
          if (active) {
            setLoading(false);
          }
        });
    }, 300);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [payloadKey]);

  const tableRows = useMemo(() => {
    if (!preview) {
      return [];
    }
    return sampledIndices(preview.x_values.length, 6).map((index) => [
      formatValue(preview.x_values[index]),
      ...preview.terms.map((term) => formatValue(term.values[index] ?? 0)),
    ]);
  }, [preview]);

  if (!parsed.request) {
    return (
      <div className="membership-preview">
        <p className="hint">{parsed.hint}</p>
      </div>
    );
  }

  const series: PlotSeries[] = preview
    ? preview.terms.map((term, index) => ({
        label: term.label,
        values: term.values,
        color: MEMBERSHIP_COLORS[index % MEMBERSHIP_COLORS.length],
        dashed: index >= MEMBERSHIP_COLORS.length,
      }))
    : [];

  return (
    <div className="membership-preview">
      {loading && <LoadingState label="Actualizando curvas de pertenencia…" compact />}
      {error && (
        <p className="hint" role="status">
          {error}
        </p>
      )}
      {preview && (
        <SimplePlot
          title={`Funciones de membresía · ${variableName || "variable"}`}
          description={`Grado de pertenencia de cada término de ${variableName || "la variable"} a lo largo de su universo.`}
          xValues={preview.x_values}
          xLabel={`${variableName || "Variable"}${unit ? ` (${unit})` : ""}`}
          yLabel="Grado de pertenencia"
          yMin={0}
          yMax={1}
          series={series}
          tableCaption={`Muestras de pertenencia de los términos de ${variableName || "la variable"}`}
          tableHeaders={["Universo", ...preview.terms.map((term) => term.label)]}
          tableRows={tableRows}
        />
      )}
    </div>
  );
}
