# Handoff para la próxima sesión

- **Última actualización:** 2026-12-15
- **Estado:** Fase 0 cerrada (M0); Fase 1 cerrada con brecha declarada del corpus del legado (licencias pendientes); **Fase 2 · primera entrega operativa implementada y verificada**
- **Repositorio:** entorno contenedor, dominio difuso/control/simulación, persistencia SQLite/Alembic, API REST `/api/v1`, trabajador con cola, artefactos CSV/JSON y UI React inicial
- **Último commit:** comprobar con `git log -1`
- **Guía operativa obligatoria:** [AGENTS.md](../AGENTS.md)
- **Detalle de las etapas:** [M1 · Entorno y contrato de motores](m1-implementacion.md), [Fase 1 · Contrato y núcleo de simulación](fase1-simulacion.md) y [Fase 2 · Primera entrega operativa](fase2-primera-entrega.md)

## Resumen

El producto será un laboratorio web completo de control con Mamdani y Takagi-Sugeno-Kang, persistencia SQLite, análisis clásico, sintonización, simulación y resultados trazables. El alcance final está aprobado; no se trata de un producto mínimo.

M0 dejó aprobadas las decisiones bloqueantes en [docs/adr/README.md](adr/README.md). La consola Jupyter y los prototipos de `Main Console` están excluidos completamente.

La Fase 1 queda cerrada con una brecha declarada: su núcleo (entorno contenedor, motores Mamdani/TSK, simulación en lazo cerrado, validación analítica, propiedades y referencias independientes) está implementado y verificado, pero el corpus comparativo del legado no se incorporó porque la licencia sigue pendiente (ADR 0005). No se copiaron datos ni código del legado; la ejecución del software antiguo sigue sin hacerse. Esta brecha no bloquea la primera entrega operativa de la Fase 2.

La Fase 2 (primera entrega operativa) está implementada y verificada de punta a punta: una simulación se crea desde la API o la UI, se encola en SQLite, la ejecuta un proceso trabajador separado, queda persistida con su instantánea y sus artefactos, se recupera por API y se exporta como CSV/JSON. No se implementaron todavía edición de sistemas difusos/controladores, comparación/historial avanzado, FIS/JSON, análisis clásico ni sintonización; esas capacidades pertenecen a las siguientes fases o a ampliaciones de cobertura.

## Qué está hecho

