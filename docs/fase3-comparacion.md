# Fase 3 · Comparación de ejecuciones

- **Estado:** implementada y cerrada la comparación de dos a cuatro simulaciones terminadas de un mismo proyecto, con superposición gráfica y exportación conjunta.
- **Incluido:** métricas y número de muestras, versión de motor, tipo de controlador/inferencia, configuración del escenario y del solucionador, y series (`time`, `reference`, `output`, `control`, `applied_control`) por ejecución.

## API y UI

- `POST /api/v1/projects/{id}/comparisons`: cuerpo `{"simulation_ids": ["...", "..."]}`; exige entre dos y cuatro simulaciones únicas del proyecto, todas en estado `succeeded` y con resultado JSON.
- Errores: 409 `comparacion_invalida` para selección inválida o repetida, 409 `simulacion_sin_resultado` si alguna no terminó correctamente y 404 `simulacion_no_encontrada` si no pertenece al proyecto.
- `POST /api/v1/projects/{id}/comparisons?download=true&format=json|csv`: exporta el conjunto comparado como JSON o como CSV combinado de series y métricas por simulación, con `Content-Disposition`.
- La UI añade «Comparación de ejecuciones» con selección múltiple de 2 a 4 simulaciones terminadas, superposición de la señal elegida (`output`, `control`, `applied_control` o `reference`) con colores y patrones, leyenda, tabla de muestras, tabla de configuración/métricas y botones de exportación JSON/CSV.
- Los resultados se leen desde los artefactos con verificación de checksum y tamaño; un resultado corrupto produce `resultado_corrupto`.

## Pruebas

- `backend/tests/test_api_comparison.py`: crea dos simulaciones, las ejecuta con el trabajador, compara sus métricas y series, cubre duplicados, selección insuficiente, simulación sin resultado, simulación de otro proyecto y exportación JSON/CSV.
- `frontend/tests/e2e/features.spec.ts`: selecciona dos simulaciones terminadas, comprueba la superposición y descarga la comparación en JSON y CSV.
