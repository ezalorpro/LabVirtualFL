# 01 · Auditoría del proyecto legado

- **Estado:** informe de Fase 0
- **Fecha:** 2026-12-15
- **Repositorio inspeccionado:** [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), commit `ac286214f9a4b32298aa1caec808717f4b2d9a29`
- **Carpeta principal:** `Main aplication`
- **Tesis:** *Laboratorio virtual de sistemas de control clásicos y difusos utilizando software libre*, marzo de 2020, 153 páginas. El PDF adjunto y `Archivos latex - tesis/principalTesis.pdf` son idénticos (SHA-256 `4fc2e1072dc291cec2e4ea8d383661a21e63455386a1211dd3e8b4052ffb7bb7`).
- **Método:** inspección estática del código, de la configuración, del material de comparación y de la tesis. **No se ejecutó la aplicación legada.**

## Propósito

Separar lo que el legado demuestra de lo que solo afirma o implementa de forma frágil, para que el rediseño reutilice conocimiento del dominio y no quede contaminado por decisiones de interfaz, dependencias copiadas o errores no verificados. Este documento no es una crítica retrospectiva gratuita: cada hallazgo se convierte en un requisito, una prueba o una decisión del plan.

## Objetivos

- Inventariar funcionalidades, dependencias y estructura sin confundir código propio con bibliotecas copiadas.
- Documentar la separación real entre cálculo, interfaz, persistencia y ejecución.
- Identificar defectos o riesgos con evidencia y distinguirlos de hipótesis.
- Clasificar qué conocimiento sirve como referencia y qué código no debe reutilizarse.
- Definir el material de validación disponible, sus condiciones y sus límites.
- Dejar una lista de comprobaciones pendientes que debe ejecutarse antes de confiar en resultados heredados.

## Alcance y límites de la inspección

### Incluido

- Estructura de `Main aplication`, dependencias declaradas y evidencia de versión de Python.
- Separación entre lógica, estado de interfaz, cálculo y persistencia.
- Inventario funcional contrastado con la tesis.
- Semántica del sistema difuso Mamdani implementado.
- Archivos de configuración, esquemas JSON/FIS y material de comparación.
- Defectos observables por lectura estática.

### No incluido

- Ejecución de la interfaz o de los solucionadores del legado.
- Reproducción de los resultados de la tesis.
- Auditoría exhaustiva de cada línea de las bibliotecas vendorizadas.
- Revisión legal de licencias.
- Evaluación de branches o historia distinta de la copia inspeccionada.

### Limitación relevante

No se ejecutó la aplicación porque el entorno reproducible no está declarado y el código depende de artefactos compilados para Windows/Python 3.7 (`*.cp37-win32.pyd`). Por tanto, los defectos que figuran como "observables" son conclusiones de lectura. Su reproducción y la comparación numérica son trabajo de la Fase 1 ([06-pruebas-verificacion-matematica.md](./06-pruebas-verificacion-matematica.md)).

## Inventario estructural

### Tamaño y procedencia

| Elemento | Evidencia |
|---|---|
| Archivos Python en `Main aplication` | 358 |
| Bibliotecas vendorizadas | 338 archivos: `controlmdf` (59), `skfuzzymdf` (30), `pyqtgraphmdf` (249) |
| Núcleo propio principal | 14 archivos: `main.py`, cinco *handlers*, ocho módulos de rutinas |
| Interfaz generada | `VentanaPrincipal.ui` (10 545 líneas) y `Ui_VentanaPrincipal.py` (5 570 líneas) |
| Tamaño del repositorio clonado | Aproximadamente 161 MB, con PDFs, imágenes y modelos de comparación |
| Pruebas automáticas de la aplicación | No se encontró una suite en los módulos propios. Los directorios `tests` pertenecen a bibliotecas vendorizadas |

La presencia de más de 330 archivos de terceros dentro de la aplicación explica que el conteo bruto de archivos no represente el tamaño del producto propio. El problema no es solo el tamaño: esas copias divergen de sus proyectos originales y no se actualizan con una dependencia declarada.

