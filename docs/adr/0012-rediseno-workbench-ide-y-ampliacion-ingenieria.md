# 0012 · Rediseño Control Workbench IDE con Canvas del Lazo, Drill-Down y ampliaciones de ingeniería

- **Estado:** aprobada (la licencia del proyecto mencionada en `B-03` quedó resuelta por [ADR 0013](0013-licencia-apache-2-0.md); `B-01`/`B-02` siguen abiertos)
- **Fecha:** 2026-12-18
- **Ámbito:** producto, dominio, interfaz, pruebas

## Contexto

Tras el cierre de la mejora incremental de la Fase 4 ([fase4-mejora-ui-ux.md](../fase4-mejora-ui-ux.md)), la evaluación práctica de la interfaz mostró que el diseño web basado en formularios apilados, cabecera permanente y gráficas estáticas limita la ergonomía como herramienta de ingeniería de control (separación entre parámetros y resultados, scroll excesivo y edición de reglas 5×5 como tarjetas verticales).

En paralelo, la auditoría funcional frente a la aplicación legada de la tesis identificó brechas concretas de cálculo y modelado: ausencia de señales de referencia distintas del escalón, perturbaciones de carga y ruido de medición; métricas temporales clásicas incompletas; falta de sintonización Ziegler-Nichols en lazo abierto (FOPDT); ausencia de curvas agregadas en la traza de inferencia Mamdani para construir un visor gráfico de reglas; y dos defectos puntuales (`measured_output` no inyectado en el simulador y etiqueta `yMid` mal posicionada en `SimplePlot.tsx`).

## Alternativas

1. **Mantener la interfaz web incremental con parches puntuales:** bajo esfuerzo inmediato, pero no resuelve el apilamiento vertical ni ofrece un flujo visual centrado en el lazo de control.
2. **Reescribir hacia un canvas libre de nodos y conexiones estilo Simulink puro:** gran potencia visual, pero elevado coste de desarrollo, accesibilidad más frágil y riesgo de sobrepasar el alcance de la versión 1.0.
3. **Evolucionar a un Control Workbench IDE (Opción A1) con Canvas interactivo del lazo y Drill-Down de controladores híbridos (A3), más las ampliaciones de dominio/API:** proporciona ergonomía de estación de trabajo de ingeniería con tema Oscuro IDE por defecto y conmutador a Claro Aula, reutiliza los paneles y contratos REST existentes, y cierra las brechas matemáticas detectadas en el mismo esfuerzo.

## Decisión

Se aprueba la alternativa 3, a ejecutar por cortes incrementales y verificables:

- **Dirección de interfaz:** adoptar la arquitectura **Control Workbench IDE (Opción A1)** —barra superior compacta, activity bar y árbol explorador, pestañas con opción *Split 50/50*, inspector contextual derecho y dock inferior colapsable (Osciloscopio, Comparación y Cola del servidor)— incorporando el **Canvas esquemático interactivo del lazo cerrado** y el **Drill-Down de controladores híbridos (de A3)** para inspeccionar y editar sub-bloques internos.
- **Temas visuales:** **Oscuro IDE** por defecto con conmutador persistido localmente a **Claro Aula**, manteniendo contraste y accesibilidad WCAG 2.2 AA en ambos temas.
- **Ampliaciones de dominio y API:** cerrar en el Corte 1 los dos defectos verificados (`measured_output` y `yMid`), añadir señales (`ramp`, `sine`, `pulse`), perturbaciones de carga y ruido reproducible, métricas clásicas completas de respuesta temporal, sintonización `ziegler_nichols_open_loop` (FOPDT) y curvas agregadas (`output_aggregates`) en la traza de inferencia Mamdani.
- **Límites inalterados:** se mantienen el dominio puro, el cálculo exclusivo en el servidor, la exclusión completa de la consola Jupyter ([ADR 0002](0002-excluir-consola-jupyter.md)), el modo local monousuario ([ADR 0001](0001-producto-local-monousuario.md)) y la separación de motores Mamdani y TSK ([ADR 0004](0004-motores-mamdani-tsk.md)).
- **Material de la tesis (B-01/B-02/B-03):** el autor de la tesis autoriza incorporar ejemplos y corpus comparativo en una etapa posterior; antes de añadir archivos del legado se acordará la selección exacta y la licencia aplicable al proyecto.

Esta decisión amplía y supera el enfoque estrictamente incremental de la [ADR 0008](0008-etapa-final-mejora-ui-ux.md) para la capa visual.

## Consecuencias

- Las vistas web apiladas actuales se sustituyen progresivamente por el shell Workbench IDE manteniendo compatibilidad con la API `/api/v1` y las instantáneas persistidas.
- Los nuevos escenarios de simulación y métricas son retrocompatibles: los campos nuevos son opcionales y los existentes no cambian de nombre.
- Las pruebas automatizadas de backend, tipado estricto, lint y build deben mantenerse en verde en cada corte; las pruebas E2E Playwright/axe se adaptarán junto con el corte del frontend.
- El material del legado no se copia hasta cerrar la selección curada y la licencia del proyecto.

## Referencias

- [ADR 0001 · Producto local monousuario](0001-producto-local-monousuario.md)
- [ADR 0002 · Excluir consola Jupyter](0002-excluir-consola-jupyter.md)
- [ADR 0004 · Motores Mamdani y TSK](0004-motores-mamdani-tsk.md)
- [ADR 0008 · Etapa final de mejora de UI/UX](0008-etapa-final-mejora-ui-ux.md)
- [ADR 0013 · Licencia Apache 2.0](0013-licencia-apache-2-0.md)
- [Fase 4 · Mejora de UI/UX](../fase4-mejora-ui-ux.md)
- [Inventario de pendientes](../inventario-pendientes.md)
