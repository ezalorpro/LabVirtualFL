# Revisión funcional: legado frente a la aplicación actual

- **Fecha:** 2026-12-17.
- **Motivo:** tras probar la Fase 4 se preguntó por la gráfica 3D de sistemas difusos y se pidió un repaso de funcionalidades frente a la aplicación anterior para conservar lo útil, no copiar defectos y mejorar integración, claridad y experiencia.
- **Fuentes:** [auditoría del legado](plans/01-auditoria-legado.md), [plan maestro](plans/00-plan-maestro.md), [dominio difuso](plans/02-dominio-motor-difuso.md), [arquitectura backend](plans/03-arquitectura-backend.md), [UI/UX](plans/05-ui-ux-web.md), documentos de Fase 1–4, [inventario de pendientes](inventario-pendientes.md) y código actual.
- **Límite de la revisión:** el repositorio legado no está copiado ni se ejecutó; la comparación se apoya en la auditoría, la tesis y las decisiones de producto ya registradas. No se copió código ni datos del legado.

## Conclusión

Las cuatro áreas funcionales principales del legado están cubiertas en el producto actual, con capacidades nuevas (TSK, persistencia real, trazabilidad, importación con pérdidas declaradas, comparación, accesibilidad) y con diferencias deliberadas donde el legado tenía un diseño deficiente (esquemas numerados opacos, consola Jupyter, guardado manual en archivos).

En esta revisión se cerraron dos huecos concretos:

1. **Superficie 3D de sistemas difusos:** ya existía la rejilla calculada por el servidor y el mapa de calor 2D, pero faltaba la vista 3D. Ahora hay una superficie 3D interactiva con giro/inclinación, vistas predefinidas, foco y teclado, leyenda de color y tabla equivalente, junto al mapa de calor y la curva 1D. No se añadieron dependencias.
2. **Selección de solucionador continuo en simulación:** el backend ya aceptaba `solver_options` (método, tolerancias y paso máximo), pero la UI enviaba siempre `{}`. Ahora se puede elegir RK45, RK23, DOP853, Radau, BDF o LSODA y ajustar `rtol`, `atol` y `max_step`; la configuración queda registrada en la instantánea de la simulación.

## Matriz de comparación

