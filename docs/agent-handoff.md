# Handoff para la próxima sesión

- **Última actualización:** 2026-12-19
- **Estado:** Fase 0 cerrada (M0); Fase 1 cerrada con brecha declarada de licencias; Fase 2 implementada; **Fase 3 cerrada funcionalmente salvo dos bloqueos externos (B-01 y B-02)**; **Fase 4 · Mejora de UI/UX cerrada** (ADR 0008); **Cortes 1–4 del rediseño Workbench IDE y ampliación de ingeniería (ADR 0012) confirmados en `main` (`0784cf1`)**; licencia **Apache-2.0** añadida en `LICENSE` (B-03 cerrado).
- **Repositorio:** entorno contenedor; dominio difuso Mamdani/TSK, control, simulación y análisis clásico; persistencia SQLite/Alembic; API REST `/api/v1`; trabajador con cola; artefactos CSV/JSON; respaldo/restauración; UI React; pruebas de backend y E2E con Playwright.
- **Último commit:** comprobar con `git log -1` (la tarea de cierre se confirma con un commit propio).
- **Guía operativa obligatoria:** [AGENTS.md](../AGENTS.md)
- **Inventario exhaustivo de pendientes:** [docs/inventario-pendientes.md](inventario-pendientes.md)

## Resumen

El producto es un laboratorio web completo de control con Mamdani y Takagi-Sugeno-Kang, persistencia SQLite, análisis clásico, sintonización, simulación y resultados trazables. El alcance final sigue aprobado en M0; la Fase 4 cerró una mejora transversal de UI/UX sin añadir capacidades funcionales, y la Fase 5 es el endurecimiento de la versión 1.0.

La consola Jupyter y los prototipos de `Main Console` siguen excluidos completamente (ADR 0002).

### Cerrado en el esfuerzo del 2026-12-16

Todos los pendientes abiertos conocidos de M1 y de las Fases 1–3 se inventariaron y cerraron, salvo los bloqueos de licencia/decisión:

1. **Espacio de estados** en planta de dominio, persistencia (`representation=state_space` con `a`/`b`/`c`/`d`), API (create/PATCH/get), instantáneas de simulación, análisis clásico y UI.
2. **Discretización** con los siete métodos del legado (`zoh`, `foh`, `backward_diff`, `euler`, `tustin`, `matched`, `impulse`) mediante `python-control` en el adaptador, endpoint `POST /plants/{id}/discretize` que crea una planta discreta nueva y formulario en la UI.
3. **Retardo continuo** en segundos (`delay_seconds`): factor exacto en frecuencia, integración exacta por tramos de control retenido en simulación continua, escalón/impulso, sintonización y Padé configurable (`pade_order`) en polos/ceros y lugar de raíces; el retardo discreto en muestras sigue exacto y se incorpora como `z^-d` en raíces.
4. **Guardado persistente de análisis y sintonización**: tabla `analysis_runs` (migración `f3a9c2b7d1e4`), artefacto JSON con SHA-256 y tamaño, `?save=true&name=...` en todos los endpoints de análisis, `GET /projects/{id}/analyses`, `GET /analyses/{id}`, `GET /analyses/{id}/artifact`, y guardado/listado/descarga en «Herramientas clásicas».
5. **Adaptador del JSON heredado** `[entradas, salidas, reglas]`: importación Mamdani con conversión gaussiana `(sigma, media)`→`(media, sigma)`, AND/OR, negación, pesos, resolución 501 y política `clip`, con pérdidas declaradas y errores estables; vista previa y confirmación en UI.
6. **Editor difuso completo** en la UI: varias entradas/salidas, términos, reglas multiconsecuente y multiantecedente, conectores, pesos, negación, consecuentes TSK constantes/lineales y configuración de inferencia; crear y editar sistemas y controladores desde formularios estructurados.
7. **Superficies avanzadas**: sistemas de una entrada, de dos y de más de dos con `fixed_inputs`; validación de entradas fijas faltantes/desconocidas/inválidas; mapa de calor SVG accesible con leyenda y tabla equivalente.
8. **Comparación**: selección de 2 a 4 simulaciones, superposición de `output`/`control`/`applied_control`/`reference` con colores y patrones, leyenda y tabla, y exportación conjunta JSON/CSV desde API y UI.
9. **Controladores híbridos y bloques de planta** (ADR 0009): composición secuencial de bloques `pid`, `fuzzy`, `gain`, `saturation`, `filter`, `integrator`, `derivative`, `sum`, `multiply`; bloques opcionales de sensor y actuador con ganancia, sesgo, filtro de primer orden y saturación; persistencia de enlaces múltiples controlador–sistema difuso; editor de bloques y plantillas en UI; simulación de punta a punta.
10. **Pruebas de UI automatizadas**: Playwright 1.49.0 + `@axe-core/playwright` 4.10.0, servicio Compose `e2e` bajo perfil `e2e`, `scripts/test-ui.sh`, pruebas de flujo completo y superficie/comparación, y auditoría axe sin violaciones moderadas/graves/críticas.
11. **Documentación**: ADR 0009, 0010 y 0011; nuevos documentos de Fase 3; README, AGENTS.md, documentos de fase, plan maestro y este handoff actualizados.

