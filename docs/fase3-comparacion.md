# Fase 3 · Comparación de ejecuciones

- **Estado:** implementada la comparación de dos a cuatro simulaciones terminadas de un mismo proyecto.
- **Incluido:** métricas y número de muestras, versión de motor, tipo de controlador/inferencia, configuración del escenario y del solucionador, y series básicas (`time`, `reference`, `output`, `control`) por ejecución.
- **Límite actual:** la superposición gráfica y la exportación conjunta quedan para la cobertura de UI posterior; la UI actual presenta una tabla comparativa accesible.

## API y UI

- `POST /api/v1/projects/{id}/comparisons`: cuerpo `{"simulation_ids": ["...", "..."]}`; exige entre dos y cuatro simulaciones únicas del proyecto, todas en estado `succeeded` y con resultado JSON.
- Errores: 409 `comparacion_invalida` para selección inválida o repetida, 409 `simulacion_sin_resultado` si alguna no terminó correctamente y 404 `simulacion_no_encontrada` si no pertenece al proyecto.
- La UI de simulaciones añade «Comparación de ejecuciones» con selección de dos simulaciones terminadas y tabla de configuración/métricas.
- Los resultados se leen desde los artefactos con verificación de checksum y tamaño; un resultado corrupto produce `resultado_corrupto`.

## Pruebas

- `backend/tests/test_api_comparison.py`: crea dos simulaciones, las ejecuta con el trabajador, compara sus métricas y series, y cubre duplicados, selección insuficiente, simulación sin resultado y simulación de otro proyecto.
