# Handoff para la próxima sesión

- **Última actualización:** 2026-12-16
- **Estado:** Fase 0 cerrada (M0); Fase 1 cerrada con brecha declarada del corpus del legado (licencias pendientes); Fase 2 implementada (primera entrega operativa + edición API + respaldo/restauración); **Fase 3 en curso con análisis clásico, sintonización, FIS/JSON, superficies, comparación, ejemplos y exportación JSON**; plan actualizado con **Fase 4 · Mejora final de UI/UX** (ADR 0008) antes de la versión 1.0
- **Repositorio:** entorno contenedor, dominio difuso/control/simulación/análisis clásico, persistencia SQLite/Alembic, API REST `/api/v1`, trabajador con cola, artefactos CSV/JSON, respaldo/restauración y UI React
- **Último commit:** comprobar con `git log -1`
- **Guía operativa obligatoria:** [AGENTS.md](../AGENTS.md)
- **Detalle de las etapas:** [M1](m1-implementacion.md), [Fase 1 · Simulación](fase1-simulacion.md), [Fase 2 · Primera entrega operativa](fase2-primera-entrega.md), [Respaldo y restauración](respaldo-restauracion.md), [Fase 3 · Análisis clásico](fase3-analisis-clasico.md), [Fase 3 · Intercambio FIS/JSON](fase3-intercambio-fis-json.md), [Fase 3 · Superficies](fase3-superficies.md), [Fase 3 · Comparación](fase3-comparacion.md), [Fase 3 · Sintonización FOPDT](fase3-sintonizacion-fopdt.md), [Fase 3 · Ejemplos](fase3-ejemplos.md), [Fase 3 · Exportación](fase3-exportacion-analisis.md) y [Fase 3 · Ramas del lugar de raíces](fase3-lugar-raices-ramas.md)

## Resumen

El producto será un laboratorio web completo de control con Mamdani y Takagi-Sugeno-Kang, persistencia SQLite, análisis clásico, sintonización, simulación y resultados trazables. El alcance final está aprobado; no se trata de un producto mínimo.

M0 dejó aprobadas las decisiones bloqueantes en [docs/adr/README.md](adr/README.md). La consola Jupyter y los prototipos de `Main Console` están excluidos completamente.

La Fase 1 queda cerrada con una brecha declarada: su núcleo (entorno contenedor, motores Mamdani/TSK, simulación en lazo cerrado, validación analítica, propiedades y referencias independientes) está implementado y verificado, pero el corpus comparativo del legado no se incorporó porque la licencia sigue pendiente (ADR 0005). No se copiaron datos ni código del legado; la ejecución del software antiguo sigue sin hacerse. Esta brecha no bloquea las fases operativas.

La Fase 2 está implementada y verificada de punta a punta: una simulación se crea desde la API o la UI, se encola en SQLite, la ejecuta un proceso trabajador separado, queda persistida con su instantánea y sus artefactos, se recupera por API y se exporta como CSV/JSON. Como pendientes tempranos se añadieron la edición de sistemas difusos y controladores por API y el respaldo/restauración de base y artefactos.

La Fase 3 está en curso con un corte amplio de análisis clásico y sintonización PID: respuesta en frecuencia (Bode, con vistas Nyquist y Nichols), márgenes, polos/ceros, respuesta al escalón e impulso en lazo abierto, lugar de las raíces con ramas y puntos de bifurcación, Ziegler-Nichols por ciclo límite, Cohen-Coon y ajuste FOPDT desde CSV, ajuste manual en lazo cerrado, exportación JSON de análisis/sintonización, exportación/importación FIS/JSON con vista previa y pérdidas, superficies numéricas para sistemas de dos entradas, comparación de ejecuciones y catálogo de ejemplos propios. **La Fase 3 no está cerrada**: faltan espacio de estados en persistencia/API/UI, discretización, retardo continuo, editor completo de variables múltiples, guardado persistente de análisis, adaptador del JSON heredado, superficies con más de dos entradas o mapa de calor, superposición gráfica/exportación conjunta de comparaciones, esquemas híbridos y bloques de sensor/accionador/saturación/filtros, catálogo curado del legado y pruebas de UI automatizadas. El plan incorpora una Fase 4 dedicada a la mejora final de UI/UX (agrupación para usuarios, coherencia visual, accesibilidad y pruebas de uso) entre la Fase 3 y la versión 1.0; la versión 1.0 pasa a Fase 5 y la evolución a Fase 6.