### Estructura propia

| Ruta | Responsabilidad observada | Observación |
|---|---|---|
| `main.py` | Arranque de Qt, instancia de la ventana, registro de *handlers* | La ventana es también el objeto receptor de estado y callbacks |
| `handlers/analisisHandler.py` | Validación y acciones de análisis clásico | Conecta widgets, valida y lanza rutinas |
| `handlers/TuningHandler.py` | Sintonización PID, incluido CSV | Lógica de flujo y presentación entrelazadas |
| `handlers/FuzzyHandler.py` | Editor difuso, reglas, prueba, carga/guardado | ~1 800 líneas; controla widgets, estado y persistencia |
| `handlers/modificadorMf.py` | Validación y transformación de funciones de membresía | Utilidades de dominio dentro del paquete de UI |
| `handlers/simulacionHandler.py` | Configuración de simulación y lanzamiento | Hilo, validaciones y presentación en el mismo módulo |
| `rutinas/rutinas_fuzzy.py` | Adaptador a scikit-fuzzy, reglas, prueba y FIS | Importa PyQtGraph y dibuja sobre `window` |
| `rutinas/rutinas_simulacion.py` | Simulación de plantas y esquemas | Importa PySide2/QThread; contiene varios bucles por esquema |
| `rutinas/rutinas_analisis.py` | Análisis clásico | Importa Matplotlib y manipula gráficas |
| `rutinas/rutinas_PID.py`, `rutinas_CSV.py` | Sintonización y aproximación desde CSV | Acopladas a la aplicación |
| `rutinas/rutinas_rk.py`, `rk_generator.py`, `discreto_generator.py` | Solvers y generación de código | Dependen de binarios o de Numba |
| `Esquemas/*.json` | Controladores difusos predefinidos | Se cargan para iniciar un diseño |

Cada función *handler* recibe la ventana completa (`self`) y accede a sus widgets. No existe una capa de casos de uso ni un repositorio de datos. La estructura de carpetas sugiere separación, pero en la práctica los objetos de una capa se pasan a la siguiente y el estado se comparte mutando widgets y listas.

## Dependencias, Python y portabilidad

### Lo que está declarado

`Main aplication/requirements.txt` contiene:

```text
matplotlib>=3.1.1
networkx==2.3
numpy>=1.17.3
parse==1.12.1
PySide2==5.13.0
scipy==1.3.1
```

### Lo que se observa en el código

- El enlace a Qt es **PySide2** (Qt 5), no PyQt5. La tesis habla de Qt5 y PySide2, coherentemente.
- `skfuzzymdf` se importa como si fuera scikit-fuzzy, pero está copiado dentro del proyecto. Su `__version__` es `0.4.1`.
- `controlmdf` está copiado y declara versión `0.8.2` con un identificador de commit propio.
- `pyqtgraphmdf` es una copia de PyQtGraph adaptada.
- `rutinas_fuzzy.py` importa `parse`, paquete declarado, y usa PyQtGraph local para graficar.
- Los generadores usan `numba` (`from numba.pycc import CC`), pero `numba` **no aparece** en `requirements.txt`.
- La aplicación importa módulos compilados `rutinas.metodos_RK` y `rutinas.discreto_sim`; los artefactos presentes son `*.cp37-win32.pyd`. El generador menciona también la variante Linux `*.cpython-37m-x86_64-linux-gnu.so`, que no está incluida.
- No hay `pyproject.toml`, metadatos de paquete, versión mínima de Python ni bloqueo de dependencias transitivas.
- `main.spec` de PyInstaller contiene una ruta absoluta de una carpeta personal de Windows. Es un problema de reproducibilidad y de privacidad, no solo de estilo.
- La combinación `numpy>=1.17.3` sin cota superior y `scipy==1.3.1` es frágil con el paso del tiempo; una instalación nueva no garantiza el mismo entorno.

