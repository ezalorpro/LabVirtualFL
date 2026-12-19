# Fase 3 · Controladores híbridos y bloques de planta

- **Estado:** implementado y verificado el 2026-12-16.
- **Decisión registrada:** [ADR 0009](adr/0009-bloques-hibridos-y-condicionamiento-planta.md).

## Controladores híbridos por bloques

Se sustituye el esquema numerado del legado por una composición de bloques con identificadores y fuentes nombradas. La definición persistida de un controlador `kind = "hybrid"` es un objeto con `blocks` (lista ordenada) y `output` (id del bloque que entrega la señal de control).

Fuentes base disponibles en cualquier bloque: `error`, `reference`, `output` (salida medida/condicionada), `measured_output` (alias de la salida medida/condicionada) y `plant_output` (salida física de la planta). Cada bloque puede usar como entrada una fuente base o la salida de un bloque anterior de la lista; las referencias hacia bloques posteriores o inexistentes se rechazan con `fuente_bloque_inexistente`. Los identificadores no pueden repetirse ni llamarse como una fuente base (`bloque_duplicado`).

Tipos de bloque implementados en `domain/control/blocks.py`:

| Tipo | Campos principales | Semántica |
|---|---|---|
| `pid` | `input`, `kp`, `ki`, `kd`, `output_min`, `output_max` | Reutiliza `PidController` con anti-windup y límites |
| `fuzzy` | `fuzzy_system_id`, `input_map`, `output_variable` | Reutiliza el motor Mamdani/TSK resuelto del sistema referenciado |
| `gain` | `input`, `gain`, `bias` | `salida = ganancia·entrada + sesgo` |
| `saturation` | `input`, `minimum`, `maximum` | Recorte a límites con mínimo ≤ máximo |
| `filter` | `input`, `time_constant`, `gain` | Filtro exponencial de primer orden `y[k] = α·y[k-1] + (1-α)·u[k]`, `α = exp(-dt/τ)`; con `dt = 0` se inicializa en la entrada |
| `integrator` | `input`, `gain` | Integración rectangular con `dt` del paso |
| `derivative` | `input`, `gain`, `filter_time_constant` | Derivada filtrada opcional; primera muestra o `dt = 0` devuelve 0 |
| `sum` | `inputs: [{source, weight}]` | Suma ponderada de fuentes |
| `multiply` | `left`, `right`, `gain` | Producto de dos fuentes con ganancia |

- El controlador híbrido implementa el protocolo `Controller` (`reset`, `compute`, `engine_versions`). Sus versiones de motor agregan las de los bloques difusos usados.
- Los controladores híbridos se persisten en `controllers` con sus enlaces a sistemas difusos en `controller_fuzzy_systems` (rol = id del bloque). Las instantáneas de simulación incluyen la definición y los sistemas difusos completos de cada bloque para que la ejecución no dependa de ediciones posteriores.
- La API acepta `kind = "hybrid"` en creación y actualización; un sistema difuso inexistente o de otro proyecto se rechaza. Cambiar un sistema difuso de forma incompatible con un controlador existente devuelve 409 `controlador_incompatible`.
- La UI de controladores incorpora un editor estructurado de bloques con identificadores, tipo, fuentes disponibles, parámetros por tipo, orden (subir/bajar), salida y plantillas legibles: «PID + difuso», «PID con saturación» y «filtro + PI». También permite editar controladores existentes.

## Bloques de planta: sensor y actuador

Cada simulación admite dos acondicionadores opcionales (`sensor` y `actuator`) con los campos `gain`, `bias`, `minimum`, `maximum` y `filter_time_constant`:

- **Sensor:** se aplica a la salida física de la planta antes de calcular el error y de entregar `output` al controlador. El resultado sigue registrando la salida física de la planta en `output`; el control reacciona a la salida medida.
- **Actuador:** se aplica a la salida del controlador antes del retardo de planta y antes de entrar a la planta. El resultado distingue `control` (salida del controlador) y `applied_control` (señal aplicada a la planta).
- Orden de acondicionamiento: ganancia y sesgo → filtro exponencial de primer orden → saturación. Los parámetros se validan en `SignalConditioner`; mínimo mayor que máximo produce `limites_invalidos`, constante de tiempo no positiva produce `controlador_invalido`.
- Los bloques se guardan en `scenario_json` y en `resolved_snapshot_json` de la simulación; `scenario_from_snapshot` los reconstruye y los reinicia en cada ejecución.
- La UI de simulaciones permite activar sensor y actuador y editar ganancia, sesgo, filtro y límites; la tabla de resultados muestra «Control aplicado».

## Pruebas

- `backend/tests/test_hybrid_blocks.py`: acondicionador de señal (ganancia, sesgo, filtro, saturación, errores), controlador híbrido PID + TSK + suma + saturación, definiciones inválidas, simulación con sensor y actuador, y flujo API completo con creación/actualización de controlador híbrido, simulación con bloques de planta, instantánea híbrida e incompatibilidad al editar el sistema difuso.
- La prueba E2E `frontend/tests/e2e/features.spec.ts` crea un controlador híbrido con la plantilla PID con saturación y ejecuta una simulación con actuador desde la UI.
