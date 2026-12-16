# Fase 3 · Sintonización Cohen-Coon y ajuste FOPDT desde CSV

- **Estado:** implementadas las ganancias Cohen-Coon para P/PI/PID y el ajuste de un modelo de primer orden con tiempo muerto (FOPDT) a una respuesta escalón en CSV.
- **Métodos disponibles en `POST /api/v1/plants/{id}/tuning`:**
  - `ziegler_nichols_ultimate`: comportamiento anterior.
  - `cohen_coon`: requiere `fopdt` con `gain`, `time_constant` y `delay`; el retardo debe ser positivo.
  - `fopdt_csv`: requiere `csv` y `step_amplitude`; ajusta por el método de dos puntos (28,3 % y 63,2 %) y aplica Cohen-Coon con el modelo estimado.
- **Fórmulas:** `Kc = (1/K)(τ/θ)·factor` con `factor` P `1+θ/(3τ)`, PI `0,9+θ/(12τ)`, PID `1,35+θ/(4τ)`; `Ti` PI `θ(30+3r)/(9+20r)` y PID `θ(32+6r)/(13+8r)`; `Td` PID `4θ/(11+2r)`, con `r=θ/τ`.
- **CSV:** encabezado opcional con alias de tiempo (`time`, `tiempo`, `t`) y respuesta (`response`, `respuesta`, `output`, `salida`, `value`, `valor`, `y`); sin encabezado se usan las dos primeras columnas; separador `,` o `;`; máximo 100 000 muestras.
- **Diagnóstico:** la respuesta debe estar en estado estacionario (cambio en el último 10 % de la ventana ≤ 5 % del cambio total), alcanzar el 63,2 % y tener tiempos crecientes. El resultado incluye `fopdt` y `fit` (`samples`, `step_amplitude`, `rmse`, `relative_rmse`).
- **Ajuste manual:** `POST /api/v1/plants/{id}/tuning/manual` simula el lazo cerrado con ganancias `kp`, `ki`, `kd` y límites opcionales de salida, sin persistir el controlador. Devuelve series (`time`, `reference`, `output`, `control`, `applied_control`), estado, métricas, diagnósticos y versión de simulación.
- **Exportación y guardado:** la sintonización y el ajuste manual admiten `?download=true` y `?save=true`; el guardado persistente se describe en [análisis persistidos](fase3-analisis-persistidos.md).

## UI

El formulario «Sintonización PID» de «Herramientas clásicas» permite elegir método, controlador, parámetros FOPDT, CSV o ganancias manuales; muestra ganancias, modelo estimado/diagnóstico y, en ajuste manual, la respuesta en lazo cerrado con su gráfica y tabla, además de los botones de descarga y guardado.

## Pruebas

- `backend/tests/test_tuning_fopdt.py`: fórmulas P/PI/PID, modelo inválido, recuperación de un FOPDT sintético, respuesta incompleta y respuesta sin cambio.
- `backend/tests/test_api_tuning_fopdt.py`: Cohen-Coon por API, ajuste CSV por API, diagnóstico de ajuste y errores de modelo/CSV faltantes o inválidos.
- `backend/tests/test_api_tuning_fopdt.py` incluye además el ajuste manual en lazo cerrado, límites inválidos y planta inexistente.
