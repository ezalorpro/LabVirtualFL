# 02 · Dominio y motor difuso

- **Estado:** propuesta para revisión
- **Fecha:** 2026-12-15
- **Depende de:** [01-auditoria-legado.md](./01-auditoria-legado.md)
- **Se complementa con:** [06-pruebas-verificacion-matematica.md](./06-pruebas-verificacion-matematica.md)

## Alcance

Este plan define el lenguaje del dominio de control difuso y la semántica matemática del motor que se propone construir. Cubre sistemas de inferencia Mamdani, su uso como bloque de control y los contratos que permiten probarlos sin interfaz ni base de datos. No implementa el motor ni fija todavía una API HTTP.

También traza la frontera con el subsistema de plantas y simulación: el motor difuso no resolverá ecuaciones diferenciales ni administrará proyectos. La simulación solicitará evaluaciones de controlador y el motor devolverá salidas, trazas y errores tipificados.

## Objetivos

- Representar el conocimiento del dominio sin depender de widgets, archivos, marcos web ni ORM.
- Definir con precisión qué significa cada operador y qué se debe conservar para reproducir un resultado.
- Permitir que un controlador sea probado de forma aislada y que el mismo objeto sea usado en simulación.
- Exponer las condiciones de error que el legado ocultaba.
- Ofrecer un subconjunto MVP acotado con un camino de ampliación claro.
- Servir de base a una validación numérica independiente, no circular.

## Hechos de partida

Del legado y la tesis se conservan estas ideas:

- Variables lingüísticas con universo de discurso, etiquetas y funciones de membresía.
- Reglas Mamdani con antecedentes combinados por AND/OR, posibilidad de negar antecedentes y pesos por consecuente.
- Fuzzificación singleton, implicación, agregación y defuzzificación.
- Métodos de defuzzificación centroid, bisector, MOM, SOM y LOM.
- Controladores difusos P, PD, PI, PID y combinaciones con bloques clásicos.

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
| Sistema difuso | Variables, funciones de membresía, reglas y configuración de inferencia | Nombres únicos; reglas referencian términos existentes; salidas con método de defuzzificación |
| Variable lingüística | Entrada o salida con nombre, universo, unidad opcional y términos | Rol definido; universo finito con mínimo menor que máximo |
| Término | Etiqueta de una variable con tipo y parámetros de membresía | Tipo soportado; parámetros finitos; etiqueta única en la variable |
| Regla | Conector, antecedentes, consecuentes y estado habilitado | Al menos un antecedente y un consecuente; referencias válidas |
| Configuración de inferencia | Operadores, política de entrada y resolución de salida | Valores de un conjunto enumerado y documentado |
| Escenario | Planta, controlador, referencia, horizonte, paso y opciones de simulación | Configuración completa y validada antes de ejecutar |
| Ejecución | Instancia inmutable de un escenario en un momento y versión del motor | Conserva la configuración efectiva y el estado |
| Traza | Evidencia opcional de fuzzificación, disparo, implicación y agregación | No altera el resultado; se solicita explícitamente |

### Agregado principal

El agregado que se edita y persiste es el **sistema difuso** completo: variables, términos y reglas. La interfaz no debe mantener una copia mutable paralela en el cliente y otra en el servidor. El servidor valida el agregado y el cliente envía una representación de edición; cualquier cambio de un término que afecte a reglas debe resolverse dentro del mismo agregado para no dejar referencias rotas.

### Composición de controladores

En vez de reproducir un selector de "esquema 1 a 9", se propone un pequeño modelo de bloques con entradas y salidas nombradas. Un controlador puede incluir:

- Un bloque PID clásico.
- Uno o más bloques difusos.
- Bloques de derivada filtrada, integrador, saturación, ganancia o programador de ganancias.
- Una topología inicialmente restringida a composiciones serie/paralelo conocidas.

El MVP no necesita un editor gráfico de topologías. Puede ofrecer un catálogo de composiciones validadas internamente, pero el modelo de dominio debe expresar la composición, no un entero opaco. La ampliación a grafos arbitrarios es una decisión posterior.

## Semántica matemática propuesta

### Convenciones generales

