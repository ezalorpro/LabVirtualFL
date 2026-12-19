# Fase 3 · Análisis y sintonización persistidos

- **Estado:** implementado y verificado el 2026-12-16.
- **Decisión registrada:** [ADR 0010](adr/0010-analisis-persistidos-como-artefactos.md).

## Modelo y almacenamiento

Los análisis y sintonizaciones pueden guardarse como registros del proyecto, además de descargarse bajo demanda. Se añade la tabla `analysis_runs` (migración `f3a9c2b7d1e4_analysis_runs.py`):

| Campo | Uso |
|---|---|
| `id`, `project_id`, `plant_id` | Identidad y trazabilidad; `plant_id` usa `ON DELETE SET NULL` |
| `kind` | `frequency`, `margins`, `poles_zeros`, `root_locus`, `step`, `impulse`, `tuning`, `manual_tuning`, `closed_loop` o `parametric_sweep` |
| `name` | Nombre opcional; si falta, la UI muestra el tipo |
| `parameters_json` | Parámetros efectivos de la petición |
| `result_json` | Resultado completo con el mismo formato que la respuesta del endpoint |
| `engine_version` | Versión de semántica de análisis (`1.1.0`) |
| `artifact_*` | Ruta relativa, SHA-256 y tamaño del artefacto JSON en el almacén de artefactos |
| `created_at` | Fecha de creación |

El artefacto se escribe con escritura atómica en `<artifacts_dir>/<project_id>/analyses/<uuid>.json`; su descarga verifica checksum y tamaño con el mismo almacén que los resultados de simulación. El respaldo y la restauración cubren la base y el directorio de artefactos sin cambios adicionales.

## API

- Los endpoints de análisis existentes aceptan `?save=true` y `?name=...`:
  - `GET /plants/{id}/analysis/frequency`
  - `GET /plants/{id}/analysis/margins`
  - `GET /plants/{id}/analysis/poles-zeros`
  - `GET /plants/{id}/analysis/root-locus`
  - `POST /plants/{id}/analysis/step`
  - `POST /plants/{id}/analysis/impulse`
  - `POST /plants/{id}/tuning`
  - `POST /plants/{id}/tuning/manual`
  - `POST /plants/{id}/analysis/closed-loop`
  - `POST /plants/{id}/analysis/sweep`
- Con `save=true`, la respuesta conserva su contenido y añade `saved_analysis` con id, tipo, nombre, parámetros, versión, fecha y metadatos del artefacto. También es compatible con `download=true`: el archivo descargado incluye el campo `saved_analysis`.
- Consulta:
  - `GET /api/v1/projects/{id}/analyses`: lista los análisis del proyecto sin el resultado completo.
  - `GET /api/v1/analyses/{id}`: detalle con `result`.
  - `GET /api/v1/analyses/{id}/artifact`: descarga el artefacto JSON con `Content-Disposition`.
- Un id inexistente devuelve 404 `analisis_no_encontrado`; un artefacto ausente o alterado devuelve `artefacto_faltante` o `artefacto_corrupto`.

## UI

«Herramientas clásicas» añade:

- campo «Nombre para guardar análisis (opcional)»;
- un botón «Guardar…» en cada resultado (frecuencia, márgenes, polos/ceros, lugar de raíces, escalón, impulso, sintonización, ajuste manual, Gang of Four y barrido paramétrico) que repite la petición con `save=true` usando los parámetros del último cálculo;
- sección «Análisis guardados» con tipo, nombre, motor, fecha y enlace de descarga del JSON.

La UI no recalcula ni modifica expresiones: el servidor valida, ejecuta, serializa y persiste. Un fallo de guardado se muestra en español sin perder el resultado ya mostrado.

## Pruebas

- `backend/tests/test_analysis_persistence.py`: guardado de frecuencia, escalón, sintonización y ajuste manual; listado; detalle; descarga del artefacto con verificación SHA-256; parámetros guardados; compatibilidad con `download=true`; errores 404.
- La prueba E2E `frontend/tests/e2e/features.spec.ts` calcula una respuesta en frecuencia, la guarda como «Bode E2E» y comprueba su aparición en «Análisis guardados» con enlace de descarga.
