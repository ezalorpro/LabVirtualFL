# 0003 · Pila tecnológica, persistencia y ejecución

- **Estado:** aprobada; entorno de ejecución complementado por la [ADR 0007](./0007-entorno-contenedor-desde-el-inicio.md)
- **Fecha:** 2026-12-15
- **Ámbito:** arquitectura, backend, frontend, operación

## Contexto

El proyecto necesita una interfaz web interactiva para diseñar reglas, funciones de membresía y gráficas; una API que valide y ejecute cálculos; persistencia para proyectos, configuraciones e historial; y ejecución de simulaciones que no bloquee la interfaz. SQLite es una decisión inicial obligatoria del encargo. El entorno debe ser reproducible y no depender de binarios antiguos ni de bibliotecas copiadas en el repositorio.

## Alternativas

1. **FastAPI + React/TypeScript/Vite + SQLite/SQLAlchemy/Alembic + trabajador separado + uv/pnpm.**
2. **Django + plantillas o HTMX + SQLite:** más baterías integradas, pero menos directo para una API de cálculo y editores interactivos.
3. **Flask + frontend propio:** más decisiones manuales de contrato, validación y estructura.
4. **PostgreSQL y cola externa desde el inicio:** mayor escala y operación, innecesaria para la primera entrega monousuario.

## Decisión

Se aprueba la alternativa 1:

- Backend: FastAPI con Pydantic, pruebas con pytest/Hypothesis y cliente tipado generado desde OpenAPI.
- Frontend: React con TypeScript y Vite, pruebas de interfaz con Playwright y herramientas de accesibilidad.
- Persistencia: SQLite con SQLAlchemy 2 y Alembic; resultados como artefactos con metadatos y checksum.
- Ejecución: proceso trabajador separado con cola persistida en SQLite.
- Entorno: uv con `pyproject.toml` y archivo de bloqueo para Python; pnpm para el frontend.
- Motores de inferencia y simulación: dominio Python propio, con `python-control` detrás de un adaptador y SciPy para integración numérica.

El entorno de ejecución descrito se monta dentro de contenedores Docker o Podman con Compose desde la Fase 1; la [ADR 0007](./0007-entorno-contenedor-desde-el-inicio.md) complementa esta decisión.

Estas decisiones se limitan a la primera versión y pueden sustituirse por nuevas ADR si cambian los requisitos de escala o de administración.

## Consecuencias

- El dominio no depende de FastAPI, SQLAlchemy ni del navegador.
- El despliegue inicial requiere API, trabajador y frontend con SQLite y almacenamiento local; no requiere Redis ni PostgreSQL.
- Las simulaciones largas se ejecutan fuera de la petición HTTP.
- SQLAlchemy y Alembic mantienen abierta la migración a PostgreSQL.
- La elección de React y Vite obliga a cuidar accesibilidad, pruebas y tamaño del paquete de interfaz.
- Se acepta el coste de mantener dos procesos desplegados y una cola en base de datos.

## Referencias

- [Arquitectura del backend](../plans/03-arquitectura-backend.md)
- [Persistencia SQLite](../plans/04-persistencia-sqlite.md)
- [Infraestructura y despliegue](../plans/07-infraestructura-despliegue-evolucion.md)