### Bloqueado por licencia o decisión externa

No se copiaron datos del legado ni se inventó contenido. Detalle y criterios de desbloqueo en [docs/inventario-pendientes.md](inventario-pendientes.md):

- **B-01 · Catálogo curado del legado:** requiere licencia/autorización de los 22 JSON y 8 FIS y su clasificación funcional.
- **B-02 · Corpus comparativo del legado y validación de paridad:** requiere licencia del corpus y autorización/ejecución del software antiguo. La validación actual usa casos analíticos, propiedades, convergencia y referencias independientes.
- **B-03 · Licencia del proyecto:** **cerrado el 2026-12-19** con **Apache License 2.0** ([LICENSE](../LICENSE), `backend/pyproject.toml` y `frontend/package.json`).

Ninguno de los bloqueos restantes impide avanzar a la Fase 5.

### Cerrado en el esfuerzo del 2026-12-17 (Fase 4 · Mejora de UI/UX)

1. **Decisión de enfoque:** mejora incremental sobre la SPA React/TypeScript/Vite existente, manteniendo componentes, lógica, contratos de API, cálculos y persistencia; sin dependencias nuevas. Documento de cierre en [docs/fase4-mejora-ui-ux.md](fase4-mejora-ui-ux.md).
2. **Navegación y agrupación:** cabecera con identidad, enlace de salto al contenido, barra de proyecto, navegación lateral por secciones (Resumen, Plantas, Sistemas difusos, Controladores, Simulaciones, Comparación, Herramientas clásicas y Ejemplos), enlaces profundos por hash, contadores por sección, resumen con estado/siguiente paso y accesos directos a flujos. Los paneles se conservan montados con `hidden` para no perder estado local.
3. **Sistema visual:** tokens de color, tipografía, espaciado, radios, sombras y foco; paleta azul/tinta/ámbar orientada a ingeniería; jerarquía tipográfica; tablas densas con cabecera fija; tarjetas de resultados, métricas, gráficas y subpaneles; estados vacíos y de carga consistentes; insignias de estado con texto y código; reglas y variables del editor difuso a ancho completo.
4. **Interacción y accesibilidad:** estados hover/foco/activo consistentes, foco visible con anillo y compensación de contraste, controles táctiles, animaciones sutiles con `prefers-reduced-motion`, errores con `role="alert"`, reintento de carga global, ayuda contextual en formularios y nombres accesibles más precisos.
5. **Resultados y gráficas:** gráfica temporal en el detalle de simulación con leyenda y tabla alternativa; `SimplePlot` con rejilla, ticks legibles y títulos SVG con `useId`; leyenda del mapa de calor agrupada semánticamente.
6. **Pruebas:** `features.spec.ts` adaptado a la navegación; nuevo `ui.spec.ts` (navegación, hash, enlace profundo, teclado, foco visible, enlace de salto, movimiento reducido y estados de carga con rutas retardadas); `accessibility.spec.ts` ampliado a las ocho secciones y a una vista con resultado de Bode; `scripts/test-ui.sh` espera también a que Vite sirva `src/main.tsx` y `src/App.tsx`.
7. **Verificación:** `./scripts/quality.sh` correcto (Ruff, mypy, **277 pruebas de backend**, `pnpm build`); `./scripts/test-ui.sh` con **6 pruebas E2E superadas** (Playwright 1.49.0 + axe-core 4.10.0); revisión visual manual en escritorio y 390 px sin desbordamiento horizontal.
8. **Ampliación posterior (mismo 2026-12-17, tras probar la UI):** edición de plantas con la API `PATCH` existente, descripción y cancelación; vista de planta con diagrama de bloques, ecuación legible, matrices desplegables y respuesta al escalón calculada en el servidor; diagramas reutilizables (`BlockFlow`) para planta, composición del controlador y lazo de simulación con sensor/actuador; y curvas de funciones de membresía en el editor difuso mediante el endpoint de solo lectura `POST /api/v1/fuzzy/membership-preview` (muestrea con `membership_array` del dominio, sin cálculo en el cliente). Se añadieron pruebas Playwright de edición/vista visual y de curvas/diagramas, se amplió axe a la vista de planta, y se reforzó el arranque en frío de Vite (`server.warmup`, `optimizeDeps.include`, helper `gotoApp`).
9. **Resultados enfocados:** «Herramientas clásicas» muestra un solo resultado activo con selector de resultados disponibles (Bode, márgenes, polos/ceros, lugar de las raíces, escalón, impulso, sintonización, ajuste manual) y desplaza/enfoca automáticamente el resultado recién calculado; el comportamiento se reutiliza en superficie, evaluación, importación/exportación difusa, comparación y detalle de simulación con `useResultFocus` (respeta `prefers-reduced-motion`). Verificación final: **279 pruebas de backend** y **9 pruebas E2E superadas**.
10. **Revisión funcional frente al legado y huecos cerrados:** nueva comparativa en [docs/revision-funcionalidades-legado.md](revision-funcionalidades-legado.md). Se añadió la **superficie 3D interactiva** de sistemas difusos (canvas propio sin dependencias, giro/inclinación con puntero/teclado/deslizadores, vistas Perspectiva/Superior/Frontal, leyenda y tabla; conmutador con mapa de calor) y la **selección de solucionador continuo** en simulaciones (RK45/RK23/DOP853/Radau/BDF/LSODA, `rtol`, `atol`, `max_step`). Se corrigió además la carrera en la que el mensaje de éxito aparecía antes de refrescar la lista (plantas, sistemas difusos, controladores y ejemplos). Verificación: **279 pruebas de backend** y **9 pruebas E2E superadas** (con 3D, teclado y RK23 cubiertos).
11. **Ejemplo avanzado listo para ejecutar:** el catálogo incorpora `mamdani-pd-advanced`, con planta de segundo orden nominal y con retardo, Mamdani de dos entradas y 25 reglas, controlador híbrido PID difuso (derivada filtrada, integrador, suma y saturación), PID clásico de referencia y **cuatro simulaciones preconfiguradas** que se encolan al crear el proyecto. El catálogo informa del número de simulaciones y la E2E crea el ejemplo, espera las cuatro ejecuciones y calcula la superficie 3D. Verificación: **279 pruebas de backend** y **10 pruebas E2E superadas**.