## Qué está hecho

- **Entorno y calidad:** `compose.yaml`, `compose.podman.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example` y `scripts/{compose,test,quality}.sh`. Servicios `api`, `worker` y `frontend` con UID/GID 1000, sin socket del motor ni privilegios; volúmenes `labvirtual-data` y `labvirtual-frontend-node-modules`. Puertos locales por defecto: API `18080`, frontend `15173`, solo en `127.0.0.1`. El puerto interno de la API en Compose queda fijo en `18080` para que el proxy de Vite (`http://api:18080`) no dependa del puerto público configurado.
- **Dominio difuso puro** (`backend/src/labvirtual/domain/fuzzy/`): 11 funciones de membresía con semántica scikit-fuzzy 0.4.1, operadores explícitos, Mamdani (malla 1001/501, implicación mínimo/producto, agregación máximo, cinco defuzzificaciones, reglas de empate) y TSK de orden 0/1 con promedio ponderado y errores tipificados.
- **Dominio de control y simulación** (`domain/control/`, `domain/simulation/`): plantas de transferencia y espacio de estados, PID con anti-windup, bloque difuso, `OpenLoopController` para análisis, escenario, referencia paso, solucionador como puerto y lazo cerrado SISO estrictamente propio continuo/discreto. Adaptadores `infrastructure/control/adapter.py` y `solver.py`.
- **Dominio de análisis clásico** (`domain/analysis/`): `frequency_response` (continuo/discreto, con retardo discreto), `stability_margins` (margen de ganancia/fase, cruces y magnitud en cruce de fase), `poles_zeros`, `step_response` e `impulse_response` en lazo abierto reutilizando el simulador, `root_locus` con ramas y puntos de bifurcación (`RootLocusBranchPoint`), `ziegler_nichols_ultimate` para P/PI/PID, `cohen_coon` y `fit_fopdt_step` para ajuste FOPDT. `AnalysisService` en `application/analysis_service.py` (incluye ajuste manual en lazo cerrado) y endpoints en `/api/v1/plants/{id}/analysis/*` y `/tuning`.
- **Aplicación:** `application/fuzzy_codec.py`, `application/fuzzy_exchange.py` (JSON nativo y FIS con pérdidas), `application/surface_service.py`, `application/comparison_service.py`, `application/examples_service.py`, `application/simulations.py`, `application/services.py` (incluye edición de sistemas difusos y controladores), `application/execution.py`, `application/analysis_service.py`, `application/ports.py`, `application/errors.py`, `application/models.py` y `application/artifacts.py`.
- **Persistencia SQLite** (`infrastructure/persistence/`): modelos SQLAlchemy 2, migración inicial Alembic `558e8cd9c2a7`, `upgrade_database()` con bloqueo de archivo, WAL/foreign keys/busy timeout, repositorio con proyectos, plantas, sistemas difusos normalizados (crear y actualizar), controladores, cola de simulaciones, resultados y artefactos. Resultados como artefactos (`<artifacts_dir>/<project_id>/<simulation_id>/timeseries.csv` y `result.json`) con SHA-256 y tamaño.
- **Respaldo y restauración** (`infrastructure/backup.py`, CLI `labvirtual.backup`): archivo `.tar.gz` con manifiesto, base consistente vía API de backup SQLite, artefactos con checksums y validación en restauración; comandos y garantías en [Respaldo y restauración](respaldo-restauracion.md).
- **API REST** (`api/`): `/health`, `/api/v1/projects`, `/plants` (+ análisis clásico y sintonización), `/fuzzy-systems` (+ `/evaluate`, PATCH, exportación/importación FIS/JSON con vista previa y `/surface`), `/controllers` (+ PATCH), `/simulations` (+ cancelación, resultado y descarga de artefactos), `/projects/{id}/comparisons`, `/examples` (+ instanciación). Errores JSON tipificados; CORS configurado; documentación OpenAPI en `/docs`.
- **Trabajador** (`trabajador/__main__.py`): cola persistida, reclamo atómico `queued -> running`, cancelación solicitada, heartbeat, recuperación de trabajos abandonados, cierre `succeeded/failed/cancelled`, escritura atómica de artefactos. No importa FastAPI.
- **UI React** (`frontend/src/`): catálogo de ejemplos, flujo de proyecto, plantas, sistemas difusos Mamdani/TSK con términos y reglas, prueba de inferencia, intercambio FIS/JSON, superficies, controladores, simulaciones con historial/estado/progreso/cancelación, resultado con métricas/series/configuración/descargas, comparación de ejecuciones y panel «Herramientas clásicas» con Bode, Nyquist, Nichols, márgenes, polos/ceros, escalón, impulso, lugar de las raíces y sintonización (Ziegler-Nichols, Cohen-Coon, CSV FOPDT y manual en lazo cerrado). Formularios etiquetados, tablas accesibles, gráficos SVG con título/descripción y tabla alternativa, foco visible y validación nativa. El navegador no calcula.
- **Pruebas:** **257 casos** entre dominio, simulación, análisis clásico, persistencia, migraciones, API, cola/trabajador, respaldo, CLI, intercambio FIS/JSON, superficies, comparación, sintonización FOPDT/manual, exportación JSON, ejemplos y flujo end-to-end; archivos nuevos de las rondas: `test_analysis.py`, `test_api_phase3.py`, `test_backup.py`, `test_fuzzy_exchange.py`, `test_api_fuzzy_exchange.py`, `test_api_surface.py`, `test_api_comparison.py`, `test_tuning_fopdt.py`, `test_api_tuning_fopdt.py`, `test_api_examples.py`, `test_api_analysis_export.py`, `test_root_locus_branches.py`.

