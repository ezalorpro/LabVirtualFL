# 06 · Pruebas y verificación matemática

- **Estado:** aprobado en Fase 0 (M0); casos analíticos y tolerancias aplicados en Fase 1, pruebas de persistencia/API/trabajador/end-to-end en Fase 2 y casos analíticos de Bode, márgenes, polos/ceros, escalón y Ziegler-Nichols en el primer corte de la Fase 3 (ver [docs/m1-implementacion.md](../m1-implementacion.md), [docs/fase1-simulacion.md](../fase1-simulacion.md), [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md) y [docs/fase3-analisis-clasico.md](../fase3-analisis-clasico.md)); el corpus comparativo del legado sigue pendiente de licencias
- **Fecha:** 2026-12-15
- **Documentos relacionados:** [01-auditoría](./01-auditoria-legado.md), [02-dominio](./02-dominio-motor-difuso.md), [03-arquitectura](./03-arquitectura-backend.md)

## Alcance

Define cómo se comprobará que el motor difuso y el simulador producen resultados correctos, repetibles y explicables. Cubre pruebas unitarias, de propiedades, de integración, de interfaz y la comparación con oráculos independientes. No implementa las pruebas ni certifica todavía resultados.

## Objetivos

- Evitar que el nuevo motor reproduzca silenciosamente los errores del legado.
- Distinguir un error de implementación de una diferencia legítima de semántica o de herramienta.
- Verificar cada fórmula con casos calculables a mano y con implementaciones independientes.
- Detectar regresiones numéricas, de persistencia y de experiencia.
- Dejar evidencia reproducible de qué se comparó, con qué configuración y con qué tolerancia.

## Principio de validación

**El código legado no es el oráculo.** Es el objeto auditado. Un resultado es aceptable si coincide con una definición matemática, con una implementación independiente o con una referencia externa usando condiciones equivalentes y documentadas. Cuando dos referencias discrepan, la discrepancia se investiga; no se elige la que más se acerca al legado.

Las referencias se jerarquizan así:

1. **Definición matemática y cálculo a mano** para casos pequeños.
2. **Implementación de referencia independiente**, deliberadamente simple y separada del código de producción.
3. **Herramienta externa** (scikit-fuzzy actual, MATLAB o SciLab) con versión, configuración y limitaciones documentadas.
4. **Datos publicados en la tesis o el repositorio**, tratados como evidencia, no como verdad.
5. **Resultados del laboratorio legado**, útiles para compatibilidad y regresión, nunca como estándar de corrección.

## Decisiones aprobadas

| Decisión | Alternativas | Decisión aprobada | Contrapartida |
|---|---|---|---|
| Marco de pruebas | unittest; pytest; prueba manual | pytest con extensiones | Menos código repetitivo y mejor integración; se agrega una dependencia de desarrollo |
| Pruebas de propiedades | Casos fijos solamente; Hypothesis | Casos fijos para la definición y Hypothesis para invariantes | Mayor cobertura de bordes; requiere acotar generadores y tiempos de ejecución |
| Oráculo del motor | Un solo solucionador externo; el legado; varias referencias | Al menos dos referencias independientes según el caso y el tipo de inferencia | Más coste de análisis; permite detectar errores de la propia referencia |
| Oráculo TSK | scikit-fuzzy; solo cálculos a mano; MATLAB/otro solucionador | Cálculos analíticos más una herramienta externa de Sugeno (por ejemplo MATLAB), con parámetros documentados | scikit-fuzzy no cubre TSK; se evita validar el motor contra sí mismo |
| Defuzzificación de referencia | Mismo algoritmo del motor; cálculo a mano; integración independiente de alta resolución | Casos a mano e integración independiente para los métodos basados en área | Más trabajo inicial; evita la validación circular |
| Datos de prueba de la tesis | Copiar todos los archivos; no usar ninguno; corpus curado | Corpus mínimo con procedencia, condiciones y licencia | Se pierde cobertura masiva; se gana trazabilidad y mantenimiento |
| Pruebas de interfaz | Solo unitarias; pruebas E2E con Playwright | Unitarias/integración para matemáticas y E2E para flujos y accesibilidad | Requiere navegador y estabilidad; cubre lo que las unitarias no ven |
| Comparación con referencias externas | Aceptar parecido visual; automatizar solo casos con datos y configuración | Automatizar donde exista evidencia reproducible y revisar el resto manualmente | No toda la tesis queda automatizada; no se finge una tolerancia que no existe |
| Política de rendimiento | Umbrales estrictos por commit; seguimiento periódico | Medición en hitos y tendencias; compuertas amplias en integración | Menos protección inmediata; se evita una suite frágil |

