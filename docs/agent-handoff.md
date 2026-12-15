# Handoff para la próxima sesión

- **Última actualización:** 2026-12-15
- **Estado:** Fase 0 cerrada (M0); Fase 1 iniciada — **entorno, motores difusos y núcleo de simulación implementados y verificados**; Fase 2 no iniciada
- **Repositorio:** entorno contenedor, dominio difuso Mamdani/TSK, control/simulación y pruebas; esqueletos de API, trabajador y frontend
- **Último commit:** comprobar con `git log -1`
- **Guía operativa obligatoria:** [AGENTS.md](../AGENTS.md)
- **Detalle de las etapas:** [M1 · Entorno y contrato de motores](m1-implementacion.md) y [Fase 1 · Contrato y núcleo de simulación](fase1-simulacion.md)

## Resumen

El producto será un laboratorio web completo de control con Mamdani y Takagi-Sugeno-Kang, persistencia SQLite, análisis clásico, sintonización, simulación y resultados trazables. El alcance final está aprobado; no se trata de un producto mínimo.

M0 dejó aprobadas las decisiones bloqueantes en [docs/adr/README.md](adr/README.md). La consola Jupyter y los prototipos de `Main Console` están excluidos completamente.

La Fase 1 tiene implementadas dos etapas:

1. **M1 — Entorno y contrato de motores:** entorno contenedor con Docker/Podman + Compose, dominio difuso puro Mamdani/TSK y pruebas de aceptación.
2. **Contrato y núcleo de simulación:** plantas lineales continuas/discretas con adaptador `python-control`, controladores PID y difuso, escenario, referencia, solucionador SciPy detrás de un puerto del dominio y lazo cerrado con métricas.

Siguen sin implementarse la persistencia SQLite/Alembic, la API de negocio, la cola del trabajador, la interfaz funcional, el análisis clásico y sintonización completos, las composiciones híbridas de control, los retardos continuos, las plantas no lineales y la importación/exportación FIS/JSON. No se copiaron datos del legado; la ejecución del software antiguo sigue sin hacerse y el corpus comparativo sigue pendiente de licencias. La Fase 2 no ha comenzado.

## Qué está hecho

- `compose.yaml`, `compose.podman.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example` y `scripts/{compose,test,quality}.sh`.
- Servicios `api`, `worker` y `frontend` con usuario UID/GID 1000 por defecto, sin socket del motor ni privilegios, y volúmenes persistentes `labvirtual-data` y `labvirtual-frontend-node-modules`.
- Puertos locales por defecto: API `18080`, frontend `15173`, publicados solo en `127.0.0.1` y configurables en `.env`.
- Backend Python con `pyproject.toml`, `uv.lock`, Ruff, mypy estricto, pytest, Hypothesis y scikit-fuzzy como oráculo de pruebas. `control` 0.10.2 y `scipy` están en las dependencias de ejecución y bloqueados.
- Dominio difuso puro en `backend/src/labvirtual/domain/fuzzy/`:
  - funciones de membresía del legado (`trimf`, `trapmf`, `gaussmf`, `gauss2mf`, `sigmf`, `dsigmf`, `psigmf`, `smf`, `zmf`, `pimf`, `gbellmf`);
  - operadores explícitos y validados;
  - Mamdani con malla configurable (1001 por defecto, 501 disponible), implicación mínimo/producto, agregación máximo y cinco métodos de defuzzificación;
  - TSK de orden 0 y 1, múltiples entradas/salidas, pesos y promedio ponderado;
  - traza opcional, errores tipificados con códigos estables y política de fuera de rango `error`/`clip`.
- Dominio de control y simulación en `backend/src/labvirtual/domain/control/` y `backend/src/labvirtual/domain/simulation/`:
  - `TransferFunctionPlant`, `StateSpaceModel`, `TimeDomain`;
  - `PidController` con límites de salida y anti-windup condicional, y `FuzzyController` que adapta `FuzzyEngine` (Mamdani o TSK) al contrato común de controlador;
  - `SimulationScenario`, `StepReference`, `SolverOptions`, `ContinuousSolver` como puerto y `SimulationResult` con series, estados, métricas, diagnósticos y versiones;
  - lazo cerrado SISO estrictamente propio (`D = 0`): integración discreta exacta con retardo entero de muestras e integración continua por intervalos con control constante.
- Adaptadores fuera del dominio: `infrastructure/control/adapter.py` (conversión TF a espacio de estados con `python-control`) e `infrastructure/control/solver.py` (`SciPyLinearSolver` con `solve_ivp`).
- API mínima con `GET /health` y versiones de semántica; trabajador en modo de espera; frontend Vite/React mínimo sin lógica de cálculo.
- Pruebas: **206 casos** entre unitarios, propiedades, referencias, convergencia, validación, pureza del dominio, control, simulación, salud de la API y pureza de arquitectura.

