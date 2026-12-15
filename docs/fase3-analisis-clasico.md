# Fase 3 · Cortes de análisis clásico y sintonización Ziegler-Nichols

- **Estado:** primer corte vertical implementado y verificado; la Fase 3 (cobertura completa del laboratorio) sigue abierta.
- **Incluido:** respuesta en frecuencia (Bode, con vistas de Nyquist y Nichols), márgenes de ganancia/fase, polos y ceros, respuesta al escalón e impulso en lazo abierto, lugar de las raíces muestreado y sintonización PID por Ziegler-Nichols de ciclo límite.
- **No incluido en este corte:** seguimiento de ramas y puntos de bifurcación del lugar de las raíces, plantas en espacio de estados en la API/UI, retardo continuo, métodos de discretización, Cohen-Coon, reacción a partir de CSV, superficies, FIS/JSON, comparación de ejecuciones y guardado de análisis como ejecución.

## Dominio puro

Módulo `backend/src/labvirtual/domain/analysis/`:

- `frequency_response(plant, frequencies)`: evalúa $G(j\omega)$ o $G(e^{j\omega T})$ con `numpy.polyval`; incluye el retardo discreto como factor $e^{-j\omega T d}$. Devuelve magnitudes, magnitudes en dB, fase desenrollada, partes real e imaginaria. Las frecuencias deben ser positivas y estrictamente crecientes; en plantas discretas no se supera Nyquist. El retardo continuo se rechaza.
- `stability_margins(plant)`: busca cruces de ganancia y fase en una malla logarítmica configurable; interpola la frecuencia en escala logarítmica y evalúa la respuesta en el cruce. Devuelve margen de ganancia (dB), margen de fase (grados), frecuencias de cruce y magnitud en el cruce de fase. Un margen inexistente en el rango es `None`, no un valor inventado.
- `poles_zeros(plant)`: raíces finitas del numerador y denominador; rechaza retardos hasta que se defina su tratamiento.
- `step_response(plant_state_space, ...)`: construye un `SimulationScenario` con `OpenLoopController` (la referencia actúa como entrada de la planta) y reutiliza el simulador existente; no duplica integración. El resultado es un `SimulationResult` con series, estado, diagnósticos y versión.
- `impulse_response(plant_state_space, ...)`: mismo contrato y reutilización que el escalón. En discreto aplica un impulso unitario en la primera muestra; en continuo aproxima el impulso por un pulso de duración `step` y área unitaria, coherente con la entrada constante por intervalo del simulador.
- `root_locus(plant, max_gain, points)`: barre ganancias proporcionales $K$ y calcula las raíces de $\text{den}(s)+K\text{num}(s)$ en cada una; incluye $K=0$ (polos en lazo abierto). En esta etapa las raíces se ordenan por ganancia y no se hace seguimiento de ramas ni detección de puntos de bifurcación. Rechaza retardos y plantas impropias.
- `ziegler_nichols_ultimate(plant, controller_type)`: obtiene $K_u=1/|G(j\omega_{pc})|$ y $T_u=2\pi/\omega_{pc}$ en el cruce de fase $-180^\circ$; aplica las fórmulas clásicas:
  - P: $K_p=0.5K_u$;
  - PI: $K_p=0.45K_u$, $T_i=T_u/1.2$, $K_i=K_p/T_i$;
  - PID: $K_p=0.6K_u$, $T_i=T_u/2$, $T_d=T_u/8$, $K_i=K_p/T_i$, $K_d=K_pT_d$.
  Si no hay cruce de fase en el rango, devuelve el error de dominio `margen_infinito`.

`OpenLoopController` se añadió a `domain/control` como bloque mínimo que devuelve la señal `reference`; sus versiones de motor son vacías y no altera el comportamiento de los controladores PID/difusos.

Las vistas de Nyquist y Nichols no tienen endpoint propio: se derivan de `real`, `imag`, `phase_degrees` y `magnitude_db` que ya devuelve la evaluación en frecuencia. El lugar de las raíces se presenta como una nube muestreada de raíces, no como un trazado de ramas continuas.

## API