- Todos los cálculos numéricos se hacen con precisión doble (`float64`).
- Los universos son intervalos cerrados `[mínimo, máximo]` con `mínimo < máximo`.
- Los valores de pertenencia se mantienen en `[0, 1]`. Cualquier valor no finito se rechaza.
- Los parámetros de las funciones de membresía pueden sobresalir del universo, pero la evaluación se realiza solo dentro de él; esto debe quedar documentado y ser visible al usuario.
- Los nombres son identificadores estables dentro de su ámbito; los cambios de nombre no deben romper reglas por un simple reemplazo textual.
- Las unidades, si se declaran, son metadatos de presentación y validación, no factores de conversión implícitos.

### Fuzzificación

Para cada entrada nítida `x` se calcula el grado de pertenencia de cada término. En el MVP se usa singleton: no se construye una forma de entrada, se evalúan directamente las funciones sobre `x`.

El resultado de una entrada fuera del universo no se recorta con `clip` de forma predeterminada. Se propone la política `error` por defecto y una política `clip` explícita si el escenario la habilita. En cualquier caso, la decisión debe registrarse en la configuración efectiva.

### Operadores

La configuración de inferencia enumera explícitamente cada operador. Para el MVP se propone:

| Etapa | Operador por defecto | Alternativa prevista |
|---|---|---|
| Conjunción (AND) | mínimo | producto |
| Disyunción (OR) | máximo | suma probabilística, si se incorpora más adelante |
| Negación | `1 - μ` | no se propone otra en el MVP |
| Implicación | mínimo | producto |
| Agregación | máximo | suma acotada o probabilística, si se incorpora |

El producto y la suma probabilística no se prometen en el primer corte salvo que se aprueben como parte del alcance. El motor no debe aceptar un nombre de operador que no entiende ni caer silenciosamente a un valor por defecto.

### Evaluación de reglas

Para una regla:

1. Se calcula el grado de cada antecedente; si está negado, se aplica la negación.
2. Se combinan los antecedentes según el conector de la regla. En el MVP una regla tiene un solo conector para todas sus premisas; no hay agrupaciones mixtas arbitrarias. Si más adelante se admiten, deberán tener una estructura explícita, no precedencia implícita.
3. El grado de disparo de la regla es el resultado de esa combinación.
4. Cada consecuente recibe una activación igual al disparo multiplicado por su peso. El peso por defecto es `1`; su rango propuesto es `[0, 1]` y cualquier otro valor requiere confirmación.
5. La implicación transforma la función de membresía del consecuente según el operador configurado.
6. Las contribuciones de todas las reglas se agregan por salida.

El porcentaje de disparo se conserva en la traza si se solicita. La traza no es necesaria para el cálculo normal.

### Defuzzificación

Las cinco alternativas que se conservan son:

- **Centroide:** centro de gravedad del conjunto agregado.
- **Bisector:** punto que divide el área en dos partes iguales.
- **Media de máximos (MOM):** promedio de todos los puntos de la meseta de máximo grado.
- **Primero a la izquierda (SOM):** menor punto de la meseta de máximo.
- **Primero a la derecha (LOM):** mayor punto de la meseta de máximo.

Las reglas de empate deben fijarse con precisión en la implementación y en las pruebas. En particular, SOM y LOM no son "elíjase un pico al azar": se aplican a la meseta de máximo grado del conjunto agregado.

#### Resolución numérica

El legado evalúa las variables en 501 puntos. El rediseño necesita una decisión explícita:

- **Alternativa A — malla fija configurable:** sencilla, vectorizable y fácil de comparar con el legado. Exactitud dependiente de la resolución.
- **Alternativa B — integración exacta por tramos:** mayor precisión para funciones y agregados manipulables, pero más compleja con combinaciones de operadores y más difícil de mantener.
- **Alternativa C — delegar en una biblioteca:** reduce trabajo inicial, pero arrastra otra vez un modelo de dependencia y valores por defecto que se quieren explícitos.

**Recomendación (por confirmar):** malla configurable con integración trapezoidal por defecto en el MVP, resolución inicial propuesta de 1001 puntos, persistida en la configuración. Las pruebas de convergencia deberán demostrar que duplicar la resolución no cambia la salida más allá de la tolerancia acordada. Para compatibilidad con casos legados se podrá seleccionar 501 de forma explícita, sin convertirlo en el valor oculto de todos los sistemas.

La integración trapezoidal y la suma discreta de la ecuación (54) de la tesis son aproximaciones distintas; se compararán en [06](./06-pruebas-verificacion-matematica.md). No se afirmará que "el centroide del legado" es una única fórmula sin aclarar versión, resolución y algoritmo.

