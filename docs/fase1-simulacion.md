# Fase 1 · Contrato y núcleo de simulación

- **Estado:** implementado y verificado el 2026-12-15; ampliado el 2026-12-16 con retardo continuo, discretización y bloques híbridos/bloques de planta (ver [inventario de pendientes](inventario-pendientes.md)).
- **Alcance:** continuación de la Fase 1 después de [M1](m1-implementacion.md): contrato de plantas lineales, controladores, escenario, solucionador y bucle de simulación en lazo cerrado.
- **No incluido en esta etapa (cerrado después):** persistencia SQLite/Alembic, API de negocio, trabajador con cola, UI funcional, análisis clásico completo, sintonización PID, composiciones híbridas de controladores, retardos continuos e importación/exportación FIS/JSON. Las plantas no lineales siguen fuera del alcance de la versión 1.0.

## Objetivo de esta etapa

El plan maestro incluye en la Fase 1 «definir simulación», y el plan de dominio separa la planta, el controlador, el escenario, el solucionador y el resultado. Esta etapa convierte esa definición en un contrato ejecutable y verificado con casos analíticos, sin acoplar el dominio a la API, la base de datos ni la interfaz.

## Decisiones de implementación

### Plantas lineales y adaptador

- El dominio define `TransferFunctionPlant` y `StateSpaceModel` inmutables con dominio temporal `continuous` o `discrete`, `sample_time` obligatorio en discreto y `delay_samples` entero no negativo.
- La conversión de función de transferencia a espacio de estados está en `domain/control` mediante el puerto de definición y en `infrastructure/control/adapter.py` mediante `python-control` 0.10.2, detrás de un adaptador. El dominio no importa `control` ni `scipy`.
- Solo se admiten funciones de transferencia propias y plantas estrictamente propias (`D = 0`) para el lazo cerrado SISO de esta etapa. Las plantas MIMO o con feedthrough directo se rechazan con errores explícitos en lugar de aproximarse.
- Los coeficientes de una función de transferencia se ordenan de mayor a menor grado, como en `python-control`.

### Controladores

- `Controller` es un protocolo con `reset()`, `compute(signals, dt)` y `engine_versions`; no hay estado global compartido y cada simulación reinicia el controlador.
- `PidController` implementa PID discreto sobre el error con `kp`, `ki`, `kd`, límites opcionales de salida y anti-windup condicional documentado. En la primera muestra (`dt = 0`) no integra ni deriva.
- `FuzzyController` adapta un `FuzzyEngine` (Mamdani o TSK) al contrato de controlador: relaciona nombres de entradas difusas con señales (`error`, `reference`, `output`) y devuelve una variable de salida numérica. El motor sigue siendo el único dueño de la inferencia.

### Escenario, referencia y resultado

- `SimulationScenario` contiene planta, controlador, referencia, horizonte, paso, estado inicial y opciones del solucionador.
- `StepReference` define un escalón con valor inicial, valor final e instante de salto. Además se añadieron `RampReference`, `SineReference` y `PulseReference` (si `period` está definido debe cumplirse `period > duration`), perturbación opcional (`DisturbanceConfig` en `plant_input`/`plant_output`) y ruido gaussiano aditivo reproducible (`NoiseConfig` con `std >= 0` y semilla entera `seed >= 0`).
- El horizonte debe ser un múltiplo entero positivo del paso; en discreto el paso debe coincidir con `sample_time`.
- `SimulationResult` conserva tiempo, referencia, salida, control del controlador, control aplicado a la planta, estados, 11 métricas (`iae`, `ise`, `itae`, `max_abs_error`, `final_output`, `steady_state_error`, `control_tv` calculada sobre `control` del controlador, `overshoot_percent`, `peak_time`, `rise_time`, `settling_time_2pct`), diagnósticos, dominio temporal, configuración del solucionador, versiones de motores difusos y versión de simulación `1.1.0`. Las cuatro métricas transitorias de escalón se calculan únicamente para `StepReference` desde `step_time`: en referencias no escalón las cuatro devuelven `null` (`None`); en escalón, `overshoot_percent` devuelve `0.0` si no hay sobreimpulso y `peak_time` devuelve `null` si no existe pico con sobreimpulso (`peak_progress > 1.0` y `peak_index > 0`), `rise_time` devuelve `null` si no se cruza el 90 % y `settling_time_2pct` devuelve `null` si la salida no termina dentro de la banda del 2 %.

### Métodos numéricos

