# Inventario de pendientes de LabVirtualFL

- **Fecha de cierre del inventario:** 2026-12-16 · actualizado el 2026-12-17 con el cierre de la Fase 4
- **Fuentes revisadas:** `README.md`, `AGENTS.md`, `docs/agent-handoff.md`, `docs/m1-implementacion.md`, `docs/fase1-simulacion.md`, `docs/fase2-primera-entrega.md`, todos los documentos `docs/fase3-*.md`, los planes `docs/plans/00` a `07`, las ADR `docs/adr/0001` a `0008` y el código de `backend/src`, `frontend/src`, `backend/tests` y `frontend/tests`.
- **Objetivo:** cerrar todos los pendientes conocidos abiertos antes de iniciar la Fase 4 (Mejora final de UI/UX), sin diferirlos a fases posteriores y sin dejar stubs, `TODO` ni datos del legado sin licencia.
- **Resultado:** **todos los pendientes de implementación están cerrados y verificados**; quedan **tres bloqueos externos** de licencia/decisión, documentados al final. La cobertura funcional de la Fase 3 está cerrada y la **Fase 4 · Mejora de UI/UX** quedó cerrada el 2026-12-17 con enfoque incremental; el proyecto está listo para la Fase 5 (endurecimiento de la versión 1.0).

## Inventario de pendientes abiertos al iniciar el esfuerzo

Cada fila tiene criterio de aceptación explícito, módulos afectados, estado final y evidencia verificable.

