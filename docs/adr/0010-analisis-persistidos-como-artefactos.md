# 0010 · Análisis y sintonizaciones persistidos como registros y artefactos del proyecto

- **Estado:** aprobada
- **Fecha:** 2026-12-16
- **Ámbito:** persistencia, API, artefactos e interfaz

## Contexto

Los análisis clásicos y las sintonizaciones podían calcularse y descargarse como JSON, pero no quedaban guardados como parte del historial del proyecto. El plan de la Fase 3 pedía guardar análisis como ejecución o artefacto. Las simulaciones ya tienen su propia tabla, cola y ciclo de vida; reutilizar `simulations` para análisis sin cola obligaría a mezclar estados y artefactos de naturaleza distinta.

## Alternativas

1. **Reutilizar `simulations`:** evita una tabla nueva, pero contamina el ciclo de la cola y el trabajador con trabajos síncronos que no se ejecutan en segundo plano.
2. **Nueva tabla `analysis_runs` con artefacto JSON:** separa el ciclo de vida síncrono del de simulación, conserva trazabilidad de parámetros, versión y resultado, y reutiliza el almacén de artefactos con checksums.
3. **Guardar solo en el navegador:** no es persistente entre dispositivos, no es auditable y contradice el modelo de persistencia del servidor.

## Decisión

Se aprueba la alternativa 2.

- Se añade la migración `f3a9c2b7d1e4_analysis_runs.py` y la tabla `analysis_runs` con `project_id`, `plant_id` opcional (`SET NULL`), `kind`, `name`, `parameters_json`, `result_json`, `engine_version`, metadatos del artefacto y `created_at`.
- El resultado se guarda en un artefacto JSON bajo `<artifacts_dir>/<project_id>/analyses/<uuid>.json`, con escritura atómica; la descarga verifica SHA-256 y tamaño como los artefactos de simulación.
- Los endpoints de análisis existentes aceptan `?save=true` y `?name=...`; la respuesta añade `saved_analysis`. Se añaden `GET /projects/{id}/analyses`, `GET /analyses/{id}` y `GET /analyses/{id}/artifact`.
- El almacenamiento de análisis no usa la cola ni el trabajador: la petición HTTP valida, ejecuta y persiste de forma síncrona, coherente con su duración acotada.
- Los análisis guardados se asocian al proyecto; si una planta se elimina, el análisis conserva su resultado y `plant_id` pasa a nulo.
- La UI ofrece guardar cada resultado de «Herramientas clásicas» y lista los análisis del proyecto con enlace de descarga.

## Consecuencias

- El respaldo SQLite y de artefactos ya existente cubre los análisis sin cambios de formato.
- La versión de semántica de análisis (`ANALYSIS_SEMANTICS_VERSION`, actualmente `1.1.0`) queda registrada en cada análisis.
- Los resultados se duplican en base y en artefacto para consulta rápida y descarga íntegra; el artefacto es la copia verificable descargable.
- No se añaden estados de cola ni trabajos asíncronos; los análisis siguen siendo síncronos.
- Queda pendiente de decisión futura si los análisis deben poder archivarse o eliminarse; no se incluyó en este cierre.

## Referencias

- [Plan de persistencia](../plans/04-persistencia-sqlite.md)
- [Fase 3 · Análisis persistidos](../fase3-analisis-persistidos.md)
- [Respaldo y restauración](../respaldo-restauracion.md)
