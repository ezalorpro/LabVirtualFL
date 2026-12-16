# 0011 · Plantas en espacio de estados, retardo continuo y discretización

- **Estado:** aprobada
- **Fecha:** 2026-12-16
- **Ámbito:** dominio de plantas lineales, persistencia, API, análisis y simulación

## Contexto

El dominio ya definía `StateSpaceModel`, pero la persistencia y la API solo aceptaban funciones de transferencia. El retardo continuo se rechazaba y no se ofrecían métodos de discretización, aunque el legado los incluía (`zoh`, `foh`, `backward_diff`, `euler`, `tustin`, `matched`, `impulse`). Cerrar estas capacidades antes de la Fase 4 exige fijar cómo se representan, validan y convierten.

## Alternativas

1. **Dejar el retardo continuo fuera:** simplifica el simulador, pero incumple la cobertura funcional y obliga a usar aproximaciones manuales.
2. **Aproximar siempre el retardo con Padé:** homogéneo, pero introduce dinámica artificial en frecuencia y simulación donde el retardo puro sí puede tratarse.
3. **Tratar el retardo de forma exacta donde es tratable y Padé solo donde se necesitan raíces finitas:** frecuencia exacta con `exp(-jωτ)`, simulación continua exacta por tramos de control retenido, escalón/impulso sobre el simulador y Padé configurable en polos/ceros y lugar de raíces; discretización mediante adaptador `python-control` con los métodos del legado.

## Decisión

Se aprueba la alternativa 3.

- Las plantas aceptan dos representaciones persistidas: `transfer_function` (numerador/denominador) y `state_space` (matrices `a`, `b`, `c`, `d`). Una planta en espacio de estados SISO se convierte a función de transferencia en dominio puro con Faddeev-LeVerrier y `numpy.poly`; un modelo MIMO se rechaza con `planta_no_siso`.
- El retardo continuo se expresa en segundos mediante el campo `delay_seconds`; el discreto sigue expresándose en `delay_samples`. En continuo, `delay_samples` distinto de cero conserva el rechazo explícito `retardo_continuo_no_soportado` para no reinterpretar datos antiguos. En discreto, `delay_seconds` distinto de cero es inválido.
- La simulación continua integra por tramos exactos del control retenido con retardo; el solucionador recibe un control constante en cada subtramo. En frecuencia el retardo es el factor exacto `exp(-jω·delay_seconds)`. En polos/ceros y lugar de raíces el retardo continuo se aproxima con Padé de orden configurable (por defecto 4, rango 1..10); en discreto el retardo se incorpora exactamente como `z^-d` en el denominador.
- La discretización se implementa en el adaptador de infraestructura con `python-control` 0.10.2, expone los siete métodos del legado y crea una planta discreta nueva mediante `POST /plants/{id}/discretize`. El retardo continuo se convierte a `ceil(delay_seconds/sample_time)` muestras y se documenta como parte del contrato.
- La UI permite crear plantas de ambas representaciones, indicar retardo en segundos o muestras según el dominio y discretizar plantas continuas con método y tiempo de muestreo explícitos.

## Consecuencias

- Las instantáneas de simulación y los artefactos conservan la representación y los campos de retardo usados.
- Los análisis aceptan ambas representaciones sin duplicar fórmulas en la API; el dominio sigue sin importar `control` ni `scipy`.
- Los resultados de polos/ceros y lugar de raíces con retardo continuo son una aproximación racional declarada, no una representación exacta de un sistema de dimensión infinita.
- Los métodos de discretización heredan las limitaciones conocidas de `python-control` (por ejemplo `matched` en espacio de estados se realiza pasando por función de transferencia).
- La validación numérica de los métodos discretizados se apoya en casos analíticos de primer orden y en las pruebas del adaptador.

## Referencias

- [Plan de dominio](../plans/02-dominio-motor-difuso.md)
- [Fase 3 · Espacio de estados, discretización y retardo](../fase3-espacio-estados-discretizacion-retardo.md)
- [ADR 0003](0003-pila-tecnologica-y-ejecucion.md)