## Entorno y comandos verificados

- **Motores verificados:** Docker 29.7.2 con Docker Compose v5.5.0 y Podman 5.7.0 sin root con `podman-compose` 1.5.0. `scripts/compose.sh` prefiere Podman sin root con `podman-compose` si está disponible y, si no, usa Docker; se puede forzar con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. Con Podman sin root añade `compose.podman.yaml` (`userns_mode: keep-id`) y ejecuta `podman-compose --in-pod false`.
- **Versiones fijadas:** `python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`; dependencias bloqueadas en `backend/uv.lock` y `frontend/pnpm-lock.yaml`.
- **Comandos reales:**
  - `./scripts/compose.sh build`
  - `./scripts/test.sh -q`
  - `./scripts/quality.sh`
  - `./scripts/compose.sh up -d --build`
  - `./scripts/compose.sh down` (conserva volúmenes; `down --volumes` los elimina)
  - `CONTAINER_ENGINE=docker ./scripts/quality.sh` para forzar Docker
- **Verificación de esta etapa:**
  - `pytest`: **206 passed** con Docker y con Podman sin root; `ruff`, formato, `mypy` estricto y `pnpm build` correctos en ambos.
  - `ruff check`, `ruff format --check`, `mypy` estricto y `pnpm build`: correctos.
  - El arranque, salud, UID 1000 y persistencia de volumen ya se verificaron en ambos motores en la etapa anterior; el puerto de la API es `18080` y el del frontend `15173`.

## Decisiones de implementación

- **Interpretación de las etapas:** [docs/plans/README.md](plans/README.md) no numera sub-etapas; se siguió el plan maestro y el handoff. La primera etapa fue M1 «Entorno y contrato de motores»; la siguiente fue el contrato y núcleo de simulación de la Fase 1. La Fase 1 no se declara cerrada porque falta el corpus comparativo del legado por licencias.
- **Funciones de membresía:** se sigue scikit-fuzzy 0.4.1 (copia del legado): `sigmf(centro, pendiente)`, `dsigmf`/`psigmf(centro1, pendiente1, centro2, pendiente2)` y `pimf` suave (producto de `smf`/`zmf`). Documentado en [docs/m1-implementacion.md](m1-implementacion.md).
- **Mamdani:** integración trapezoidal sobre malla configurable, 1001 por defecto, y reglas de empate explícitas para bisector y MOM/SOM/LOM.
- **TSK:** contrato separado; sin defuzzificación ni términos de salida; error `salida_tsk_no_definida` si la suma de activaciones es cero.
- **Simulación:** dominio puro con puerto `ContinuousSolver`; adaptadores en `infrastructure/control`. La planta debe ser SISO y estrictamente propia (`D = 0`) en esta etapa; el retardo continuo se rechaza explícitamente y el discreto es exacto por historial de controles. El PID usa derivada sobre error, integración rectangular y anti-windup condicional documentado.
- **Dependencias:** `control` 0.10.2 y `scipy` pasan a ejecución; `scikit-fuzzy` 0.5.0 sigue solo para pruebas porque no declara sus dependencias en los metadatos. `matplotlib` entra como dependencia transitiva de `python-control`.
- **pnpm:** se aprobó explícitamente el script de construcción de `esbuild` en `frontend/pnpm-workspace.yaml` (`allowBuilds`), porque pnpm 12 falla por builds no revisados.
- **Puertos publicados:** API `18080` y frontend `15173` por defecto, solo en `127.0.0.1`, configurables en `.env` (`LABVIRTUAL_API_PORT`, `LABVIRTUAL_FRONTEND_PORT`, `LABVIRTUAL_FRONTEND_ORIGIN`).

## Próximo hito y pendientes

1. Cerrar el corpus mínimo comparativo de la Fase 1 con datos del legado tras revisar licencias; no se incorporó ningún archivo del legado.
2. Mantener fuera de alcance hasta nueva instrucción: SQLite/Alembic, API de negocio, trabajador con cola, UI funcional y FIS/JSON (Fase 2 y posteriores).
3. Etapas posteriores de cobertura: análisis clásico y sintonización completos, composiciones híbridas de controladores, retardos continuos, plantas no lineales, superficies y comparación histórica.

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
- [Fase 1 · Simulación](fase1-simulacion.md)

El código legado, la tesis en LaTeX, el corpus de comparación y los ejemplos **no están copiados en este repositorio**. Se citan en la auditoría a partir de [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`.

## Al cerrar la próxima sesión

Actualiza este archivo con: estado real, comandos que funcionan, decisiones nuevas, archivos relevantes y el siguiente paso. Si cambia una decisión aprobada, añade una ADR; no reescribas la anterior.