**Pendiente declarado de la Fase 4:** validación con 3–5 personas usuarias y pruebas manuales con lector de pantalla real; no fue posible en esta sesión y queda documentada en [docs/fase4-mejora-ui-ux.md](fase4-mejora-ui-ux.md) para la Fase 5.

### Cerrado en el esfuerzo del 2026-12-18 (Cortes 1 y 2 · ADR 0012)

1. **ADR 0012:** [docs/adr/0012-rediseno-workbench-ide-y-ampliacion-ingenieria.md](adr/0012-rediseno-workbench-ide-y-ampliacion-ingenieria.md) registrada en [docs/adr/README.md](adr/README.md) (rediseño Workbench IDE con Canvas del Lazo + Drill-Down híbrido, tema Oscuro IDE por defecto con conmutador Claro Aula y ampliaciones de ingeniería en backend).
2. **Corte 1 · Backend y correcciones:**
   - Corrección de `measured_output` en `SIGNAL_SOURCES` (`domain/control/blocks.py`) y en `signals` (`domain/simulation/runner.py`).
   - Corrección de alineación vertical de `yMid` en `SimplePlot.tsx` (luego ampliado en Corte 2).
   - Nuevas referencias (`ramp`, `sine`, `pulse`), perturbaciones (`plant_input`/`plant_output` con partición exacta en integración continua) y ruido de sensor gaussiano reproducible (`np.random.default_rng`).
   - Métricas de simulación ampliadas a 11 claves (`iae`, `ise`, `itae`, `max_abs_error`, `final_output`, `steady_state_error`, `control_tv`, `overshoot_percent`, `peak_time`, `rise_time`, `settling_time_2pct`).
   - Método `ziegler_nichols_open_loop` (P/PI/PID desde FOPDT) expuesto en dominio, servicio y API.
   - `output_aggregates` muestreado en `InferenceTrace` de Mamdani cuando `include_trace=True`.
   - Verificado con **285 pruebas pytest** (incluidas 6 nuevas en `backend/tests/test_engineering_upgrades.py`).