## Entorno y comandos verificados

- **Motores:** Docker 29.7.2 con Docker Compose v5.5.0 y Podman 5.7.0 sin root con `podman-compose` 1.5.0. `scripts/compose.sh` prefiere Podman sin root si está disponible; se puede forzar con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. Con Podman añade `compose.podman.yaml` (`userns_mode: keep-id`) y usa `--in-pod false`.
- **Versiones fijadas:** `python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`; bloqueos en `backend/uv.lock` y `frontend/pnpm-lock.yaml`. SQLAlchemy 2.1.x, Alembic 1.20.x y Pydantic 2.x están en dependencias de ejecución del backend.
- **Comandos reales:**
  - `./scripts/compose.sh build`
  - `./scripts/test.sh -q`
  - `./scripts/quality.sh`
  - `./scripts/compose.sh up -d --build`
  - `./scripts/compose.sh down` (conserva volúmenes; `--volumes` los elimina)
  - `./scripts/compose.sh run --rm --no-deps api python -m labvirtual.backup create|restore ...` (ver [Respaldo y restauración](respaldo-restauracion.md))
  - `CONTAINER_ENGINE=docker ./scripts/quality.sh` para forzar Docker
- **Verificación de la ronda:**
  - `pytest`: **257 passed** en contenedor. La verificación con Podman sin root incluyó el flujo HTTP de la Fase 2 y los endpoints de la Fase 3 con el stack real: Bode, márgenes (tercer orden: $K_u=6$, $T_u=2\pi/\sqrt{2}$), polos/ceros, escalón, impulso, lugar de las raíces, sintonización Ziegler-Nichols/Cohen-Coon/CSV, exportación FIS y superficie de dos entradas. En navegador se comprobó que la UI muestra el intercambio FIS/JSON, el formulario de superficies, la comparación y el selector de métodos de sintonización sin errores de consola; el catálogo de ejemplos, la exportación JSON y las ramas del lugar de raíces están cubiertos por pruebas de API/dominio y build del frontend.
  - Navegador real en `http://127.0.0.1:15173` (Chrome DevTools): proyecto con plantas de primer/tercer orden; se probaron Bode, Nyquist, Nichols, márgenes, polos/ceros, escalón, impulso, lugar de las raíces y sintonización, con gráficos y tablas; sin errores en consola. Lighthouse snapshot: Accesibilidad 100, Best Practices 100.
  - `ruff check`, `ruff format --check`, `mypy` estricto y `pnpm build`: correctos. La última ronda se cerró con `./scripts/quality.sh` (Podman sin root) y `CONTAINER_ENGINE=docker ./scripts/quality.sh`: **257 passed** y compuertas correctas en ambos motores.
  - Las migraciones se aplican automáticamente al arrancar API y trabajador; base y artefactos viven en `/data` dentro de `labvirtual-data`.