- **Entorno y calidad:** `compose.yaml`, `compose.podman.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example` y `scripts/{compose,test,quality}.sh`. Servicios `api`, `worker` y `frontend` con UID/GID 1000, sin socket del motor ni privilegios; volúmenes `labvirtual-data` y `labvirtual-frontend-node-modules`. Puertos locales por defecto: API `18080`, frontend `15173`, solo en `127.0.0.1`. El puerto interno de la API en Compose queda fijo en `18080` para que el proxy de Vite (`http://api:18080`) no dependa del puerto público configurado.
- **Dominio difuso puro** (`backend/src/labvirtual/domain/fuzzy/`): 11 funciones de membresía con semántica scikit-fuzzy 0.4.1, operadores explícitos, Mamdani (malla 1001/501, implicación mínimo/producto, agregación máximo, cinco defuzzificaciones, reglas de empate) y TSK de orden 0/1 con promedio ponderado y errores tipificados. Sin dependencias de infraestructura.
- **Dominio de control y simulación** (`domain/control/`, `domain/simulation/`): plantas de transferencia y espacio de estados, PID con anti-windup, bloque difuso, escenario, referencia paso, solucionador como puerto y lazo cerrado SISO estrictamente propio continuo/discreto. Adaptadores `infrastructure/control/adapter.py` y `solver.py`.
- **Aplicación:** `application/fuzzy_codec.py` (diccionario de intercambio y validación de sistemas), `application/simulations.py` (resolución de planta/controlador/escenario, instantánea y reconstrucción), `application/services.py` (casos de uso y validaciones), `application/execution.py` (ejecución de trabajos y artefactos), `application/ports.py`, `application/errors.py`, `application/models.py` y `application/artifacts.py`.
- **Persistencia SQLite** (`infrastructure/persistence/`): modelos SQLAlchemy 2, migración inicial Alembic `558e8cd9c2a7`, `upgrade_database()` con bloqueo de archivo para evitar carreras entre procesos, WAL/foreign keys/busy timeout, repositorio con proyectos, plantas, sistemas difusos normalizados, controladores, cola de simulaciones, resultados y artefactos. Resultados como artefactos (`artifacts/<project_id>/<simulation_id>/timeseries.csv` y `result.json`) con SHA-256 y tamaño.
- **API REST** (`api/`): `/health`, `/api/v1/projects`, `/plants`, `/fuzzy-systems` (+ `/evaluate`), `/controllers`, `/simulations` (+ cancelación, resultado y descarga de artefactos). Errores JSON tipificados; CORS configurado para el origen del frontend; documentación OpenAPI en `/docs`.
- **Trabajador** (`trabajador/__main__.py`): cola persistida, reclamo atómico `queued -> running`, cancelación solicitada, heartbeat, recuperación de trabajos abandonados, cierre `succeeded/failed/cancelled`, escritura atómica de artefactos. No importa FastAPI.
- **UI inicial React** (`frontend/src/`): proyectos, plantas, sistemas difusos Mamdani/TSK con términos y reglas, prueba de inferencia en servidor, controladores PID/difusos, simulaciones con historial/estado/progreso/cancelación, resultado con métricas/series/configuración usada y descargas. Formularios etiquetados, regiones y tablas accesibles, foco visible y validación nativa. El navegador no calcula; todo pasa por la API.
- **Pruebas:** **217 casos** entre dominio, simulación, persistencia, migraciones, API, cola/trabajador y flujo end-to-end; se añadieron `conftest.py`, `test_api_phase2.py`, `test_worker_queue.py` y `test_migrations.py`.

## Entorno y comandos verificados

- **Motores:** Docker 29.7.2 con Docker Compose v5.5.0 y Podman 5.7.0 sin root con `podman-compose` 1.5.0. `scripts/compose.sh` prefiere Podman sin root si está disponible; se puede forzar con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. Con Podman añade `compose.podman.yaml` (`userns_mode: keep-id`) y usa `--in-pod false`.
- **Versiones fijadas:** `python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`; bloqueos en `backend/uv.lock` y `frontend/pnpm-lock.yaml`. SQLAlchemy 2.1.x, Alembic 1.20.x y Pydantic 2.x se añadieron a las dependencias de ejecución del backend.
- **Comandos reales:**
  - `./scripts/compose.sh build`
  - `./scripts/test.sh -q`
  - `./scripts/quality.sh`
  - `./scripts/compose.sh up -d --build`
  - `./scripts/compose.sh down` (conserva volúmenes; `--volumes` los elimina)
  - `CONTAINER_ENGINE=docker ./scripts/quality.sh` para forzar Docker
- **Verificación de esta ronda:**
  - `pytest`: **217 passed** con Docker. La API/worker reales se levantaron con Docker, se creó una simulación TSK por HTTP, el worker la ejecutó, el resultado devolvió 11 muestras y los artefactos descargados coincidieron con su SHA-256.
  - Navegador real en `http://127.0.0.1:15173` (Chrome DevTools): la UI cargó el proyecto, permitió seleccionar la simulación y mostró resultado, tabla, configuración y artefactos; sin errores en consola. Lighthouse snapshot: Accesibilidad 100 y Best Practices 100.
  - `ruff check`, `ruff format --check`, `mypy` estricto y `pnpm build`: correctos. También se verificó con Podman sin root (imagen backend reconstruida con SQLAlchemy/Alembic): flujo TSK real, artefactos y persistencia de proyecto/simulación tras `down` y `up -d`; calidad completa con Podman: **217 passed**.
  - Las migraciones se aplican automáticamente al arrancar API y trabajador; el bloqueo de archivo evita carreras. La base y los artefactos viven en `/data` dentro de `labvirtual-data`.

