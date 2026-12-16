# Fase 3 · Cortes de análisis clásico y sintonización Ziegler-Nichols

- **Estado:** primer corte vertical implementado y verificado; la cobertura funcional de la Fase 3 se cerró el 2026-12-16 en los documentos y commits posteriores. Quedan solo los bloqueos externos de licencia registrados en [inventario de pendientes](inventario-pendientes.md).
- **Incluido:** respuesta en frecuencia (Bode, con vistas de Nyquist y Nichols), márgenes de ganancia/fase, polos y ceros, respuesta al escalón e impulso en lazo abierto, lugar de las raíces muestreado y sintonización PID por Ziegler-Nichols de ciclo límite.
- **No incluido en este primer corte (cerrado después):** seguimiento de ramas y puntos de bifurcación, espacio de estados, retardo continuo, discretización, Cohen-Coon, CSV, superficies, FIS/JSON, comparación y guardado persistente de análisis. Ver [ramas](fase3-lugar-raices-ramas.md), [espacio de estados, discretización y retardo](fase3-espacio-estados-discretizacion-retardo.md), [sintonización FOPDT](fase3-sintonizacion-fopdt.md), [superficies](fase3-superficies.md), [intercambio FIS/JSON](fase3-intercambio-fis-json.md), [comparación](fase3-comparacion.md) y [análisis persistidos](fase3-analisis-persistidos.md).

## Dominio puro

Módulo `backend/src/labvirtual/domain/analysis/`:

- `frequency_response(plant, frequencies)`: evalúa $G(j\omega)$ o $G(e^{j\omega T})$ con `numpy.polyval`; incluye el retardo discreto como factor $e^{-j\omega T d}$ y el retardo continuo como factor exacto $e^{-j\omega\tau}$. Acepta función de transferencia o espacio de estados SISO. Devuelve magnitudes, magnitudes en dB, fase desenrollada, partes real e imaginaria. Las frecuencias deben ser positivas y estrictamente crecientes; en plantas discretas no se supera Nyquist.
- `stability_margins(plant)`: busca cruces de ganancia y fase en una malla logarítmica configurable; interpola la frecuencia en escala logarítmica y evalúa la respuesta en el cruce. Devuelve margen de ganancia (dB), margen de fase (grados), frecuencias de cruce y magnitud en el cruce de fase. Un margen inexistente en el rango es `None`, no un valor inventado.
- `poles_zeros(plant, pade_order=4)`: raíces finitas del numerador y denominador. El retardo discreto se incorpora como $z^{-d}$ en el denominador; el retardo continuo se aproxima por Padé de orden configurable.
- `step_response(plant_state_space, ...)`: construye un `SimulationScenario` con `OpenLoopController` (la referencia actúa como entrada de la planta) y reutiliza el simulador existente; no duplica integración. El resultado es un `SimulationResult` con series, estado, diagnósticos y versión.
- `impulse_response(plant_state_space, ...)`: mismo contrato y reutilización que el escalón. En discreto aplica un impulso unitario en la primera muestra; en continuo aproxima el impulso por un pulso de duración `step` y área unitaria, coherente con la entrada constante por intervalo del simulador.
- `root_locus(plant, max_gain, points, pade_order=4)`: barre ganancias proporcionales $K$ y calcula las raíces de $\text{den}(s)+K\text{num}(s)$ en cada una; incluye $K=0$ (polos en lazo abierto). Las ramas y puntos de bifurcación se añadieron en [fase3-lugar-raices-ramas.md](fase3-lugar-raices-ramas.md). Acepta espacio de estados y retardos (Padé en continuo, $z^{-d}$ exacto en discreto); rechaza plantas impropias.
- `ziegler_nichols_ultimate(plant, controller_type)`: obtiene $K_u=1/|G(j\omega_{pc})|$ y $T_u=2\pi/\omega_{pc}$ en el cruce de fase $-180^\circ$; aplica las fórmulas clásicas:
  - P: $K_p=0.5K_u$;
  - PI: $K_p=0.45K_u$, $T_i=T_u/1.2$, $K_i=K_p/T_i$;
  - PID: $K_p=0.6K_u$, $T_i=T_u/2$, $T_d=T_u/8$, $K_i=K_p/T_i$, $K_d=K_pT_d$.
  Si no hay cruce de fase en el rango, devuelve el error de dominio `margen_infinito`.