## Niveles de prueba

| Nivel | Qué cubre | Herramientas propuestas | Cuándo se ejecuta |
|---|---|---|---|
| Unitarias | Funciones de membresía, operadores, reglas, defuzzificación, validaciones, serialización | pytest | En cada cambio |
| Propiedades | Invariantes matemáticas y de rangos con entradas generadas | Hypothesis | En cada cambio o al menos en la integración |
| Referencia numérica | Casos con solución analítica, implementación de referencia y datos externos | pytest + datos de prueba versionados | En cada cambio que toque cálculo |
| Integración | API, repositorio, trabajador, artefactos, migraciones | pytest, cliente HTTP de pruebas, SQLite temporal | En integración continua |
| Contrato | Esquemas de API y compatibilidad con el frontend | OpenAPI, pruebas de contrato, generación de tipos | En integración continua |
| End-to-end | Flujos de usuario en navegador | Playwright | En integración y antes de liberar |
| Accesibilidad | Operación por teclado, semántica, contraste y alternativas a gráficas | axe u equivalente + revisión manual | En cada vista nueva y antes de liberar |
| No funcionales | Rendimiento, tamaño de resultados, límites, recuperación | Benchmarks reproducibles y pruebas de carga acotadas | Antes de hitos y en seguimiento periódico |

Todas las pruebas se ejecutan dentro del entorno contenedor definido en [ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md); el host no necesita Python ni Node. Las pruebas de integración usan el mismo `compose.yaml` que la aplicación, con un volumen temporal o aislado.

## Estrategia de verificación matemática

### 1. Funciones de membresía

Para cada tipo se verifica:

- Valor en los puntos característicos (extremos, pico, meseta, puntos de cruce).
- Salida dentro de `[0, 1]` en todo el universo.
- Comportamiento fuera del universo.
- Parámetros degenerados o inválidos.
- Coincidencia con la fórmula de la tesis o con la referencia bibliográfica.
- Que la evaluación vectorizada coincida con la evaluación en un punto.

Los casos se construyen con números exactos cuando sea posible para que el resultado esperado no dependa de otra implementación.

### 2. Operadores y reglas

Se prueban tablas de verdad de los operadores o sus propiedades equivalentes; por ejemplo:

- Min/máximo con valores `0`, `0.25`, `0.5`, `1`.
- Producto, si se incorpora: propiedad de que un grado cero anula la conjunción.
- Negación: doble negación devuelve el valor original dentro de la precisión.
- Conmutatividad y asociatividad de los operadores que las posean.
- Regla con un antecedente simple, dos antecedentes, negación, conector AND y OR.
- Efecto del peso: peso cero no contribuye; disminuir el peso no aumenta el disparo resultante.
- Reglas sin disparo; reglas con conflicto; varias reglas sobre el mismo consecuente.
- Referencias inválidas entre variables, términos y sistemas.

### 3. Defuzzificación

Cada método tiene casos con geometría conocida:

- Conjunto triangular simétrico: centroide y bisector en el eje de simetría.
- Meseta plana: MOM, SOM y LOM con meseta no degenerada.
- Dos picos: MOM es el promedio de la meseta de máximo, SOM el extremo izquierdo y LOM el derecho.
- Conjunto agregado con intersección de reglas: resultado comparado con una implementación por integración de referencia.
- Conjunto vacío o área nula: error.
- Universo con desplazamiento: el centroide se desplaza igual que el conjunto.
- Refinamiento de malla: los métodos basados en área deben converger; MOM/SOM/LOM se evalúan con cuidado porque su dependencia de la discretización es distinta.

