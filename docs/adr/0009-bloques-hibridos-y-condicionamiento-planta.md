# 0009 · Controladores híbridos por composición de bloques y bloques de planta

- **Estado:** aprobada
- **Fecha:** 2026-12-16
- **Ámbito:** dominio de control, simulación, persistencia, API e interfaz

## Contexto

El legado ofrecía esquemas de control numerados y bloques adicionales de sensor, accionador y saturación. La arquitectura del laboratorio ya modela controladores con el contrato `Controller` y advierte en el plan de dominio que los esquemas numerados ocultan la composición. Quedaba pendiente cerrar los esquemas híbridos y los bloques de sensor/accionador/saturación/filtros antes de la Fase 4.

## Alternativas

1. **Reproducir esquemas numerados:** rápido de comparar con el legado, pero oculta la composición, dificulta la validación y mezcla el dominio con la interfaz.
2. **Grafo arbitrario de bloques:** máxima flexibilidad, pero exige editor visual, detección de ciclos más costosa y un modelo de datos mayor del necesario para las composiciones del laboratorio.
3. **Composición secuencial de bloques con fuentes nombradas:** cada bloque recibe señales base (`error`, `reference`, `output`, `plant_output`) o la salida de un bloque anterior; la salida final se declara por identificador. Los bloques de planta se modelan como acondicionadores opcionales de sensor y actuador.

## Decisión

Se aprueba la alternativa 3.

- Un controlador `kind = "hybrid"` se define con `blocks` (lista ordenada) y `output`. Los bloques disponibles son `pid`, `fuzzy`, `gain`, `saturation`, `filter`, `integrator`, `derivative`, `sum` y `multiply`. Los bloques difusos referencian un sistema difuso del mismo proyecto; la instantánea de simulación conserva copia completa de esos sistemas.
- La lista ordenada debe respetar las dependencias: una fuente solo puede ser una señal base o un bloque anterior. Un identificador repetido o una fuente inexistente son errores de dominio explícitos.
- La simulación admite `sensor` y `actuator` opcionales con ganancia, sesgo, filtro exponencial de primer orden y saturación. El sensor condiciona la salida antes del error; el actuador condiciona el control antes del retardo y de la planta. El resultado distingue `control` y `applied_control`.
- Los bloques de planta viajan en `scenario_json` y `resolved_snapshot_json`; no se añaden a la definición de la planta.
- La UI expone la composición como formularios estructurados y plantillas legibles, nunca como JSON como entrada principal.

## Consecuencias

- Se cubren las combinaciones PID/difusas, filtros, integradores, ganancias, saturaciones, sumas y productos sin reproducir los números de esquema del legado.
- Los ciclos no son representables por construcción al exigir orden topológico en la lista.
- El mismo contrato `Controller` sirve para PID, difuso e híbrido y el motor difuso sigue siendo el único dueño de la inferencia.
- Los bloques de planta se prueban en dominio, API y UI; no modifican el comportamiento por defecto cuando no se configuran.
- La persistencia mantiene enlaces múltiples controlador–sistema difuso con rol de bloque, de modo que editar un sistema incompatible con un híbrido se rechaza con 409.

## Referencias

- [Plan de dominio](../plans/02-dominio-motor-difuso.md)
- [Fase 3 · Bloques híbridos](../fase3-bloques-hibridos.md)
- [ADR 0004](0004-motores-mamdani-tsk.md)
