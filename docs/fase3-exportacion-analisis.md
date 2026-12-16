# Fase 3 · Exportación de análisis y sintonización

- **Estado:** los resultados de análisis clásico y sintonización pueden descargarse como JSON desde la API y la UI.
- **Mecanismo:** los endpoints existentes aceptan `?download=true`; la respuesta conserva el mismo JSON, añade `Content-Disposition: attachment` y un nombre estable por planta y tipo.
- **Cobertura:** frecuencia, márgenes, polos/ceros, lugar de raíces, escalón, impulso, sintonización (Ziegler-Nichols, Cohen-Coon, CSV FOPDT) y ajuste manual en lazo cerrado.
- **UI:** cada resultado de «Herramientas clásicas» incluye un botón «Descargar JSON de …» que solicita el archivo al servidor; la UI no recalcula el resultado.
- **Guardado persistente:** los endpoints aceptan además `save=true` y `name`; el análisis queda registrado en `analysis_runs` y su JSON se guarda como artefacto verificable. Se puede listar, consultar y descargar desde la API y desde la UI; ver [análisis persistidos](fase3-analisis-persistidos.md).

## Pruebas

- `backend/tests/test_api_analysis_export.py`: descarga de frecuencia, escalón, Cohen-Coon y ajuste manual con cabecera de adjunto y contenido JSON.
- `backend/tests/test_analysis_persistence.py`: guardado, listado, detalle y descarga verificada de análisis y sintonizaciones.
