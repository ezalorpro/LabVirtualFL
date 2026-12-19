# Fase 2 · Primera entrega operativa

- **Estado:** implementada y verificada el 2026-12-15; pendientes tempranos y UI ampliados el 2026-12-16 (ver [inventario de pendientes](inventario-pendientes.md)).
- **Alcance:** persistencia SQLite con SQLAlchemy 2 y Alembic, API REST `/api/v1`, trabajador con cola SQLite, artefactos de resultados, flujo de simulación de punta a punta y UI inicial en React.
- **Criterio de salida cubierto:** una simulación se crea, encola, ejecuta en un proceso trabajador separado, se guarda, se recupera y se exporta de punta a punta.

## Cierre de la Fase 1

La Fase 1 se cierra con una brecha declarada: el corpus comparativo del legado no se incorporó porque su licencia sigue pendiente (ADR 0005). La validación del núcleo se cerró con casos analíticos, propiedades, referencias independientes (`scikit-fuzzy` y recurrencias manuales) y pruebas de convergencia; no se copiaron datos ni código del legado. Esta brecha está registrada en el handoff y no bloquea la primera entrega operativa de la Fase 2. La ejecución del software legado sigue sin realizarse.

## Persistencia

- `infrastructure/persistence/models.py`: tablas `projects`, `plants`, `fuzzy_systems`, `fuzzy_variables`, `membership_functions`, `rules`, `rule_antecedents`, `mamdani_consequents`, `tsk_consequents`, `controllers`, `controller_fuzzy_systems`, `simulations`, `simulation_results` y `result_artifacts`.
- `infrastructure/persistence/database.py`: motor SQLAlchemy 2 con SQLite, `PRAGMA foreign_keys=ON`, `journal_mode=WAL` y `busy_timeout=5000`; sesiones con `expire_on_commit=False`.
- `infrastructure/persistence/migrations/`: migración inicial Alembic `558e8cd9c2a7_initial_schema.py` y `upgrade_database()` programático con bloqueo de archivo para evitar carreras entre API y trabajador.
- Los sistemas difusos se guardan normalizados (variables, términos, reglas, antecedentes, consecuentes Mamdani y TSK). Al cargarlos se reconstruyen y validan con el mismo contrato de dominio; la API rechaza mezclar términos/defuzzificación en TSK o reglas del tipo opuesto.
- Las entidades referenciadas por una simulación se pueden actualizar o archivar; la simulación conserva su instantánea resuelta.
- La base y los artefactos viven en `/data` (`LABVIRTUAL_DATA_DIR`), dentro del volumen persistente `labvirtual-data`.

## API REST

Prefijo `/api/v1`; documentación interactiva generada por FastAPI en `/docs`. Errores de dominio y aplicación usan JSON con `code`, `detail`, `status` y `context` (422 validación de dominio, 404 recurso inexistente, 409 conflicto).

| Recurso | Endpoints principales |
|---|---|
| Proyectos | `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}` (DELETE archiva) |
| Plantas | `GET/POST /projects/{id}/plants`, `GET/PATCH/DELETE /plants/{id}` |
| Sistemas difusos | `GET/POST /projects/{id}/fuzzy-systems`, `GET/DELETE /fuzzy-systems/{id}`, `POST /fuzzy-systems/{id}/evaluate` |
| Controladores | `GET/POST /projects/{id}/controllers`, `GET/DELETE /controllers/{id}` |
| Simulaciones | `GET/POST /projects/{id}/simulations`, `GET /simulations/{id}`, `POST /simulations/{id}/cancel` |
| Resultados y artefactos | `GET /simulations/{id}/result`, `GET /simulations/{id}/artifacts/{artifact_id}` |
| Salud | `GET /health` y `GET /api/v1/health` |

La creación de una simulación responde `202` con estado `queued` y guarda:

- `scenario_json`: referencia, horizonte, paso, estado inicial y opciones del solucionador;
- `solver_json`: método y tolerancias explícitas;
- `resolved_snapshot_json`: planta, controlador (PID o bloque difuso con su sistema completo), escenario y versiones de motores/simulación;
- `engine_version`: versión combinada de simulación y motores.

En la creación se valida la planta, el controlador, el sistema difuso y el escenario con el dominio. El trabajador ejecuta únicamente la instantánea persistida, de modo que editar después planta o controlador no cambia una ejecución ya encolada.

## Trabajador y cola

- `trabajador/__main__.py` arranca un proceso separado que consume la cola persistente en SQLite. Al iniciar aplica migraciones y comprueba trabajos abandonados.
- `application/execution.py` reclama el siguiente trabajo con transición condicional `queued -> running`, ejecuta el simulador con `SciPyLinearSolver` y escribe artefactos de forma atómica (temporal + `os.replace`).
- Transiciones: `queued -> running -> succeeded | failed | cancelled`. `cancel_requested` permite solicitar cancelación de un trabajo en ejecución; el trabajador comprueba la bandera antes y después del cálculo y no presenta un resultado parcial como exitoso.
- Un fallo de dominio, del solucionador o interno cierra el trabajo como `failed` con `error_code` y `error_message`, sin resultado. Un trabajo `running` con latido caducado se devuelve a `queued` (o `cancelled` si tenía cancelación solicitada) para recuperación idempotente.
- Los artefactos se guardan bajo `<artifacts_dir>/<project_id>/<simulation_id>/` (por defecto `/data/artifacts/<project_id>/<simulation_id>/`):
  - `timeseries.csv` con `time,reference,output,control,applied_control,state_*`;
  - `result.json` con series, métricas, diagnóstico, configuración del solucionador y versiones.
- Cada artefacto tiene `sha256`, tamaño y ruta relativa en `result_artifacts`. La descarga verifica checksum y tamaño; un archivo ausente o alterado produce `artefacto_faltante` o `artefacto_corrupto`.

## UI inicial

`frontend/src/App.tsx` y componentes en `frontend/src/components/` implementan el flujo inicial sin cálculos en cliente:

1. Crear/seleccionar proyecto.
2. Crear plantas con coeficientes numéricos de función de transferencia, dominio continuo/discreto, muestreo y retardo.
3. Crear sistemas difusos Mamdani o TSK con términos (etiqueta, función y parámetros numéricos) y reglas; hay ejemplos guiados para ambos tipos; los campos son formularios estructurados, no JSON como entrada principal.
4. Probar inferencia contra `POST /fuzzy-systems/{id}/evaluate` y ver salidas y disponibilidad de traza.
5. Crear controladores PID o bloques difusos sobre los sistemas del proyecto.
6. Crear y encolar simulaciones, ver historial/estado/progreso, cancelar trabajos activos, consultar métricas y tabla de muestras, ver la configuración usada y descargar CSV/JSON.

La UI usa el proxy `/api` de Vite hacia `http://api:18080`, por lo que no necesita CORS en el navegador para su flujo normal; la API también admite el origen del frontend (con equivalencia `localhost`/`127.0.0.1`). Se verificó en navegador con el stack real: carga de proyecto, selección de simulación, visualización de resultado y artefactos, sin errores de aplicación en consola. Lighthouse (snapshot) dio 100 en Accesibilidad y 100 en Best Practices.

## Pruebas

Nuevos bloques en `backend/tests/`:

- `test_migrations.py`: migración desde una base vacía e idempotencia.
- `test_api_phase2.py`: flujo end-to-end proyecto → planta → sistema difuso → controlador → simulación → trabajador → resultado → CSV/JSON; Mamdani y TSK; errores de validación/conflicto/404; instantánea inmutable ante edición posterior de planta; cancelación; integridad de artefactos; round-trip de sistemas difusos y aislamiento entre proyectos.
- `test_worker_queue.py`: reclamo/ejecución de cola, artefactos, fallo del solucionador, cancelación en cola y en ejecución, recuperación de trabajos con latido caducado y conflicto al cancelar un trabajo terminal.

