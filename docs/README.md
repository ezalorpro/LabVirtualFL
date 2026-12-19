# Documentación técnica y estado del proyecto

Índice completo de la documentación de arquitectura, planes, decisiones, etapas de implementación y verificación de **LabVirtualFL**. Si acabas de llegar al repositorio, empieza por el [README principal](../README.md).

## Estado actual

- **Hitos cerrados:** M0 (definición y ADR), Fase 1 (núcleo difuso, control y simulación, con brecha declarada de licencias del legado), Fase 2 (persistencia SQLite/Alembic, API REST, trabajador con cola y UI inicial), Fase 3 (cobertura funcional completa salvo bloqueos externos), Fase 4 (mejora incremental de UI/UX, ADR 0008) y rediseño **Control Workbench IDE** con ampliaciones de ingeniería (ADR 0012).
- **Verificación vigente:**
  - `./scripts/quality.sh`: Ruff check y formato limpios (`114` archivos), `mypy` estricto sin errores (`75` archivos fuente), **`301` pruebas `pytest` superadas** y build de producción del frontend (`tsc -b && vite build`).
  - `./scripts/test-ui.sh`: **`15` pruebas Playwright E2E y `axe-core` superadas** en temas oscuro y claro.
- **Bloqueos externos abiertos:** `B-01` (catálogo curado del legado) y `B-02` (corpus comparativo/validación de paridad), ambos pendientes de licencia/autorización; no se copiaron datos del legado. `B-03` (licencia del proyecto) quedó **cerrado el 2026-12-19** con **Apache License 2.0** ([LICENSE](../LICENSE)).
- **Siguiente etapa:** endurecimiento de la versión 1.0 (**Fase 5**), incluyendo validación con personas usuarias, lector de pantalla real y revisión manual de zoom al 200 % (ver [handoff](agent-handoff.md) e [inventario de pendientes](inventario-pendientes.md)).

## Resumen por áreas

| Área | Estado |
|---|---|
| Producto y alcance | Aprobados en M0 (versión 1.0 completa, sin producto mínimo) |
| Decisiones de arquitectura | Aprobadas y registradas en [ADR](adr/README.md) (ADR 0001–0013) |
| Planes técnicos | Aprobados; preguntas restantes no bloqueantes |
| Código de aplicación | Dominio difuso Mamdani/TSK, control/bloques híbridos, simulación, análisis clásico, persistencia SQLite/Alembic, API REST `/api/v1`, trabajador con cola, artefactos, respaldo/restauración y UI React Workbench IDE |
| Entorno contenedor | Verificado con Docker 29.7.2 + Compose v5.5.0 y Podman 5.7.0 sin root + podman-compose 1.5.0 |
| Pruebas y compuertas | `301` pruebas de backend, `15` pruebas E2E Playwright/axe, Ruff, mypy estricto y build del frontend activos |
| Validación numérica del legado | No ejecutada; auditoría estática completada (`B-02`) |
| Licencia | Apache-2.0 ([LICENSE](../LICENSE), [NOTICE](../NOTICE), [ADR 0013](adr/0013-licencia-apache-2-0.md)); `B-03` cerrado |

## Índice de documentos

