import { useCallback, useEffect, useState } from "react";

export type WorkbenchTheme = "dark" | "light";

const STORAGE_KEY = "labvirtual-theme";

function readInitialTheme(): WorkbenchTheme {
  if (typeof window === "undefined") {
    return "dark";
  }
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored === "light" || stored === "dark") {
      return stored;
    }
  } catch {
    // Si el almacenamiento no está disponible, se usa Oscuro IDE por defecto.
  }
  return "dark";
}

export function useWorkbenchTheme(): {
  theme: WorkbenchTheme;
  toggleTheme: () => void;
  setTheme: (next: WorkbenchTheme) => void;
} {
  const [theme, setThemeState] = useState<WorkbenchTheme>(readInitialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem(STORAGE_KEY, theme);
    } catch {
      // Ignora restricciones de almacenamiento local.
    }
  }, [theme]);

  const setTheme = useCallback((next: WorkbenchTheme) => {
    setThemeState(next);
  }, []);

  const toggleTheme = useCallback(() => {
    setThemeState((current) => (current === "dark" ? "light" : "dark"));
  }, []);

  return { theme, toggleTheme, setTheme };
}