### Conclusión de portabilidad

El legado no se puede considerar ejecutable en un entorno Python actual sin trabajo previo. La evidencia apunta a un entorno Python 3.7 de 32 bits en Windows, con extensiones compiladas. Esto refuerza la decisión de no heredar el arranque ni las dependencias y de construir un entorno reproducible sobre Python moderno, pero también obliga a que la validación contra el legado se haga con procedimientos explícitos, no asumiendo que "debería funcionar".

## Acoplamiento entre dominio, interfaz y persistencia

### Hechos

1. **El dominio depende de la UI.** `FuzzyController` contiene métodos para graficar funciones de membresía y respuesta en PyQtGraph; recibe la ventana como argumento. `FuzzyHandler` instancia y muta ese controlador a medida que el usuario edita widgets.
2. **La simulación depende de Qt.** `SimpleThread` extiende `QThread`; las rutinas de simulación importan `PySide2.QtCore`. No hay un ejecutor independiente de la interfaz.
3. **La validación está duplicada.** El *handler* valida el texto de los campos y actualiza listas propias; el objeto del motor tiene su propia interpretación del estado. La sincronización se hace por llamadas manuales y por listas mutables.
4. **El guardado es una responsabilidad de la UI.** `FuzzyHandler` abre diálogos de archivo y serializa JSON; no existe una entidad persistente con identidad, versión o validación de integridad.
5. **La presentación de resultados está integrada al cálculo.** Las rutinas de análisis crean figuras y las de lógica difusa pintan sobre los widgets.

### Consecuencia de diseño

No se puede extraer un motor reutilizable sin redefinir antes sus entradas, salidas, errores e invariantes. Un simple traslado de clases a una API web conservaría el acoplamiento y multiplicaría los errores de sincronización. El plan propone un dominio puro con objetos inmutables y adaptadores en los bordes ([03-arquitectura-backend.md](./03-arquitectura-backend.md)).

## Funcionalidades del legado

La descripción de la tesis y el código coinciden en cuatro áreas principales:

1. **Análisis de sistemas de control:** respuesta al escalón e impulso, Bode, Nyquist, lugar de las raíces, Nichols, márgenes; plantas en función de transferencia o espacio de estados; tiempo continuo y discreto; retardos; métodos de discretización.
2. **Sintonización PID:** ganancias manuales, Ziegler-Nichols y Cohen-Coon, y ajuste a partir de datos CSV de respuesta al escalón con un modelo de primer orden con tiempo muerto.
3. **Diseño de controladores difusos:** editor Mamdani genérico o basado en esquemas; entradas y salidas de hasta diez, etiquetas lingüísticas, funciones de membresía, reglas con AND/OR, negación de antecedentes, pesos por salida; prueba de inferencia; guardado JSON y carga/exportación FIS con limitaciones.
4. **Simulación en lazo cerrado:** PID clásico, PID/PI/PD difusos, combinaciones de controladores y esquemas de ganancia; planta continua o discreta; bloques adicionales de sensor, accionador y saturación; solucionadores Runge-Kutta explícitos y embebidos.

La tesis añade que los esquemas de simulación son configuraciones predefinidas, no un grafo arbitrario de bloques. Es una decisión funcional relevante: el nuevo producto puede empezar con un catálogo reducido de controladores y crecer hacia composiciones explícitas.

## Semántica difusa observada

### Funciones de membresía

La copia de scikit-fuzzy 0.4.1 implementa las funciones descritas por la tesis: `trimf`, `trapmf`, `gaussmf`, `gauss2mf`, `sigmf`, `dsigmf`, `psigmf`, `smf`, `zmf`, `pimf` y `gbellmf`. La tesis advierte que las transformaciones de una función de membresía a otra son "aproximadamente equivalentes", no identidades. Esto importa porque el editor permite cambiar el tipo de una etiqueta y convierte parámetros: una transformación puede modificar la curva original.

### Reglas y operadores

En el código inspeccionado:

- Las reglas usan un conector AND u OR para todas las premisas de una regla.
- Una premisa puede negarse; el consecuente no puede negarse.
- Cada consecuente puede llevar un peso.
- Los valores por defecto de la biblioteca son mínimo para AND, máximo para OR, mínimo para implicación, máximo para agregación y máximo para acumulación por término.
- El método de defuzzificación es configurable por salida; por defecto, centroide.
- El universo se crea con 501 puntos y las entradas de simulación se recortan a los extremos del universo.

La tesis describe conjunción, disyunción, implicación y agregación en forma general. La aplicación no expone todos los operadores como opciones del usuario; hereda los valores por defecto de la biblioteca. Una arquitectura nueva debe hacer explícito el contrato y no depender de los valores por defecto de una versión concreta.

### Diferencia de definición del centroide

La ecuación (54) de la tesis presenta el centro de área como una suma discreta sobre un número finito de puntos. La implementación vendorizada de `defuzzify/defuzz.py` calcula el centroide mediante integración por segmentos, no mediante la suma de la ecuación. Las dos aproximaciones pueden converger al mismo valor con suficiente resolución, pero no son literalmente el mismo algoritmo. Es un punto que debe documentarse y someterse a prueba de convergencia ([06](./06-pruebas-verificacion-matematica.md)).

## Persistencia y datos

### Hechos

- No hay motor de base de datos en la aplicación.
- Los controladores se guardan como un arreglo JSON de tres partes: lista de entradas, lista de salidas y reglas. Cada variable contiene nombre, número de etiquetas, etiquetas con tipo/definición y rango; las salidas contienen además el método de defuzzificación.
- La carga y exportación FIS usan un analizador basado en YAPFLM.
- La tesis reconoce limitaciones de FIS: no permite salidas negadas al importar; al exportar, se toma el peso de la primera salida y el método de defuzzificación de la primera salida.
- Las simulaciones no parecen tener un registro persistente; la evidencia de persistencia se limita a controladores y a archivos de intercambio.
- No hay usuarios, proyectos, permisos ni historial.

### Consecuencias

El legado no aporta un modelo relacional que migrar. Los únicos datos candidatos a importación son archivos de controladores JSON/FIS. La migración de datos no es un requisito del MVP; cualquier importador futuro será una herramienta de compatibilidad con validación y reporte de pérdidas, no una copia automática de archivos.

## Material de validación disponible

El repositorio contiene `comparisonFiles`, con cientos de archivos de MATLAB, SciLab y del laboratorio, además de tablas y figuras de la tesis. Entre los activos útiles están:

- Tablas 6 y 7 de la tesis con entradas y salidas de dos controladores difusos frente a MATLAB y SciLab.
- Archivos `.fis` de los controladores de comparación.
- Modelos `.slx` de MATLAB, datos `.mat` de SciLab y hojas `.xlsx`.
- Resultados de análisis y simulación para distintos esquemas y solucionadores.
- Códigos de comparación en `comparisonFiles/codigos`.

### Cautelas

1. **No todo lo que está en la carpeta es un resultado confiable.** La propia tesis reporta que MATLAB produjo un comportamiento indebido al usar SOM en el controlador 2.
2. **No todo resultado es reproducible con la información disponible.** Faltan condiciones exactas de varios experimentos; algunas tablas fueron redondeadas.
3. **No se deben copiar todos los archivos al nuevo repositorio.** Hay que seleccionar un corpus mínimo, registrar procedencia, licencia y condiciones, y empaquetarlo como datos de prueba versionados.
4. **Los resultados del legado no son el estándar de oro.** Son una implementación que se está auditando. La validación debe comparar contra definiciones matemáticas, implementaciones independientes y datos externos con limitaciones documentadas.

## Defectos y riesgos observables

### D1. El método de defuzzificación se aplica al objeto equivocado