## Decisiones de implementación

- **Cierre de Fase 1:** brecha del corpus del legado registrada por licencia; no se afirma que el corpus esté incorporado.
- **Persistencia y cola:** SQLite con SQLAlchemy 2 y Alembic; resultados en artefactos; cola en `simulations`; un solo trabajador suficiente para el modo local monousuario. El respaldo usa la API de backup SQLite y valida manifiesto/checksums/tamaños; restauración sin `--force` se niega si hay datos.
- **Edición de configuraciones:** PATCH de sistemas difusos conserva el tipo de inferencia, reescribe la definición normalizada y rechaza el cambio si deja incompatibles los controladores existentes (`controlador_incompatible`). PATCH de controladores valida de nuevo la definición y la relación con el sistema difuso; un `input_map` debe declarar exactamente las entradas del sistema y la salida debe existir.
- **Instantánea de ejecución:** al encolar se guarda `resolved_snapshot_json` con planta, controlador, sistema difuso, escenario, solucionador y versiones; editar o archivar después no altera el trabajo. El trabajador ejecuta solo la instantánea.
- **Cancelación y recuperación:** `cancel_requested` en trabajos `running`; el trabajador comprueba la bandera antes y después de calcular. Los trabajos con latido caducado vuelven a `queued` o pasan a `cancelled` si tenían cancelación solicitada.
- **Artefactos:** escritura atómica temporal + `os.replace`, verificación de ruta relativa y checksum/tamaño en lectura; un archivo ausente o alterado devuelve `artefacto_faltante`/`artefacto_corrupto`.
- **API:** `/api/v1` versionada, FastAPI y Pydantic v2; DELETE archiva lógicamente; validaciones de dominio también en creación. La UI usa proxy de Vite `/api` y no necesita CORS en su flujo. El puerto interno de Compose es fijo `18080`; el público se controla con `LABVIRTUAL_API_PORT`.
- **Análisis clásico (cortes implementados):** fase desenrollada con `numpy.unwrap`; malla logarítmica; frecuencias discretas limitadas a Nyquist; retardo discreto incluido en frecuencia y rechazado en polos/ceros, escalón/impulso y lugar de raíces; retardo continuo rechazado. Márgenes y Ziegler-Nichols devuelven error explícito si no hay cruce; no se inventan valores. `step_response` e `impulse_response` son de planta en lazo abierto y reutilizan el simulador existente; el impulso continuo es un pulso de área unitaria de duración `step`. El lugar de las raíces es un barrido de $K$ con raíces ordenadas por ganancia, ramas seguidas por proximidad y puntos de bifurcación reales detectados por el wronskiano. Nyquist y Nichols se derivan de la respuesta en frecuencia. La exportación JSON está disponible con `?download=true`.
- **Sintonización:** Ziegler-Nichols por cruce de fase $-180^\circ$; Cohen-Coon sobre FOPDT (retardo positivo); ajuste FOPDT por dos puntos desde CSV con diagnóstico RMSE y validación de estado estacionario; ajuste manual mediante simulación en lazo cerrado. La UI permite los cuatro métodos y la descarga JSON; el guardado persistente como ejecución/artefacto queda pendiente.
- **UI:** formularios estructurados; el editor inicial de sistemas difusos se limita a una entrada `error` y una salida `control` (la API admite definiciones más generales y ya permite PATCH). Las herramientas clásicas muestran los datos del servidor con SVG + tablas alternativas; el estado inicial vacío significa estado cero automático.
- **Dependencias:** `scikit-fuzzy` 0.5.0 solo para pruebas; `control` 0.10.2 y `scipy` en ejecución; `pnpm` con `allowBuilds` para `esbuild`.
- **Puertos:** API `18080` y frontend `15173` por defecto, solo en `127.0.0.1`, configurables en `.env`.

## Próximo hito y pendientes