| ID | Pendiente | Criterio de aceptación | Ficheros/módulos afectados | Estado | Evidencia |
|---|---|---|---|---|---|
| P-01 | Espacio de estados en persistencia, API y UI | Crear, consultar, actualizar y persistir plantas `state_space` con matrices A/B/C/D; usarlas en simulación, análisis clásico, instantáneas y UI | `domain/control/plants.py`, `application/services.py`, `application/simulations.py`, `api/schemas.py`, `api/routes.py`, `api/serializers.py`, `frontend/src/components/PlantsPanel.tsx` | **Cerrado** | `backend/tests/test_state_space_delay_discretization.py`, `backend/tests/test_api_phase2.py`, prueba E2E de creación de planta en `frontend/tests/e2e/features.spec.ts` |
| P-02 | Métodos de discretización del legado | Discretizar plantas continuas con `zoh`, `foh`, `backward_diff`, `euler`, `tustin`, `matched` e `impulse`, conservar dominio temporal, muestreo y retardo como muestras; errores explícitos para métodos o dominios inválidos | `domain/control/plants.py` (`DISCRETIZATION_METHODS`), `infrastructure/control/adapter.py` (`discretize_plant`), `application/services.py` (`discretize_plant_record`), `api/routes.py`, `frontend/src/components/PlantsPanel.tsx` | **Cerrado** | `backend/tests/test_state_space_delay_discretization.py::test_discretization_methods_and_errors`, `test_api_state_space_delay_and_discretization` |
| P-03 | Retardo continuo | Soportar retardo en segundos (`delay_seconds`) en frecuencia (fase exacta), simulación continua (integración exacta por intervalos con retardo), escalón, impulso, sintonización y análisis de raíces mediante Padé explícito; conservar el retardo en muestras del dominio discreto | `domain/control/plants.py`, `domain/simulation/runner.py`, `domain/analysis/frequency.py`, `domain/analysis/rational.py`, `domain/analysis/rootlocus.py`, `application/simulations.py`, `application/analysis_service.py` | **Cerrado** | `backend/tests/test_state_space_delay_discretization.py` (`test_continuous_delay_in_frequency_response_and_simulation`, `test_poles_zeros_and_root_locus_accept_continuous_delay_with_pade`) |
| P-04 | Guardado persistente de análisis y sintonización | Persistir cada análisis/sintonización como registro del proyecto (`analysis_runs`) con parámetros, resultado JSON, versión y artefacto verificable; listar, consultar y descargar desde API y UI | `infrastructure/persistence/models.py` (`AnalysisRunRow`), migración `f3a9c2b7d1e4_analysis_runs.py`, `application/analysis_runs.py`, `application/ports.py`, `infrastructure/persistence/repository.py`, `api/routes.py`, `frontend/src/components/ClassicToolsPanel.tsx` | **Cerrado** | `backend/tests/test_analysis_persistence.py`, prueba E2E de guardado de frecuencia y listado en `frontend/tests/e2e/features.spec.ts` |
| P-05 | Adaptador del JSON heredado `[entradas, salidas, reglas]` | Importar el formato heredado como sistema Mamdani, convertir el orden de parámetros gaussiano heredado `(sigma, media)` al del laboratorio, respetar conectores AND/OR, negaciones y pesos, aplicar resolución 501 y política `clip`, informar transformaciones como pérdidas y rechazar estructuras inválidas con códigos estables | `application/fuzzy_exchange.py` (`import_legacy_json`), `domain/fuzzy` (validación existente), `frontend/src/components/FuzzySystemsPanel.tsx` | **Cerrado** | `backend/tests/test_legacy_json_import.py`, actualización de `backend/tests/test_fuzzy_exchange.py` y `backend/tests/test_api_fuzzy_exchange.py`, prueba E2E de importación con vista previa en `frontend/tests/e2e/features.spec.ts` |
| P-06 | Editor completo de variables múltiples y edición estructurada desde la UI | Editar sistemas difusos Mamdani/TSK con varias entradas y salidas, términos, reglas con múltiples antecedentes/consecuentes, conectores, pesos, negación, consecuentes TSK constantes/lineales y configuración de inferencia; crear y actualizar desde la UI sin JSON como entrada principal; editar controladores PID, difusos e híbridos | `frontend/src/components/FuzzySystemsPanel.tsx`, `frontend/src/components/ControllersPanel.tsx`, `frontend/src/api.ts`, `api/routes.py` (PATCH ya existente) | **Cerrado** | Prueba E2E de creación, edición, alta de segunda entrada y evaluación en `frontend/tests/e2e/features.spec.ts`; pruebas de API existentes de PATCH de sistemas y controladores |
| P-07 | Superficies avanzadas y mapa de calor | Permitir sistemas de una entrada, de dos entradas y de más de dos entradas con valores fijos para las restantes; validar entradas fijas faltantes/desconocidas; presentar mapa de calor SVG accesible con leyenda y tabla equivalente en la UI | `application/surface_service.py`, `api/schemas.py`, `api/routes.py`, `api/serializers.py`, `frontend/src/components/FuzzySystemsPanel.tsx`, `frontend/src/components/HeatmapPlot.tsx` | **Cerrado** | `backend/tests/test_api_surface.py::test_surface_with_fixed_extra_inputs_and_one_dimensional`, prueba E2E de superficie de tres entradas con mapa de calor en `frontend/tests/e2e/features.spec.ts` |
| P-08 | Superposición gráfica y exportación conjunta de comparaciones | Seleccionar de dos a cuatro simulaciones en UI, superponer series con colores y patrones diferenciados, leyenda y tabla alternativa; exportar el conjunto comparado en JSON y CSV desde API y UI | `application/comparison_service.py`, `api/routes.py`, `api/serializers.py`, `frontend/src/components/ComparisonPanel.tsx`, `frontend/src/components/SimplePlot.tsx` | **Cerrado** | `backend/tests/test_api_comparison.py` (exportación JSON/CSV), prueba E2E de superposición y descarga JSON/CSV en `frontend/tests/e2e/features.spec.ts` |
| P-09 | Esquemas híbridos y bloques de planta | Componer controladores híbridos por bloques nombrados (`pid`, `fuzzy`, ganancia, saturación, filtro, integrador, derivada filtrada, suma y multiplicación), persistirlos y validarlos; aplicar bloques opcionales de sensor y actuador con ganancia, sesgo, saturación y filtro de primer orden; soportar UI estructurada y simulación de punta a punta | `domain/control/blocks.py`, `domain/control/__init__.py`, `domain/simulation/models.py`, `domain/simulation/runner.py`, `application/simulations.py`, `application/services.py`, `infrastructure/persistence/repository.py`, `api/schemas.py`, `api/routes.py`, `frontend/src/components/ControllersPanel.tsx`, `frontend/src/components/SimulationsPanel.tsx` | **Cerrado** | `backend/tests/test_hybrid_blocks.py`, prueba E2E de controlador híbrido y simulación con actuador en `frontend/tests/e2e/features.spec.ts` |
| P-10 | Pruebas de UI automatizadas | Añadir pruebas Playwright de flujos reales (proyecto, plantas, espacio de estados, discretización, análisis guardado, editor difuso, importación heredada, inferencia, controlador híbrido, simulación con bloques, superficie, mapa de calor, comparación y exportación) y auditoría axe sin violaciones graves; comando reproducible en contenedores | `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/playwright.config.ts`, `frontend/tests/e2e/`, `frontend/Dockerfile` (objetivo `e2e`), `compose.yaml` (servicio `e2e`), `scripts/test-ui.sh`, `frontend/vite.config.ts` (`allowedHosts`) | **Cerrado** | `frontend/tests/e2e/accessibility.spec.ts`, `frontend/tests/e2e/features.spec.ts`; resultado final 3/3 al cierre de la Fase 3, ampliado a 6 pruebas en la Fase 4 (ver F4-05) |
| P-11 | Ajuste manual guiado desde la UI y guardado de sintonización | Presentar el ajuste manual con resultados, gráfica/tabla, descarga y guardado persistente; retirar el texto de pendiente de la UI | `frontend/src/components/ClassicToolsPanel.tsx`, `application/analysis_runs.py`, `api/routes.py` | **Cerrado** | `backend/tests/test_api_tuning_fopdt.py`, `backend/tests/test_analysis_persistence.py` |
| P-12 | Catálogo curado del legado | Clasificar y curar los 22 JSON y 8 FIS del legado en ejemplos revisados y explicados, sin copiar datos sin licencia | `docs/fase3-ejemplos.md`, `application/examples_service.py` | **Bloqueado** | Ver bloqueo B-01 |
| P-13 | Corpus comparativo del legado y validación de paridad | Incorporar el corpus mínimo autorizado y ejecutar la validación comparativa/paridad con el legado | `docs/plans/01-auditoria-legado.md`, `docs/fase1-simulacion.md`, documentación de verificación | **Bloqueado** | Ver bloqueo B-02 |
| P-14 | Licencia del proyecto e inventario formal de licencias | Definir la licencia del proyecto y documentar licencias de dependencias y de datos del legado | `README.md`, ficheros de licencia/avisos por crear | **Bloqueado** | Ver bloqueo B-03 |