| Capacidad del legado | Estado actual | Valoración |
|---|---|---|
| Plantas en función de transferencia y espacio de estados; tiempo continuo/discreto; retardos | Implementado en dominio, API, persistencia y UI; retardo continuo exacto en frecuencia/integración y Padé en raíces; 7 métodos de discretización | **Mejorada:** además hay edición de plantas, ecuación legible, diagrama de bloques, matrices y respuesta al escalón en la vista de planta |
| Respuesta al escalón e impulso en lazo abierto | Implementado en «Herramientas clásicas» con gráfica y tabla; reutiliza el mismo simulador | **Equivalente/mejorada** en presentación, tablas accesibles y foco automático del resultado |
| Bode, Nyquist, Nichols y márgenes | Implementado; Nyquist y Nichols se derivan de la misma respuesta en frecuencia | **Mejorada:** menos duplicación de cálculo, paneles agrupados y tablas alternativas |
| Polos, ceros y lugar de las raíces | Implementado con Padé para retardo continuo, retardo discreto exacto, ramas y puntos de bifurcación | **Mejorada** frente al muestreo más limitado del legado |
| Sintonización PID: manual, Ziegler-Nichols, Cohen-Coon y FOPDT desde CSV | Implementado, con ajuste manual en lazo cerrado, guardado persistente y exportación | **Mejorada:** resultados trazables y reutilizables como artefactos |
| Editor difuso Mamdani | Implementado con variables múltiples, 11 funciones de membresía, reglas con AND/OR, negación, pesos, conectores y métodos de defuzzificación por salida; se añadió TSK de orden 0/1 | **Ampliada:** TSK no existía en el legado; se añadieron curvas de membresía editables y superficie 3D |
| Prueba de inferencia | Evaluación en servidor con salida, versión y traza de reglas | **Mejorada:** resultado enfocado y sin cálculo en cliente |
| Importación/exportación JSON y FIS, JSON heredado | Intercambio JSON/FIS con informe de pérdidas y confirmación; adaptador de JSON heredado con pérdidas declaradas | **Mejorada:** el legado no informaba de forma estructurada las pérdidas |
| Esquemas de control predefinidos (1–9) | Composición genérica de bloques (PID, difuso, ganancia, saturación, filtro, integrador, derivada, suma, multiplicación), plantillas PID+diffuso, PID+saturación y filtro+PI | **Mejorada:** desaparece el esquema numerado opaco; los casos se componen y se visualizan como diagrama |
| Simulación en lazo cerrado continua/discreta | Implementada con cola persistente, trabajador, resultados, métricas, artefactos y versiones; sensor/actuador con ganancia, sesgo, filtro y saturación | **Mejorada:** trazabilidad y reproducibilidad; ahora con solucionador configurable |
| Solucionadores Runge-Kutta explícitos/embebidos del legado | Integrador SciPy detrás de puerto de dominio; UI con RK45, RK23, DOP853 (explícitos), Radau, BDF y LSODA (implícitos) | **Equivalente/mejorada:** métodos adaptativos con tolerancias; no se reprodujo un esquema fijo concreto del legado, se cubre con `max_step` y tolerancias |
| Guardado y persistencia | SQLite/Alembic con proyectos, plantas, sistemas, controladores, simulaciones, análisis y artefactos; respaldo/restauración | **Mejorada:** el legado guardaba controladores en JSON sin historial ni proyectos |
| Programador de ganancias / esquemas de ganancia | Componible con bloque difuso + bloque multiplicador/ganancia; no hay un bloque dedicado de tabla de ganancias | **Cubierto composicionalmente**, con posibilidad de bloque dedicado si se necesita paridad explícita |
| Ejemplos/controladores predefinidos del legado (22 JSON + 8 FIS) | Catálogo de ejemplos propios; los archivos del legado están bloqueados por licencia (B-01) y no se copiaron | **Bloqueado por licencia**, no por capacidad técnica; el importador permite usar archivos propios autorizados |
| Interfaz Qt/PySide2 | SPA web React accesible, navegación por secciones, responsive, diagramas, 3D, foco visible, movimiento reducido y pruebas Playwright/axe | **Mejorada** de forma deliberada: no se copió la UI de escritorio |
| Consola Jupyter de `Main Console` | Excluida completamente (ADR 0002) | **Diferencia deliberada:** no es una capacidad del producto; no se reincorpora |

## Detalles de la superficie 3D añadida

- Reutiliza exactamente la rejilla `outputs[salida][x][y]` que devuelve `POST /api/v1/fuzzy-systems/{id}/surface`; la UI no calcula inferencia.
- Vista 3D por defecto para superficies 2D, con conmutador a mapa de calor; ambos comparten la tabla de datos accesible.
- Interacción con arrastre de puntero, flechas del teclado cuando el canvas tiene foco, deslizadores de giro/inclinación y vistas «Perspectiva», «Vista superior» y «Vista frontal».
- Título, descripción, rango de la salida y leyenda de color; el canvas expone `role="img"` con nombre accesible y la tabla equivalente sigue disponible.
- Funciona con sistemas Mamdani y TSK, con cualquier número de entradas fijadas mediante `fixed_inputs`.

## Pendientes y recomendaciones

- **Bloqueos externos:** B-01 (catálogo curado del legado) y B-02 (corpus comparativo/paridad) siguen abiertos; B-03 cerrado con licencia Apache-2.0 en `LICENSE`.
- **Validación con usuarios:** faltan sesiones moderadas, lector de pantalla real y comprobación manual de zoom al 200 %, ya declaradas en la Fase 4.
- **Mejoras opcionales no bloqueantes:** plantillas adicionales para esquemas frecuentes del legado; bloque dedicado de programador de ganancias por tabla si se requiere paridad explícita; exponer también método/tolerancias del solucionador en los formularios de escalón/impulso de «Herramientas clásicas».
- **Pruebas:** 301 pruebas de backend y 15 pruebas E2E (incluye 3D, controles de vista, teclado, solucionador RK23, ejemplo avanzado con simulaciones, Corte 4, regresiones de revisión y auditoría axe en temas oscuro y claro).