1. **Fase 3 · análisis y simulación:** plantas en espacio de estados en persistencia/API/UI, métodos de discretización, retardo continuo y guardado persistente de análisis como ejecución/artefacto.
2. **Fase 3 · diseño difuso y simulación:** editor completo de variables múltiples, adaptador del JSON heredado, superficies de más de dos entradas o mapa de calor, esquemas híbridos y bloques de sensor/accionador/saturación/filtros.
3. **Fase 3 · plataforma:** superposición gráfica y exportación conjunta de comparaciones, catálogo curado del legado y pruebas de UI/navegador automatizadas.
4. **Fase 4 · Mejora final de UI/UX:** agrupación por tareas, navegación, sistema visual, estados, accesibilidad y validación con usuarios; no añade funciones fuera de alcance. La versión 1.0 pasa a Fase 5 y la evolución a Fase 6 (ADR 0008).
5. **Licencias:** revisar y ejecutar la validación comparativa con el legado cuando exista autorización; no incorporar archivos del legado sin esa revisión.
6. Evaluar con el usuario las preguntas abiertas: licencias del proyecto/corpus, retención de resultados, plataforma de CI y validación con usuarios.

## Archivos relevantes de esta ronda

- `backend/src/labvirtual/domain/analysis/` (`frequency.py`, `step.py`, `rootlocus.py`, `tuning.py`, `errors.py`, `__init__.py`)
- `backend/src/labvirtual/domain/control/controllers.py` y `__init__.py` (`OpenLoopController`)
- `backend/src/labvirtual/application/{analysis_service,services,simulations,execution,fuzzy_codec,fuzzy_exchange,surface_service,comparison_service,examples_service,models,artifacts,ports,errors}.py`
- `backend/src/labvirtual/infrastructure/{backup.py,artifacts/store.py,persistence/...}` y `labvirtual/backup.py`
- `backend/src/labvirtual/api/{app,routes,schemas,serializers}.py`
- `backend/src/labvirtual/trabajador/__main__.py`
- `frontend/src/{api.ts,App.tsx,styles.css}` y `frontend/src/components/`
- `backend/tests/{test_analysis.py,test_api_phase3.py,test_backup.py,test_api_phase2.py,test_worker_queue.py,test_migrations.py,test_fuzzy_exchange.py,test_api_fuzzy_exchange.py,test_api_surface.py,test_api_comparison.py,test_tuning_fopdt.py,test_api_tuning_fopdt.py,test_api_examples.py,test_api_analysis_export.py,test_root_locus_branches.py}`
- `docs/fase3-analisis-clasico.md`, `docs/fase3-intercambio-fis-json.md`, `docs/fase3-superficies.md`, `docs/fase3-comparacion.md`, `docs/fase3-sintonizacion-fopdt.md`, `docs/fase3-ejemplos.md`, `docs/fase3-exportacion-analisis.md`, `docs/fase3-lugar-raices-ramas.md` y `docs/respaldo-restauracion.md`

## Recursos de referencia

- [Guía operativa AGENTS](../AGENTS.md)
- [Plan maestro](plans/00-plan-maestro.md)
- [Auditoría del legado](plans/01-auditoria-legado.md)
- [Dominio y motores](plans/02-dominio-motor-difuso.md)
- [Arquitectura](plans/03-arquitectura-backend.md)
- [Persistencia](plans/04-persistencia-sqlite.md)
- [Interfaz web](plans/05-ui-ux-web.md)
- [Pruebas](plans/06-pruebas-verificacion-matematica.md)
- [Infraestructura](plans/07-infraestructura-despliegue-evolucion.md)
- [Decisiones aprobadas](adr/README.md)
- [Implementación M1](m1-implementacion.md)
- [Fase 1 · Simulación](fase1-simulacion.md)
- [Fase 2 · Primera entrega operativa](fase2-primera-entrega.md)
- [Respaldo y restauración](respaldo-restauracion.md)
- [Fase 3 · Análisis clásico](fase3-analisis-clasico.md)

El código legado, la tesis en LaTeX, el corpus de comparación y los ejemplos **no están copiados en este repositorio**. Se citan en la auditoría a partir de [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`.

## Al cerrar la próxima sesión

Actualiza este archivo con: estado real, comandos que funcionan, decisiones nuevas, archivos relevantes y el siguiente paso. Si cambia una decisión aprobada, añade una ADR; no reescribas la anterior.