- **Ubicación:** `rutinas/rutinas_fuzzy.py`, `FuzzyController.cambiar_metodo`.
- **Hecho:** el método asigna `defuzzify_method` a `self.fuzz_inputs[o]`; la firma y la documentación indican que debería modificar una salida.
- **Contexto:** el *handler* actualiza primero `OutputList[no]["metodo"]`, por lo que la interfaz muestra el nuevo valor y la lista se guarda, pero el objeto de inferencia en memoria no actualiza su salida. El cambio puede no aplicarse hasta recargar el controlador.
- **Riesgo:** resultados de simulación que no corresponden al método mostrado o guardado; posible `IndexError` si se elige una salida sin una entrada de índice equivalente.
- **Prueba de regresión propuesta:** cambiar el método de una salida, evaluar sin recargar y comprobar que el valor coincide con el método seleccionado; probar con más salidas que entradas.

### D2. Errores de inferencia convertidos en cero

- **Ubicación:** `FuzzyController.calcular_valor`, rutas con `except:` en el *handler* y la prueba interactiva.
- **Hecho:** si `Controlador.compute()` lanza una excepción, se devuelve una lista de ceros. La prueba interactiva captura y continúa. En el hilo de simulación también se usan bloques `except` amplios que terminan el trabajo o emiten un código genérico.
- **Riesgo:** no distinguir una salida válida de un sistema mal definido o sin reglas activadas; los resultados parecen plausibles.
- **Decisión de diseño:** los errores del dominio deben ser explícitos, tipificados y visibles en el resultado del trabajo. No se permitirá un cero silencioso.

### D3. Universo fijo y recorte implícito

- **Ubicación:** creación de variables y `calcular_valor`.
- **Hecho:** las variables usan 501 puntos fijos; en simulación la entrada se recorta con `np.clip` al universo, sin aviso.
- **Riesgo:** la precisión de la defuzzificación depende de una resolución no visible; el recorte oculta una entrada fuera de rango.
- **Decisión:** persistir la resolución y la política de fuera de rango; probar convergencia.

### D4. Divergencia entre tesis y biblioteca en el centroide

Ya descrita en la sección de semántica. Requiere una definición explícita y una prueba que compare con una integral de referencia.

### D5. Dependencias incompletas y binarios no portables

- `numba` no está declarado.
- Los solucionadores y el sistema discreto importan extensiones compiladas.
- Los binarios incluidos son de Python 3.7 de 32 bits en Windows.
- La especificación de PyInstaller contiene una ruta personal.
- No hay versión de Python ni resolución reproducible.

**Consecuencia:** no se puede prometer instalación en Linux/macOS ni en Python actual sin una reconstrucción y validación.

### D6. Ausencia de pruebas de la aplicación

No se encontró una suite que cubra handlers, rutinas propias, controladores, simulación o persistencia. Las pruebas de las bibliotecas vendorizadas no sustituyen la validación del producto. Esto hace que defectos como D1 sean difíciles de detectar y que la comparación con MATLAB/SciLab haya sido fundamentalmente visual y tabular, sin tolerancias automatizadas.

### D7. Limitaciones de interoperabilidad FIS

La tesis documenta pérdidas al exportar pesos y métodos de defuzzificación por salida, y una restricción con salidas negadas. No son "errores" del diseño si se informan, pero sí requisitos de un importador/exportador: el usuario debe ver qué se pierde y el sistema no debe fingir una ida y vuelta sin pérdida.

### D8. Acoplamiento y duplicación que dificultan el cambio

Los bucles de simulación por esquema repiten estructura; los *handlers* repiten validaciones y actualizaciones; las rutinas de dominio importan widgets y bibliotecas de gráficos. El riesgo no es solo estético: cambiar una convención de signo, un estado o una ecualización de bloques obliga a revisar múltiples lugares.

### D9. Aspectos de reproducibilidad científica

Los resultados de la tesis se compararon con diferentes solucionadores, tolerancias y parámetros según la herramienta. El código y el material de comparación no incluyen una semilla, una versión de motor ni una configuración normalizada que permita repetir cada tabla sin interpretación. La nueva aplicación debe registrar la configuración efectiva y la versión del motor en cada ejecución.