## Decisiones de implementación

- **Cierre de Fase 1:** se registra la brecha del corpus del legado por licencia y se cierra el resto con evidencia; no se afirma que el corpus esté incorporado.
- **Persistencia:** SQLite con SQLAlchemy 2 y Alembic; resultados en artefactos y no como filas por muestra; cola en la propia tabla `simulations`; un solo trabajador es suficiente para el modo local monousuario.
- **Instantánea de ejecución:** al encolar se guarda `resolved_snapshot_json` con planta, controlador, sistema difuso, escenario, solucionador y versiones; editar o archivar después no altera el trabajo. El trabajador ejecuta solo la instantánea.
- **Cancelación y recuperación:** `cancel_requested` en trabajos `running`; el trabajador comprueba la bandera antes y después de calcular. Los trabajos con latido caducado vuelven a `queued` o pasan a `cancelled` si tenían cancelación solicitada.
- **Artefactos:** escritura atómica temporal + `os.replace`, verificación de ruta relativa y checksum/tamaño en lectura; un archivo ausente o alterado devuelve `artefacto_faltante`/`artefacto_corrupto`.
- **API:** `/api/v1` versionada, FastAPI y Pydantic v2; DELETE archiva lógicamente; validaciones de dominio también en creación. La UI usa proxy de Vite `/api` y no necesita CORS en su flujo. El puerto interno de Compose es fijo `18080`; el público se controla con `LABVIRTUAL_API_PORT`.
- **UI:** formularios estructurados con ejemplos guiados Mamdani/TSK; el editor inicial se limita a una entrada `error` y una salida `control`, mientras la API admite definiciones más generales. Cada elemento de la UI muestra la configuración usada y enlaces de descarga; no reimplementa fórmulas.
- **Dependencias:** `scikit-fuzzy` 0.5.0 solo para pruebas; `control` 0.10.2 y `scipy` en ejecución; `pnpm` con `allowBuilds` para `esbuild`.
- **Puertos:** API `18080` y frontend `15173` por defecto, solo en `127.0.0.1`, configurables en `.env` (`LABVIRTUAL_API_PORT`, `LABVIRTUAL_FRONTEND_PORT`, `LABVIRTUAL_FRONTEND_ORIGIN`).

## Próximo hito y pendientes

1. Ampliar cobertura de la Fase 2/3: edición de sistemas difusos y controladores, historial/comparación, superficies, importación/exportación FIS/JSON, análisis clásico y sintonización.
2. Revisar licencias y ejecutar la validación comparativa con el legado cuando exista autorización; no incorporar archivos del legado sin esa revisión.
3. Añadir pruebas de UI/navegador automatizadas si el coste se justifica; la verificación actual de UI fue manual en navegador real y por build.
4. Evaluar con el usuario las preguntas abiertas: licencias del proyecto/corpus, retención de resultados, plataforma de CI y validación con usuarios.

## Archivos relevantes de esta ronda

- `backend/src/labvirtual/application/{simulations,services,execution,fuzzy_codec,models,artifacts,ports,errors}.py`
- `backend/src/labvirtual/infrastructure/persistence/{models,database,repository,migrations.py}` y `migrations/`
- `backend/src/labvirtual/infrastructure/artifacts/store.py`
- `backend/src/labvirtual/api/{app,routes,schemas,serializers}.py`
- `backend/src/labvirtual/trabajador/__main__.py`
- `frontend/src/{api.ts,App.tsx,styles.css}` y `frontend/src/components/`
- `backend/tests/{conftest.py,test_api_phase2.py,test_worker_queue.py,test_migrations.py}`
- `docs/fase2-primera-entrega.md`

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

El código legado, la tesis en LaTeX, el corpus de comparación y los ejemplos **no están copiados en este repositorio**. Se citan en la auditoría a partir de [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`.

## Al cerrar la próxima sesión

Actualiza este archivo con: estado real, comandos que funcionan, decisiones nuevas, archivos relevantes y el siguiente paso. Si cambia una decisión aprobada, añade una ADR; no reescribas la anterior.