### Condiciones de borde

| Situación | Comportamiento propuesto |
|---|---|
| Ninguna regla alcanza disparo positivo | Error de dominio `sin_reglas_activadas` con los valores de entrada; nunca una salida cero implícita, salvo que exista una política de respaldo configurada y visible |
| Salida activada con área cero | Error numérico de defuzzificación, no un valor arbitrario |
| Entrada fuera del universo | Error por defecto; `clip` solo si está configurado y se registra |
| Regla sin consecuente o variable sin términos | Error de validación antes de ejecutar |
| Etiqueta duplicada o término inexistente | Error de validación con referencia a la regla/variable |
| Universo degenerado o parámetros no finitos | Error de validación |
| Método de defuzzificación desconocido | Error de validación |
| Empate en la meseta de máximo | Aplicación determinista de la definición del método |

## Funcionalidades por nivel

| Nivel | Funcionalidades |
|---|---|
| Motor mínimo (Fase 1) | Variables entrada/salida, trimf, trapmf, gaussmf, sigmf, reglas con un conector, negación de antecedentes y pesos por consecuente, mínimo/máximo, defuzzificación con los cinco métodos, validación y traza de inferencia |
| Motor ampliado (Fase 4) | Trapezoide/gaussiana compuestas, resto de funciones del legado, operadores producto/probabilísticos si se aprueban, importación/exportación FIS con informe de pérdidas, diagramas de respuesta |
| Fuera de alcance inicial | Takagi-Sugeno, Tsukamoto, Larsen, control adaptativo, razonamiento aproximado distinto de Mamdani |

El motor puede tener una representación general de variables y reglas aunque la interfaz del MVP solo ofrezca un subconjunto. Las limitaciones deben expresarse como validación de producto, no como suposiciones escondidas en el código.

## Frontera con plantas y simulación

- La planta se modela con una representación de sistema lineal (función de transferencia o espacio de estados) y un dominio temporal. El MVP se centra en funciones de transferencia; la representación de estados y los métodos de discretización avanzados quedan para fases posteriores.
- Las operaciones lineales estándar (conversiones, discretización, análisis de frecuencia) se apoyarán preferentemente en `python-control` detrás de un adaptador, no en una copia vendorizada. La versión y el comportamiento del adaptador forman parte del registro de la simulación.
- La integración numérica de plantas continuas con control difuso se delega a SciPy en el MVP, con una política de paso y tolerancias explícitas. Los retardos continuos y los sistemas rígidos se abordan en la Fase 4; no se simularán con una aproximación silenciosa.
- El lazo cerrado solicita `evaluar(entradas) → salidas` al bloque difuso. El bloque no conoce el tiempo, la planta ni la interfaz.
- El registro de la ejecución incluye la configuración resuelta (incluida la resolución de malla), la versión del motor, las versiones de las dependencias relevantes, el solucionador y sus tolerancias.

## Decisiones abiertas y alternativas

| Decisión | Alternativas | Recomendación | Contrapartida |
|---|---|---|---|
| Implementación del motor | scikit-fuzzy; motor propio; servicio externo | Motor propio tipado, con scikit-fuzzy solo como oráculo de pruebas | Más trabajo inicial, control de semántica y rendimiento; se evita una dependencia antigua y opaca |
| Número de entradas/salidas | 2/1 fijo; hasta 10 como el legado; ilimitado con límites prácticos | Motor general con límites configurables; UI inicial para pocas variables | Generalidad sin prometer un editor complejo desde el día uno |
| Resolución de salida | Malla 501 fija; malla configurable; integración exacta | Malla configurable, 1001 por defecto, persistida | Precisión y coste; hay que medir y probar convergencia |
| Operadores del MVP | Solo mín/máx; producto y otras t-normas desde el inicio | Mín/máx por defecto, con contrato extensible | Menor alcance inicial; no se cierra la puerta a mejores operadores |
| Pesos de consecuente | Ignorar; admitir cualquier real; restringir a [0,1] | Restringir a [0,1] salvo decisión contraria | Claridad matemática; puede requerir adaptación de casos legados con pesos fuera de rango |
| FIS en el MVP | Incluir ya; posponer; no admitir nunca | Posponer a Fase 4 con informe de pérdidas | Entrega más rápida; la compatibilidad se planifica con honestidad |
| Semántica de entrada fuera de rango | Recortar como el legado; fallar; configurable | Error por defecto y política configurable | Más seguro; algo más de fricción para escenarios que deliberadamente saturan |