No se confundirá la precisión de visualización con la tolerancia de cálculo. Los valores se redondean solo al presentar.

### 4. Takagi-Sugeno-Kang

TSK se valida con casos independientes de Mamdani:

- Una regla TSK de orden 0 devuelve exactamente su constante.
- Dos reglas con disparos conocidos y constantes distintas devuelven el promedio ponderado esperado.
- Una regla de orden 1 reproduce una función lineal `c₀ + Σ cᵢxᵢ` dentro del dominio de sus entradas.
- Varias reglas de primer orden sobre una función lineal conocida aproximan la salida y permiten comprobar la partición del espacio de entrada.
- Los pesos por consecuente modifican la ponderación sin alterar el valor de las reglas con peso cero.
- Una salida sin activaciones devuelve error, no cero.
- Varias salidas se calculan de forma independiente y con sus propios pesos.
- Los coeficientes referencian variables de entrada por identidad; reordenar la interfaz no cambia el resultado.
- Una regla TSK no se evalúa mediante defuzzificación ni sus salidas tienen términos lingüísticos.
- La evaluación de un consecuente TSK es invariante frente al redondeo de visualización.

Se comparará con una implementación de referencia sencilla y con una herramienta externa que soporte Sugeno. La coincidencia con Mamdani en los antecedentes no exime de validar la etapa de salida.

### 5. Convergencia y semántica discreta

La resolución de salida es configurable. Para cada caso de referencia se calculará con al menos dos resoluciones y se observará la diferencia. Se propone:

- Registrar la resolución usada en toda salida.
- Definir una tolerancia de convergencia antes de fijar el valor por defecto.
- No aceptar un cambio de resultado grande al pasar de 501 a 1001 puntos sin explicación.
- Separar el error de aproximación de la malla del error de implementación.
- Comparar la suma discreta de la ecuación (54) de la tesis con la integración trapezoidal cuando se reproduzcan casos antiguos.

La decisión final de resolución y algoritmo de integración se toma con esta evidencia, no por heredar 501.

### 6. Comparación con el legado

El legado se usará para:

- Reproducir defectos conocidos y demostrar que el rediseño no los hereda.
- Comprobar compatibilidad donde la semántica y las condiciones estén documentadas.
- Explicar diferencias, no esconderlas.

No se usará para:

- Declarar correcta una fórmula porque coincide con la implementación antigua.
- Aceptar los ceros silenciosos o la falta de diagnóstico.
- Considerar que el comportamiento de una copia vendorizada equivale a la especificación.

## Corpus de referencia

### Casos propios base

Se crearán casos pequeños y legibles que cubran:

1. Un sistema de una entrada, una salida, una regla no ponderada.
2. Dos reglas con implicación mínimo y agregación máximo.
3. Una regla con antecedente negado.
4. Una regla con dos consecuentes y pesos distintos.
5. Una regla con dos antecedentes combinados por AND y otra por OR.
6. Los cinco métodos de defuzzificación sobre un conjunto de referencia.
7. Una entrada fuera del universo con política de error y con política de clip.
8. Un sistema sin reglas activas.
9. Un controlador evaluado en una secuencia de entradas, para verificar que no hay estado oculto indebido.
10. Una planta continua con solución analítica controlada por PID.
11. Una planta discreta con retardo entero, verificando el desplazamiento exacto de muestras.
12. Un lazo cerrado con controlador difuso, con solución de referencia independiente.
13. Un TSK de orden 0 con una y varias reglas, y otro de orden 1 que reproduzca una función lineal conocida.
14. Un TSK con dos salidas, pesos distintos, una regla deshabilitada y una salida sin activaciones.

### Datos de la tesis y del repositorio

El material de `Archivos latex - tesis`, `comparisonFiles`, `Ejemplo de controladores difusos` y las tablas de la tesis permiten construir datos de prueba, pero no se copiarán de forma indiscriminada. Cada dato de prueba deberá incluir:

- Nombre y propósito.
- Origen exacto (archivo, tabla, figura o página de la tesis).
- Fecha de extracción.
- Condiciones de simulación (planta, controlador, solucionador, tolerancias, paso, horizonte, referencia).
- Método de referencia y versión de la herramienta.
- Limitaciones conocidas.
- Tolerancia de aceptación y justificación.
- Licencia o autorización de uso cuando corresponda.

