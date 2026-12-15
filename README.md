# Laboratorio Virtual de Control con Lógica Difusa

Aplicación web en construcción para reemplazar el antiguo *Laboratorio Virtual de sistemas de control clásicos y difusos* (Python + NumPy + Qt5/PySide2) por un laboratorio de control moderno, accesible y persistente.

El objetivo no es portar el código ni la interfaz de Qt. Se está rediseñando el producto desde el dominio: **Mamdani y Takagi-Sugeno-Kang (TSK)**, análisis clásico, sintonización PID, simulación en lazo cerrado, historial de resultados y todas las capacidades del legado ampliadas.

> **Estado: M0 cerrado — Fase 0 aprobada.** Las decisiones de producto y arquitectura están aprobadas en [ADR](docs/adr/README.md). La Fase 1 de implementación todavía no ha comenzado; este repositorio contiene únicamente documentación. La consola Jupyter de `Main Console` está excluida por completo del producto.

## Punto de partida

- **Proyecto legado:** [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), carpeta `Main aplication`, commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`.
- **Tesis:** *Laboratorio virtual de sistemas de control clásicos y difusos utilizando software libre* (marzo de 2020, 153 páginas), disponible en el repositorio legado dentro de `Archivos latex - tesis`. Incluye el PDF, fuentes LaTeX, bibliografía, tablas, anexos y figuras; también hay archivos de comparación y ejemplos de controladores.
- **Referencia técnica del legado:** Python 3.7, PySide2 5.13, NumPy/SciPy y copias locales de bibliotecas (scikit-fuzzy 0.4.1, python-control 0.8.2 y PyQtGraph). El código mezcla dominio, interfaz y persistencia en archivos; no tiene pruebas de aplicación.
- **Decisión de producto:** el rediseño no reutiliza el código como arquitectura. La [auditoría del legado](docs/plans/01-auditoria-legado.md) separa lo que debe servir de referencia de lo que no debe heredarse.
- **Entorno:** desde la Fase 1 el desarrollo y la ejecución serán contenedores con **Docker o Podman** y Compose, usando el motor disponible. El host solo necesita Git y el motor; Python, Node y las herramientas viven en las imágenes. El detalle está en la [ADR 0007](docs/adr/0007-entorno-contenedor-desde-el-inicio.md).

## Estado actual

| Área | Estado |
|---|---|
| Producto y alcance | Aprobados en M0 (versión 1.0 completa, sin producto mínimo) |
| Decisiones de arquitectura | Aprobadas y registradas en [ADR](docs/adr/README.md) |
| Planes técnicos | Aprobados; preguntas restantes no bloqueantes |
| Código de aplicación | No iniciado |
| Entorno y comandos de ejecución | Enfoque contenedor aprobado (Docker o Podman + Compose); archivos y comandos aún no creados |
| Validación numérica del legado | No ejecutada; auditoría estática completada |
| Licencia | Pendiente de definir |

## Cómo empezar

### Para una persona

1. Lee este README y la [auditoría del legado](docs/plans/01-auditoria-legado.md) si necesitas contexto histórico.
2. Revisa el [plan maestro](docs/plans/00-plan-maestro.md) para alcance, fases y criterios de aceptación.
3. Consulta las [decisiones aprobadas](docs/adr/README.md) antes de proponer cambios de arquitectura o alcance.
4. Toma el plan específico del área: [dominio](docs/plans/02-dominio-motor-difuso.md), [backend](docs/plans/03-arquitectura-backend.md), [persistencia](docs/plans/04-persistencia-sqlite.md), [interfaz](docs/plans/05-ui-ux-web.md), [pruebas](docs/plans/06-pruebas-verificacion-matematica.md) o [infraestructura](docs/plans/07-infraestructura-despliegue-evolucion.md).

### Para un agente

1. Lee [AGENTS.md](AGENTS.md): contiene los límites que no se renegocian, las convenciones y el flujo de trabajo.
2. Lee [docs/agent-handoff.md](docs/agent-handoff.md): estado exacto, próximas tareas y recursos.
3. Sigue el orden de lectura y las reglas de cierre que indica `AGENTS.md`.

## Documentación

| Documento | Para qué sirve |
|---|---|
| [Plan maestro](docs/plans/00-plan-maestro.md) | Visión, alcance completo, fases, riesgos y puertas de aceptación |
| [Auditoría del legado](docs/plans/01-auditoria-legado.md) | Evidencia del código y la tesis, defectos observables, fuentes reutilizables y límites |
| [Dominio y motores](docs/plans/02-dominio-motor-difuso.md) | Modelo, semántica Mamdani, TSK, operadores, errores y decisiones abiertas no bloqueantes |
| [Arquitectura backend](docs/plans/03-arquitectura-backend.md) | Límites entre dominio, API, trabajador, persistencia e interfaz |
| [Persistencia](docs/plans/04-persistencia-sqlite.md) | Esquema SQLite, artefactos, integridad y migración futura |
| [Interfaz web](docs/plans/05-ui-ux-web.md) | Flujos, pantallas, usabilidad y accesibilidad |
| [Pruebas y validación](docs/plans/06-pruebas-verificacion-matematica.md) | Estrategia de pruebas, oráculos independientes y tolerancias |
| [Infraestructura](docs/plans/07-infraestructura-despliegue-evolucion.md) | Entorno, dependencias, calidad, empaquetado, despliegue y evolución |
| [ADR](docs/adr/README.md) | Decisiones aprobadas y plantilla para nuevas decisiones |
| [Handoff](docs/agent-handoff.md) | Punto de partida de la próxima sesión |
| [Planes: índice](docs/plans/README.md) | Convenciones de lectura y enlaces |

## Siguiente paso

Iniciar la Fase 1 con el entorno contenedor reproducible (Docker o Podman + Compose), el contrato de los motores Mamdani/TSK y los casos iniciales de validación. El orden y las tareas concretas están en el [handoff](docs/agent-handoff.md).

No hay `compose.yaml`, Dockerfiles ni comandos de instalación, pruebas o arranque todavía; deberán incorporarse al README y al handoff cuando se cree el entorno. No se instalará Python o Node en el host para desarrollar el proyecto.

## Licencia

Pendiente de definir. Cualquier reutilización futura de código o datos del proyecto legado requiere revisar antes las licencias de los componentes originales, de las bibliotecas incorporadas y del material de comparación.
