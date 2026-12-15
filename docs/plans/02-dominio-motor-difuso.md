# 02 · Dominio y motores de inferencia difusa

- **Estado:** propuesta para revisión
- **Fecha:** 2026-12-15
- **Depende de:** [01-auditoria-legado.md](./01-auditoria-legado.md)
- **Se complementa con:** [06-pruebas-verificacion-matematica.md](./06-pruebas-verificacion-matematica.md)

## Alcance

Este plan define el lenguaje del dominio de control difuso y la semántica matemática de los motores que se propone construir. Cubre dos tipos de sistema: **Mamdani** y **Takagi-Sugeno-Kang (TSK)**. Incluye su uso como bloque de control y los contratos que permiten probarlos sin interfaz ni base de datos. No implementa los motores ni fija todavía una API HTTP.

También traza la frontera con el subsistema de plantas y simulación: los motores difusos no resolverán ecuaciones diferenciales ni administrarán proyectos. La simulación solicitará evaluaciones de controlador y los motores devolverán salidas, trazas y errores tipificados.

## Objetivos

- Representar el conocimiento del dominio sin depender de widgets, archivos, marcos web ni ORM.
- Definir con precisión qué significa cada operador y qué se debe conservar para reproducir un resultado.
- Soportar Mamdani y TSK como ciudadanos de primera clase, con contratos separados donde su semántica difiere.
- Permitir que un controlador sea probado de forma aislada y que el mismo objeto sea usado en simulación.
- Exponer las condiciones de error que el legado ocultaba.
- Cubrir la funcionalidad completa del laboratorio, no un subconjunto mínimo.
- Servir de base a una validación numérica independiente, no circular.

## Hechos de partida

Del legado y la tesis se conservan estas ideas:

- Variables lingüísticas con universo de discurso, etiquetas y funciones de membresía.
- Reglas Mamdani con antecedentes combinados por AND/OR, posibilidad de negar antecedentes y pesos por consecuente.
- Fuzzificación singleton, implicación, agregación y defuzzificación.
- Métodos de defuzzificación centroid, bisector, MOM, SOM y LOM.
- Controladores difusos P, PD, PI, PID y combinaciones con bloques clásicos.

De la teoría de la tesis y de su capítulo de conclusiones surge la ampliación a TSK:

- La tesis señala que los consecuentes de una regla pueden ser conjuntos difusos **o funciones matemáticas**.
- La tesis recomienda implementar Takagi-Sugeno-Kang y Tsukamoto en trabajos futuros.
- El código legado solo implementa Mamdani; TSK es una capacidad nueva, no una variante ya existente que haya que "arreglar".

Se descartan como modelo de destino:

- La clase que mezcla inferencia y dibujo.
- Los esquemas numerados que ocultan la composición de bloques.
- La captura silenciosa de excepciones.
- El universo fijo de 501 puntos como constante no configurable.
- La dependencia de una copia vendorizada de scikit-fuzzy.

## Reinterpretación del dominio

### Conceptos

| Concepto | Definición propuesta | Invariantes |
|---|---|---|
| Proyecto | Contenedor de plantas, controladores y ejecuciones | Nombre único dentro de su propietario, si existe |
| Planta | Modelo dinámico que recibe una acción de control y produce una salida | Representación y dominio temporal explícitos |
| Controlador | Composición de bloques que transforma señales de error/proceso en una señal de control | Sin estado global compartido; configuración serializable |
| Sistema difuso | Variables, reglas, configuración de inferencia y, según el tipo, funciones de membresía o consecuentes funcionales | Nombres únicos; referencias válidas; semántica del tipo declarada |
| Tipo de inferencia | Mamdani o TSK | Un solo tipo por sistema; no se mezclan consecuentes lingüísticos y funcionales dentro del mismo sistema |
| Variable de entrada | Variable con nombre, universo, unidad opcional y términos | Universo finito con mínimo menor que máximo; términos únicos |
| Variable de salida Mamdani | Variable lingüística con términos y método de defuzzificación | Al menos un término; método válido |
| Variable de salida TSK | Variable numérica con dominio de salida y, opcionalmente, unidad | Sin función de membresía ni método de defuzzificación; el dominio sirve de referencia y presentación |
| Término | Etiqueta de una variable con tipo y parámetros de membresía | Tipo soportado; parámetros finitos; etiqueta única en la variable |
| Regla | Conector, antecedentes, consecuentes y estado habilitado | Al menos un antecedente; consecuentes compatibles con el tipo de sistema |
| Consecuente Mamdani | Término de salida y peso | Referencia a una variable de salida Mamdani y a un término existente |
| Consecuente TSK | Función constante o lineal de las entradas y peso | Referencia a una variable de salida TSK; coeficientes finitos; sin términos de salida |
| Configuración de inferencia | Operadores, política de entrada y, para Mamdani, resolución de salida | Valores de un conjunto enumerado y documentado |
| Escenario | Planta, controlador, referencia, horizonte, paso y opciones de simulación | Configuración completa y validada antes de ejecutar |
| Ejecución | Instancia inmutable de un escenario y una versión de motores | Conserva la configuración efectiva y el estado |
| Traza | Evidencia opcional de fuzzificación, disparo y consecuente | No altera el resultado; se solicita explícitamente |