### Casos con evidencia externa

- **Tablas 6 y 7 de la tesis:** entradas y salidas de dos controladores difusos. La tabla 6 muestra una diferencia porcentual promedio pequeña entre herramientas. La tabla 7 es útil para SOM si se usa SciLab, porque la propia tesis reporta un comportamiento incorrecto de MATLAB para ese método.
- **Fuentes LaTeX de la tesis:** las ecuaciones y tablas se citan por archivo y etiqueta, no solo por página del PDF; esto permite rastrear una fórmula hasta su definición.
- **Archivos FIS de comparación:** permiten comprobar importación y evaluación, con las limitaciones de FIS documentadas. El corpus incluye FIS de tipo Mamdani con métodos centroid y SOM; los FIS TSK se construirán como casos nuevos.
- **Ejemplos JSON de `Ejemplo de controladores difusos`:** 22 diseños válidos en estructura, con 1–3 entradas, 1–3 salidas y 1–29 reglas; se usan como regresiones y plantillas después de clasificarlos.
- **Respuestas de simulación:** solo si se dispone de datos numéricos o condiciones reproducibles; las comparaciones visuales no son una tolerancia automática.

La discrepancia ya reconocida del PI difuso con retardo de 0,5 s debe tratarse como un caso de investigación. No se convertirá en un test que exija "parecerse al legado". Se construirá una referencia independiente y se documentará si el nuevo resultado difiere de MATLAB/SciLab y por qué.

## Fuentes de contraste

Las referencias se usarán de forma explícita, no como autoridad vaga:

- **Tesis:** definiciones y ecuaciones de funciones de membresía (41–47), reglas, implicación, agregación y defuzzificación (48–54), tablas de comparación 6 y 7, y descripción de los esquemas de control. La tesis actúa como fuente del dominio, no como especificación de implementación.
- **Bibliografía citada por la tesis:** Ponce (2010) para lógica difusa y defuzzificación; Riid (2002) para conjuntos difusos, operadores y sistemas transparentes. Cualquier fórmula que se adopte de allí debe quedar identificada en el caso de prueba.
- **Literatura TSK:** Takagi y Sugeno (1985), *Fuzzy identification of systems and its applications to modeling and control*, y Sugeno y Kang (1988), *Structure identification of fuzzy model*, para la formulación de consecuentes funcionales y el mecanismo de promedio ponderado; cualquier convención de pesos y operadores se documenta en el caso.
- **Implementaciones de referencia:** scikit-fuzzy, en una versión fijada para pruebas de Mamdani y separada del motor de producción; una implementación de prueba deliberadamente simple para defuzzificación, Mamdani y TSK. Su comportamiento se documenta; no se presume correcto.
- **Herramientas externas:** MATLAB y SciLab, con versión, función utilizada, solucionador, parámetros y método de interpolación registrados. Sus errores conocidos se excluyen como oráculos o se señalan en el caso.
- **Documentación de las bibliotecas numéricas:** SciPy y `python-control` para la semántica de integración, discretización y tolerancias que use el adaptador. La versión debe quedar registrada.

## Tolerancias: propuesta inicial

Las tolerancias definitivas deben aprobarse con el equipo. Esta tabla fija el criterio de trabajo y evita que cada prueba invente la suya.

