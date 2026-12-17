import { useEffect, useRef, useState } from "react";

/**
 * Lleva el foco y la vista al resultado de un cálculo cuando este se actualiza.
 * Si el resultado ya está visible no fuerza un desplazamiento innecesario; con
 * `prefers-reduced-motion` el desplazamiento es instantáneo.
 */
export function useResultFocus<T extends HTMLElement = HTMLDivElement>() {
  const ref = useRef<T | null>(null);
  const [request, setRequest] = useState(0);

  useEffect(() => {
    if (request === 0) {
      return;
    }
    const element = ref.current;
    if (!element) {
      return;
    }
    const viewport = window.innerHeight || document.documentElement.clientHeight;
    const rect = element.getBoundingClientRect();
    if (rect.top < 0 || rect.top > viewport * 0.65) {
      const reduced =
        typeof window.matchMedia === "function" &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      element.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
    }
    element.focus({ preventScroll: true });
  }, [request]);

  return {
    ref,
    focusResult: () => setRequest((value) => value + 1),
  };
}