## Fase 4 · Mejora de UI/UX (cerrada el 2026-12-17)

Enfoque incremental sobre la SPA React/TypeScript/Vite existente, sin dependencias nuevas y sin cambios de dominio, API, cálculos o persistencia. Detalle en [docs/fase4-mejora-ui-ux.md](fase4-mejora-ui-ux.md).

| ID | Mejora | Resultado | Evidencia |
|---|---|---|---|
| F4-01 | Agrupación y navegación | Cabecera con identidad, enlace de salto, barra de proyecto, navegación lateral por secciones con contadores y `aria-current`, enlaces profundos por hash, resumen con siguiente paso y accesos a los flujos principales; paneles conservan estado al cambiar de sección | `frontend/src/App.tsx`, `frontend/src/navigation.ts`, `frontend/src/components/ProjectOverview.tsx`, `ui.spec.ts` |
| F4-02 | Sistema visual y estados | Tokens de color/tipografía/espaciado/foco, subpaneles, tablas densas, tarjetas de resultados, insignias de estado, estados de carga/vacío/error y reintento, ayuda contextual en formularios; reglas y variables a ancho completo | `frontend/src/styles.css`, `frontend/src/components/*.tsx`, `Feedback.tsx` |
| F4-03 | Accesibilidad e interacción | Foco visible con anillo y compensación de contraste, hover/activo consistentes, controles táctiles, `prefers-reduced-motion`, nombres accesibles precisos, títulos SVG únicos con `useId`, leyenda del mapa de calor agrupada | `frontend/src/styles.css`, pruebas `ui.spec.ts` y `accessibility.spec.ts` |
| F4-04 | Presentación de resultados | Gráfica temporal en el detalle de simulación con leyenda y tabla alternativa; rejilla y ticks más legibles en `SimplePlot`; reglas/variables del editor difuso sin columna estrecha | `SimulationsPanel.tsx`, `SimplePlot.tsx`, `FuzzySystemsPanel.tsx`, `ControllersPanel.tsx` |
| F4-05 | Pruebas de UI | Suite ampliada a 6 pruebas E2E: flujo funcional adaptado a navegación, navegación/hash/teclado/foco/movimiento reducido, estados de carga con rutas retardadas y axe en las ocho secciones más una vista con resultado de Bode; espera de Vite reforzada en `test-ui.sh` (luego 8 con F4-06) | `frontend/tests/e2e/features.spec.ts`, `ui.spec.ts`, `accessibility.spec.ts`, `scripts/test-ui.sh`; `6 passed` iniciales |
| F4-06 | Edición de plantas y visualización | Edición de plantas con la API existente; diagrama de bloques, ecuación legible, matrices y respuesta al escalón en la vista de planta; diagramas de composición del controlador y del lazo; curvas de funciones de membresía mediante endpoint de solo lectura `POST /api/v1/fuzzy/membership-preview` que reutiliza el dominio; refuerzo del arranque de pruebas (Vite warmup y helper `gotoApp`) | `PlantsPanel.tsx`, `PlantVisual.tsx`, `BlockFlow.tsx`, `MembershipPreview.tsx`, `ControllersPanel.tsx`, `SimulationsPanel.tsx`, `FuzzySystemsPanel.tsx`, `backend/src/labvirtual/api/routes.py`, `schemas.py`, `test_api_membership_preview.py`; `9 passed` |
| F4-07 | Resultados enfocados sin apilamiento | Un solo resultado activo por vez en «Herramientas clásicas» con selector de resultados; desplazamiento y foco automáticos del resultado recién calculado; mismo comportamiento en superficie, evaluación, importación/exportación difusa, comparación y detalle de simulación; respeto de `prefers-reduced-motion` | `ClassicToolsPanel.tsx`, `FuzzySystemsPanel.tsx`, `ComparisonPanel.tsx`, `SimulationsPanel.tsx`, `hooks/useResultFocus.ts`, `ui.spec.ts`; `9 passed` |

