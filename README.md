# LabVirtualFL

**Laboratorio Virtual de Control con Lógica Difusa** — aplicación web local para diseñar, simular, analizar y comparar sistemas de control clásico, **Mamdani**, **Takagi-Sugeno-Kang (TSK)** e híbridos.

[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](backend/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](backend/pyproject.toml)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](frontend/package.json)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)](frontend/package.json)
[![Containers](https://img.shields.io/badge/Docker%20%7C%20Podman-Compose-2496ED?logo=docker&logoColor=white)](compose.yaml)
[![Tests](https://img.shields.io/badge/Tests-301%20backend%20%C2%B7%2015%20E2E-2ea043)](docs/README.md)

## ¿Qué es?

LabVirtualFL reemplaza el antiguo laboratorio de escritorio en Python/Qt5 por un entorno web moderno, accesible, persistente y reproducible, ejecutado íntegramente en contenedores. Está pensado para ingeniería de control, docencia e investigación: todos los cálculos se ejecutan en el servidor (la interfaz no reimplementa fórmulas ni inferencia) y cada simulación o análisis puede guardarse y exportarse como artefacto verificable.

La consola de ejecución de código arbitrario (`Main Console` / Jupyter) del proyecto antiguo está **excluida por diseño** ([ADR 0002](docs/adr/0002-excluir-consola-jupyter.md)).

## Capacidades principales

- **Inferencia difusa Mamdani y TSK:** motores independientes de dominio puro, 11 tipos de funciones de membresía, particiones uniformes (3/5/7), conversión asistida, auditoría de cobertura de reglas, matriz FAM 2D, visor gráfico de activación y agregación, superficies 3D interactivas, mapas de calor e importación/exportación **JSON / FIS / JSON heredado** con vista previa y pérdidas declaradas.
- **Controladores y simulación:** plantas en función de transferencia o espacio de estados (continuas y discretas, 7 métodos de discretización, retardo discreto exacto y continuo por tramos/Padé), controladores PID con anti-windup, difusos e **híbridos por bloques** (`pid`, `fuzzy`, `gain`, `saturation`, `filter`, `integrator`, `derivative`, `sum`, `multiply`), acondicionamiento de sensor/actuador, referencias `step`/`ramp`/`sine`/`pulse`, perturbaciones, ruido gaussiano reproducible, solucionador continuo configurable (RK45, RK23, DOP853, Radau, BDF, LSODA) y 11 métricas temporales e integrales.
- **Análisis clásico y sintonización:** Bode, Nyquist, Nichols, márgenes de ganancia y fase, polos/ceros, lugar de las raíces con ramas, ceros y puntos de bifurcación, respuesta al escalón e impulso, sensibilidades en lazo cerrado (*Gang of Four*: `S`, `T`, `CS`, `PS`), barrido paramétrico PID y sintonización Ziegler-Nichols (lazo cerrado y abierto), Cohen-Coon, ajuste FOPDT desde CSV y ajuste manual con creación de controlador PID en un clic.
- **Workbench IDE y trazabilidad:** interfaz con temas **Oscuro IDE** y **Claro Aula**, **Canvas del Lazo** con *drill-down* a sub-bloques híbridos, vista dividida *Split 50/50*, inspector de parámetros/KPIs, dock redimensionable con osciloscopio 1:1 y cola de trabajos, comparación de 2–4 ejecuciones, exportación SVG/CSV/JSON, análisis persistidos con checksum SHA-256 e informe técnico descargable en Markdown.

## Requisitos e inicio rápido

Solo necesitas **Git** y **Docker** o **Podman** con soporte de Compose. No hace falta instalar Python, Node, `uv` ni `pnpm` en tu máquina.

```sh
git clone https://github.com/ezalorpro/LabVirtualFL.git
cd LabVirtualFL
./scripts/compose.sh up -d --build
```

Una vez levantados los servicios:

| Servicio | URL por defecto |
|---|---|
| Interfaz web | `http://127.0.0.1:15173` |
| API REST (documentación OpenAPI) | `http://127.0.0.1:18080/docs` |
| Estado de salud de la API | `http://127.0.0.1:18080/health` |

Los puertos están publicados solo en `127.0.0.1` y son poco habituales para evitar colisiones. Si necesitas cambiarlos o tu UID/GID no es `1000`, copia `.env.example` a `.env` y ajusta `LABVIRTUAL_API_PORT`, `LABVIRTUAL_FRONTEND_PORT`, `LABVIRTUAL_UID` o `LABVIRTUAL_GID`.

Para detener el stack conservando la base de datos y los artefactos:

```sh
./scripts/compose.sh down
```

> No uses `--volumes` si quieres conservar los proyectos y resultados guardados en el volumen `labvirtual-data`.

## Primeros pasos

1. **Crea un proyecto o carga un ejemplo:** en la sección **Ejemplos**, instancia `mamdani-pd-advanced` para empezar con plantas (nominal y con retardo), un sistema Mamdani de 25 reglas, un controlador híbrido PID difuso, un PID de referencia y cuatro simulaciones listas para ejecutar.
2. **Modela el sistema:** define o edita plantas, funciones de membresía/reglas (lista o matriz FAM 2D) y controladores PID, difusos o híbridos.
3. **Simula y analiza:** inspecciona el **Canvas del Lazo** (con *drill-down* en controladores híbridos), ejecuta simulaciones desde **Simulaciones**, revisa curvas en el osciloscopio del dock y calcula Bode, Nyquist, lugar de raíces, *Gang of Four* o barridos en **Herramientas clásicas**.
4. **Compara y exporta:** superpone de 2 a 4 ejecuciones en **Comparación**, guarda análisis persistentes con SHA-256 y descarga resultados en **SVG, CSV, JSON** o el **informe técnico en Markdown** desde el resumen del proyecto.

## Pruebas y desarrollo

`./scripts/compose.sh` prefiere Podman sin root con `podman-compose` si está disponible y, si no, usa Docker. Puedes forzar el motor con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`.

```sh
./scripts/quality.sh      # Ruff (lint + formato), mypy estricto, pytest y build del frontend
./scripts/test.sh -q      # Solo pruebas del backend (pytest) dentro del contenedor
./scripts/test-ui.sh      # Levanta el stack, ejecuta Playwright E2E + axe-core y detiene
```

## Arquitectura en breve

- **Dominio puro (`backend/src/labvirtual/domain`):** motores Mamdani/TSK, control, simulación y análisis clásico en `float64`, sin dependencias de FastAPI, SQLAlchemy, archivos ni variables de entorno.
- **API y trabajador (`backend/src/labvirtual/api`, `trabajador`):** FastAPI REST bajo `/api/v1` con cola persistente en SQLite/Alembic y resultados almacenados como artefactos verificados por SHA-256.
- **Frontend (`frontend/src`):** SPA en React 18, TypeScript y Vite organizada como Workbench IDE; valida y renderiza resultados calculados por el servidor.
- **Respaldo y restauración:** utilidad de respaldo/restauración para la base SQLite y el directorio de artefactos ([guía](docs/respaldo-restauracion.md)).

## Documentación técnica

| Documento | Contenido |
|---|---|
| [docs/README.md](docs/README.md) | **Estado actual por fases**, métricas de verificación e índice completo de documentos |
| [docs/adr/README.md](docs/adr/README.md) | Decisiones de arquitectura aprobadas (ADR 0001–0013) |
| [docs/plans/00-plan-maestro.md](docs/plans/00-plan-maestro.md) | Alcance completo, fases y criterios de aceptación |
| [docs/revision-funcionalidades-legado.md](docs/revision-funcionalidades-legado.md) | Comparativa funcional frente al proyecto legado |
| [docs/agent-handoff.md](docs/agent-handoff.md) | Punto de partida operativo y decisiones recientes |
| [AGENTS.md](AGENTS.md) | Convenciones, límites y comandos obligatorios para agentes |

## Origen y licencia

Inspirado en el proyecto legado [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl) (commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`) y su tesis de marzo de 2020. No se ha copiado código ni datos del repositorio legado.

Distribuido bajo la licencia **Apache License 2.0** — consulta [LICENSE](LICENSE) y [NOTICE](NOTICE) para más detalles.
