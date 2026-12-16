# Fase 3 · Espacio de estados, discretización y retardo continuo

- **Estado:** implementado y verificado el 2026-12-16.
- **Alcance:** cierre de los pendientes de modelado de plantas lineales de la Fase 1/3: representación en espacio de estados en persistencia/API/UI, discretización con los métodos del legado y retardo continuo.

## Espacio de estados

- El dominio ya disponía de `StateSpaceModel`; ahora se persiste con `representation = "state_space"` y `definition_json` con las claves `a`, `b`, `c`, `d`, `sample_time`, `delay_samples` y `delay_seconds`.
- `PlantCreate`/`PlantUpdate` aceptan `representation`, las matrices `a`/`b`/`c`/`d` y `delay_seconds`; la API valida dimensiones, finitud, dominio temporal y restricciones del modelo con el dominio.
- `plant_from_record`, `plant_from_snapshot` y `application/simulations.py` aceptan plantas de función de transferencia o de espacio de estados; las instantáneas de simulación guardan la representación usada.
- La UI de plantas permite elegir la representación y editar las matrices con filas separadas por `;` (por ejemplo `0, 1; -1, -2`).
- El análisis clásico acepta ambas representaciones: `to_transfer_function` convierte un modelo SISO con la fórmula de Faddeev-LeVerrier y `numpy.poly`, sin depender de la infraestructura. Un modelo MIMO se rechaza con `planta_no_siso`.

## Retardo continuo

- Los modelos lineales añaden `delay_seconds` (segundos) para el dominio continuo; el dominio discreto sigue usando `delay_samples` y rechaza `delay_seconds` distinto de cero. `delay_samples` distinto de cero en continuo conserva el rechazo explícito `retardo_continuo_no_soportado` para no reinterpretar datos antiguos.
- **Frecuencia:** `frequency_response` multiplica la respuesta por `exp(-j·ω·delay_seconds)`, de modo que magnitud y fase del retardo son exactas. Los márgenes y Ziegler-Nichols heredan el retardo.
- **Simulación continua:** el integrador aplica el control retenido (ZOH) con el retardo exacto: divide cada intervalo de paso en los tramos en que el control retrasado cambia y llama al solucionador en cada tramo. `applied_control` registra el valor en el instante de muestra. El dominio discreto mantiene el historial exacto por muestras.
- **Escalón e impulso:** reutilizan el simulador y por tanto soportan el retardo continuo sin duplicar integración.
- **Polos/ceros y lugar de raíces:** el retardo continuo se aproxima con un Padé `[orden/orden]` configurable (`pade_order`, por defecto 4, rango 1..10) porque el retardo puro es de dimensión infinita. El retardo discreto se incorpora exactamente como factor `z^-d` en el denominador. Los errores de orden inválido usan `orden_pade_invalido`.
- **Discretización:** una planta continua con `delay_seconds` se discretiza en su parte racional y el retardo se convierte en `ceil(delay_seconds/sample_time)` muestras; este tratamiento está documentado y no se oculta.

## Discretización

- `domain/control` expone `DISCRETIZATION_METHODS = ("zoh", "foh", "backward_diff", "euler", "tustin", "matched", "impulse")`, los mismos métodos que ofrecía el legado.
- El adaptador `infrastructure/control/adapter.py::discretize_plant` usa `python-control` 0.10.2 detrás del puerto de aplicación. Conserva la representación (función de transferencia o espacio de estados), fija `time_domain = discrete` y `sample_time`, y copia el retardo como muestras.
- `POST /api/v1/plants/{id}/discretize` crea una nueva planta discreta del mismo proyecto con `name`, `description`, `sample_time` y `method`. No modifica la planta original.
- Errores: `dominio_continuo_requerido` si la planta ya es discreta, `metodo_discretizacion_desconocido`, `tiempo_muestreo_invalido`, `retardo_continuo_no_soportado` para el campo antiguo de muestras en continuo y `discretizacion_invalida` si el adaptador falla.
- La UI de plantas añade el formulario «Discretizar planta continua» con selector de planta, nombre, método y tiempo de muestreo.

## Pruebas

- `backend/tests/test_state_space_delay_discretization.py`: conversión y análisis de espacio de estados frente a función de transferencia, rechazo MIMO, retardo continuo en frecuencia y simulación, Padé en polos/ceros y lugar de raíces, siete métodos de discretización con valores analíticos para primer orden, retardo discretizado, errores de método/dominio/muestreo y ciclo de API (crear, analizar, actualizar, discretizar).
- La prueba E2E `frontend/tests/e2e/features.spec.ts` crea una planta con retardo, una planta en espacio de estados y una planta discreta por ZOH desde la UI.