## Hitos y fases

1. **Contrato del motor (M1):** glosario, esquema de datos, operadores, errores y ejemplos de cálculo acordados.
2. **Núcleo mínimo:** funciones de membresía, fuzzificación, reglas, implicación, agregación y defuzzificación.
3. **Traza y validación:** observabilidad de una sola evaluación, validación de entradas y corpus de pruebas.
4. **Integración:** el motor es consumido por el simulador y por el probador de inferencia; no conoce la UI ni la base de datos.
5. **Ampliación:** funciones y operadores adicionales y FIS, solo después de cerrar los criterios anteriores.

## Tareas accionables

- Acordar el glosario y la representación de términos, reglas y configuración de inferencia.
- Escribir las definiciones operativas de cada operador y método de defuzzificación.
- Elegir y documentar la resolución inicial y la política de convergencia.
- Definir los errores de validación y de evaluación, con códigos estables y mensajes aptos para usuario.
- Implementar el núcleo como módulo puro y sin dependencias de UI.
- Crear casos de cálculo a mano para una variable y una regla, dos reglas, reglas ponderadas y los cinco métodos de defuzzificación.
- Incorporar la traza de inferencia como salida opcional.
- Auditar que el dominio no importe FastAPI, SQLAlchemy, Qt, archivos ni configuración de entorno.
- Construir el corpus de validación y comparar con al menos dos oráculos independientes.
- Revisar las diferencias con el legado y decidir cuáles son defectos, cuáles son semántica distinta y cuáles son errores de referencia.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Implementar una variante sutilmente distinta de Mamdani | Especificación escrita, casos a mano, comparación con dos oráculos y pruebas de propiedades |
| Que la resolución de malla produzca valores inestables | Persistir resolución; prueba de convergencia; advertir si el resultado cambia al refinarla |
| Que el usuario no entienda por qué falla una inferencia | Errores con contexto: variable, término, regla, valor y causa |
| Que la traza se convierta en coste para la simulación | Traza opt-in; el camino normal no la construye |
| Que el motor crezca hasta ser un lenguaje de reglas genérico | Congelar MVP; evaluar operadores y composiciones con casos de uso |
| Que los pesos o la negación se implementen de forma incompatible con la tesis | Contrastar la fórmula y documentar la diferencia; no ocultar el peso en la biblioteca |
| Que la integración con plantas acople dominio y solucionador | Interfaz explícita; el motor no conoce tiempo ni planta |

## Criterios de verificación y aceptación

- Las definiciones de fuzzificación, reglas, implicación, agregación y defuzzificación están escritas y son suficientes para implementarlas sin consultar el código legado.
- Los casos de una regla y de reglas múltiples producen valores esperados calculados a mano.
- Los cinco métodos de defuzzificación tienen comportamiento definido y pruebas de empates.
- Una entrada fuera de rango, una regla sin términos, un método desconocido y una inferencia sin reglas activadas producen errores distintos y visibles.
- El motor no importa paquetes de interfaz, base de datos, HTTP ni lectura de archivos.
- El resultado persiste la configuración de inferencia, la resolución y la versión del motor.
- Existe evidencia de convergencia numérica y de comparación con al menos dos oráculos independientes.
- Las diferencias frente al legado están explicadas o registradas como pendientes, no silenciadas.
- La ampliación de funcionalidades no requiere reescribir el núcleo ni la UI.

## Preguntas abiertas

1. ¿Se acepta la malla configurable con 1001 puntos por defecto o se exige 501 para compatibilidad?
2. ¿Se admitirán pesos fuera de `[0, 1]` por compatibilidad con archivos antiguos?
3. ¿El motor debe evaluar lotes de entradas para superficies de respuesta en el MVP o basta la evaluación individual?
4. ¿Qué métodos alternativos de implicación/agregación son requisito de producto y no solo de investigación?
5. ¿Se necesita conservar la definición de los esquemas de control del legado con sus nombres originales en la interfaz?
6. ¿La ampliación de funciones de membresía debe incluir todas las de la tesis o solo las más usadas?