### Agregado principal

El agregado que se edita y persiste es el **sistema difuso** completo. La interfaz no debe mantener una copia mutable paralela en el cliente y otra en el servidor. El servidor valida el agregado y el cliente envía una representación de edición; cualquier cambio de un término que afecte a reglas debe resolverse dentro del mismo agregado para no dejar referencias rotas.

El tipo de inferencia condiciona la forma del agregado:

- **Mamdani:** las variables de salida tienen términos y método de defuzzificación; las reglas tienen consecuentes lingüísticos ponderados.
- **TSK:** las variables de salida no tienen términos ni defuzzificación; las reglas tienen consecuentes constantes o lineales ponderados. Las entradas conservan sus funciones de membresía y términos.

Cambiar el tipo de un sistema existente no será una edición silenciosa: o se crea uno nuevo o se realiza una conversión explícita con vista previa y pérdidas declaradas. Las reglas no pueden quedar a medio convertir entre tipos.

### Composición de controladores

En vez de reproducir un selector de "esquema 1 a 9", se propone un modelo de bloques con entradas y salidas nombradas. Un controlador puede incluir:

- Un bloque PID clásico.
- Uno o más bloques difusos, Mamdani o TSK.
- Bloques de derivada filtrada, integrador, saturación, ganancia o programador de ganancias.
- Una topología restringida a composiciones serie/paralelo conocidas en la versión 1.0.

La interfaz no necesita un editor gráfico de topologías desde el primer día. Puede ofrecer un catálogo de composiciones validadas internamente, pero el modelo de dominio debe expresar la composición, no un entero opaco. La ampliación a grafos arbitrarios es una decisión posterior.

## Semántica común a Mamdani y TSK

### Convenciones generales

- Todos los cálculos numéricos se hacen con precisión doble (`float64`).
- Los universos de entrada y los dominios de salida son intervalos cerrados `[mínimo, máximo]` con `mínimo < máximo`.
- Los valores de pertenencia se mantienen en `[0, 1]`. Cualquier valor no finito se rechaza.
- Los parámetros de las funciones de membresía pueden sobresalir del universo, pero la evaluación se realiza solo dentro de él; esto debe quedar documentado y ser visible al usuario.
- Los nombres son identificadores estables dentro de su ámbito; los cambios de nombre no deben romper reglas por un simple reemplazo textual.
- Las unidades, si se declaran, son metadatos de presentación y validación, no factores de conversión implícitos.

### Fuzzificación

Para cada entrada nítida `x` se calcula el grado de pertenencia de cada término. Se usa fuzzificación singleton: no se construye una forma de entrada, se evalúan directamente las funciones sobre `x`. Esto aplica a Mamdani y TSK.

El resultado de una entrada fuera del universo no se recorta con `clip` de forma predeterminada. Se propone la política `error` por defecto y una política `clip` explícita si el escenario la habilita. En cualquier caso, la decisión debe registrarse en la configuración efectiva.

### Operadores de antecedentes

La configuración de inferencia enumera explícitamente cada operador. Para la versión 1.0 se prevé el siguiente conjunto:

| Etapa | Operadores previstos | Valor por defecto |
|---|---|---|
| Conjunción (AND) | mínimo; producto | mínimo |
| Disyunción (OR) | máximo | máximo |
| Negación | `1 - μ` | `1 - μ` |