3. **Corte 2 · Frontend Workbench IDE (sin dependencias npm nuevas):**
   - **Tema dual persistente** (`frontend/src/theme.ts`): `Oscuro IDE` por defecto y conmutador a `Claro Aula` persistido en `localStorage["labvirtual-theme"]`.
   - **Navegación y API** (`frontend/src/navigation.ts`, `frontend/src/api.ts`): nueva sección `Canvas del Lazo` (`#lazo`), tipos de `OutputAggregateTrace` y helpers de actualización/archivado.
   - **Gráficas mejoradas:** `SimplePlot.tsx` con medición real del ancho vía `ResizeObserver` (relación 1:1 en píxeles CSS), altura configurable (`plotHeight`), densidad de ticks adaptativa, crosshair interactivo con lectura de valores, leyenda conmutadora, líneas de referencia y botón `Exportar SVG`; `RootLocusPlot.tsx` adaptado a tokens de tema con círculo unitario `|z| = 1` en discreto; `SurfacePlot3D.tsx` con `MutationObserver` sobre `data-theme`.
   - **Canvas del Lazo, Inspector y Dock:** `LoopCanvas.tsx` (Nivel 1 esquemático interactivo + Nivel 2 Drill-Down para sub-bloques híbridos con auto-layout), `WorkbenchInspector.tsx` (parámetros del bloque/sub-bloque y 7 KPIs de la última simulación) y `WorkbenchDock.tsx` (pestañas `Osciloscopio`, `Comparación rápida`, `Cola del servidor` con cancelación, separador horizontal redimensionable por cursor/teclado/doble clic, botón `Expandir`/`Restaurar` y altura persistida en `localStorage["labvirtual-dock-height"]`).
   - **Shell IDE y estilos duales:** `ProjectBar.tsx` como topbar compacta (`Split 50/50`, conmutador de tema y `▶ Simular`), `App.tsx` con Activity Bar depurada (solo los 3 botones para alternar explorador, inspector y dock), Explorador colapsable con árbol de entidades y pestañas de editor (`.editor-tabs`, con las 9 secciones) visibles únicamente cuando el explorador está oculto para evitar redundancia; `flex: none` en `.workbench-topbar` y `.editor-tabs` para impedir su recorte vertical; vista dividida `Split 50/50`, Inspector y Dock; `SimulationsPanel.tsx` con etiquetas en español para las 11 métricas; `styles.css` reescrito con tokens semánticos oscuros/claros, diseño responsivo y layout IDE de escritorio (`min-width: 1101px`) a `100vh` con scroll independiente por panel.
   - **Verificación real (2026-12-18):**
     - `./scripts/quality.sh`: Ruff check limpio, 108 archivos formateados, mypy estricto `Success: no issues found in 71 source files`, **`285 passed, 1 warning`** y `tsc -b && vite build` correcto (`2.52s`).
     - `./scripts/test-ui.sh`: **`12 passed`** (Playwright + axe-core), incluyendo las pruebas del Workbench IDE (sin duplicación de navegación y `.editor-tabs` sin compactación), escalado 1:1 y redimensionamiento persistente del dock/osciloscopio, y auditoría de accesibilidad sin violaciones moderadas/graves/críticas en ambos temas (`dark` y `light`).
