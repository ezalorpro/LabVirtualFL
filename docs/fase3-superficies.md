# Fase 3 · Superficies de respuesta

- **Estado:** implementado para sistemas de una o más entradas; rejilla numérica, superficie 3D interactiva, mapa de calor SVG, curva 1D y tabla en la UI.
- **Alcance:** evaluación del motor en una malla regular de una o dos variables seleccionadas y todas las salidas del sistema. Las entradas adicionales se fijan con `fixed_inputs`. El servidor valida variables, rangos, entradas fijas y resolución; la UI solo presenta los valores recibidos.

## API y UI

- `POST /api/v1/fuzzy-systems/{id}/surface`: cuerpo con `x_variable`, `y_variable` (opcional solo en sistemas de una entrada), rangos `x_min`, `x_max`, `y_min`, `y_max`, `fixed_inputs` (mapa nombre→valor para las entradas no representadas en los ejes) y `resolution` (2..101).
- Respuesta: variables, `dimension` (1 o 2), `fixed_inputs`, ejes, versión del motor y salidas como matrices `[x][y]` (en 1D, una columna por valor de X).
- La UI permite elegir X/Y, fijar valores de las entradas adicionales, calcular la rejilla y seleccionar la salida. Para dos entradas se puede alternar entre **superficie 3D interactiva** (giro e inclinación con puntero, teclado o deslizadores; vistas Perspectiva/Superior/Frontal; leyenda de color) y **mapa de calor SVG**, con la tabla equivalente accesible siempre debajo. Para sistemas de una entrada presenta una curva y una tabla.
- La superficie 3D se dibuja en `<canvas>` sin dependencias externas a partir de la matriz que devuelve el servidor; expone `role="img"`, nombre accesible con rango de salida y respeta `prefers-reduced-motion` en los desplazamientos de la interfaz.

Los errores de dominio devuelven 422 con códigos estables: variable inexistente, variables duplicadas, rangos inválidos, resolución fuera de rango, `entrada_fija_requerida`, `entrada_fija_desconocida` y `entrada_fija_invalida`.

## Pruebas

- `backend/tests/test_api_surface.py`: sistemas TSK de dos y tres entradas con salida lineal conocida, valores fijos, sistema de una entrada, errores de entradas fijas, variables duplicadas y sistema inexistente.
- `frontend/tests/e2e/features.spec.ts`: superficie de tres entradas con `e3` fija, superficie 3D, vistas superior/frontal, control por teclado de la rotación, mapa de calor SVG, leyenda y tabla.
