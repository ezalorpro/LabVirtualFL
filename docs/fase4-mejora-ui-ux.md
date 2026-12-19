# Fase 4 · Mejora de UI/UX

- **Estado:** cerrada el 2026-12-17, con revisión heurística y verificación automatizada; queda pendiente la validación con personas usuarias reales y lector de pantalla.
- **Marco:** [ADR 0008](adr/0008-etapa-final-mejora-ui-ux.md) y [plan de UI/UX](plans/05-ui-ux-web.md).
- **Alcance:** presentación, agrupación, navegación, estados, accesibilidad y usabilidad. No se modificaron dominio, cálculos, API, persistencia ni capacidades funcionales.

## Decisión: mejora incremental

Se eligió una **mejora incremental** y no un refactor completo. La UI existente ya era una SPA React 18 + TypeScript + Vite con un único archivo de estilos, componentes funcionales conectados a la API y pruebas Playwright/axe; la deuda principal era de agrupación y sistema visual, no de arquitectura de componentes. Reescribir los paneles habría multiplicado el riesgo de regresiones en formularios densos y en los flujos ya cubiertos por la Fase 3.

Supuestos de partida:

- El framework y el sistema de estilos se mantienen: React 18, TypeScript, Vite y CSS propio; no se añadieron dependencias.
- Los cálculos siguen siendo responsabilidad exclusiva del servidor; la UI solo presenta y envía datos.
- Los componentes existentes conservan su lógica, sus `id` de formularios y sus contratos con la API.
- Los paneles se mantienen montados y se ocultan con el atributo `hidden` al cambiar de sección, para no perder borradores ni estado local.
- La terminología visible se mantiene en español y conserva los términos del dominio ya usados (`Mamdani`, `TSK`, `FOPDT`, `PID`, etc.).

## Diagnóstico inicial

- Todos los paneles se apilaban en una única página larga sin navegación entre flujos.
- No había enlace para saltar al contenido, ni separación entre el contexto del proyecto y las áreas de trabajo.
- La hoja de estilos cubría lo mínimo: sin tokens, sin estados de hover/activo, foco con un color de bajo contraste sobre fondos claros y sin preferencia de movimiento reducido.
- Faltaban estados de carga y vacío consistentes en proyectos, datos del proyecto, catálogo de ejemplos, historial de simulaciones, detalle de simulación y análisis guardados.
- El detalle de una simulación mostraba métricas y muestras, pero no una gráfica de la respuesta; las reglas y variables del editor difuso quedaban comprimidas en una columna estrecha.
- Las pruebas axe solo auditaban la pantalla principal en un estado vacío.

## Qué cambió

### Navegación y agrupación

- Cabecera con identidad visual, título, propósito y características del entorno local.
- Enlace **Saltar al contenido principal** como primer elemento enfocable.
- Barra de proyecto con selector, descripción y formulario de alta agrupados.
- Navegación lateral por secciones del proyecto: **Resumen, Plantas, Sistemas difusos, Controladores, Simulaciones, Comparación y Herramientas clásicas**, más **Ejemplos** en el grupo de apoyo.
- Sección **Resumen** con estado del proyecto, siguiente paso sugerido y accesos directos a los seis flujos principales.
- Enlaces profundos por hash (`#plantas`, `#sistemas`, `#comparacion`, …) para compartir o retomar una sección dentro de la instalación local.
- Contadores visibles por sección y estado activo con `aria-current="page"`.

### Sistema visual

- Tokens de color, tipografía, espaciado, radios, sombras y foco en `frontend/src/styles.css`.
- Paleta azul petróleo, tinta y ámbar orientada a paneles técnicos, con texto de alto contraste y cifras tabulares en tablas y métricas.
- Jerarquía tipográfica consistente (`eyebrow`, `h1`–`h4`, etiquetas, texto auxiliar, datos monoespaciados en bloques de código y trazas).
- Agrupación visual de formularios y resultados en subpaneles; formularios de dos columnas en escritorio y una columna en pantallas estrechas.
- Tablas con cabecera fija, filas alternas, hover, caption y desplazamiento local; en contenedores estrechos se convierten en tarjetas con etiquetas.
- Tarjetas de resultados, gráficas con rejilla y tipografía más legible, mapas de calor con borde y leyenda agrupada, y estados en formato de insignia con texto además del color.
- Iconografía mínima mediante SVG propio (marca de la aplicación), sin fuentes ni librerías externas.

### Estados e interacción

- Estados de carga con indicador textual y animación discreta: carga de proyectos, carga de datos del proyecto, catálogo de ejemplos, detalle de simulación, análisis guardados, edición de sistema difuso y evaluación de inferencia.
- Estados vacíos explícitos en plantas, sistemas difusos, controladores, historial de simulaciones, detalle sin selección, comparación sin ejecuciones suficientes, análisis guardados y catálogo de ejemplos.
- Estados de error con `role="alert"`; el error global de carga ofrece reintento.
- Hover, foco visible y activo consistentes en botones, enlaces, inputs, selectores, áreas de texto, navegación y resúmenes de `details`; foco de teclado con anillo de 3 px y compensación de contraste.
- Animación sutil de entrada de paneles y del indicador de carga; con `prefers-reduced-motion: reduce` se desactivan animaciones, transiciones y desplazamiento suave.
- El detalle de simulación muestra una gráfica temporal con referencia, salida y control aplicado, además de métricas, artefactos y tabla de muestras.
- Los controles de formulario usan etiquetas focales consistentes, ayudas contextuales (`aria-describedby`) y botones primarios para las acciones de envío.

