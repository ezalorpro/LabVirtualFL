# Handoff para la próxima sesión

- **Última actualización:** 2026-12-15
- **Estado:** Fase 0 cerrada (M0); Fase 1 iniciada — **M1 implementado y verificado**; Fase 2 no iniciada
- **Repositorio:** entorno contenedor, dominio difuso Mamdani/TSK y pruebas; esqueletos de API, trabajador y frontend
- **Último commit:** comprobar con `git log -1`
- **Guía operativa obligatoria:** [AGENTS.md](../AGENTS.md)
- **Detalle de la etapa:** [docs/m1-implementacion.md](m1-implementacion.md)

## Resumen

El producto será un laboratorio web completo de control con Mamdani y Takagi-Sugeno-Kang, persistencia SQLite, análisis clásico, sintonización, simulación y resultados trazables. El alcance final está aprobado; no se trata de un producto mínimo.

M0 dejó aprobadas las decisiones bloqueantes en [docs/adr/README.md](adr/README.md). La consola Jupyter y los prototipos de `Main Console` están excluidos completamente.

En la sesión del 2026-12-15 se implementó la primera etapa de la Fase 1, **M1 — Entorno y contrato de motores**, con el núcleo de dominio ejecutable y sus pruebas. No se implementaron persistencia SQLite, API de negocio, cola del trabajador, interfaz funcional, simulación, plantas ni importación/exportación FIS/JSON. No se copiaron datos del legado; la ejecución del software antiguo sigue sin hacerse.

## Qué está hecho

- `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example` y `scripts/{compose,test,quality}.sh`.
- Servicios `api`, `worker` y `frontend` con usuario UID/GID 1000 por defecto, sin socket del motor ni privilegios, y volúmenes persistentes `labvirtual-data` y `labvirtual-frontend-node-modules`.
- Backend Python con `pyproject.toml`, `uv.lock`, Ruff, mypy estricto, pytest, Hypothesis y scikit-fuzzy como oráculo de pruebas.
- Dominio difuso puro en `backend/src/labvirtual/domain/fuzzy/`:
  - funciones de membresía del legado (`trimf`, `trapmf`, `gaussmf`, `gauss2mf`, `sigmf`, `dsigmf`, `psigmf`, `smf`, `zmf`, `pimf`, `gbellmf`);
  - operadores explícitos y validados;
  - Mamdani con malla configurable (1001 por defecto, 501 disponible), implicación mínimo/producto, agregación máximo y cinco métodos de defuzzificación;
  - TSK de orden 0 y 1, múltiples entradas/salidas, pesos y promedio ponderado;
  - traza opcional, errores tipificados con códigos estables y política de fuera de rango `error`/`clip`.
- API mínima con `GET /health` y versiones de semántica; trabajador en modo de espera; frontend Vite/React mínimo sin lógica de cálculo.
- Pruebas: 175 casos entre unitarios, propiedades, referencias, convergencia, validación, pureza del dominio y salud de la API.

## Entorno y comandos verificados

- **Motores verificados:** Docker 29.7.2 con Docker Compose v5.5.0 y Podman 5.7.0 sin root con `podman-compose` 1.5.0. `scripts/compose.sh` prefiere Podman sin root con `podman-compose` si está disponible y, si no, usa Docker; se puede forzar con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. Con Podman sin root añade `compose.podman.yaml` (`userns_mode: keep-id`) y ejecuta `podman-compose --in-pod false`.
- **Versiones fijadas:** `python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`; dependencias bloqueadas en `backend/uv.lock` y `frontend/pnpm-lock.yaml`.
- **Comandos reales:**
  - `./scripts/compose.sh build`
  - `./scripts/test.sh -q`
  - `./scripts/quality.sh`
  - `./scripts/compose.sh up -d --build`
  - `./scripts/compose.sh down` (conserva volúmenes; `down --volumes` los elimina)
- **Verificación de esta sesión:**
  - `pytest`: **175 passed** con Docker y con Podman sin root.
  - `ruff check`, `ruff format --check`, `mypy` estricto y `pnpm build`: correctos.
  - `down --volumes` seguido de `up -d --build`: `api` y `frontend` sanos; `worker` en ejecución; UID 1000 en los tres servicios (Docker y Podman).
  - `curl http://127.0.0.1:18080/health` devolvió `{"status":"ok","version":"0.1.0","mamdani_semantics_version":"1.0.0","tsk_semantics_version":"1.0.0"}`.
  - Un marcador en `/data/artifacts` sobrevivió a `down` y `up -d` (volumen persistente) en ambos motores.

## Decisiones de implementación de esta sesión

- **Interpretación de «primera etapa»:** [docs/plans/README.md](plans/README.md) no numera sub-etapas; se siguió el plan maestro y este handoff: Fase 1 → M1 «Entorno y contrato de motores». Para que los criterios de aceptación fueran verificables, se implementó el núcleo de dominio ejecutable además del entorno. La Fase 1 no se declara cerrada.
- **Convención de funciones de membresía:** se sigue scikit-fuzzy 0.4.1 (copia del legado): `sigmf(centro, pendiente)`, `dsigmf`/`psigmf(centro1, pendiente1, centro2, pendiente2)` y `pimf` suave (producto de `smf`/`zmf`). Está documentado en [docs/m1-implementacion.md](m1-implementacion.md).
- **Mamdani:** integración trapezoidal sobre malla configurable, 1001 por defecto, y reglas de empate explícitas para bisector y MOM/SOM/LOM.
- **TSK:** contrato separado; sin defuzzificación ni términos de salida; error `salida_tsk_no_definida` si la suma de activaciones es cero.
- **Dependencias:** `scipy` se declara en el grupo de desarrollo porque `scikit-fuzzy` 0.5.0 no declara sus dependencias en los metadatos; no se usa en el dominio de producción.
- **pnpm:** se aprobó explícitamente el script de construcción de `esbuild` en `frontend/pnpm-workspace.yaml` (`allowBuilds`), porque pnpm 12 falla por builds no revisados.
- **Puertos publicados:** la API usa `18080` y el frontend `15173` por defecto, publicados solo en `127.0.0.1`, para no chocar con puertos habituales como `8000`, `5173` o los de otras aplicaciones locales; se configuran en `.env` (`LABVIRTUAL_API_PORT`, `LABVIRTUAL_FRONTEND_PORT`, `LABVIRTUAL_FRONTEND_ORIGIN`).

## Próximo hito y pendientes

Siguiente trabajo antes de abrir la Fase 2:

1. Cerrar los casos y tolerancias comparativos de la Fase 1 con un corpus mínimo curado del legado, revisando licencias antes de incorporar cualquier archivo.
2. Definir el contrato de simulación/plantas de la Fase 1.
3. Mantener fuera de alcance hasta nueva instrucción: SQLite/Alembic, API de negocio, trabajador con cola, UI funcional, simulación y FIS/JSON (Fase 2 y posteriores).

Preguntas no bloqueantes aún abiertas: disponibilidad de MATLAB/SciLab o entorno legado ejecutable, política de licencias del proyecto y de datos de comparación, retención de resultados, plataforma de CI/alojamiento y si se requiere validación con usuarios.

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

El código legado, la tesis en LaTeX, el corpus de comparación y los ejemplos **no están copiados en este repositorio**. Se citan en la auditoría a partir de [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`.

## Al cerrar la próxima sesión

Actualiza este archivo con: estado real, comandos que funcionan, decisiones nuevas, archivos relevantes y el siguiente paso. Si cambia una decisión aprobada, añade una ADR; no reescribas la anterior.