| Tipo de comparación | Tolerancia inicial propuesta | Nota |
|---|---|---|
| Fórmula cerrada de función de membresía | `1e-12` absoluta o relativa en valores de escala unitaria | La implementación usa doble precisión; el caso debe ser numéricamente estable |
| Operador booleano difuso evaluado con valores dados | `1e-12` | Comparación directa |
| Motor contra implementación independiente con la misma malla y semántica | `1e-9` relativa en salidas de escala unitaria | Si difiere, revisar primero la semántica |
| TSK contra cálculo analítico o implementación independiente | `1e-12` para constantes y `1e-9` relativa para funciones lineales | La operación es algebraica, sin malla de defuzzificación |
| Defuzzificación contra referencia de alta resolución | A fijar con prueba de convergencia; objetivo inicial `1e-4` relativo para el error de malla | No usar el mismo algoritmo como única referencia |
| Tablas publicadas con pocos decimales | Media unidad del último decimal mostrado o redondeo documentado | Por ejemplo, no exigir más de dos decimales a una tabla que muestra dos |
| Simulación contra solución analítica de un caso lineal | Objetivo inicial: error máximo absoluto `1e-4` veces la escala de la señal y RMSE `5e-4` de la escala | Calibrar con el caso; registrar solucionador y tolerancias |
| Simulación contra solucionador de referencia de alta precisión | Convergencia al reducir tolerancia/paso y acuerdo dentro de la tolerancia acordada | No comparar contra un solucionador de baja precisión y llamarlo verdad |
| Resultados de MATLAB/SciLab | Tolerancia específica por caso | Depende de versión, solucionador, parámetros y errores conocidos de la herramienta |

La escala de la señal debe definirse por caso (por ejemplo, amplitud del escalón). No se usará `error porcentual` ingenuo cuando el valor de referencia sea cercano a cero.

Para detectar convergencia, se comparan al menos dos resoluciones o tolerancias. El error debe disminuir o estabilizarse dentro de lo esperado; una diferencia errática indica un problema de implementación o una discontinuidad no tratada.

## Validación de la simulación de lazos cerrados

### Casos base

- Planta de primer orden sin retardo con PID clásico; respuesta analítica para comprobar el lazo, la señal de control y la integración del error.
- Planta de segundo orden subamortiguada con PID; contraste con una integración de referencia de alta precisión.
- Planta discreta de primer orden con retardo; comprobación de que un impulso aparece en la muestra correcta, sin desplazamiento de un paso.
- Saturación del accionador: comprobar que la señal de control respeta el límite y que el integrador no se comporta de forma no documentada.
- Controlador difuso PD con planta sencilla: verificar la señal de control en varios pasos contra dos implementaciones independientes.
- Horizonte corto, paso grande, condiciones iniciales no nulas y entradas constantes.

### Sistemas continuos y discretos

- Para sistemas continuos con solucionador adaptativo: validar tolerancias, tamaño de paso máximo, eventos y salida en tiempos solicitados.
- Para sistemas discretos: validar el índice temporal, el número de muestras y la convención de retardo. Un error de un paso es un defecto, no una tolerancia.
- Los retardos continuos forman parte del alcance de la versión 1.0; no se marcarán como soportados hasta contar con una implementación definida y una referencia de validación.
- Las no linealidades duras (saturación, conmutación, reglas difusas) deben probarse con pasos controlados y con detección de eventos cuando corresponda.

### Incertidumbres y no determinismo

Los cálculos deben ser deterministas para una misma configuración, versiones y plataforma dentro de tolerancias numéricas. Si una biblioteca introduce variación por BLAS u orden de operaciones, se documentará y la tolerancia lo contemplará. No se introducirá aleatoriedad en el motor sin una semilla explícita; la versión 1.0 no necesita Monte Carlo.

## Pruebas de regresión de los defectos del legado

Se proponen casos que habrían detectado los problemas observados:

1. **Método de defuzzificación:** cambiar el método de la salida, evaluar sin recargar y comprobar que el resultado corresponde al nuevo método. Repetir con más salidas que entradas.
2. **Fallo de inferencia:** construir un sistema que no pueda evaluarse y comprobar que devuelve un error de dominio, no una lista de ceros.
3. **Sin reglas activadas:** entrada que deja todas las reglas en grado cero; comprobar el error y el contexto.
4. **Fuera de rango:** comprobar política de error y política de clip; verificar que el camino por defecto no recorta.
5. **Resolución:** verificar que el valor de resolución guardado es el usado y que no se sustituye por una constante interna.
6. **Referencias rotas:** renombrar o eliminar un término usado y comprobar que la regla no queda silenciosamente inválida.
7. **Persistencia y recarga:** guardar, recargar y evaluar; comprobar que la semántica es la misma.
8. **Reproducibilidad histórica:** editar una regla después de ejecutar y verificar que el resultado anterior sigue mostrando la configuración usada.