4. **Corte 3 · Capacidades de ingeniería en la UI (2026-12-18):**
   - **Trazas y gráficas:** `frontend/src/api.ts` tipa `AntecedentTrace`, `ConsequentTrace` y `RuleTrace` en `EvaluationResponse.trace.rules`; `SimplePlot.tsx` añade `verticalMarkers` (usado para señalar el valor defuzzificado en las curvas agregadas).
   - **Simulaciones avanzadas** (`SimulationsPanel.tsx`): selector de referencia `step`/`ramp`/`sine`/`pulse`, perturbación opcional (`plant_input`/`plant_output`, amplitud, inicio, duración) y ruido gaussiano reproducible de sensor (`std`, `seed`); además se corrigió el bug por el que `plantId`/`controllerId` conservaban IDs obsoletos al cambiar de proyecto (y se limpia `selectedId` al cambiar `projectId`).
   - **Sintonización:** `ClassicToolsPanel.tsx` incorpora `ziegler_nichols_open_loop` (reutilizando los campos FOPDT).
   - **Visor gráfico de reglas y matriz FAM 2D:** nuevos componentes `RuleViewer.tsx` (curvas agregadas `output_aggregates` con marcador defuzzificado + barras de activación de reglas y filtro `Solo reglas activadas`) y `FamMatrixEditor.tsx` (tabla matricial 2D con contador de cobertura y conmutador `Lista de reglas` / `Matriz FAM 2D`), integrados en `FuzzySystemsPanel.tsx` y estilizados para temas oscuro y claro en `styles.css`.
   - **Verificación real Corte 3 (2026-12-18):**
     - `./scripts/quality.sh`: Ruff check limpio, 108 archivos formateados, mypy estricto `Success: no issues found in 71 source files`, **`285 passed, 1 warning`** y `tsc -b && vite build` correcto (`1.69s`).
     - `./scripts/test-ui.sh`: **`13 passed`** (`1.2m`, Playwright + axe-core), incluyendo la nueva prueba de Corte 3 (ZN lazo abierto, edición FAM 2D, visor gráfico de reglas y simulación senoidal con perturbación y ruido) y auditoría axe sin violaciones moderadas/graves/críticas en ambos temas (`dark` y `light`) con pulso/perturbación/ruido desplegados.
5. **Corte 4 · Mejoras de productividad y análisis + Auditoría integral (2026-12-18):**
   - **Dominio y API:**
     - Particiones uniformes (`3/5/7` términos, `trimf`/`trapmf`/`gaussmf`) en `domain/fuzzy/helpers.py` (`POST /api/v1/fuzzy/generate-partition`) y conversión asistida entre las 11 funciones de membresía (`POST /api/v1/fuzzy/convert-membership`).
     - Auditoría de huecos de cobertura de reglas (`domain/fuzzy/coverage.py`, `POST /api/v1/fuzzy-systems/{id}/coverage-audit`), usando `_cartesian_product` en Python puro sin `itertools` para cumplir `test_architecture.py`.
     - Ceros en lazo abierto en `rootlocus.py` (calculados antes del *zero-padding* del numerador).
     - Sensibilidades en lazo cerrado *Gang of Four* (`S, T, CS, PS`, picos `Ms` y `Mt`) y barrido paramétrico PID en `domain/analysis/closed_loop.py` (`POST /api/v1/plants/{id}/analysis/closed-loop` y `/analysis/sweep`).
     - Informe técnico Markdown descargable (`application/report_service.py`, `GET /api/v1/projects/{id}/report`).
   - **Interfaz:** `ConfirmArchiveButton.tsx` (confirmación en línea de 2 clics para archivar proyectos, plantas, controladores y sistemas difusos), renombrado/descripción en `ProjectOverview.tsx`, descarga de informe `.md`, creación de controlador PID en 1 clic desde sintonización/ajuste manual, parámetros avanzados de análisis, marcadores en Bode/Nyquist, ceros `○` en `RootLocusPlot.tsx` y resaltado de mejor métrica en `ComparisonPanel.tsx`.
   - **Correcciones de la auditoría integral (Fase B):**
     - `closed_loop.py` (Alta): `complementary_db` usaba el complejo `t_tf` en lugar de `np.abs(t_tf)`, y en discreto con `ki == 0.0` el integrador devolvía `np.inf` en `z == 1`.
     - `controllers.py` (Alta): anti-windup condicional de `PidController` ahora evalúa `integral_push = self.ki * error` (evita *windup* cuando `ki < 0`).
     - `tuning.py` (Media): mensaje de `validate_fopdt_model` generalizado a `"para sintonización FOPDT"`.
     - `SimplePlot.tsx` (Media): `exportSvg()` resuelve variables CSS `var(--...)` mediante `getComputedStyle`.
     - Aislamiento entre proyectos (`useEffect([projectId])`) en `PlantsPanel.tsx`, `ControllersPanel.tsx`, `FuzzySystemsPanel.tsx` y `ComparisonPanel.tsx`; separación de efectos en `ProjectOverview.tsx` para no borrar el aviso `"Proyecto actualizado."` al renombrar; y contador `systemRevision` en `FuzzySystemsPanel.tsx` para refrescar evaluador y superficie al editar el sistema activo.
     - Pruebas de regresión añadidas en `backend/tests/test_corte4_improvements.py` y `backend/tests/test_audit_regressions.py`.
   - **Verificación real Corte 4 + auditoría (2026-12-18):**
     - `./scripts/quality.sh`: Ruff check limpio, `114 files already formatted`, mypy estricto `Success: no issues found in 75 source files`, **`294 passed, 1 warning`** (`20.54s`) y `tsc -b && vite build` correcto (`2.84s`).
     - `./scripts/test-ui.sh`: **`14 passed`** (`1.7m`, Playwright + axe-core en temas `dark` y `light`).
     - Stack levantado en `http://127.0.0.1:15173` y `http://127.0.0.1:18080/health`.
