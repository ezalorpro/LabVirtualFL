# Laboratorio Virtual de Control con Lógica Difusa

Aplicación web en construcción para reemplazar el antiguo *Laboratorio Virtual de sistemas de control clásicos y difusos* (Python + NumPy + Qt5/PySide2) por un laboratorio de control moderno, accesible y persistente.

El objetivo no es portar el código ni la interfaz de Qt. Se está rediseñando el producto desde el dominio: **Mamdani y Takagi-Sugeno-Kang (TSK)**, análisis clásico, sintonización PID, simulación en lazo cerrado, historial de resultados y todas las capacidades del legado ampliadas.

> **Estado: M0 cerrado — Fase 1 cerrada con brecha declarada, Fase 2 implementada, Fase 3 cerrada funcionalmente, Fase 4 cerrada y rediseño Workbench IDE / ampliaciones de ingeniería (ADR 0012) implementados y verificados; lista para el endurecimiento de la versión 1.0 (Fase 5).** Las decisiones de producto y arquitectura están aprobadas en [ADR](docs/adr/README.md), incluidas las ADR 0009–0012. El entorno contenedor, el núcleo difuso Mamdani/TSK, la simulación, la persistencia SQLite/Alembic, la API REST, el trabajador con cola, la UI y la edición estructurada están implementados y verificados de punta a punta. La Fase 3 cierra análisis clásico completo (Bode, Nyquist y Nichols, márgenes, polos/ceros, escalón, impulso y lugar de las raíces con ramas y puntos de bifurcación), sintonización Ziegler-Nichols, Cohen-Coon, CSV FOPDT y manual, exportación y guardado persistente de análisis, espacio de estados, discretización con los siete métodos del legado, retardo continuo, intercambio FIS/JSON y JSON heredado, superficies de una o más entradas con mapa de calor, comparación de 2 a 4 ejecuciones con superposición y exportación conjunta, esquemas híbridos con bloques de sensor/accionador/filtros, catálogo de ejemplos propios y pruebas de UI automatizadas con Playwright y axe. La **Fase 4** añade navegación por secciones con enlaces profundos, resumen del proyecto con siguiente paso y accesos rápidos, sistema visual coherente, estados de carga/vacío/error, gráfica de resultados de simulación, foco visible y movimiento reducido; además incorpora edición de plantas, diagramas de bloques (planta, controlador y lazo), ecuaciones legibles, respuesta al escalón en la vista de planta, curvas de funciones de membresía calculadas en el servidor, superficie 3D interactiva de sistemas difusos y solucionador continuo configurable. La comparativa funcional frente al legado está en [revisión de funcionalidades](docs/revision-funcionalidades-legado.md). Quedan **bloqueados** por licencia/decisión únicamente el catálogo curado del legado, el corpus comparativo/validación de paridad y la definición de licencia del proyecto; no se copiaron datos del legado. El inventario trazable está en [inventario de pendientes](docs/inventario-pendientes.md) y el detalle en [handoff](docs/agent-handoff.md), [M1](docs/m1-implementacion.md), [Fase 1 · Simulación](docs/fase1-simulacion.md), [Fase 2 · Primera entrega operativa](docs/fase2-primera-entrega.md), los documentos de [Fase 3](docs/fase3-analisis-clasico.md) y [Fase 4 · Mejora de UI/UX](docs/fase4-mejora-ui-ux.md). La consola Jupyter de `Main Console` está excluida por completo del producto.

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
| Código de aplicación | Dominio difuso/control/simulación/análisis clásico, persistencia SQLite/Alembic, API REST `/api/v1`, trabajador con cola, artefactos, respaldo/restauración y UI React con herramientas clásicas, editor difuso multivariable, controladores híbridos y shell de navegación/UX de la Fase 4 |
| Entorno y comandos de ejecución | Implementado y verificado con Docker 29.7.2 + Compose v5.5.0 y con Podman 5.7.0 sin root + podman-compose 1.5.0; versiones fijadas dentro de las imágenes |
| Pruebas y compuertas | Suite de dominio, simulación, análisis clásico, persistencia, API, cola, respaldo, análisis persistidos, bloques híbridos, JSON heredado, estados/retardo/discretización, Corte 4 y regresiones de auditoría; 301 pruebas de backend y 15 pruebas E2E de UI (Playwright + axe por secciones en temas oscuro y claro); pytest, Ruff, mypy y build del frontend activos |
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

## Ejecución y pruebas

El host solo necesita Git y un motor Docker o Podman con Compose. Python, `uv`, Node, `pnpm`, pytest y las herramientas de calidad viven dentro de las imágenes. Siguiendo la preferencia de la ADR 0007, `scripts/compose.sh` prefiere Podman sin root con `podman-compose` si está disponible; si no, usa Docker. Se puede forzar un motor con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. Con Podman sin root el script añade `compose.podman.yaml` (mapeo de UID con `userns_mode: keep-id`) automáticamente.

```sh
# Construir las imágenes
./scripts/compose.sh build

# Ejecutar la suite de pruebas del backend en el contenedor
./scripts/test.sh -q

# Ejecutar lint, formato, tipos, pruebas y compilación del frontend
./scripts/quality.sh

# Ejecutar las pruebas E2E de interfaz (levanta, espera, prueba y detiene el entorno)
./scripts/test-ui.sh

# Levantar API, trabajador y frontend
./scripts/compose.sh up -d --build
curl http://127.0.0.1:18080/health
curl http://127.0.0.1:15173/

# Detener sin borrar los volúmenes persistentes
./scripts/compose.sh down
```

