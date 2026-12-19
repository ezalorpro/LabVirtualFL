# AGENTS.md — Laboratorio Virtual de Control con Lógica Difusa

Este archivo es la guía operativa para agentes que trabajen en este repositorio. Las decisiones aprobadas viven en [docs/adr/README.md](docs/adr/README.md); el estado de la obra y el punto de partida de la próxima sesión están en [docs/agent-handoff.md](docs/agent-handoff.md).

## Estado y objetivo

El objetivo es una aplicación web completa de laboratorio de control con inferencia **Mamdani y Takagi-Sugeno-Kang (TSK)**, plantas clásicas, persistencia y todas las capacidades del legado ampliadas. Las fases son incrementos de entrega; el alcance final no es un producto mínimo.

M0 está aprobada y todas las decisiones bloqueantes están registradas en ADR. La Fase 1 está cerrada con la brecha declarada del corpus comparativo del legado (licencias pendientes): entorno contenedor, motores Mamdani/TSK y núcleo de simulación implementados. La Fase 2 (primera entrega operativa) está implementada: persistencia SQLite/Alembic, API REST `/api/v1`, trabajador con cola persistente, artefactos CSV/JSON, edición API, respaldo/restauración y UI React; una simulación se crea, ejecuta, guarda, recupera y exporta de punta a punta. La Fase 3 está **cerrada funcionalmente** (2026-12-16): análisis clásico completo con espacio de estados, discretización y retardo continuo, sintonización Ziegler-Nichols/Cohen-Coon/CSV/manual, exportación y guardado persistente de análisis, intercambio FIS/JSON y adaptador del JSON heredado, editor difuso multivariable, superficies de una o más entradas con mapa de calor, comparación de 2–4 ejecuciones con superposición y exportación conjunta, esquemas híbridos y bloques de planta, catálogo de ejemplos propios y pruebas de UI automatizadas con Playwright y axe. La **Fase 4 · Mejora final de UI/UX** (ADR 0008) está **cerrada** (2026-12-17) con un enfoque incremental: navegación por secciones con enlaces profundos, resumen del proyecto y accesos a flujos, sistema visual coherente, estados de carga/vacío/error, foco visible, movimiento reducido y pruebas Playwright/axe ampliadas; incluye edición de plantas, diagramas de bloques (planta, controlador y lazo), ecuaciones legibles, respuesta al escalón en la vista de planta, curvas de funciones de membresía muestreadas por el servidor, superficie 3D interactiva y solucionador continuo configurable; el proyecto está listo para el endurecimiento de la versión 1.0 (Fase 5). La comparativa funcional frente al legado está en [docs/revision-funcionalidades-legado.md](docs/revision-funcionalidades-legado.md). Quedan **bloqueados** por licencia o decisión externa únicamente el catálogo curado del legado y el corpus comparativo/validación de paridad (`B-01` y `B-02`, ver [docs/inventario-pendientes.md](docs/inventario-pendientes.md)). La licencia del proyecto es **Apache-2.0** ([ADR 0013](docs/adr/0013-licencia-apache-2-0.md), [LICENSE](LICENSE), `B-03` cerrado). El estado resumido por fases y el índice completo viven en [docs/README.md](docs/README.md); el detalle operativo está en [docs/agent-handoff.md](docs/agent-handoff.md), [docs/m1-implementacion.md](docs/m1-implementacion.md), [docs/fase1-simulacion.md](docs/fase1-simulacion.md), [docs/fase2-primera-entrega.md](docs/fase2-primera-entrega.md), los documentos de [Fase 3](docs/fase3-analisis-clasico.md) y [Fase 4](docs/fase4-mejora-ui-ux.md).

## Al empezar una sesión

1. Ejecuta `git status --short --branch` y `git log --oneline -5`. Si hay cambios sin confirmar, léelos antes de continuar.
2. Lee `README.md`, este archivo y [docs/agent-handoff.md](docs/agent-handoff.md).
3. Lee [docs/plans/00-plan-maestro.md](docs/plans/00-plan-maestro.md) y [docs/adr/README.md](docs/adr/README.md).
4. Abre el plan específico de la tarea: dominio [02](docs/plans/02-dominio-motor-difuso.md), backend [03](docs/plans/03-arquitectura-backend.md), datos [04](docs/plans/04-persistencia-sqlite.md), interfaz [05](docs/plans/05-ui-ux-web.md), pruebas [06](docs/plans/06-pruebas-verificacion-matematica.md) o infraestructura [07](docs/plans/07-infraestructura-despliegue-evolucion.md).

No necesitas cargar todos los planes a la vez. El plan maestro y las ADR fijan el marco; el plan específico aporta el detalle de tu tarea.

## Límites que no se renegocian

