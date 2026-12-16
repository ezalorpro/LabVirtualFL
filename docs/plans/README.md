# Planes del proyecto

Documentación de la Fase 0 (planificación). Las decisiones bloqueantes de M0 están **aprobadas** y registradas en [docs/adr/README.md](../adr/README.md); las preguntas abiertas restantes son detalles no bloqueantes. El alcance objetivo es la aplicación completa, con Mamdani y Takagi-Sugeno-Kang; las fases son incrementos de entrega, no un producto mínimo. La Fase 1 está cerrada con la brecha declarada del corpus comparativo del legado (licencias pendientes): M1 y el núcleo de simulación están implementados en [docs/m1-implementacion.md](../m1-implementacion.md) y [docs/fase1-simulacion.md](../fase1-simulacion.md). La Fase 2 (primera entrega operativa) está implementada y verificada en [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md). La Fase 3 está **cerrada funcionalmente** el 2026-12-16, con los bloqueos externos de licencia registrados en [docs/inventario-pendientes.md](../inventario-pendientes.md); ver [docs/fase3-analisis-clasico.md](../fase3-analisis-clasico.md) y los documentos de Fase 3.

Antes de modificar código o planes, consulta [AGENTS.md](../../AGENTS.md) y el estado de la próxima sesión en [docs/agent-handoff.md](../agent-handoff.md).

| Documento | Propósito |
|---|---|
| [00-plan-maestro.md](./00-plan-maestro.md) | Visión, alcance completo, decisiones, fases y gobierno del plan |
| [01-auditoria-legado.md](./01-auditoria-legado.md) | Evidencia del código, las fuentes LaTeX y el material del root; hallazgos y límites de reutilización |
| [02-dominio-motor-difuso.md](./02-dominio-motor-difuso.md) | Reinterpretación del dominio, Mamdani, TSK y semántica matemática |
| [03-arquitectura-backend.md](./03-arquitectura-backend.md) | Límites, capas, servicios, API y ejecución de simulaciones |
| [04-persistencia-sqlite.md](./04-persistencia-sqlite.md) | Modelo de datos, SQLite y ruta de migración |
| [05-ui-ux-web.md](./05-ui-ux-web.md) | Flujos, vistas, usabilidad y accesibilidad |
| [06-pruebas-verificacion-matematica.md](./06-pruebas-verificacion-matematica.md) | Pruebas y validación numérica de Mamdani y TSK contra oráculos independientes |
| [07-infraestructura-despliegue-evolucion.md](./07-infraestructura-despliegue-evolucion.md) | Entorno, dependencias, calidad, empaquetado y evolución |

## Decisiones aprobadas

Las decisiones de producto, alcance, pila tecnológica, motores de inferencia, datos del legado y exclusión de la consola Jupyter están en [docs/adr/README.md](../adr/README.md).

## Convenciones de lectura

- **Hecho verificado:** respaldado por una inspección directa del repositorio legado o del PDF de la tesis.
- **Propuesta abierta:** recomendación sobre un detalle aún no aprobado; no reemplaza una ADR.
- **Supuesto:** hipótesis de trabajo necesaria para avanzar.
- **Pendiente:** información, recurso o decisión que falta.

## Estado de la tesis

El encargo inicial indicaba que el documento de tesis no estaba incluido. Durante la ejecución se comprobó que el PDF adjunto *principalTesis (2).pdf* sí estaba disponible y que su SHA-256 es idéntico al de `Archivos latex - tesis/principalTesis.pdf` dentro del repositorio legado. Por tanto, la tesis se ha usado como fuente primaria y **no** queda registrada como documentación ausente. Quedan detalles no bloqueantes y la ejecución del software legado, que no se realizó en esta fase.

Además del PDF, se revisaron las fuentes LaTeX, las tablas y anexos, `comparisonFiles`, los ejemplos de controladores y la variante `Main Console`. El plan de auditoría documenta qué se puede usar de cada recurso y qué no debe reutilizarse sin validación.

## Alcance de esta fase

La Fase 0 (planificación) está cerrada. La Fase 1 se cerró con la brecha declarada del corpus comparativo del legado: se implementaron M1 (entorno contenedor reproducible, dominio difuso puro Mamdani/TSK y pruebas) y el núcleo de simulación; ver [docs/m1-implementacion.md](../m1-implementacion.md) y [docs/fase1-simulacion.md](../fase1-simulacion.md). La Fase 2 implementó persistencia SQLite/Alembic, API REST, trabajador con cola, artefactos y UI; ver [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md). La Fase 3 cerró el análisis clásico y la sintonización, el espacio de estados, la discretización, el retardo continuo, el guardado persistente de análisis, FIS/JSON y JSON heredado, el editor difuso multivariable, las superficies con mapa de calor, la comparación con superposición/exportación, los esquemas híbridos y bloques de planta, y las pruebas de UI con Playwright/axe; ver [docs/fase3-analisis-clasico.md](../fase3-analisis-clasico.md), [docs/inventario-pendientes.md](../inventario-pendientes.md) y [docs/agent-handoff.md](../agent-handoff.md).