- **Dominio discreto:** actualización exacta de la ecuación de estado `x[k+1] = A x[k] + B v[k]`, con `v` igual al control o al control retrasado entero `delay_samples` muestras. El retardo se implementa con el historial exacto de controles y se verifica por desplazamiento de muestra.
- **Dominio continuo:** integración por intervalos con control constante (retención de orden cero) usando `SciPyLinearSolver`, que implementa el puerto `ContinuousSolver` del dominio con `scipy.integrate.solve_ivp`. Método, `rtol`, `atol` y `max_step` son explícitos en `SolverOptions`.
- El retardo continuo se expresa con `delay_seconds` y se integró en la Fase 3: frecuencia exacta, simulación continua exacta por tramos del control retenido y Padé en polos/ceros y lugar de raíces. El campo antiguo `delay_samples` distinto de cero en continuo conserva el rechazo `retardo_continuo_no_soportado` para no reinterpretar datos. Ver [fase3-espacio-estados-discretizacion-retardo.md](fase3-espacio-estados-discretizacion-retardo.md).
- Un fallo del solucionador o un estado no finito produce `SolverError`; un control no finito o no numérico es un error de simulación, nunca un cero silencioso.

## Errores principales

`planta_invalida`, `planta_impropia`, `tiempo_muestreo_invalido`, `retardo_invalido`, `dominio_temporal_desconocido`, `controlador_invalido`, `senal_faltante`, `senal_invalida`, `motor_invalido`, `salida_control_inexistente`, `escenario_invalido`, `horizonte_invalido`, `paso_invalido`, `estado_inicial_invalido`, `planta_no_siso`, `planta_con_feedthrough_no_soportada`, `referencia_invalida`, `opciones_solucionador_invalidas`, `solucionador_requerido`, `retardo_continuo_no_soportado`, `solucionador_fallido`, `solucionador_invalido`, `control_no_numerico`, `control_no_finito`.

## Pruebas y evidencia

La suite cubre, entre otros:

- Realización de funciones de transferencia continuas y discretas con `python-control`; validación de dimensiones, retardo, dominio temporal y plantas impropias.
- PID proporcional, integral, derivativo, reset, saturación y anti-windup.
- Adaptación de un motor TSK al contrato de controlador y propagación de versiones.
- Planta discreta con retardo entero: el impulso aparece exactamente en la muestra desplazada y el control aplicado conserva el historial.
- Planta continua de primer orden con PID (`kp=2`, `ki=kd=0`) comparada contra la solución analítica muestreada de la ecuación lineal en cada intervalo.
- Lazo cerrado discreto con controlador difuso TSK comparado con una recurrencia analítica independiente.
- Lazo cerrado discreto con controlador Mamdani comparado con una recurrencia independiente que invoca el motor directamente.
- Rechazo explícito de escenarios inválidos, plantas no SISO, feedthrough, retardo continuo declarado con el campo antiguo de muestras, solucionador ausente y fallo del solucionador; el retardo continuo en segundos se verificó en `test_state_space_delay_discretization.py`.

Comandos verificados en contenedores:

```sh
./scripts/test.sh -q
./scripts/quality.sh
CONTAINER_ENGINE=docker ./scripts/quality.sh
```

Resultado de verificación vigente tras las ampliaciones de ingeniería y la revisión de regresiones: **301 passed**, Ruff y formato sin errores, mypy estricto sin errores y compilación del frontend correcta.

## Dependencias añadidas

- `control` 0.10.2 y `scipy` pasan al grupo de ejecución en `backend/pyproject.toml` y se bloquean en `backend/uv.lock`; `matplotlib` entra como dependencia transitiva de `python-control`.
- `scikit-fuzzy` sigue siendo solo una dependencia de desarrollo para los oráculos de Mamdani.

## Pendiente de la Fase 1 y siguientes fases

1. Cerrar el corpus comparativo mínimo del legado, que sigue pendiente de revisión de licencias; no se incorporaron datos del legado en esta etapa.
2. La Fase 1 se cierra con esa brecha declarada: la validación del núcleo se cerró con casos analíticos, propiedades, referencias independientes y convergencia; no se copiaron datos ni código del legado.
3. La Fase 2 se implementó después (ver [docs/fase2-primera-entrega.md](fase2-primera-entrega.md)) y la Fase 3 cerró el análisis clásico, la sintonización, las composiciones híbridas, los retardos continuos y FIS/JSON. Solo el corpus comparativo/licencias sigue **bloqueado** (ver [inventario](inventario-pendientes.md)); las plantas no lineales no forman parte del alcance de la versión 1.0.