## Red de seguridad de integración

- Cada migración de base de datos se aplica desde cero y desde la versión anterior.
- Se prueban restricciones de integridad y la imposibilidad de reglas cruzadas.
- Se prueba que TSK no se guarda con términos de salida y que Mamdani no admite consecuentes funcionales.
- La API devuelve errores consistentes y no expone trazas internas.
- Un trabajo encolado se ejecuta, persiste artefactos y se puede recuperar.
- Matar el trabajador durante una ejecución deja un estado recuperable y no un éxito falso.
- Cancelar un trabajo no publica resultados parciales como completos.
- Las descargas verifican checksum y existencia del archivo.
- El frontend no reconstruye resultados; consume los datos persistidos.
- La importación/exportación FIS y JSON se prueba con los ejemplos del legado y con TSK; las pérdidas esperadas se verifican y muestran.

## Pruebas de interfaz y accesibilidad

- Pruebas E2E de los flujos 1 a 6 del plan de UI.
- Operación por teclado en el editor de reglas, consecuentes TSK y funciones.
- Verificación de nombres accesibles, foco, mensajes de error y anuncios de estado.
- Navegación de las gráficas y alternativas tabulares.
- Pruebas de zoom y movimiento reducido.
- Pruebas con un lector de pantalla en los flujos críticos.

## Rendimiento y límites

- Medir separadamente: evaluación difusa, pasos de simulación, persistencia y serialización.
- Comparar con el legado solo como referencia histórica; los tiempos absolutos dependen del hardware.
- Definir límites de variables, reglas, pasos y tamaño de resultado.
- Comprobar que un sistema grande no provoca un bloqueo indefinido ni un consumo no acotado.
- Medir la degradación con 501/1001/2001 puntos y con distintos números de reglas.
- No usar pruebas de rendimiento estrictas en cada commit si son inestables; usar umbrales amplios en integración y seguimiento de tendencias.

## Gobernanza de datos y reproducibilidad

- Los datos de prueba numéricos se guardan como datos versionados, no como capturas de pantalla.
- Se registra la versión de Python, dependencias, solucionador, tolerancias, configuración efectiva y versión del motor.
- Las comparaciones con herramientas externas se documentan con versión y parámetros.
- Si se usan resultados de la tesis, se cita la tabla/página y se respeta su nivel de precisión.
- No se incluyen datos personales ni rutas de usuario en los datos de prueba.
- La licencia se revisa antes de incorporar archivos de MATLAB/SciLab al repositorio.

## Integración continua y compuertas de calidad

- Las pruebas unitarias, de propiedad y de referencia se ejecutan en cada cambio.
- El CI construye las imágenes y ejecuta las pruebas dentro de ellas con Docker o Podman; no instala el stack Python/Node en el host del runner.
- Las de integración se ejecutan en cada propuesta de cambio o, como mínimo, antes de integrar.
- Las E2E y de accesibilidad se ejecutan antes de cerrar un hito y antes de liberar.
- El tipado y el linting son compuertas, no informes opcionales.
- Las mediciones comparativas se ejecutan en un entorno fijo y sus resultados se registran; no se exige igualdad exacta entre plataformas.
- Una diferencia numérica no explicada bloquea la aceptación del caso correspondiente.

## Hitos y fases

1. **Corpus inicial y tolerancias:** definir casos, oráculos y tolerancias de la validación inicial.
2. **Motores:** cubrir funciones, operadores, Mamdani, defuzzificación, TSK y errores.
3. **Simulación:** cubrir plantas analíticas, discretas, retardo, saturación y convergencia.
4. **Integración:** API, persistencia, trabajador, artefactos y recuperación.
5. **Intercambio:** FIS/JSON para Mamdani y TSK, con pérdidas explícitas.
6. **UI:** accesibilidad, flujos E2E y TSK.
7. **Informe de validación:** documentar evidencia, diferencias y decisiones antes de cerrar la versión 1.0.

## Tareas accionables