`./scripts/compose.sh down --volumes` elimina los volúmenes persistentes; no debe usarse si se quieren conservar datos. La API escucha por defecto en `127.0.0.1:18080` y el frontend en `127.0.0.1:15173`, puertos poco habituales para evitar choques con otras aplicaciones; se pueden cambiar en `.env`. El volumen `labvirtual-data` guarda `/data`, con la base SQLite y los artefactos de resultados. La API y el trabajador aplican las migraciones Alembic al arrancar; la documentación interactiva de la API está en `http://127.0.0.1:18080/docs`. El trabajador consume la cola persistente y guarda `timeseries.csv` y `result.json` por simulación.

Si el UID/GID de tu usuario no es `1000`, copia `.env.example` a `.env` y ajusta `LABVIRTUAL_UID` y `LABVIRTUAL_GID` antes de levantar los contenedores.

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
| [M1 · Entorno y contrato de motores](docs/m1-implementacion.md) | Alcance, contrato de dominio, decisiones y evidencia de verificación de la primera etapa implementada |
| [Fase 1 · Contrato y núcleo de simulación](docs/fase1-simulacion.md) | Plantas lineales, controladores, escenario, solucionador y verificación de la simulación en lazo cerrado |
| [Fase 2 · Primera entrega operativa](docs/fase2-primera-entrega.md) | Persistencia SQLite/Alembic, API REST, trabajador con cola, artefactos, UI inicial y verificación end-to-end |
| [Respaldo y restauración](docs/respaldo-restauracion.md) | Formato, comandos y garantías para respaldar y restaurar base SQLite y artefactos |
| [Fase 3 · Análisis clásico](docs/fase3-analisis-clasico.md) | Primer corte de Bode, márgenes, polos/ceros, escalón en lazo abierto y sintonización Ziegler-Nichols |
| [Fase 3 · Intercambio FIS/JSON](docs/fase3-intercambio-fis-json.md) | Exportación/importación JSON nativa y FIS Mamdani/Sugeno con vista previa y pérdidas declaradas |
| [Fase 3 · Superficies de respuesta](docs/fase3-superficies.md) | Rejilla numérica de salida para sistemas de dos entradas y tabla accesible en la UI |
| [Fase 3 · Comparación de ejecuciones](docs/fase3-comparacion.md) | Comparación de métricas, configuración y series de simulaciones terminadas |
| [Fase 3 · Sintonización FOPDT](docs/fase3-sintonizacion-fopdt.md) | Cohen-Coon, ajuste de modelo primer orden con tiempo muerto desde CSV y ajuste manual en lazo cerrado |
| [Fase 3 · Ejemplos](docs/fase3-ejemplos.md) | Catálogo de proyectos didácticos propios y creación de proyecto desde ejemplo |
| [Fase 3 · Exportación de análisis](docs/fase3-exportacion-analisis.md) | Descarga JSON de análisis clásico y sintonización desde API y UI |
| [Fase 3 · Ramas del lugar de raíces](docs/fase3-lugar-raices-ramas.md) | Seguimiento de ramas y detección de puntos de bifurcación reales |
| [Fase 3 · Espacio de estados, discretización y retardo](docs/fase3-espacio-estados-discretizacion-retardo.md) | Plantas en espacio de estados, siete métodos de discretización y retardo continuo exacto/Padé |
| [Fase 3 · Bloques híbridos](docs/fase3-bloques-hibridos.md) | Controladores híbridos por composición de bloques y bloques de planta sensor/actuador |
| [Fase 3 · Análisis persistidos](docs/fase3-analisis-persistidos.md) | Guardado, listado, detalle y descarga de análisis y sintonizaciones como artefactos del proyecto |
| [Fase 3 · Pruebas de UI](docs/fase3-pruebas-ui.md) | Playwright 1.49.0, axe-core, servicio E2E y `scripts/test-ui.sh` |
| [Fase 4 · Mejora de UI/UX](docs/fase4-mejora-ui-ux.md) | Decisión incremental, sistema visual, navegación, estados, accesibilidad y verificación |
| [Revisión funcional frente al legado](docs/revision-funcionalidades-legado.md) | Comparativa de capacidades, diferencias deliberadas, brechas cubiertas y pendientes |
| [Inventario de pendientes](docs/inventario-pendientes.md) | Lista exhaustiva con criterio de aceptación, estado, evidencia y bloqueos de licencia |

## Siguiente paso

Iniciar el endurecimiento de la **Fase 5 · Versión 1.0** con la Fase 4 cerrada y la cobertura funcional de la Fase 3 completa (ver [ADR 0006](docs/adr/0006-alcance-completo-por-fases.md) y el [plan maestro](docs/plans/00-plan-maestro.md)). Los tres bloqueos de licencia/decisión (catálogo curado del legado, corpus comparativo/paridad y licencia del proyecto) están registrados en el [inventario de pendientes](docs/inventario-pendientes.md) y no impiden avanzar. El orden y las tareas concretas están en el [handoff](docs/agent-handoff.md).

## Licencia

Pendiente de definir (bloqueo B-03 del [inventario de pendientes](docs/inventario-pendientes.md)). Cualquier reutilización futura de código o datos del proyecto legado requiere revisar antes las licencias de los componentes originales, de las bibliotecas incorporadas y del material de comparación.