6. **Revisión externa resuelta (2026-12-19, sobre `1072e94`):**
   - **Bloqueantes (RB-01..RB-05):** validación `seed >= 0` y rechazo de booleanos para `sensor_noise` en API (`NoiseIn`) y dominio (`runner.py`) + `min="0"` en UI; métricas transitorias calculadas únicamente para `StepReference` desde `step_time` (en referencias no escalón las cuatro devuelven `null`/`None`; en escalón, `overshoot_percent` devuelve `0.0` sin sobreimpulso, `peak_time` devuelve `null` si no existe pico con sobreimpulso, `rise_time` devuelve `null` si no cruza el 90 % y `settling_time_2pct` devuelve `null` si no termina dentro de la banda del 2 %), actualizando tipos/UI/CSV/informe; remapeo atómico de referencias de reglas en `applyUniformPartition` (`FuzzySystemsPanel.tsx`); preservación de consecuentes de otras salidas al limpiar celdas en `FamMatrixEditor.tsx`; persistencia y descarga (`?save=true&name=...&download=true`) para `closed_loop` y `parametric_sweep` conforme a ADR 0010.
   - **Menores y residuales (RM-01..RM-08):** regla de 2 columnas para `.workbench-body.no-explorer` en `@media (max-width: 1200px)` (`styles.css`); `<style>` incrustado con variables resueltas y `<rect width="100%" height="100%" fill="...">` en `SimplePlot.exportSvg()` para legibilidad en tema oscuro fuera de la app; reseteo completo de `editor` e importación, filtro `projectFuzzySystems` por `projectId` y guardia `activeProjectIdRef` en `startEditing`/`applyUniformPartition`/`handleTermKindChange` (`FuzzySystemsPanel.tsx`); WCAG 2.5.3 Label in Name en `ProjectBar.tsx`; `<desc>` actualizado en `RootLocusPlot.tsx`; soporte de leyenda con todas las series ocultas sin restaurarlas ni ocultar controles (`SimplePlot.tsx`); pruebas de regresión en `test_audit_regressions.py`, `test_analysis_persistence.py` y `ui.spec.ts` (incluye fondo SVG, carrera asíncrona de edición, RM-05/RM-06 y horizonte `30 s` en `test_extended_step_metrics_on_underdamped_plant`); sincronización documental en `README.md`, `docs/fase1-simulacion.md`, `docs/fase3-bloques-hibridos.md`, `docs/fase3-analisis-persistidos.md`, `docs/fase3-pruebas-ui.md`, `docs/fase4-mejora-ui-ux.md`, `docs/inventario-pendientes.md`, `docs/revision-funcionalidades-legado.md` y este handoff.
   - **Decisiones de diseño aplicadas (2026-12-19):** `control_tv` medido sobre `control` (salida del controlador, sin ruido de perturbación de entrada); `PulseReference` exige `period > duration` cuando `period` no es nulo (en dominio, `reference_from_dict`, `ReferenceIn` y UI); `SIMULATION_SEMANTICS_VERSION` incrementado a `1.1.0`; e informe Markdown ampliado con la sección `## 5. Análisis y sintonizaciones guardados` (resumen condensado, artefacto/SHA-256 y escape de tablas).
   - **Verificación real (2026-12-19):**
     - `./scripts/quality.sh`: Ruff check limpio, `114 files already formatted`, mypy estricto `Success: no issues found in 75 source files`, **`301 passed, 1 warning`** (`9.24s`) y `tsc -b && vite build` correcto (`1.12s`).
     - `./scripts/test-ui.sh`: **`15 passed`** (Playwright + axe-core en temas `dark` y `light`).