- Crear la matriz de casos y referencias de Mamdani y TSK.
- Definir las tolerancias definitivas y la escala de cada caso.
- Implementar casos a mano con valores esperados explícitos.
- Construir una implementación de referencia independiente para defuzzificación y evaluación de reglas.
- Construir una implementación de referencia independiente para TSK y contrastarla con una herramienta de Sugeno.
- Seleccionar y documentar datos de prueba de la tesis, `comparisonFiles` y `Ejemplo de controladores difusos`.
- Reproducir el defecto de defuzzificación y el de excepción silenciosa.
- Escribir pruebas de propiedades para rangos, simetría, identidad y monotonía.
- Definir pruebas de convergencia de malla.
- Probar el retardo discreto con un impulso en el índice esperado.
- Probar TSK de orden 0 y 1, la suma de pesos cero, las salidas múltiples y la independencia de cada salida.
- Probar edición, recarga y exportación FIS de sistemas Mamdani y TSK.
- Probar recuperación de trabajos tras fallo.
- Probar con el otro motor de contenedores cuando esté disponible y registrar diferencias; las pruebas no deben depender de una función exclusiva.
- Verificar que las pruebas y las migraciones corren dentro de la imagen y no requieren herramientas instaladas en el host.
- Definir la compuerta de CI y el informe de resultados.
- Programar una revisión periódica de tolerancias y datos de prueba.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Validación circular contra el mismo motor | Implementación de referencia separada y casos a mano |
| Comparar con MATLAB/SciLab sin condiciones equivalentes | Documentar versión, solucionador, parámetros y limitaciones; no comparar solo visualmente |
| Tolerancias demasiado estrictas que vuelven frágil la suite | Escala definida, tolerancias justificadas y pruebas de convergencia |
| Tolerancias demasiado laxas que ocultan errores | Casos analíticos, revisión de diferencias y compuertas de aceptación |
| Datos de prueba grandes y sin licencia clara | Corpus mínimo, metadatos y revisión de licencias |
| Diferencias entre plataformas numéricas | Tolerancias razonables y registro de entorno; no comparación bit a bit sin justificación |
| La regresión visual sustituye la numérica | E2E para flujo, pero validación numérica con datos |
| No se ejecuta el legado y se asume su comportamiento | Fase 1 con reproducción controlada o declaración explícita de lo que queda sin verificar |
| La suite se vuelve lenta y se desactiva | Separar niveles, ejecución selectiva por ruta y mediciones comparativas fuera del ciclo rápido |

## Criterios de verificación y aceptación

- Existe una matriz de casos que cubre funciones, operadores, reglas, defuzzificación Mamdani, TSK, errores y simulación.
- Los casos analíticos tienen un valor esperado independiente y reproducible.
- Las tolerancias están acordadas y justificadas.
- Los cinco métodos de defuzzificación están cubiertos, incluidos los empates.
- Los casos TSK de orden 0 y 1 están cubiertos con promedios ponderados, pesos, salidas múltiples y errores.
- Los casos de regresión de los defectos conocidos existen y fallan con el comportamiento antiguo.
- No se acepta un resultado sin configuración, versión de motor y tolerancia asociados.
- Las diferencias frente a la tesis o MATLAB/SciLab están explicadas o marcadas como abiertas.
- Las pruebas de integración cubren persistencia, trabajador, recuperación y artefactos.
- La recuperación de sistemas TSK y la importación/exportación FIS/JSON están cubiertas por pruebas.
- Las pruebas de accesibilidad cubren los flujos principales.
- El informe de validación se revisa antes de declarar cerrada la cobertura matemática de la versión 1.0.
- La suite puede ejecutarse desde el entorno contenedor con Docker o Podman, sin dependencias de ejecución instaladas en el host.

## Preguntas abiertas no bloqueantes

1. ¿Qué tolerancia es aceptable para el usuario en los resultados de simulación?
2. ¿Se dispone de MATLAB/SciLab para regenerar datos, o solo de los archivos existentes?
3. ¿Qué casos de la tesis son obligatorios para la versión 1.0 y cuáles pueden quedar como validaciones adicionales?
4. ¿Se podrá ejecutar el legado en un entorno controlado para comparar?
5. ¿Qué licencia y condiciones tienen los archivos de comparación?
6. ¿Se requiere validación con estudiantes o docentes como parte de la aceptación?