## Qué partes del legado son fuente de verdad

| Fuente | Qué aporta | Nivel de confianza | Uso propuesto |
|---|---|---|---|
| Tesis, capítulos II y IV | Definiciones, esquemas de control, alcance funcional, comparaciones | Alta como documento de referencia; no es una especificación de software | Base conceptual y casos de aceptación, revisando ambigüedades |
| Tesis, capítulo IV y anexos | Resultados y parámetros de comparación | Media: condiciones no siempre completas; se reconoce al menos una discrepancia no explicada | Evidencia para diseñar pruebas; no verdad absoluta |
| Código de inferencia sobre scikit-fuzzy | Comportamiento efectivo del legado en su versión 0.4.1 | Media: define un comportamiento, pero contiene defectos y valores por defecto ocultos | Referencia de compatibilidad documentada y casos de regresión |
| scikit-fuzzy 0.4.1 vendorizado | Semántica de operadores y funciones de membresía | Limitada como oráculo: copia modificada y antigua | Oráculo secundario; contrastar con definiciones y otra implementación |
| Datos de MATLAB y SciLab | Comparaciones externas | Variable: dependen de solucionador, versión, configuración y errores conocidos | Oráculos condicionales con condiciones documentadas |
| Handlers y UI Qt | Flujo y vocabulario de la aplicación antigua | Baja para la arquitectura; útil para inventario de funciones | No reutilizar; extraer conceptos |
| `comparisonFiles` | Evidencia numérica y modelos | Media; requiere curaduría y licencias | Corpus mínimo de validación |

### Conocimiento que sí conviene reutilizar

- La separación conceptual entre fuzzificación, evaluación de reglas, implicación, agregación y defuzzificación.
- La noción de variables lingüísticas, universos, funciones de membresía y reglas Mamdani.
- Los esquemas de control como composición de bloques (PID, difuso, derivada, integrador, saturación, sensor), no como números de esquema difíciles de mantener.
- Las limitaciones y lecciones de interoperabilidad FIS.
- El valor didáctico de poder probar una entrada y ver las activaciones, no solo el resultado final.
- El interés por comparar contra matemáticas conocidas y herramientas de referencia.

### Código que no debe reutilizarse

- Los *handlers* y la clase de ventana como arquitectura de aplicación.
- Las copias vendorizadas de control, gráficos y lógica difusa.
- Los binarios compilados y la especificación de empaquetado.
- El esquema JSON heredado como formato de persistencia principal.
- Las rutinas de dibujo acopladas al motor.

La reutilización de ideas no exige copiar código. Cuando se use una definición matemática, se implementará de nuevo con pruebas y se citará la fuente.

## Decisiones propuestas a partir de la auditoría

| Decisión | Alternativas | Recomendación | Contrapartida |
|---|---|---|---|
| Papel del legado en la validación | Estándar de oro; referencia histórica; descartarlo | Referencia histórica y objeto de prueba, nunca oráculo único | Se conserva compatibilidad y se evita heredar errores; exige oráculos adicionales |
| Reutilización de código | Copiar y limpiar; portar por partes; rediseñar | Rediseñar el dominio y no copiar handlers, binarios ni bibliotecas vendorizadas | Más trabajo inicial; se eliminan acoplamientos y deuda de dependencias |
| Migración de datos | Importar automáticamente JSON/FIS; no migrar; importador asistido posterior | No migrar en el MVP; ofrecer importador validado en una fase posterior | Los diseños antiguos no están disponibles de inmediato; se evitan defectos y pérdidas silenciosas |
| Validación matemática | Contra el código legado; contra sí mismo; contra referencias independientes | Contra definiciones, implementaciones independientes y herramientas externas con condiciones documentadas | Requiere más trabajo de análisis y curaduría; es la única forma de distinguir defecto de compatibilidad |
| Alcance inicial | Paridad completa con la tesis; núcleo difuso primero | Núcleo difuso y flujo vertical primero; análisis clásico y sintonización después | Se prioriza valor verificable; algunas funciones conocidas llegan más tarde |
| Reproducción del legado | Intentar ejecutarlo todo; no ejecutarlo; reproducir casos acotados | Reproducción acotada y documentada de casos críticos | Menos cobertura que una reconstrucción completa; más realizable y útil para la validación |