## Pendientes heredados ya cerrados antes de este esfuerzo

Se revisaron para comprobar que no quedaba ninguno abierto fuera del `README.md`:

| Pendiente previo | Estado | Evidencia |
|---|---|---|
| Lugar de raíces con seguimiento de ramas y puntos de bifurcación | Cerrado en commit anterior | `docs/fase3-lugar-raices-ramas.md`, `backend/tests/test_root_locus_branches.py` |
| Sintonización Cohen-Coon, ajuste FOPDT desde CSV y ajuste manual | Cerrado en commits anteriores | `docs/fase3-sintonizacion-fopdt.md`, `backend/tests/test_tuning_fopdt.py`, `backend/tests/test_api_tuning_fopdt.py` |
| Exportación JSON de análisis y sintonización | Cerrado en commit anterior; ahora ampliado con guardado persistente | `docs/fase3-exportacion-analisis.md`, `backend/tests/test_api_analysis_export.py` |
| Intercambio FIS/JSON con vista previa y pérdidas | Cerrado en commit anterior; ahora ampliado con JSON heredado | `docs/fase3-intercambio-fis-json.md`, `backend/tests/test_fuzzy_exchange.py`, `backend/tests/test_api_fuzzy_exchange.py` |
| Superficies de dos entradas | Cerrado en commit anterior; ahora ampliado a una y más de dos entradas y mapa de calor | `docs/fase3-superficies.md`, `backend/tests/test_api_surface.py` |
| Catálogo de ejemplos propios | Cerrado en commit anterior; el catálogo del legado queda bloqueado | `docs/fase3-ejemplos.md`, `backend/tests/test_api_examples.py` |
| Comparación de ejecuciones (tabla de métricas y configuración) | Cerrado en commit anterior; ahora ampliado con superposición y exportación conjunta | `docs/fase3-comparacion.md`, `backend/tests/test_api_comparison.py` |

## Bloqueos externos

### B-01 · Catálogo curado del legado (P-12)

- **Motivo:** la licencia de los archivos del repositorio legado (`Ejemplo de controladores difusos/`, 22 JSON y 8 FIS) no está aclarada. La ADR 0005 prohíbe copiarlos al repositorio sin autorización; no se ha copiado ni inventado contenido.
- **Qué se requeriría para desbloquear:** autorización escrita o licencia compatible para reutilizar los archivos, clasificación funcional de los 22 JSON/8 FIS y revisión de que cada ejemplo es correcto y útil antes de incorporarlo al catálogo.
- **Estado en código:** el catálogo propio sigue disponible; no se añadieron entradas del legado.