El motor no debe aceptar un nombre de operador que no entiende ni caer silenciosamente a un valor por defecto. La suma probabilística y otras T-conormas quedan como ampliaciones si se aprueban.

### Evaluación de antecedentes

Para una regla:

1. Se calcula el grado de cada antecedente; si está negado, se aplica la negación.
2. Se combinan los antecedentes según el conector de la regla. En la versión 1.0 una regla tiene un solo conector para todas sus premisas; no hay agrupaciones mixtas arbitrarias. Si más adelante se admiten, deberán tener una estructura explícita, no precedencia implícita.
3. El grado de disparo `w_r` es el resultado de esa combinación.

El grado de disparo se conserva en la traza si se solicita. La traza no es necesaria para el cálculo normal.

## Inferencia Mamdani

### Consecuentes, implicación y agregación

Para cada consecuente Mamdani:

1. Su activación es `w_r × peso_consecuente`.
2. La implicación transforma la función de membresía del término de salida según el operador configurado.
3. Las contribuciones de todas las reglas se agregan por variable de salida.

La versión 1.0 prevé implicación por mínimo o producto y agregación por máximo, con mínimo y máximo como valores por defecto. La agregación y la implicación son configuraciones explícitas, no constantes ocultas de una biblioteca.

### Defuzzificación

Las cinco alternativas del legado se conservan:

- **Centroide:** centro de gravedad del conjunto agregado.
- **Bisector:** punto que divide el área en dos partes iguales.
- **Media de máximos (MOM):** promedio de todos los puntos de la meseta de máximo grado.
- **Primero a la izquierda (SOM):** menor punto de la meseta de máximo.
- **Primero a la derecha (LOM):** mayor punto de la meseta de máximo.

Las reglas de empate deben fijarse con precisión en la implementación y en las pruebas. En particular, SOM y LOM no son "elíjase un pico al azar": se aplican a la meseta de máximo grado del conjunto agregado.

### Resolución numérica de Mamdani

El legado evalúa las variables en 501 puntos. El rediseño necesita una decisión explícita:

- **Alternativa A — malla fija configurable:** sencilla, vectorizable y fácil de comparar con el legado. Exactitud dependiente de la resolución.
- **Alternativa B — integración exacta por tramos:** mayor precisión para funciones y agregados manipulables, pero más compleja con combinaciones de operadores y más difícil de mantener.
- **Alternativa C — delegar en una biblioteca:** reduce trabajo inicial, pero arrastra un modelo de dependencia y valores por defecto que se quieren explícitos.

**Recomendación (por confirmar):** malla configurable con integración trapezoidal por defecto, resolución inicial propuesta de 1001 puntos, persistida en la configuración. Las pruebas de convergencia deberán demostrar que duplicar la resolución no cambia la salida más allá de la tolerancia acordada. Para compatibilidad con casos legados se podrá seleccionar 501 de forma explícita, sin convertirlo en el valor oculto de todos los sistemas.

La integración trapezoidal y la suma discreta de la ecuación (54) de la tesis son aproximaciones distintas; se compararán en [06](./06-pruebas-verificacion-matematica.md). No se afirmará que "el centroide del legado" es una única fórmula sin aclarar versión, resolución y algoritmo.

## Inferencia Takagi-Sugeno-Kang

### Forma de las reglas

Un sistema TSK usa los mismos antecedentes difusos, pero el consecuente es una función de las entradas nítidas. Se implementan dos órdenes:

- **Orden 0:** consecuente constante, `f(x) = c₀`. Es equivalente a un consecuente singleton nítido.
- **Orden 1:** consecuente lineal, `f(x) = c₀ + Σᵢ cᵢ·xᵢ`, donde cada `xᵢ` es una variable de entrada del sistema y los coeficientes no usados son cero.

Cada regla puede tener consecuentes para una o varias salidas TSK. Un consecuente TSK no referencia términos de salida; referencia una variable de salida numérica y una función. El conjunto de coeficientes debe ser finito y validado.

La función no se escribe como expresión libre de Python ni como texto evaluable. Se edita como coeficiente constante más un coeficiente por variable de entrada. Esto evita ejecución arbitraria y permite validar referencias.

### Activación y salida

Para cada salida TSK `j`:

1. El grado de disparo `w_r` se calcula con la misma semántica de antecedentes que en Mamdani.
2. La activación de un consecuente es `a_{r,j} = w_r × peso_{r,j}`.
3. El valor nítido del consecuente es `f_{r,j}(x)`.
4. La salida se obtiene por promedio ponderado:

   `y_j = Σᵣ a_{r,j} · f_{r,j}(x) / Σᵣ a_{r,j}`

5. Si la suma de activaciones de una salida es cero, no hay una salida definida y se devuelve el error de dominio correspondiente. Nunca se devuelve cero por defecto.

Las sumas se hacen solo sobre reglas que tengan consecuente para esa salida. Las salidas TSK no usan implicación sobre conjuntos, agregación por máximo ni defuzzificación. El peso por consecuente permite ponderar la contribución de una regla a una salida; el rango propuesto es `[0, 1]`.

El dominio de salida TSK se usa para presentación, validación y límites declarados. No se recorta la salida de forma automática; si el usuario necesita saturación, se configura un bloque explícito.

### Relación con Mamdani

Ambos tipos comparten fuzzificación, términos de entrada, antecedentes, conectores, negación, política de fuera de rango y validación de entradas. Difieren en la forma del consecuente y en cómo se obtiene la salida:

| Aspecto | Mamdani | TSK |
|---|---|---|
| Consecuente | Término lingüístico | Constante o función lineal |
| Salida por regla | Conjunto difuso implicado | Valor nítido |
| Combinación de reglas | Agregación de conjuntos | Promedio ponderado |
| Defuzzificación | Centroide, bisector, MOM, SOM o LOM | No aplica |
| Términos de salida | Obligatorios | No aplican |
| Error si no hay disparos | Sin salida definida | Sin salida definida |

## Condiciones de borde

| Situación | Comportamiento propuesto |
|---|---|
| Ninguna regla alcanza disparo positivo | Error de dominio `sin_reglas_activadas` con los valores de entrada; nunca una salida cero implícita, salvo que exista una política de respaldo configurada y visible |
| Mamdani: salida activada con área cero | Error numérico de defuzzificación, no un valor arbitrario |
| TSK: suma de activaciones cero para una salida | Error de dominio de salida no definida |
| Entrada fuera del universo | Error por defecto; `clip` solo si está configurado y se registra |
| Consecuente TSK sin coeficientes o con valores no finitos | Error de validación antes de ejecutar |
| Regla Mamdani sin término de salida, o TSK con término de salida | Error de validación antes de ejecutar |
| Etiqueta duplicada o término inexistente | Error de validación con referencia a la regla/variable |
| Universo o dominio degenerado | Error de validación |
| Método de defuzzificación desconocido en Mamdani | Error de validación |
| Empate en la meseta de máximo | Aplicación determinista de la definición del método |
| Cambio de tipo de inferencia sobre un sistema existente | Conversión explícita o creación de un sistema nuevo; nunca pérdida silenciosa |

## Cobertura funcional

El objetivo es cubrir todo lo propuesto para el laboratorio, no un subconjunto inicial:

| Área | Versión 1.0 |
|---|---|
| Mamdani | Funciones de membresía de la tesis, reglas con AND/OR, negación, pesos, cinco métodos de defuzzificación, traza, superficies y simulación |
| TSK | Orden 0 y 1, múltiples entradas y salidas, pesos por consecuente, traza, superficies y simulación |
| Operadores | Mínimo/producto para AND, máximo para OR, mínimo/producto para implicación Mamdani, máximo para agregación Mamdani, promedio ponderado para TSK, negación estándar |
| Intercambio | Importación/exportación FIS y JSON con validación, vista previa y reporte de pérdidas |
| Extensión | Tsukamoto, Larsen, TSK de orden superior y control adaptativo quedan fuera de la versión 1.0 salvo decisión contraria |

La implementación puede organizarse en fases, pero ambos tipos de inferencia están en el alcance de la versión 1.0 y deben quedar cubiertos por pruebas y persistencia. La interfaz puede habilitar primero un subconjunto de edición, siempre que el modelo y los cálculos no lo traten como límite permanente.

## Frontera con plantas y simulación