### Accesibilidad

- HTML semántico: `header`, `main`, `nav`, `section` con `aria-labelledby`, `article`/listas y encabezados jerárquicos.
- Nombres accesibles más precisos en botones de edición y de simulación.
- Insignias de estado con etiqueta en español y código de estado visible, sin depender solo del color.
- Foco visible y operable por teclado en flujos principales; enlace de salto y foco programático al contenido.
- Gráficas con `role="img"`, título, descripción, leyenda y tabla alternativa; el mapa de calor conserva su tabla equivalente.
- Se corrigieron espacios de nombres duplicados en títulos SVG mediante `useId` de React.
- Contraste de controles y texto revisado: bordes de controles más oscuros, foco azul oscuro con separación y textos auxiliares sobre fondo claro.

### Pruebas de UI

- `frontend/tests/e2e/features.spec.ts`: se adaptó el flujo existente a la navegación por secciones y se comprobó que el estado de carga del detalle desaparece.
- `frontend/tests/e2e/ui.spec.ts` (nuevo): navegación por secciones, accesos del resumen, actualización de hash, enlace profundo, foco visible por teclado, enlace de salto, `prefers-reduced-motion` y estados de carga simulados con rutas retardadas.
- `frontend/tests/e2e/accessibility.spec.ts`: la auditoría axe se ejecuta en las ocho secciones y en una vista con resultado de Bode (gráficas, tablas y acciones), manteniendo el filtro de violaciones moderadas, graves y críticas.
- `scripts/test-ui.sh`: la espera del frontend comprueba también que Vite sirva `src/main.tsx` y `src/App.tsx`, reduciendo la carrera de arranque que podía dejar la primera prueba esperando el montaje de React.

### Ampliación posterior (2026-12-17): edición de plantas y visualización

Tras probar la Fase 4 se detectó que la API ya permitía actualizar plantas (`PATCH /api/v1/plants/{id}`) pero la UI no exponía la edición, y que la interfaz seguía siendo demasiado numérica. Se añadió:

- **Edición de plantas:** botones «Ver» y «Editar» por planta; el formulario se carga con la definición existente (incluida la descripción), actualiza con la API existente, permite cancelar y muestra el estado de guardado. La lista presenta las funciones de transferencia de forma legible (`G(s) = 1 / (s + 1)`).
- **Vista de la planta:** diagrama de bloques con entrada/salida y retardo, ecuación de transferencia como fracción tipográfica o ecuaciones de espacio de estados con matrices desplegables, características resumidas y **respuesta al escalón** calculada por el servidor mediante el análisis clásico existente, con horizonte y paso ajustables y tabla alternativa.
- **Diagramas de control:** `BlockFlow` reutilizable para el diagrama de bloques de plantas, la composición actual del controlador (PID, difuso o híbrido) y el lazo de control de la simulación (referencia → controlador → actuador opcional → planta → salida, con realimentación y sensor opcional).
- **Curvas de funciones de membresía:** nuevo endpoint de solo lectura `POST /api/v1/fuzzy/membership-preview` que muestrea términos con las funciones de membresía del dominio (`membership_array`) para que el cliente no reimplemente fórmulas. El editor difuso muestra curvas 0–1 por variable, con leyenda, tabla equivalente y validación mientras se edita; el muestreo se hace con un pequeño retardo para no lanzar una petición por pulsación.
- **Resultados sin desplazamiento manual:** «Herramientas clásicas» muestra un solo resultado activo con un selector de resultados disponibles (evita apilar Bode, márgenes, raíces, escalón, etc.) y enfoca/desplaza automáticamente el resultado recién calculado mediante el hook reutilizable `useResultFocus`. El mismo enfoque se aplica a los resultados de superficie, evaluación, importación/exportación difusa, comparación y detalle de simulación; respeta `prefers-reduced-motion` y no desplaza si el resultado ya está visible.
- **Superficie 3D y solucionador configurable:** la respuesta de un sistema difuso de dos entradas se visualiza como superficie 3D interactiva (`SurfacePlot3D`, `<canvas>` propio, giro/inclinación con puntero, teclado o deslizadores, vistas predefinidas y leyenda) con conmutador a mapa de calor y tabla equivalente; la simulación expone el método de solucionador continuo (RK45, RK23, DOP853, Radau, BDF, LSODA) y tolerancias/paso máximo. Ver la comparativa funcional en [docs/revision-funcionalidades-legado.md](revision-funcionalidades-legado.md).
- **Estabilidad de pruebas:** `frontend/vite.config.ts` precalienta los módulos de entrada y optimiza dependencias; `frontend/tests/e2e/helpers.ts` abre la aplicación y reintenta una recarga si el primer montaje en frío tarda. `accessibility.spec.ts` audita también la vista de planta con diagrama y respuesta al escalón.
- **Verificación de la ampliación:** `./scripts/quality.sh` con **279 pruebas de backend** en el cierre de la Fase 4 (luego ampliadas a **301 pruebas de backend** con ADR 0012 y revisiones) y `pnpm build`; `./scripts/test-ui.sh` con **10 pruebas E2E superadas** en ese cierre (**15 pruebas E2E** vigentes).

