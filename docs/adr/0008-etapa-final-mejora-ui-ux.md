# 0008 · Etapa final de mejora de UI/UX antes de la versión 1.0

- **Estado:** aprobada
- **Fecha:** 2026-12-15
- **Ámbito:** producto, interfaz, planificación

## Contexto

La aplicación ya tiene un flujo operativo completo y una UI inicial con formularios, tablas, gráficas y estados de trabajo. Sin embargo, la interfaz está organizada por bloques funcionales acumulados durante las primeras entregas y todavía no ofrece una experiencia suficientemente agrupada, coherente y agradable para usuarios finales. El usuario pidió explícitamente que la aplicación quede «bonita y agrupada para usuarios» y que eso forme parte del plan, aunque el proyecto siga en una etapa temprana.

La Fase 3 debe seguir incorporando cobertura funcional (análisis clásico completo, sintonización, FIS/JSON, superficies, comparación y esquemas híbridos). Mezclar esa cobertura con un rediseño visual profundo en cada corte aumenta el riesgo de retrabajo y de ocultar regresiones funcionales bajo cambios de presentación.

## Alternativas

1. **Incluir la mejora de UI/UX dentro de la Fase 4 actual (versión 1.0):** evita una etapa nueva, pero diluye la mejora visual entre seguridad, rendimiento, documentación y empaquetado.
2. **Mejorar la UI de forma continua mientras se implementan funciones:** mantiene la interfaz al día, pero no garantiza una revisión global de agrupación, jerarquía, consistencia ni validación con usuarios.
3. **Añadir una etapa final dedicada de mejora de UI/UX después de la cobertura funcional y antes de la versión 1.0:** reserva un bloque explícito para pulido visual, agrupación, accesibilidad, pruebas de uso y consistencia, sin confundirla con nuevas capacidades.

## Decisión

Se aprueba la alternativa 3. El plan incorpora la **Fase 4 · Mejora final de UI/UX** entre la cobertura completa de la Fase 3 y el endurecimiento de la versión 1.0 (que pasa a ser la Fase 5; la evolución pasa a la Fase 6). La nueva etapa:

- no añade capacidades funcionales nuevas fuera del alcance aprobado;
- revisa la arquitectura de información, la agrupación de las áreas del proyecto y la navegación para tareas reales;
- unifica jerarquía visual, tipografía, espaciado, color, estados vacíos/carga/error y patrones de formularios, tablas y gráficas;
- mantiene y profundiza la accesibilidad WCAG 2.2 AA, la navegación por teclado, los textos alternativos y las pruebas automatizadas de interfaz;
- se valida con revisión heurística y, si es posible, sesiones moderadas con usuarios;
- se cierra con criterios de salida propios antes de iniciar el endurecimiento de la versión 1.0.

La accesibilidad básica y el diseño coherente se siguen cuidando en todas las fases; esta etapa no es una excusa para aplazar problemas básicos hasta el final.

## Consecuencias

- La numeración de las fases posteriores cambia: Versión 1.0 es Fase 5 y Evolución es Fase 6.
- La Fase 4 tiene alcance acotado a presentación, agrupación, usabilidad y accesibilidad; no sirve para introducir funcionalidades pendientes de la Fase 3.
- La UI mantiene la regla de no calcular: cualquier cambio de presentación debe consumir la API existente.
- El trabajo de UI/UX de las fases tempranas se conserva; la Fase 4 hace una revisión global y final.
- La fecha de revisión de esta decisión es el cierre de la Fase 3, cuando se conozca la superficie completa de pantallas que habrá que pulir.

## Referencias

- [Plan maestro](../plans/00-plan-maestro.md)
- [Interfaz web](../plans/05-ui-ux-web.md)
- [Pruebas y validación](../plans/06-pruebas-verificacion-matematica.md)
- [ADR 0006 · Alcance completo por fases](./0006-alcance-completo-por-fases.md)