- La planta se modela con una representación de sistema lineal (función de transferencia o espacio de estados) y un dominio temporal. La versión 1.0 cubre ambas representaciones, tiempo continuo y discreto, retardos y los métodos de discretización del legado.
- Las operaciones lineales estándar (conversiones, discretización, análisis de frecuencia) se apoyarán preferentemente en `python-control` detrás de un adaptador, no en una copia vendorizada. La versión y el comportamiento del adaptador forman parte del registro de la simulación.
- La integración numérica de plantas continuas con control difuso se delega a SciPy, con una política de paso y tolerancias explícitas. Los retardos continuos y los sistemas rígidos se abordan en el alcance completo; no se simularán con una aproximación silenciosa.
- El lazo cerrado solicita `evaluar(entradas) → salidas` al bloque difuso. El bloque no conoce el tiempo, la planta ni la interfaz. El simulador debe poder usar indistintamente un bloque Mamdani o TSK mediante el mismo contrato.
- El registro de la ejecución incluye la configuración resuelta (tipo de inferencia, resolución Mamdani, operadores), la versión de los motores, las versiones de las dependencias relevantes, el solucionador y sus tolerancias.

## Decisiones abiertas y alternativas

| Decisión | Alternativas | Recomendación | Contrapartida |
|---|---|---|---|
| Implementación de motores | scikit-fuzzy; motor propio; servicio externo | Motor propio tipado para Mamdani y TSK; scikit-fuzzy solo como oráculo de pruebas de Mamdani | Más trabajo inicial, control de semántica y rendimiento; se evita una dependencia antigua y se habilita TSK de verdad |
| Órdenes TSK | Solo orden 0; orden 0 y 1; orden 1 y superior | Orden 0 y 1 en la versión 1.0 | Cubre control y aproximación lineal; el orden superior puede añadirse sin cambiar el antecedente |
| Número de entradas/salidas | 2/1 fijo; hasta 10 como el legado; ilimitado con límites prácticos | Motor general con límites configurables; la UI del legado admite hasta 10 | Generalidad sin prometer un editor complejo; hay límites por medir |
| Resolución Mamdani | Malla 501 fija; malla configurable; integración exacta | Malla configurable, 1001 por defecto, persistida | Precisión y coste; hay que medir y probar convergencia |
| Operadores de la versión 1.0 | Solo mín/máx; mínimo/producto; conjunto ampliado | Mín/máx por defecto y producto disponible para AND e implicación | Más superficie de prueba; cubre casos de uso sin abrir un lenguaje de operadores |
| Pesos de consecuente | Ignorar; admitir cualquier real; restringir a [0,1] | Restringir a [0,1] salvo decisión contraria | Claridad matemática; puede requerir adaptación de casos legados con pesos fuera de rango |
| FIS | Incluir en la versión 1.0; posponer; no admitir nunca | Incluir en la versión 1.0 con vista previa y reporte de pérdidas | Aumenta alcance de compatibilidad; se evita prometer ida y vuelta sin pérdidas |
| Expresión del consecuente TSK | Coeficientes por variable; texto libre; fórmula simbólica | Coeficientes por variable y constante | Menos flexible que una fórmula libre, pero validable, serializable y sin ejecución arbitraria |
| Semántica de entrada fuera de rango | Recortar como el legado; fallar; configurable | Error por defecto y política configurable | Más seguro; algo más de fricción para escenarios que deliberadamente saturan |

## Hitos y fases

1. **Contrato de motores (M1):** glosario, tipos, operadores, errores y ejemplos de cálculo para Mamdani y TSK.
2. **Núcleo común:** funciones de membresía, fuzzificación, evaluación de antecedentes, política de entrada y validación.
3. **Motor Mamdani:** implicación, agregación, defuzzificación y resolución de malla.
4. **Motor TSK:** consecuentes constantes y lineales, promedio ponderado, salidas múltiples y errores de salida no definida.
5. **Traza y validación:** observabilidad de una evaluación, validación de entradas y corpus de pruebas.
6. **Integración:** los motores son consumidos por el simulador y el probador de inferencia; no conocen la UI ni la base de datos.
7. **Intercambio:** FIS y JSON con conversión y reporte de pérdidas, después de estabilizar la semántica interna.

## Tareas accionables

