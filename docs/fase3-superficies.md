# Fase 3 · Superficies de respuesta

- **Estado:** implementado para sistemas con exactamente dos entradas; rejilla numérica y tabla en la UI.
- **Alcance:** evaluación del motor en una malla regular de dos variables de entrada seleccionadas y todas las salidas del sistema. El servidor valida variables, rangos y resolución; la UI solo presenta los valores recibidos.
- **Límite actual:** sistemas con una o más de dos entradas, valores fijos para entradas adicionales y mapa de calor gráfico quedan para la cobertura/UI posteriores. La tabla numérica con encabezados y región desplazable es la alternativa accesible actual.

## API y UI

- `POST /api/v1/fuzzy-systems/{id}/surface`: cuerpo con `x_variable`, `y_variable`, rangos `x_min`, `x_max`, `y_min`, `y_max` y `resolution` (2..101).
- Respuesta: variables, ejes, versión del motor y salidas como matrices `[x][y]`.
- La UI de sistemas difusos permite seleccionar un sistema de dos entradas, elegir variables y rangos, calcular la rejilla y consultar una salida en una tabla.

Los errores de dominio devuelven 422 con códigos estables: sistema sin exactamente dos entradas, variable inexistente, variables duplicadas, rangos inválidos o resolución fuera de rango.

## Pruebas

- `backend/tests/test_api_surface.py`: sistema TSK de dos entradas con salida lineal conocida, verificación de valores en la malla, variables duplicadas y sistema inexistente.