## Archivos principales

- `frontend/src/App.tsx`, `frontend/src/navigation.ts`, `frontend/vite.config.ts`
- `frontend/src/styles.css`
- `frontend/src/components/Feedback.tsx`, `ProjectOverview.tsx`
- `frontend/src/components/ProjectBar.tsx`, `ExamplesPanel.tsx`, `PlantsPanel.tsx`, `FuzzySystemsPanel.tsx`, `ControllersPanel.tsx`, `SimulationsPanel.tsx`, `ComparisonPanel.tsx`, `ClassicToolsPanel.tsx`
- `frontend/src/components/BlockFlow.tsx`, `PlantVisual.tsx`, `MembershipPreview.tsx`
- `frontend/src/components/SurfacePlot3D.tsx`
- `frontend/src/hooks/useResultFocus.ts`
- `backend/src/labvirtual/api/routes.py`, `backend/src/labvirtual/api/schemas.py`, `backend/tests/test_api_membership_preview.py`
- `frontend/src/components/SimplePlot.tsx`, `HeatmapPlot.tsx`, `RootLocusPlot.tsx`
- `frontend/tests/e2e/*.spec.ts`, `frontend/tests/e2e/helpers.ts`, `scripts/test-ui.sh`

## Verificación ejecutada

- `./scripts/quality.sh`: Ruff check y formato sin errores, mypy estricto sin errores, **279 pruebas de backend superadas** al cierre de Fase 4 (**301 pruebas** vigentes) y `pnpm build` (TypeScript estricto + Vite) correcto.
- `./scripts/test-ui.sh`: **10 pruebas E2E superadas** al cierre de Fase 4 (**15 pruebas** vigentes) con Playwright 1.49.0 y axe-core 4.10.0 en el stack Compose.
- Revisión visual manual con el stack levantado: cabecera, resumen, plantas, herramientas clásicas con resultado de Bode, simulaciones con detalle y gráfica, sistemas difusos y vista móvil de 390 px sin desbordamiento horizontal.
- Revisión de teclado y foco en la barra de navegación, acceso rápido y enlace de salto mediante prueba automatizada.

## Revisión heurística

Se revisó la interfaz contra los criterios del plan de UI/UX y la ADR 0008:

1. **Visibilidad del estado:** carga, error, vacío, éxito, estado de simulación y progreso son visibles y anunciados.
2. **Correspondencia con el dominio:** la navegación usa el vocabulario del laboratorio y las gráficas conservan unidades, títulos, descripciones y tablas.
3. **Consistencia:** todos los paneles comparten tokens, tarjetas, insignias, tablas, botones y mensajes.
4. **Prevención y recuperación de errores:** validación existente en servidor, mensajes junto a la acción, reintento en la carga global y estados deshabilitados durante operaciones.
5. **Reconocimiento:** el resumen indica el siguiente paso y ofrece accesos directos; la sección activa es evidente.
6. **Accesibilidad:** foco visible, teclado, contraste, alternativas textuales/tabulares y movimiento reducido.
7. **Eficiencia:** la navegación por secciones evita recorrer una página larga y conserva el estado de los paneles al cambiar.
8. **Diseño sobrio:** animaciones breves y no bloqueantes, sin dependencias nuevas ni cambios de dominio.

## Limitaciones y pendientes

- **Validación con usuarios:** no se realizaron sesiones moderadas con 3–5 personas del perfil objetivo ni pruebas manuales con lector de pantalla real (NVDA/VoiceOver/TalkBack). La revisión se apoya en pruebas automatizadas de teclado, axe y revisión visual; debe completarse antes de cerrar la versión 1.0.
- **Zoom y contraste reales:** se comprobó la disposición responsive y contraste de estilos, pero no una sesión manual con zoom del 200 % en todos los navegadores; queda como verificación manual de la Fase 5.
- **Tema visual:** se mantiene un tema claro coherente; no se añadió selector de tema oscuro porque no estaba en el alcance acordado.
- **Bloqueos externos:** B-01 (catálogo curado del legado) y B-02 (corpus comparativo/paridad) siguen abiertos; B-03 (licencia del proyecto) quedó cerrado el 2026-12-19 con Apache-2.0 ([ADR 0013](adr/0013-licencia-apache-2-0.md)).
- **Siguiente paso:** iniciar el endurecimiento de la **Fase 5 · Versión 1.0** (seguridad, rendimiento, empaquetado, documentación y validación final) conforme a la ADR 0006 y el plan maestro.
