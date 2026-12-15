# Planes del proyecto

Documentación de la Fase 0 (planificación). Las decisiones bloqueantes de M0 están **aprobadas** y registradas en [docs/adr/README.md](../adr/README.md); las preguntas abiertas restantes son detalles no bloqueantes. El alcance objetivo es la aplicación completa, con Mamdani y Takagi-Sugeno-Kang; las fases son incrementos de entrega, no un producto mínimo. La Fase 1 está iniciada: M1 (entorno contenedor y contrato/núcleo de motores) y el contrato/núcleo de simulación están implementados y verificados en [docs/m1-implementacion.md](../m1-implementacion.md) y [docs/fase1-simulacion.md](../fase1-simulacion.md).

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

La Fase 0 (planificación) está cerrada. En la Fase 1 se implementó M1 (entorno contenedor reproducible con Compose, dominio difuso puro Mamdani/TSK y pruebas de aceptación) y el contrato/núcleo de simulación (plantas lineales, PID, bloque difuso, lazo cerrado continuo/discreto); ver [docs/m1-implementacion.md](../m1-implementacion.md) y [docs/fase1-simulacion.md](../fase1-simulacion.md). No se ha implementado base de datos, API de negocio ni interfaz funcional; la Fase 2 no ha comenzado.