| Documento | Para qué sirve |
|---|---|
| [Plan maestro](plans/00-plan-maestro.md) | Visión, alcance completo, fases, riesgos y puertas de aceptación |
| [Auditoría del legado](plans/01-auditoria-legado.md) | Evidencia del código y la tesis, defectos observables, fuentes reutilizables y límites |
| [Dominio y motores](plans/02-dominio-motor-difuso.md) | Modelo, semántica Mamdani, TSK, operadores, errores y decisiones abiertas |
| [Arquitectura backend](plans/03-arquitectura-backend.md) | Límites entre dominio, API, trabajador, persistencia e interfaz |
| [Persistencia](plans/04-persistencia-sqlite.md) | Esquema SQLite, artefactos, integridad y migración futura |
| [Interfaz web](plans/05-ui-ux-web.md) | Flujos, pantallas, usabilidad y accesibilidad |
| [Pruebas y validación](plans/06-pruebas-verificacion-matematica.md) | Estrategia de pruebas, oráculos independientes y tolerancias |
| [Infraestructura](plans/07-infraestructura-despliegue-evolucion.md) | Entorno, dependencias, calidad, empaquetado, despliegue y evolución |
| [Planes: índice](plans/README.md) | Convenciones de lectura y enlaces entre planes |
| [ADR](adr/README.md) | Decisiones aprobadas (0001–0013) y plantilla |
| [Handoff](agent-handoff.md) | Estado real y punto de partida para la próxima sesión |
| [M1 · Entorno y contrato de motores](m1-implementacion.md) | Entorno contenedor y contrato inicial de los motores difusos |
| [Fase 1 · Contrato y núcleo de simulación](fase1-simulacion.md) | Plantas lineales, controladores, referencias, métricas y simulación en lazo cerrado |
| [Fase 2 · Primera entrega operativa](fase2-primera-entrega.md) | Persistencia SQLite/Alembic, API REST, trabajador con cola, artefactos y UI inicial |
| [Respaldo y restauración](respaldo-restauracion.md) | Formato, comandos y garantías de respaldo de base SQLite y artefactos |
| [Fase 3 · Análisis clásico](fase3-analisis-clasico.md) | Bode, Nyquist, Nichols, márgenes, polos/ceros, escalón y sintonización Ziegler-Nichols |
| [Fase 3 · Intercambio FIS/JSON](fase3-intercambio-fis-json.md) | Exportación/importación JSON nativa, FIS y JSON heredado con vista previa y pérdidas |
| [Fase 3 · Superficies de respuesta](fase3-superficies.md) | Rejilla numérica, superficies 3D, mapa de calor y tabla accesible |
| [Fase 3 · Comparación de ejecuciones](fase3-comparacion.md) | Superposición gráfica, tabla de métricas y exportación conjunta JSON/CSV |
| [Fase 3 · Sintonización FOPDT](fase3-sintonizacion-fopdt.md) | Cohen-Coon, Ziegler-Nichols lazo abierto, ajuste FOPDT desde CSV y ajuste manual |
| [Fase 3 · Ejemplos](fase3-ejemplos.md) | Catálogo de proyectos didácticos propios (`mamdani-pd-advanced` y otros) |
| [Fase 3 · Exportación de análisis](fase3-exportacion-analisis.md) | Descarga JSON de análisis clásico y sintonización desde API y UI |
| [Fase 3 · Ramas del lugar de raíces](fase3-lugar-raices-ramas.md) | Seguimiento de ramas, ceros en lazo abierto y puntos de bifurcación reales |
| [Fase 3 · Espacio de estados, discretización y retardo](fase3-espacio-estados-discretizacion-retardo.md) | Plantas en espacio de estados, siete métodos de discretización y retardo continuo/Padé |
| [Fase 3 · Bloques híbridos](fase3-bloques-hibridos.md) | Controladores híbridos por composición de bloques y acondicionamiento sensor/actuador |
| [Fase 3 · Análisis persistidos](fase3-analisis-persistidos.md) | Guardado, listado, detalle y descarga de análisis y sintonizaciones como artefactos |
| [Fase 3 · Pruebas de UI](fase3-pruebas-ui.md) | Playwright 1.49.0, axe-core, servicio E2E y `scripts/test-ui.sh` |
| [Fase 4 · Mejora de UI/UX](fase4-mejora-ui-ux.md) | Decisión incremental, sistema visual, navegación, estados y accesibilidad |
| [Revisión funcional frente al legado](revision-funcionalidades-legado.md) | Comparativa de capacidades, diferencias deliberadas y brechas cubiertas |
| [Inventario de pendientes](inventario-pendientes.md) | Lista trazable con criterios de aceptación, evidencia y bloqueos externos |