- **Sin consola de código.** Jupyter, REPLs y los prototipos de `Main Console` están excluidos. La aplicación no ejecuta Python aportado por el usuario.
- **Sin heredar código.** No se copian *handlers*, binarios, librerías incorporadas ni el esquema JSON como arquitectura. El legado se consulta como evidencia; la [auditoría](docs/plans/01-auditoria-legado.md) indica qué revisar.
- **Mamdani y TSK son motores distintos.** TSK de orden 0/1 usa consecuentes constantes o lineales y promedio ponderado; no se defuzzifica ni se modela como Mamdani con otro nombre. Un fallo o una ausencia de reglas activadas es un error explícito, nunca un cero silencioso.
- **Modo local monousuario en la versión 1.0.** No se añaden cuentas, roles ni compartición sin una ADR que cambie la [ADR 0001](docs/adr/0001-producto-local-monousuario.md).
- **Entorno contenedor desde la Fase 1.** Desarrollo, pruebas y ejecución usan Docker o Podman con Compose, el que esté disponible. El host no necesita Python ni Node; las herramientas viven en las imágenes. No se usan funciones exclusivas de un motor, ni se monta el socket del motor dentro de los contenedores. Ver [ADR 0007](docs/adr/0007-entorno-contenedor-desde-el-inicio.md).
- **SQLite primero.** La persistencia usa SQLAlchemy 2 y Alembic; no se introduce PostgreSQL, una cola externa ni almacenamiento de objetos sin una señal operativa y una decisión nueva. Los resultados se guardan como artefactos, no como una fila por muestra.
- **Dominio puro.** Los módulos de `domain/` no importan FastAPI, SQLAlchemy, Qt, archivos ni configuración de entorno. Los motores propios no dependen de scikit-fuzzy en ejecución; scikit-fuzzy es, como mucho, un oráculo de pruebas de Mamdani.
- **La UI no calcula.** El servidor valida y ejecuta; la interfaz no reimplementa fórmulas, reglas ni defuzzificación.
- **El legado no es el oráculo.** No se usa el código antiguo para declarar correcta una fórmula. Las referencias y la precedencia están en [06-pruebas-verificacion-matematica.md](docs/plans/06-pruebas-verificacion-matematica.md).

Si una tarea parece requerir romper uno de estos límites, no lo resuelvas por tu cuenta: plantea la decisión al usuario y registra una ADR si se aprueba.

## Precedencia

Una ADR aprobada manda sobre el plan maestro; el plan maestro manda sobre los planes específicos; los planes mandan sobre el código. Si el código contradice una ADR, no se "legaliza" el código: se corrige o se propone una ADR nueva. Si una petición del usuario contradice una ADR, se le advierte y se registra la nueva decisión antes de cambiarla.

## Convenciones

- Documentación, ADR, mensajes visibles y comunicación con el usuario en español.
- Código nuevo con nombres de módulos, clases, funciones y pruebas en inglés. Los mensajes de error visibles se escriben en español.
- Mensajes de commit en imperativo y con prefijo de tipo (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`). No se hace `push` sin petición expresa.
- Métodos numéricos en `float64`; no se cambia el modelo por defecto de un operador sin actualizar [02](docs/plans/02-dominio-motor-difuso.md), las pruebas y la versión de semántica.
- No se añaden dependencias sin actualizar `pyproject.toml`/archivo de bloqueo cuando existan, y sin revisar licencia y compatibilidad.

## Flujo de trabajo

1. **Delimita la tarea.** Identifica el plan, las ADR y los criterios de aceptación aplicables. Si la petición cambia el alcance o una decisión aprobada, escribe una ADR nueva antes de implementar.
2. **Empieza por el dominio.** En la Fase 1, el orden es: entorno contenedor reproducible, contrato de motores, casos de cálculo y pruebas; después API, persistencia y UI. No empieces por pantallas o tablas antes de tener un contrato verificable.
3. **Haz un cambio coherente.** Prefiere una mejora pequeña y completa a varias capas a medio hacer. Añade o actualiza pruebas en el mismo cambio que el comportamiento.
4. **Verifica y deja evidencia.** Ejecuta las comprobaciones disponibles (tests, tipado, lint, migraciones, build). Si el comando falla o no existe todavía, dilo; no presentes una suposición como resultado.
5. **Cierra la sesión.** Actualiza [docs/agent-handoff.md](docs/agent-handoff.md) con el estado real, lo hecho, lo que falta y cualquier decisión nueva. Confirma con un commit cuando la tarea esté cerrada.

Una tarea está terminada cuando el comportamiento pedido existe, las pruebas relevantes pasan, la documentación afectada está actualizada y no has dejado decisiones tácitas que contradigan las ADR.

## Entorno y comandos

El host solo necesita Git y un motor Docker o Podman con soporte de Compose. El entorno está definido en `compose.yaml`, `backend/Dockerfile` y `frontend/Dockerfile`; las versiones fijadas viven en las imágenes (`python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`) y en los archivos de bloqueo `backend/uv.lock` y `frontend/pnpm-lock.yaml`.

Comandos reales:

```sh
./scripts/compose.sh build          # construye las imágenes
./scripts/test.sh -q                # pytest dentro del contenedor
./scripts/quality.sh                # Ruff, mypy, pytest y build del frontend dentro de contenedores
./scripts/compose.sh up -d --build  # levanta API, trabajador y frontend
./scripts/compose.sh down           # detiene conservando los volúmenes
./scripts/test-ui.sh                # levanta, espera, ejecuta Playwright E2E y detiene (usa el perfil e2e)
```

`scripts/compose.sh` prefiere Podman sin root con `podman-compose` si está disponible (ADR 0007) y, si no, usa Docker; se puede forzar con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. En la sesión del 2026-12-15 se verificó con Docker 29.7.2 + Docker Compose v5.5.0 y con Podman 5.7.0 sin root + podman-compose 1.5.0; con Podman el script añade `compose.podman.yaml` (`userns_mode: keep-id`) y usa `--in-pod false`. No cambies de motor sin motivo y no agregues funciones exclusivas de uno. No instales Python, Node, `uv` ni `pnpm` en el host ni inventes comandos que no existan.

## Delegación

Si delegas a un subagente, incluye el objetivo, los archivos concretos que debe leer, las restricciones de este archivo y el resultado esperado. Un subagente no hereda esta conversación; si no puede leer el repositorio, no le pidas que edite archivos. Los subagentes no hacen commits ni push.

## Fuentes externas

El proyecto legado no está copiado en este repositorio. La referencia es [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`; la tesis está en `Archivos latex - tesis` del mismo repositorio. El corpus de comparación y los ejemplos se citan en [01-auditoria-legado.md](docs/plans/01-auditoria-legado.md); no se copia masivamente y su licencia debe revisarse antes de incorporar archivos.