`OpenLoopController` se añadió a `domain/control` como bloque mínimo que devuelve la señal `reference`; sus versiones de motor son vacías y no altera el comportamiento de los controladores PID/difusos.

Las vistas de Nyquist y Nichols no tienen endpoint propio: se derivan de `real`, `imag`, `phase_degrees` y `magnitude_db` que ya devuelve la evaluación en frecuencia. El lugar de las raíces se presenta con seguimiento de ramas y puntos de bifurcación reales; ver [fase3-lugar-raices-ramas.md](fase3-lugar-raices-ramas.md).

## API

| Endpoint | Descripción |
|---|---|
| `GET /api/v1/plants/{id}/analysis/frequency` | Malla de Bode; parámetros opcionales `min_frequency`, `max_frequency`, `points` |
| `GET /api/v1/plants/{id}/analysis/margins` | Márgenes y frecuencias de cruce |
| `GET /api/v1/plants/{id}/analysis/poles-zeros` | Polos y ceros finitos; `pade_order` opcional para retardo continuo |
| `POST /api/v1/plants/{id}/analysis/step` | Respuesta al escalón unitario en lazo abierto; `horizon`, `step`, `initial_state`, `solver_options` |
| `POST /api/v1/plants/{id}/analysis/impulse` | Respuesta al impulso unitario o pulso de área unitaria en lazo abierto; mismos campos que el escalón |
| `GET /api/v1/plants/{id}/analysis/root-locus` | Raíces de `den + K num`; parámetros opcionales `max_gain`, `points` y `pade_order` |
| `POST /api/v1/plants/{id}/tuning` | Ziegler-Nichols, Cohen-Coon o ajuste FOPDT desde CSV; `controller_type` `p`, `pi` o `pid` |

Todos los endpoints de análisis aceptan `save=true` y `name` para guardar el resultado como artefacto del proyecto, y `download=true` para descargarlo; ver [análisis persistidos](fase3-analisis-persistidos.md) y [exportación](fase3-exportacion-analisis.md).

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
- Suite completa al cierre de este documento: **236 passed** con Docker y con Podman sin root; Ruff, formato, mypy estricto y `pnpm build` correctos. Al cierre de la Fase 3 la suite es de **277 pruebas de backend y 3 de UI**; ver [inventario](inventario-pendientes.md).
- Verificación real con el stack Podman: proyecto con plantas de primer y tercer orden, todos los endpoints nuevos por HTTP (incluidos impulso y lugar de las raíces), gráficos de Bode, Nyquist, Nichols, escalón, impulso y lugar de las raíces con tablas en navegador real sin errores de consola; Lighthouse snapshot con Accesibilidad 100 y Best Practices 100.

## Estado de los pendientes de la Fase 3 al 2026-12-16

1. **Análisis:** ramas y puntos de bifurcación, espacio de estados, discretización y retardo continuo **cerrados**.
2. **Sintonización:** Cohen-Coon, CSV, ajuste manual guiado, exportación y guardado persistente **cerrados**.
3. **Diseño difuso:** editor completo de variables múltiples, superficies 1D/2D/>2D con mapa de calor, FIS/JSON y JSON heredado **cerrados**.
4. **Simulación:** esquemas híbridos, bloques de sensor/accionador/saturación/filtros, retardo continuo y discretización **cerrados**.
5. **Plataforma:** comparación con superposición y exportación conjunta, catálogo de ejemplos propios y pruebas de UI automatizadas **cerrados**.
6. **Licencias del legado y corpus comparativo:** **bloqueados** por licencia; no se incorporó material sin autorización. Detalle en [inventario de pendientes](inventario-pendientes.md).

La cobertura funcional de la Fase 3 está cerrada y la matriz de cobertura está en el inventario. La validación de paridad con el legado queda declarada como bloqueo externo y no impide iniciar la Fase 4.