Resultado verificado: **217 passed** y compuertas equivalentes con Docker y Podman sin root; Ruff, formato, mypy estricto y `pnpm build` correctos.

Verificación manual reproducible con el stack levantado:

```sh
./scripts/compose.sh up -d --build
# La API expone /docs; el frontend está en http://127.0.0.1:15173
curl http://127.0.0.1:18080/health
```

Se creó una simulación TSK mediante la API real, el trabajador la ejecutó, `GET /simulations/{id}/result` devolvió las muestras con métricas y los dos artefactos descargados coincidieron con su SHA-256. También se repitió el flujo con Podman sin root y se verificó que el proyecto y la simulación persistían tras `./scripts/compose.sh down` y un nuevo `up -d`.

## Decisiones y límites de esta entrega

- Un solo proceso trabajador y cola en SQLite, suficiente para la versión local monousuario; no se añadió Redis.
- Las operaciones de borrado de proyectos/plantas/sistemas/controladores son archivado lógico; no se ofrece exportación completa de proyecto ni importación FIS/JSON en esta entrega.
- La simulación sigue siendo SISO y estrictamente propia para el lazo cerrado; el retardo continuo en segundos y los bloques de sensor/actuador se incorporaron en la Fase 3.
- La UI inicial restringía el editor difuso a una entrada `error` y una salida `control`; la cobertura de la Fase 3 añadió el editor completo multivariable, la edición estructurada de sistemas y controladores y las pruebas Playwright.
- No hay autenticación ni cuentas (ADR 0001, modo local monousuario). Los datos no salen del contenedor salvo por los artefactos descargados.
- No se incorporaron datos del legado; la licencia del proyecto se resolvió posteriormente como Apache-2.0 ([ADR 0013](adr/0013-licencia-apache-2-0.md)), mientras que los derechos del corpus comparativo (`B-02`) siguen pendientes.

## Actualización de pendientes tempranos

- **Edición de configuraciones:** la API admite `PATCH /fuzzy-systems/{id}`, `PATCH /controllers/{id}` y `PATCH /plants/{id}`. La edición de un sistema difuso conserva su tipo de inferencia, reconstruye la definición normalizada y rechaza el cambio si deja incompatibles los controladores existentes; la edición de controladores valida de nuevo la definición y la relación con el sistema difuso. La edición estructurada completa desde la UI y el editor de sistemas de varias entradas se cerraron en la Fase 3.
- **Respaldo y restauración:** implementados en `labvirtual.backup` con validación de manifiesto, checksums, tamaños y rutas; el procedimiento y las garantías están en [Respaldo y restauración](respaldo-restauracion.md). Cubre el criterio de operación SQLite del plan 04.
- **Pendientes de licencia:** los datos del legado siguen **bloqueados** por licencia; la comparación automática de UI, la importación/exportación FIS/JSON y el resto de la cobertura de la Fase 3 se cerraron el 2026-12-16. Ver [inventario](inventario-pendientes.md).

## Siguientes pasos

1. La cobertura funcional de la Fase 2/3 y la **Fase 4 · Mejora final de UI/UX** están cerradas (esta última el 2026-12-17); el siguiente paso es el endurecimiento de la **Fase 5 · Versión 1.0** conforme al plan maestro.
2. Revisar licencias del material del legado y ejecutar la validación comparativa cuando exista autorización; `B-01`/`B-02` siguen abiertos (`B-03` cerrado con Apache-2.0 en [ADR 0013](adr/0013-licencia-apache-2-0.md)). Ver [inventario de pendientes](inventario-pendientes.md).
3. Mantener la UI sin cálculos: cualquier nueva fórmula o regla debe residir en el dominio y ejecutarse en el servidor.
