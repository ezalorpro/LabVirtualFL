# 0004 · Motores propios Mamdani y TSK

- **Estado:** aprobada
- **Fecha:** 2026-12-15
- **Ámbito:** dominio, cálculo, pruebas

## Contexto

El legado usa una copia antigua y modificada de scikit-fuzzy para Mamdani. No implementa TSK, aunque la tesis admitía consecuentes como funciones matemáticas y recomendaba Takagi-Sugeno-Kang como trabajo futuro. La aplicación debe cubrir ambos tipos con semántica explícita, resultados reproducibles y pruebas independientes. scikit-fuzzy no cubre TSK y sus valores por defecto ocultos complican la compatibilidad.

## Alternativas

1. **Usar scikit-fuzzy para Mamdani y una solución ad hoc para TSK:** poco trabajo inicial, pero dos semánticas y dependencias distintas.
2. **Usar un servicio de inferencia externo:** aísla el cálculo, pero añade infraestructura y una dependencia de red.
3. **Motor propio tipado para Mamdani y TSK, con scikit-fuzzy solo como oráculo de pruebas de Mamdani:** más trabajo inicial, pero control total de semántica, validación, errores y rendimiento.

## Decisión

Se aprueba la alternativa 3. Los motores propios cubrirán:

- Mamdani con funciones de membresía del legado, reglas con AND/OR, negación de antecedentes, pesos por consecuente y defuzzificación centroide, bisector, MOM, SOM y LOM.
- TSK de orden 0 (consecuente constante) y orden 1 (consecuente lineal) con consecuentes por variable de salida y promedio ponderado; sin defuzzificación ni términos de salida.
- Operadores explícitos: AND mínimo o producto; OR máximo; negación `1 - μ`; implicación Mamdani mínimo o producto; agregación Mamdani máximo; TSK por promedio ponderado.
- Resolución configurable de Mamdani con 1001 puntos por defecto, persistida con cada ejecución; 501 disponible para comparaciones con el legado.
- Pesos en `[0, 1]` salvo decisión posterior.

scikit-fuzzy solo se usará como oráculo de pruebas de Mamdani, nunca como dependencia de ejecución. TSK se validará con casos analíticos, una implementación de referencia simple y una herramienta externa de Sugeno cuando esté disponible.

## Consecuencias

- Es necesario implementar y mantener dos motores y su contrato de evaluación común.
- No se hereda la copia vendorizada de scikit-fuzzy.
- TSK no se simula como Mamdani con otro nombre: tiene tablas, reglas y pruebas propias.
- El cálculo queda sin dependencias de interfaz y puede probarse de forma aislada.
- Las diferencias con el legado se explican por semántica y no se ocultan bajo un valor por defecto.

## Referencias

- [Dominio y motores de inferencia](../plans/02-dominio-motor-difuso.md)
- [Pruebas y verificación matemática](../plans/06-pruebas-verificacion-matematica.md)
- [Persistencia](../plans/04-persistencia-sqlite.md)