- Acordar el glosario y la representación de variables, términos, reglas y consecuentes para ambos tipos.
- Escribir las definiciones operativas de cada operador y método de defuzzificación.
- Definir la semántica TSK de orden 0 y 1 con ejemplos, coeficientes, pesos y promedio ponderado.
- Elegir y documentar la resolución inicial de Mamdani y la política de convergencia.
- Definir los errores de validación y de evaluación, con códigos estables y mensajes aptos para usuario.
- Implementar los motores como módulos puros y sin dependencias de UI.
- Crear casos de cálculo a mano para una variable y una regla, dos reglas, reglas ponderadas, cinco métodos de Mamdani y reglas TSK de orden 0 y 1.
- Incorporar la traza de inferencia como salida opcional para ambos tipos.
- Auditar que el dominio no importe FastAPI, SQLAlchemy, Qt, archivos ni configuración de entorno.
- Construir el corpus de validación Mamdani y TSK y comparar con referencias independientes.
- Revisar las diferencias con el legado y decidir cuáles son defectos, cuáles son semántica distinta y cuáles son errores de referencia.
- Definir el plan de importación/exportación FIS para Mamdani y TSK, incluidas las pérdidas conocidas.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Implementar una variante sutilmente distinta de Mamdani | Especificación escrita, casos a mano, comparación con dos oráculos y pruebas de propiedades |
| Tratar TSK como Mamdani con otro nombre | Contrato separado, tablas de datos distintas y pruebas específicas; no usar defuzzificación en TSK |
| Que la resolución de malla produzca valores inestables | Persistir resolución; prueba de convergencia; advertir si el resultado cambia al refinarla |
| Que el usuario no entienda por qué falla una inferencia | Errores con contexto: variable, término, regla, valor y causa |
| Que la traza se convierta en coste para la simulación | Traza opt-in; el camino normal no la construye |
| Que el editor de consecuentes TSK crezca como un lenguaje de programación | Solo constante y coeficientes por variable; no fórmulas libres |
| Que el motor crezca hasta ser un lenguaje de reglas genérico | Alcance funcional congelado; evaluar operadores y composiciones con casos de uso |
| Que los pesos o la negación se implementen de forma incompatible con la tesis | Contrastar la fórmula y documentar la diferencia; no ocultar el peso en la biblioteca |
| Que la integración con plantas acople dominio y solucionador | Interfaz explícita; el motor no conoce tiempo ni planta |
| Que TSK quede cubierto solo en el motor y no en interfaz y persistencia | Tareas y criterios de aceptación específicos en [04](./04-persistencia-sqlite.md) y [05](./05-ui-ux-web.md) |

## Criterios de verificación y aceptación

- Las definiciones de fuzzificación, antecedentes, Mamdani y TSK están escritas y son suficientes para implementarlas sin consultar el código legado.
- Los casos de una regla y de reglas múltiples producen valores esperados calculados a mano.
- Los cinco métodos de defuzzificación de Mamdani tienen comportamiento definido y pruebas de empates.
- Los consecuentes TSK de orden 0 y 1 producen el valor y el promedio ponderado esperados; la suma de pesos cero devuelve error.
- Una entrada fuera de rango, una regla sin consecuente, un método desconocido y una inferencia sin reglas activadas producen errores distintos y visibles.
- El motor no importa paquetes de interfaz, base de datos, HTTP ni lectura de archivos.
- El resultado persiste el tipo de inferencia, configuración, resolución Mamdani y versión de los motores.
- Existe evidencia de convergencia numérica y de comparación con al menos dos referencias independientes por tipo.
- Las diferencias frente al legado están explicadas o registradas como pendientes, no silenciadas.
- La ampliación de funcionalidades no requiere reescribir el núcleo ni la UI.

## Preguntas abiertas

1. ¿Se acepta la malla configurable con 1001 puntos por defecto o se exige 501 para compatibilidad?
2. ¿Se admitirán pesos fuera de `[0, 1]` por compatibilidad con archivos antiguos?
3. ¿Se confirma TSK de orden 0 y 1 para la versión 1.0, dejando orden superior como extensión?
4. ¿Qué operadores alternativos de AND/OR e implicación se exponen en la versión 1.0 además de los mínimos?
5. ¿La evaluación por lotes de entradas para superficies de respuesta es requisito de la versión 1.0?
6. ¿Se necesita conservar la definición de los esquemas de control del legado con sus nombres originales en la interfaz?
7. ¿La importación FIS debe soportar TSK desde la versión 1.0 o puede llegar en un hito posterior de la misma versión?
