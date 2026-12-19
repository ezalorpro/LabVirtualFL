export type SectionId =
  | "resumen"
  | "lazo"
  | "plantas"
  | "sistemas"
  | "controladores"
  | "simulaciones"
  | "comparacion"
  | "clasicas"
  | "ejemplos";

export type NavSection = {
  id: SectionId;
  label: string;
  group: "project" | "support";
};

export const NAV_SECTIONS: NavSection[] = [
  { id: "resumen", label: "Resumen", group: "project" },
  { id: "lazo", label: "Canvas del Lazo", group: "project" },
  { id: "plantas", label: "Plantas", group: "project" },
  { id: "sistemas", label: "Sistemas difusos", group: "project" },
  { id: "controladores", label: "Controladores", group: "project" },
  { id: "simulaciones", label: "Simulaciones", group: "project" },
  { id: "comparacion", label: "Comparación", group: "project" },
  { id: "clasicas", label: "Herramientas clásicas", group: "project" },
  { id: "ejemplos", label: "Ejemplos", group: "support" },
];

export function isSectionId(value: string): value is SectionId {
  return NAV_SECTIONS.some((section) => section.id === value);
}
