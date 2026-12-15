# Handoff para la próxima sesión

- **Última actualización:** 2026-12-15
- **Estado:** Fase 0 cerrada (M0); Fase 1 no iniciada
- **Repositorio:** solo documentación; sin código de aplicación
- **Último commit:** comprobar con `git log -1`
- **Guía operativa obligatoria:** [AGENTS.md](../AGENTS.md)

## Resumen

El producto será un laboratorio web completo de control con Mamdani y Takagi-Sugeno-Kang, persistencia SQLite, análisis clásico, sintonización, simulación y resultados trazables. El alcance final está aprobado; no se trata de un producto mínimo.

M0 dejó aprobadas las decisiones bloqueantes en [docs/adr/README.md](adr/README.md). La consola Jupyter y los prototipos de `Main Console` están excluidos completamente. Todos los planes están aprobados y las preguntas que siguen abiertas son detalles no bloqueantes.

La ejecución del legado **no se ha realizado**. La auditoría fue estática; no se ha validado todavía ningún resultado numérico del software antiguo.

## Próximo hito

**Fase 1, inicio de M1: contrato de motores y validación inicial.**

El entorno debe ser contenedor desde el primer commit (Docker o Podman + Compose; ver [ADR 0007](adr/0007-entorno-contenedor-desde-el-inicio.md)). No se instala Python ni Node en el host.

Orden recomendado:

1. Detectar Docker o Podman disponible y crear el entorno contenedor reproducible con Compose; fijar versiones exactas de Python (>= 3.12), Node, `uv` y `pnpm` dentro de las imágenes.
2. Crear el esqueleto del backend y las pruebas dentro del contenedor; el dominio debe quedar sin FastAPI, SQLAlchemy, Qt ni acceso a archivos.
3. Cerrar el [contrato de dominio](plans/02-dominio-motor-difuso.md): tipos, errores, operadores, Mamdani y TSK de orden 0/1.
4. Cerrar los casos y tolerancias iniciales de [06-pruebas-verificacion-matematica.md](plans/06-pruebas-verificacion-matematica.md) antes de implementar los motores.
5. Implementar el núcleo de dominio y sus pruebas; después, recién entonces, integración con simulación, API y persistencia.

No empezar por la interfaz web ni por la base de datos.

## Entorno

No existen `pyproject.toml`, tests, archivos de paquete, `compose.yaml`, Dockerfiles ni comandos de ejecución. El primer trabajo de Fase 1 es crear el entorno contenedor y documentar los comandos reales, el motor usado y su versión en el README y en este handoff.

En la sesión de planificación del 2026-12-15 estaban disponibles `docker` y `podman`, ambos con soporte de Compose. Verificar su disponibilidad al retomar; el proyecto debe funcionar con el que esté presente y no depender de una característica exclusiva de uno.

## Primeras tareas concretas

- Crear `compose.yaml`, Dockerfiles y la estructura de paquete descrita en [03-arquitectura-backend.md](plans/03-arquitectura-backend.md).
- Instalar `uv`, Node y `pnpm` dentro de las imágenes, no en el host; persistir SQLite y artefactos en un volumen.
- Configurar pytest, cobertura mínima de los casos de dominio, formateo y verificación de tipos dentro del contenedor.
- Escribir pruebas de funciones de membresía, operadores, Mamdani y TSK con valores calculados a mano.
- Decidir si se puede ejecutar el legado en un entorno aislado; documentar el resultado.
- Seleccionar un primer subconjunto de datos de prueba desde la tesis, `comparisonFiles` y `Ejemplo de controladores difusos`.
- Revisar licencias antes de incorporar cualquier dato del legado.

## Pendientes no bloqueantes

Las preguntas abiertas están al final de cada plan. Las más relevantes para las próximas decisiones técnicas son:

- casos y tolerancias iniciales;
- disponibilidad de MATLAB/SciLab y de un entorno legado ejecutable;
- política de licencias del proyecto y de los datos de comparación;
- retención de resultados, versionado de diseños y búsqueda;
- plataforma de CI, alojamiento y sistema operativo.

Ninguna de ellas impide iniciar el contrato de dominio. No se resolverán por omisión: si una elección afecta a la arquitectura, se registra en una ADR.

## Recursos de referencia

- [Plan maestro](plans/00-plan-maestro.md)
- [Auditoría del legado](plans/01-auditoria-legado.md)
- [Dominio y motores](plans/02-dominio-motor-difuso.md)
- [Arquitectura](plans/03-arquitectura-backend.md)
- [Persistencia](plans/04-persistencia-sqlite.md)
- [Interfaz web](plans/05-ui-ux-web.md)
- [Pruebas](plans/06-pruebas-verificacion-matematica.md)
- [Infraestructura](plans/07-infraestructura-despliegue-evolucion.md)
- [Decisiones aprobadas](adr/README.md)

El código legado, la tesis en LaTeX, el corpus de comparación y los ejemplos **no están copiados en este repositorio**. Se citan en la auditoría a partir de [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`.

## Al cerrar la próxima sesión

Actualiza este archivo con: estado real, comandos que funcionan, decisiones nuevas, archivos relevantes y el siguiente paso. Si cambia una decisión aprobada, añade una ADR; no reescribas la anterior.