## Estrategia de migración de datos

**Propuesta:** no migrar datos automáticamente en el MVP.

- No hay usuarios, proyectos, historial de simulaciones ni base de datos que trasladar.
- Los controladores JSON/FIS son un formato de intercambio, no un modelo de datos de aplicación.
- Importar diseños sin validarlos perpetuaría una selección de operadores y una resolución no documentadas.
- La importación de controladores heredados se planifica como una herramienta posterior: lectura → validación → vista previa de diferencias → guardado como sistema nuevo → informe de pérdidas.
- Los archivos de comparación se seleccionan como datos de prueba, no como datos de producción.

## Tareas de auditoría antes de cerrar la Fase 1

1. Reproducir al menos un entorno legado mínimo en una máquina aislada o contenedor, documentando versión de Python, dependencias y binarios usados.
2. Reejecutar los casos de la tabla 6 (controlador difuso 1) y contrastar con SciLab y con una implementación independiente.
3. Reproducir el defecto D1 y escribir un caso que falle en el legado pero pase en el rediseño.
4. Identificar la causa de la discrepancia del PI difuso con retardo de 0,5 s. Si no se puede, documentarla como diferencia abierta y no convertirla en requisito de igualdad.
5. Revisar licencias de las dependencias vendorizadas y del material de comparación.
6. Curar un subconjunto pequeño de datos de prueba con procedencia, condiciones y tolerancia esperada.
7. Convertir la matriz de funcionalidades en una matriz de paridad priorizada.

## Fases de la auditoría

1. **A — Inspección estática (completada en esta fase):** estructura, dependencias, lector de tesis, inventario funcional y defectos observables por lectura.
2. **B — Reproducción acotada (inicio de Fase 1):** entorno legado controlado, casos críticos, defecto D1 y discrepancia del PI difuso con retardo.
3. **C — Validación numérica:** comparación con referencias independientes, selección de datos de prueba y decisión sobre tolerancias.
4. **D — Matriz de paridad:** priorización de funcionalidades heredadas para las fases 4 y 5, con dependencias y costes.

La auditoría estática no se considera suficiente para declarar correcto ni incorrecto el comportamiento numérico del legado. Las fases B y C son compuertas para reutilizar cualquier resultado como referencia de aceptación.

## Riesgos de heredar el legado

| Riesgo | Mitigación |
|---|---|
| Copiar el comportamiento en lugar de comprenderlo | Contrato de dominio y oráculos independientes |
| Importar archivos FIS con pérdidas | Informe de diferencias y confirmación del usuario |
| Mantener los operadores por defecto sin decisión | Configuración explícita y documentada |
| Gastar el proyecto en paridad con cada solucionador de MATLAB/SciLab | Prioridad a un conjunto validado de casos y a la explicación de diferencias |
| Reutilizar dependencias antiguas | Inventario de licencias; dependencias actuales con pruebas; no vendorizar |
| Asumir que el material de la tesis es reproducible sin condiciones | Registro de configuración efectiva y de versión del motor |

## Criterios de aceptación de esta auditoría

- Cada afirmación sobre estructura, dependencias o defectos tiene una ruta o evidencia en el repositorio o la tesis.
- Se distingue lo observado de lo inferido y de lo que falta por ejecutar.
- Las funcionalidades del legado y los límites de su reutilización están enumerados.
- El corpus de validación y sus cautelas están identificados.
- La estrategia de no migración y de futura compatibilidad está definida.
- No se ha incorporado código legado al nuevo repositorio.