### B-02 · Corpus comparativo del legado y validación de paridad (P-13)

- **Motivo:** el corpus comparativo (archivos de MATLAB/SciLab, resultados y tablas de la tesis) sigue sujeto a revisión de licencias y a autorización para ejecutar el software legado. No se copiaron datos en este repositorio.
- **Qué se requeriría para desbloquear:** licencia/autorización del corpus, selección mínima de casos con condiciones reproducibles y ejecución controlada del software antiguo o de los casos de referencia. La validación actual del núcleo se apoya en casos analíticos, propiedades, convergencia y referencias independientes (`scikit-fuzzy` y recurrencias propias), que no se sustituyen por el legado.
- **Impacto:** no bloquea la Fase 4 ni las capacidades funcionales de la versión 1.0; queda declarado como brecha de validación comparativa.

### B-03 · Licencia del proyecto e inventario formal de licencias (P-14)

- **Motivo:** la licencia del proyecto está pendiente de definición y el inventario formal de licencias de dependencias y datos no se ha decidido. Es una decisión de producto/legal, no una capacidad de código.
- **Qué se requeriría para desbloquear:** decisión de los responsables del proyecto sobre la licencia, revisión de dependencias (incluidas las de desarrollo usadas como oráculo) y publicación de `LICENSE`/avisos de terceros. Mientras tanto se mantiene la restricción de no incorporar datos del legado.

## Matriz de cobertura final

| Capacidad | Dominio/backend | Persistencia | API | UI | Pruebas |
|---|---|---|---|---|---|
| Plantas en espacio de estados | Sí | Sí (`representation=state_space`) | Sí | Sí | Backend + E2E |
| Discretización (7 métodos) | Sí (adaptador) | Sí (nueva planta discreta) | Sí | Sí | Backend + E2E |
| Retardo continuo | Sí (frecuencia exacta, simulación exacta por tramos, Padé en raíces) | Sí (`delay_seconds`) | Sí | Sí | Backend |
| Análisis y sintonización persistidos | Sí | Sí (`analysis_runs` + artefacto) | Sí (guardar/listar/ver/descargar) | Sí (guardar/listar/descargar) | Backend + E2E |
| JSON heredado | Sí (adaptador Mamdani con pérdidas) | Sí (al confirmar) | Sí (vista previa/confirmar) | Sí (archivo + vista previa) | Backend + E2E |
| Editor difuso multivariable | Sí | Sí | Sí (create/PATCH) | Sí (estructurado) | Backend + E2E |
| Superficies 1D/2D/>2D + mapa de calor | Sí | — | Sí (`fixed_inputs`) | Sí (SVG + tabla) | Backend + E2E |
| Comparación 2–4 con superposición y exportación | Sí | — | Sí (`download=true`, `format=json|csv`) | Sí (gráfica + descargas) | Backend + E2E |
| Controladores híbridos | Sí (bloques + motor difuso) | Sí (definición + enlaces) | Sí | Sí (editor de bloques/plantillas) | Backend + E2E |
| Bloques de sensor/actuador | Sí (ganancia, sesgo, filtro, saturación) | Sí (instantánea del escenario) | Sí | Sí | Backend + E2E parcial (actuador) |
| Pruebas UI automatizadas | — | — | — | — | Playwright + axe (9 pruebas E2E) |

## Estado final

- **Fase 3:** cobertura funcional cerrada y verificada; los únicos elementos abiertos son los bloqueos externos B-01, B-02 y B-03.
- **Fase 4:** cerrada el 2026-12-17 conforme a la ADR 0008 con enfoque incremental; queda como limitación declarada la validación con personas usuarias y lector de pantalla real, a completar en la Fase 5.
- **Pruebas:** 279 pruebas de backend en `backend/tests` y 9 pruebas de UI en `frontend/tests/e2e`; la suite completa de backend, las compuertas de calidad y la suite E2E están documentadas en `docs/agent-handoff.md`, `docs/fase3-pruebas-ui.md` y `docs/fase4-mejora-ui-ux.md`.
- **Consola Jupyter de `Main Console`:** sigue completamente excluida (ADR 0002); no se reevaluó como pendiente.
- **Plantas no lineales:** no forman parte del alcance de la versión 1.0 descrita en el plan maestro; no se registran como pendiente abierto.