7. **Pendiente:** decisión explícita del usuario sobre la selección exacta de archivos de tesis para desbloquear `B-01`/`B-02` (no se han copiado archivos del legado). El bloqueo `B-03` (licencia del proyecto) quedó cerrado el 2026-12-19 con **Apache-2.0** ([ADR 0013](adr/0013-licencia-apache-2-0.md)). Base actual en `main`: `0784cf1`.

## Documentación de las etapas

- [M1 · Entorno y contrato de motores](m1-implementacion.md)
- [Fase 1 · Simulación](fase1-simulacion.md)
- [Fase 2 · Primera entrega operativa](fase2-primera-entrega.md)
- [Respaldo y restauración](respaldo-restauracion.md)
- [Fase 3 · Análisis clásico](fase3-analisis-clasico.md)
- [Fase 3 · Intercambio FIS/JSON](fase3-intercambio-fis-json.md)
- [Fase 3 · Superficies](fase3-superficies.md)
- [Fase 3 · Comparación](fase3-comparacion.md)
- [Fase 3 · Sintonización FOPDT](fase3-sintonizacion-fopdt.md)
- [Fase 3 · Ejemplos](fase3-ejemplos.md)
- [Fase 3 · Exportación de análisis](fase3-exportacion-analisis.md)
- [Fase 3 · Ramas del lugar de raíces](fase3-lugar-raices-ramas.md)
- [Fase 3 · Espacio de estados, discretización y retardo](fase3-espacio-estados-discretizacion-retardo.md)
- [Fase 3 · Bloques híbridos](fase3-bloques-hibridos.md)
- [Fase 3 · Análisis persistidos](fase3-analisis-persistidos.md)
- [Fase 3 · Pruebas de UI](fase3-pruebas-ui.md)
- [Fase 4 · Mejora de UI/UX](fase4-mejora-ui-ux.md)
- [Revisión funcional frente al legado](revision-funcionalidades-legado.md)
- [Inventario de pendientes](inventario-pendientes.md)

## Decisiones de arquitectura

Las ADR aprobadas viven en [docs/adr/README.md](adr/README.md). Este cierre añadió:

- [ADR 0009](adr/0009-bloques-hibridos-y-condicionamiento-planta.md): controladores híbridos por composición de bloques y bloques de planta.
- [ADR 0010](adr/0010-analisis-persistidos-como-artefactos.md): análisis y sintonizaciones persistidos como registros y artefactos del proyecto.
- [ADR 0011](adr/0011-plantas-espacio-estados-retardo-discretizacion.md): plantas en espacio de estados, retardo continuo y discretización.
- [ADR 0012](adr/0012-rediseno-workbench-ide-y-ampliacion-ingenieria.md): rediseño Workbench IDE con Canvas del Lazo, Drill-Down híbrido, tema dual y ampliación de ingeniería.
- [ADR 0013](adr/0013-licencia-apache-2-0.md): licencia Apache 2.0 del proyecto, `NOTICE` y cierre de `B-03`.

## Entorno, comandos y verificación

El host solo necesita Git y un motor Docker o Podman con Compose. Las versiones fijadas viven en las imágenes (`python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`, y `mcr.microsoft.com/playwright:v1.49.0` para E2E).

```sh
# Imágenes
./scripts/compose.sh build

# Suite de backend dentro del contenedor
./scripts/test.sh -q

# Ruff, formato, mypy, pytest y build del frontend
./scripts/quality.sh

# Pruebas E2E de UI: levanta el entorno, espera API/frontend, construye e2e, ejecuta Playwright y detiene
./scripts/test-ui.sh
./scripts/test-ui.sh features.spec.ts -g "superficie"

# Stack manual
./scripts/compose.sh up -d --build
curl http://127.0.0.1:18080/health
curl http://127.0.0.1:15173/
./scripts/compose.sh down

# Ejecución E2E manual con el stack ya levantado
./scripts/compose.sh --profile e2e build e2e
./scripts/compose.sh --profile e2e run --rm --no-deps e2e pnpm exec playwright test
```

Resultados de la última verificación del cierre (2026-12-19):