| Endpoint | Descripción |
|---|---|
| `GET /api/v1/plants/{id}/analysis/frequency` | Malla de Bode; parámetros opcionales `min_frequency`, `max_frequency`, `points` |
| `GET /api/v1/plants/{id}/analysis/margins` | Márgenes y frecuencias de cruce |
| `GET /api/v1/plants/{id}/analysis/poles-zeros` | Polos y ceros finitos |
| `POST /api/v1/plants/{id}/analysis/step` | Respuesta al escalón unitario en lazo abierto; `horizon`, `step`, `initial_state`, `solver_options` |
| `POST /api/v1/plants/{id}/analysis/impulse` | Respuesta al impulso unitario o pulso de área unitaria en lazo abierto; mismos campos que el escalón |
| `GET /api/v1/plants/{id}/analysis/root-locus` | Raíces de `den + K num`; parámetros opcionales `max_gain` y `points` |
| `POST /api/v1/plants/{id}/tuning` | Ziegler-Nichols por ciclo límite; `controller_type` `p`, `pi` o `pid` |

Los errores de dominio (frecuencia fuera de Nyquist, malla inválida, sin cruce de fase, retardo no soportado) llegan como 422 con su código estable. La API reutiliza el adaptador `realize_plant` y el solucionador SciPy ya existentes; no hay cálculo en el manejador HTTP salvo la orquestación.

## UI

`frontend/src/components/ClassicToolsPanel.tsx` añade «Herramientas clásicas» al proyecto:

- selección de planta;
- respuesta en frecuencia con gráficas SVG de magnitud y fase y tablas alternativas desplegables;
- diagramas de Nyquist y Nichols derivados de la misma respuesta en frecuencia;
- márgenes en tarjetas numéricas con texto para los casos sin cruce;
- listado de polos y ceros;
- lugar de las raíces como diagrama en el plano complejo con tabla de raíces por ganancia;
- formulario de respuesta temporal con escalón e impulso, gráfica y tabla;
- sintonización con selector P/PI/PID y presentación de $K_p$, $K_i$, $K_d$, $K_u$ y $T_u$.

Los gráficos tienen título/descripción accesibles y tabla de datos asociada como alternativa textual; la UI solo da formato y dibuja, nunca calcula la respuesta. El estado inicial vacío significa «estado cero de dimensión automática», lo que evita errores en plantas de orden superior.

## Pruebas y verificación

- `backend/tests/test_analysis.py`: primera planta continua, planta discreta con retardo, Nyquist, validación de mallas, márgenes de segundo y tercer orden con valores analíticos, polos/ceros, escalón/impulso continuo y discreto, lugar de las raíces con un polinomio cúbico conocido y las tres variantes de Ziegler-Nichols, incluido el error sin cruce.
- `backend/tests/test_api_phase3.py`: endpoints de frecuencia, márgenes, polos/ceros, escalón, impulso, lugar de las raíces y sintonización, errores 422 y 404.
- `backend/tests/test_backup.py`: ciclo de respaldo/restauración y CLI.
- Suite completa: **236 passed** con Docker y con Podman sin root; Ruff, formato, mypy estricto y `pnpm build` correctos.
- Verificación real con el stack Podman: proyecto con plantas de primer y tercer orden, todos los endpoints nuevos por HTTP (incluidos impulso y lugar de las raíces), gráficos de Bode, Nyquist, Nichols, escalón, impulso y lugar de las raíces con tablas en navegador real sin errores de consola; Lighthouse snapshot con Accesibilidad 100 y Best Practices 100.

## Pendientes de la Fase 3

1. Análisis: seguimiento de ramas y puntos de bifurcación del lugar de las raíces, representación en espacio de estados en persistencia/API/UI, discretización y retardo continuo.
2. Sintonización: Cohen-Coon, ajuste a partir de CSV, ajuste manual guiado y guardado de resultados de análisis/sintonización como ejecución o exportación.
3. Diseño difuso: editor completo de variables múltiples, superficies de respuesta, FIS/JSON con vista previa e informe de pérdidas.
4. Simulación: esquemas híbridos, bloques de sensor/accionador/saturación/filtros, retardos continuos y métodos de discretización.
5. Plataforma: comparación de ejecuciones, catálogo de ejemplos y pruebas de UI/navegador automatizadas.
6. Licencias del legado y corpus comparativo; no se incorporó material sin autorización.

La Fase 3 no se cierra con este corte; la matriz de cobertura y la validación de paridad siguen pendientes.
