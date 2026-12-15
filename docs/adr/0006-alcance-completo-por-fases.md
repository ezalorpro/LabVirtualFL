# 0006 · Alcance completo por fases, sin producto mínimo

- **Estado:** aprobada
- **Fecha:** 2026-12-15
- **Ámbito:** producto, planificación

## Contexto

El legado incluye análisis clásico, sintonización PID, diseño difuso Mamdani, simulación y material de comparación. La reimaginación añade TSK, persistencia, trazabilidad y una interfaz nueva. Reducir el objetivo a un producto mínimo dejaría fuera capacidades que el usuario considera parte del laboratorio completo. A la vez, intentar entregar todo en un único bloque aumenta el riesgo de no validar ni arquitectura ni experiencia a tiempo.

## Alternativas

1. **Producto mínimo como alcance final:** rápida primera entrega, pero no cumple el objetivo de aplicación completa.
2. **Producto completo solo al final, sin entregas intermedias:** evita recortes de alcance, pero retrasa la validación de arquitectura y experiencia.
3. **Producto completo con entregas incrementales:** el alcance final queda aprobado; las fases son puntos de control y no rebajas del producto.

## Decisión

Se aprueba la alternativa 3. La versión 1.0 cubre las funcionalidades de `Main aplication` —análisis clásico, sintonización, diseño difuso, simulación y formatos de intercambio— y añade Mamdani/TSK, persistencia, historial, comparación, traza y accesibilidad. Las fases de entrega son incrementos; la primera entrega operativa no se considera el producto terminado. La consola Jupyter queda fuera de todas las fases por la [ADR 0002](./0002-excluir-consola-jupyter.md).

## Consecuencias

- El alcance no se recorta para llegar antes a una demo.
- Cada hito tiene criterios de salida y puede validar arquitectura o experiencia sin cerrar el producto.
- El proyecto es más ambicioso que un prototipo y requiere gestión de alcance para no convertirse en un clon de MATLAB.
- Las funcionalidades del legado que entren en conflicto con el nuevo diseño se adaptan, no se copian.

## Referencias

- [Plan maestro](../plans/00-plan-maestro.md)
- [Interfaz web](../plans/05-ui-ux-web.md)