- **Backend:** `301 passed` en `backend/tests` (incluye `test_corte4_improvements.py`, `test_audit_regressions.py`, persistencia de `closed_loop`/`parametric_sweep`, `SIMULATION_SEMANTICS_VERSION = 1.1.0`, `control_tv`, `PulseReference` e informe Markdown con análisis guardados).
- **Frontend:** `pnpm build` correcto (TypeScript estricto + Vite).
- **Compuertas:** Ruff check/formato (`114 files already formatted`) y mypy estricto (`75 source files`) sin errores; `scripts/quality.sh` ejecuta lo mismo dentro de contenedores.
- **UI E2E:** `15 passed` con Playwright y axe en el stack Compose (temas oscuro y claro, Workbench IDE, Corte 3, Corte 4 y regresiones RB-03/04/05 + RM-01/02/07); verificado también el arranque manual y la conectividad `frontend:5173`/`api:18080`.
- **Migraciones:** la migración nueva `f3a9c2b7d1e4` se aplica al arrancar y está cubierta por `test_migrations.py`.

Notas operativas:

- Con Podman sin root, `scripts/compose.sh` usa `--in-pod false` y `compose.podman.yaml`; `scripts/test-ui.sh` pasa `--profile e2e` a los comandos de build/run de E2E porque `podman-compose` oculta los servicios de perfil si no se activa.
- `scripts/test-ui.sh` espera a que el frontend responda `/`, `src/main.tsx` y `src/App.tsx` antes de lanzar Playwright, para evitar que la primera prueba empiece mientras Vite todavía compila el módulo de entrada.
- El servicio `e2e` no se inicia con `up`: solo con el perfil `e2e` o con `scripts/test-ui.sh`.
- `frontend/vite.config.ts` permite los hosts `frontend`, `localhost` y `127.0.0.1`; sin `allowedHosts`, Vite devuelve 403 al contenedor E2E.
- El volumen persistente contiene proyectos de pruebas manuales; las pruebas E2E crean nombres únicos con marca temporal y no dependen de datos previos.

## Verificación funcional realizada

- **Análisis clásico y sintonización:** Bode, márgenes, polos/ceros, escalón, impulso, lugar de raíces, Ziegler-Nichols, Cohen-Coon, CSV FOPDT y ajuste manual por API y UI; guardado persistente, descarga verificada por SHA-256 y visualización de artefactos.
- **Plantas:** espacio de estados en UI/API/persistencia; retardo continuo con comprobación de fase y respuesta; discretización ZOH/FOH/Euler/backward/tustin/matched/impulse con comprobaciones analíticas y UI.
- **Sistemas difusos:** editor multivariable y actualización por PATCH desde UI; evaluación dinámica; exportación/importación FIS/JSON y JSON heredado con vista previa; superficies 1D y >2D con mapa de calor.
- **Simulación:** controlador híbrido y bloques de sensor/actuador; la UI muestra «Control aplicado»; el trabajador ejecuta la instantánea con sistemas difusos embebidos.
- **Comparación:** selección de 2–4 simulaciones, superposición gráfica, tabla y descarga JSON/CSV.
- **Accesibilidad:** axe-core sin violaciones moderadas, graves o críticas en la pantalla principal; gráficas con título, descripción, leyenda y tablas equivalentes.

## Siguiente sesión · Fase 5 (endurecimiento de la versión 1.0)

1. Leer la [ADR 0006](adr/0006-alcance-completo-por-fases.md), el [plan maestro](plans/00-plan-maestro.md), el [plan de infraestructura](plans/07-infraestructura-despliegue-evolucion.md), el cierre de [Fase 4](fase4-mejora-ui-ux.md) y el [inventario de pendientes](inventario-pendientes.md).
2. Abordar el endurecimiento de la versión 1.0: seguridad, rendimiento, respaldo/restauración, empaquetado y documentación de usuario, sin reabrir capacidades cerradas salvo defectos nuevos verificados.
3. Completar la validación pendiente de la Fase 4: sesiones moderadas con usuarios si es posible, pruebas manuales con lector de pantalla y comprobación de zoom al 200 % en los flujos principales.
4. Mantener el flujo de verificación: `./scripts/quality.sh`, `./scripts/test.sh -q` y `./scripts/test-ui.sh`; ampliar Playwright/axe según los cambios.
5. No incorporar el corpus ni ejemplos del legado sin resolver primero `B-01`/`B-02`; mantener compatibilidad con Apache-2.0 ([ADR 0013](adr/0013-licencia-apache-2-0.md)) e incluir `LICENSE`/`NOTICE` en cualquier distribución de imágenes o paquetes.

## Al cerrar la próxima sesión

Actualiza este archivo con: estado real, comandos que funcionan, decisiones nuevas, archivos relevantes y el siguiente paso. Si cambia una decisión aprobada, añade una ADR; no reescribas la anterior.
