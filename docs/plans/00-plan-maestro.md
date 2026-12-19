# 00 · Plan maestro

- **Estado:** aprobado en Fase 0 (M0 cerrado); Fase 1 cerrada con brecha declarada del corpus del legado; Fase 2 (primera entrega operativa) implementada; Fase 3 cerrada funcionalmente el 2026-12-16 salvo los bloqueos externos de licencia/decisión; Fase 4 · Mejora final de UI/UX cerrada el 2026-12-17 con enfoque incremental y validación con usuarios pendiente; proyecto listo para el endurecimiento de la versión 1.0 (Fase 5) (ver [docs/agent-handoff.md](../agent-handoff.md), [inventario de pendientes](../inventario-pendientes.md), [docs/m1-implementacion.md](../m1-implementacion.md), [docs/fase1-simulacion.md](../fase1-simulacion.md), [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md), [docs/fase3-analisis-clasico.md](../fase3-analisis-clasico.md) y [docs/fase4-mejora-ui-ux.md](../fase4-mejora-ui-ux.md))
- **Fecha de redacción:** 2026-12-15
- **Fecha de aprobación:** 2026-12-15
- **Actualización:** 2026-12-17, cierre de la Fase 4 (mejora incremental de UI/UX); 2026-12-16, cierre de la Fase 3 y ADR 0009–0011; 2026-12-15, entorno contenedor aprobado en [ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md)
- **Nombre de trabajo:** Laboratorio Virtual de Control con Lógica Difusa
- **Alcance de este documento:** visión, límites, capacidades objetivo, decisiones aprobadas, estrategia de entrega y criterios de aceptación.
- **Decisiones registradas:** [docs/adr/README.md](../adr/README.md)
- **Planes derivados:** [01-auditoría](./01-auditoria-legado.md), [02-dominio y motores de inferencia](./02-dominio-motor-difuso.md), [03-arquitectura](./03-arquitectura-backend.md), [04-persistencia](./04-persistencia-sqlite.md), [05-UI/UX](./05-ui-ux-web.md), [06-pruebas y verificación](./06-pruebas-verificacion-matematica.md), [07-infraestructura](./07-infraestructura-despliegue-evolucion.md).

## Resumen ejecutivo

El proyecto legado es una aplicación de escritorio para análisis de sistemas de control, sintonización PID, diseño de controladores difusos Mamdani y simulación en lazo cerrado. Fue desarrollada en 2020 con Python, NumPy/SciPy, PySide2 (Qt5) y copias incorporadas de bibliotecas de control, gráficos y lógica difusa. Su tesis aporta el marco matemático, la descripción funcional y un conjunto de comparaciones con MATLAB y SciLab. El código mezcla interfaz, estado de Qt, cálculo y persistencia en archivos, no tiene pruebas de aplicación y no separa los motores de inferencia del programa de escritorio.

La reimaginación propuesta no es un traslado de Qt a la web. Es un producto nuevo, pensado para completar todas las capacidades del laboratorio y ampliarlas con **Mamdani y Takagi-Sugeno-Kang (TSK)**, persistencia real, trazabilidad, comparación de resultados y una interfaz accesible. El objetivo no es un producto mínimo: las fases organizan la entrega para controlar el riesgo, pero el alcance final es la aplicación completa descrita en este documento. Una primera entrega operativa es un punto de control, no el techo del producto.

La tesis **sí estuvo disponible** para esta planificación. El PDF adjunto y `Archivos latex - tesis/principalTesis.pdf` del repositorio legado tienen el mismo SHA-256 (`4fc2e107...ffb7bb7`). Además de la tesis en PDF, el repositorio contiene las fuentes LaTeX, figuras, anexos, ejemplos de controladores, archivos de comparación y una variante `Main Console` con una consola Jupyter. Esos materiales se incorporaron al inventario y a la estrategia de validación.

## Hechos verificados que condicionan el plan

1. El repositorio legado se inspeccionó en el commit `ac286214f9a4b32298aa1caec808717f4b2d9a29` (2020-03-15). La carpeta `Main aplication` contiene 358 archivos `.py`; 338 pertenecen a bibliotecas incorporadas como copia local (`controlmdf`, `skfuzzymdf`, `pyqtgraphmdf`) y los módulos propios principales son 14: `main.py`, cinco *handlers* y ocho módulos de rutinas.
2. La interfaz es Qt5 mediante **PySide2**, no PyQt5. `requirements.txt` fija `PySide2==5.13.0`, `networkx==2.3`, `scipy==1.3.1`, `parse==1.12.1`, y deja rangos abiertos para NumPy y Matplotlib. No declara versiones de NumPy/Matplotlib compatibles entre sí, ni `numba`, aunque los generadores de código lo usan. Hay binarios compilados para `cp37-win32` de Python 3.7.
3. La lógica no está separada de la interfaz: los *handlers* leen y escriben widgets de Qt y guardan estado en la ventana; `rutinas_fuzzy.py` importa PyQtGraph y contiene métodos que dibujan en la UI; `rutinas_simulacion.py` hereda de `QThread`. La consecuencia es que el cálculo no se puede probar ni reutilizar sin Qt.
4. El motor difuso del legado es una capa de adaptación sobre una copia local de scikit-fuzzy 0.4.1: Mamdani, inferencia por mínimos/máximos, implicación por mínimo, agregación por máximo, variables discretizadas en 501 puntos y defuzzificación por área, entre otros métodos. La tesis describe el centro de área como una suma discreta, mientras la biblioteca incorporada lo calcula por integración trapezoidal sobre la malla; **son semánticas que deben distinguirse y validarse**.
5. La tesis abre explícitamente la posibilidad de que los consecuentes de una regla sean conjuntos difusos **o funciones matemáticas**. Sin embargo, el software legado solo implementa Mamdani; TSK aparece como recomendación de trabajo futuro y no como funcionalidad existente. La ampliación a TSK es, por tanto, una capacidad nueva y no una reparación de algo ya implementado.
6. La persistencia identificada es de controladores en archivos JSON propios y FIS; no se encontró una base de datos ni historial de simulaciones. Los resultados se mantienen en memoria y se grafican/exportan desde la interfaz.
7. Hay defectos observables en el código: `FuzzyController.cambiar_metodo()` escribe el método de defuzzificación sobre `fuzz_inputs[o]` en vez de `fuzz_outputs[o]`, aunque el *handler* actualiza la lista de salidas; varias rutas capturan excepciones sin diagnóstico y la simulación devuelve ceros si falla la inferencia. El análisis detallado está en [01-auditoria-legado.md](./01-auditoria-legado.md).
8. La tesis documenta diferencias no explicadas frente a MATLAB/SciLab en el PI difuso con retardo de 0,5 s y en otras configuraciones, y señala que el origen de al menos una discrepancia era desconocido. Además advierte que MATLAB produjo resultados erróneos en la defuzzificación SOM del segundo controlador de comparación. Por tanto, **ningún software externo aislado es un oráculo absoluto**.
9. El repositorio contiene más materiales de los usados en el análisis inicial: fuentes LaTeX de la tesis (`Archivos latex - tesis`), 443 archivos de comparación en `comparisonFiles`, 30 ejemplos de controladores en `Ejemplo de controladores difusos` (22 JSON y 8 FIS), programas sueltos en `Codigos utiles`, diagramas y presentaciones, y una aplicación alternativa `Main Console` con una pestaña de consola Jupyter. También incluye una tesis en PDF y su código LaTeX, lo que permite verificar ecuaciones y tablas directamente en la fuente.
10. `Main Console` añade una consola Jupyter y utilidades de visualización experimental, pero conserva la misma arquitectura acoplada, las dependencias incorporadas y los binarios de Python 3.7/Windows. La consola ejecuta código arbitrario y su propio widget está limitado a ejecuciones con el Python del usuario, no a paquetes autocontenidos. Por decisión expresa, la consola queda excluida del producto; se conserva como evidencia histórica.

## Problema y propósito

El código original resolvió un problema real de laboratorio, pero su diseño dificulta mantenerlo, probar sus cálculos, ejecutarlo fuera del escritorio y evolucionar hacia una experiencia de aprendizaje más clara. El propósito de este proyecto es ofrecer un laboratorio web completo que haga explícito el modelo de control difuso, permita experimentar de forma reproducible y presente los resultados con trazabilidad suficiente para confiar en ellos.

## Objetivos

- Cubrir todas las capacidades funcionales del laboratorio legado, no solo un subconjunto inicial.
- Soportar sistemas de inferencia **Mamdani y Takagi-Sugeno-Kang** con semántica explícita, documentada y verificable.
- Permitir diseñar controladores, probar su inferencia y simular su comportamiento en lazo cerrado.
- Persistir proyectos, configuraciones y resultados de forma recuperable y auditable.
- Separar el dominio matemático de la API, la persistencia y la interfaz web.
- Ofrecer una experiencia orientada al aprendizaje y al análisis, no una réplica de las pestañas de Qt.
- Superar el legado en trazabilidad, diagnóstico de errores, accesibilidad, reproducibilidad y comparación de resultados.
- Establecer un camino de evolución hacia otros motores de inferencia, multiusuario y otros motores de base de datos sin acoplar el dominio a SQLite.

## Alcance del producto

El producto objetivo es la aplicación completa de laboratorio. Las fases de entrega pueden ser incrementales, pero ninguna de ellas define el alcance final por sí sola.

### Capacidades funcionales objetivo

| Área | Capacidades incluidas en la versión 1.0 |
|---|---|
| Análisis clásico | Respuesta al escalón e impulso, Bode, Nyquist, lugar de las raíces y Nichols; plantas en función de transferencia o espacio de estados; dominio continuo y discreto; retardos; métodos de discretización del legado; visualización y datos exportables |
| Sintonización PID | Ajuste manual, Ziegler-Nichols, Cohen-Coon y sintonización a partir de CSV con modelo de primer orden con tiempo muerto; visualización de la respuesta y de los parámetros |
| Diseño difuso | Sistemas Mamdani y TSK; variables lingüísticas y numéricas; funciones de membresía del legado; reglas con conectores, negaciones y ponderaciones; métodos de defuzzificación de Mamdani; consecuentes constantes y lineales de TSK; importación y exportación FIS/JSON con informe de pérdidas |
| Simulación | Controladores clásicos, difusos Mamdani, difusos TSK y esquemas híbridos del legado; sensor, accionador, saturación y filtros; planta continua/discreta; retardos; solucionadores adecuados; resultados persistidos |
| Depuración y aprendizaje | Prueba de inferencia con traza de activación; superficies de respuesta; comparación de ejecuciones; resultados explicables y exportables |
| Plataforma | Proyectos, plantas, controladores, ejecuciones y resultados persistidos; catálogo de ejemplos; validaciones; tareas en segundo plano; control de versiones de configuración y motor |
| Calidad de uso | Interfaz accesible, mensajes de error accionables, estados de carga y cancelación, historial de ejecuciones y consistencia visual |

### Ampliaciones sobre el legado

- **Takagi-Sugeno-Kang** de orden 0 y orden 1, con múltiples salidas y ponderación por regla, desde el diseño del dominio y no como parche posterior.
- Trazabilidad de inferencia y de simulación: configuración efectiva, versión del motor, reglas activadas y motivos de error.
- Historial persistente de ejecuciones, comparación y reproducción de resultados.
- Operadores y métodos expuestos de forma explícita, sin depender de valores ocultos de una biblioteca.
- Mejor diagnóstico de errores de cálculo y de validación.
- Importación/exportación con reporte de pérdidas y compatibilidad acotada, no silenciosa.
- Interfaz accesible y teclado-completa, sin copiar la disposición de Qt.
- Base de pruebas numéricas y de regresión construida a partir de la tesis y del material de comparación.

### Límites y extensiones fuera de la versión 1.0

- No es objetivo sustituir a MATLAB ni a un SCADA, ni controlar hardware en tiempo real.
- No se promete reproducir exactamente cada resultado de MATLAB/SciLab; se documentan diferencias y semántica.
- Takagi-Sugeno de orden superior, Tsukamoto, Larsen, control adaptativo y métodos de razonamiento adicionales quedan como extensiones posteriores, salvo que se aprueben antes de la implementación.
- La consola Jupyter de `Main Console` queda **completamente excluida** del producto. No se implementa como módulo opcional ni como extensión futura. `Main Console` se conserva únicamente como evidencia histórica de una exploración del autor.
- Multiusuario, compartición y administración institucional se incorporan cuando se confirme el modo de despliegue; el modelo y la arquitectura deben dejar esa puerta abierta.

## Decisiones aprobadas

Las tecnologías no se eligen por inercia. Cada decisión tiene alternativa y contrapartida; las aprobadas en M0 y la actualización posterior de entorno están registradas en ADR. Las preguntas abiertas restantes son detalles que no bloquean el inicio de la Fase 1. La consola Jupyter quedó **completamente excluida** del producto por decisión expresa.

| Tema | Opciones evaluadas | Decisión aprobada | Motivo principal | Plan |
|---|---|---|---|---|
| Marco web | FastAPI; Django; Flask | **FastAPI + Pydantic** | API explícita, validación tipada, buen encaje con cálculo Python y trabajos en segundo plano | [03](./03-arquitectura-backend.md) |
| Enfoque de interfaz web | SPA React/TypeScript; plantillas con HTMX; Next.js | **React + TypeScript + Vite** | Editores interactivos, reglas, TSK y gráficas; separación clara de la API | [05](./05-ui-ux-web.md) |
| Motores de inferencia | scikit-fuzzy; motor propio; servicio externo | **Motor propio tipado para Mamdani y TSK; scikit-fuzzy como oráculo de pruebas de Mamdani** | Control de semántica, soporte real de TSK, rendimiento y ausencia de dependencia de una copia antigua | [02](./02-dominio-motor-difuso.md) |
| TSK | Solo orden 0; orden 0 y 1; orden 1 y superior | **Orden 0 y orden 1 en la versión 1.0** | Cubre los casos de uso de control y permite consecuentes constantes y lineales; deja abierta la generalización | [02](./02-dominio-motor-difuso.md) |
| Sistemas lineales | python-control; SciPy.signal; implementación propia | **python-control detrás de un adaptador, SciPy para EDO** | Evita reimplementar conversiones y análisis de control; mantiene el dominio aislado | [02](./02-dominio-motor-difuso.md) |
| Persistencia | SQLite + SQLAlchemy/Alembic; SQLite crudo; PostgreSQL desde el inicio | **SQLite + SQLAlchemy 2 + Alembic** | Cumple el requisito inicial y prepara migración sin acoplar el dominio | [04](./04-persistencia-sqlite.md) |
| Ejecución de simulaciones | hilo de la API; proceso trabajador con cola en SQLite; Celery/Redis | **Proceso trabajador separado y cola persistida en SQLite** | Aísla CPU, sobrevive reinicios y evita infraestructura extra | [03](./03-arquitectura-backend.md) |
| Consola de código | Incorporarla al laboratorio; excluirla; módulo aislado | **Excluida completamente del producto; no se implementa** | Ejecuta código arbitrario y exige un modelo de seguridad ajeno al laboratorio de control | [ADR 0002](../adr/0002-excluir-consola-jupyter.md) |
| Pruebas | unittest; pytest; pruebas manuales | **pytest + Hypothesis + Playwright** | Cobertura unitaria, propiedades numéricas e integración de UI | [06](./06-pruebas-verificacion-matematica.md) |
| Entorno y dependencias | pip/venv; Poetry; uv | **uv + pyproject.toml** para Python; pnpm para frontend | Resolución reproducible y rapidez; alternativa: Poetry si el equipo lo prefiere | [07](./07-infraestructura-despliegue-evolucion.md) |
| Entorno de desarrollo y ejecución | herramientas en el host; contenedores opcionales; contenedores desde el inicio | **Contenedores con Docker o Podman y Compose desde la Fase 1** | El host solo necesita Git y el motor; Python, Node y herramientas viven en imágenes reproducibles | [ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md) |

### Decisiones semánticas que no deben quedar implícitas

- Los operadores de conjunción, disyunción, implicación y agregación serán configuración explícita del sistema difuso, no valores ocultos de una biblioteca.
- La resolución de la malla de evaluación y el método de defuzzificación de Mamdani forman parte de la configuración persistida y del registro de la simulación.
- En TSK, el consecuente es una función constante o lineal de las entradas; la salida se obtiene por promedio ponderado de los consecuentes, no por defuzzificación de conjuntos. Si la suma de pesos es cero, el resultado es un error definido.
- Un error de inferencia no puede convertirse en una salida cero. Si no se activa ninguna regla, el resultado debe ser una condición de error definida o una respuesta explícita del dominio, acordada con el usuario.
- El recorte de entradas fuera del universo de discurso no se hará de forma silenciosa en el dominio. Se representará como una política configurable y visible.
- La compatibilidad con el legado se declarará por características, tipo de inferencia y casos de prueba, no por parecido visual.
- La importación FIS/JSON nunca sobrescribe un diseño existente sin vista previa; cualquier pérdida de información se informa.

## Arquitectura objetivo

```mermaid
flowchart LR
    Browser["Navegador"] -->|HTTP/JSON| API["API web (FastAPI)"]
    API --> APP["Servicios de aplicación"]
    API --> DB[("SQLite")]
    APP --> DB
    API --> JOBS[("Cola de simulaciones en SQLite")]
    JOBS --> WORKER["Proceso trabajador"]
    WORKER --> ENGINE["Dominio: Mamdani, TSK, plantas y simulación"]
    WORKER --> DB
    WORKER --> ART[("Artefactos de resultados")]
    API -->|descarga| ART
```

La regla de dependencia es unidireccional: la interfaz web no contiene matemáticas; la API no implementa inferencia; el dominio no conoce FastAPI, SQLAlchemy, archivos ni Qt; la persistencia adapta el dominio a SQLite. El detalle está en [03-arquitectura-backend.md](./03-arquitectura-backend.md).

El flujo principal será: proyecto → planta y controlador → prueba de inferencia → configuración de simulación → trabajo en segundo plano → resultado persistido → inspección, comparación y exportación. La interfaz no será una traducción de las pestañas `Análisis`, `Entonación`, `Diseño difuso` y `Simulación` de Qt: se organiza como un espacio de trabajo de proyectos con un flujo guiado y vistas transversales ([05-ui-ux-web.md](./05-ui-ux-web.md)).

## Estrategia de entrega

Las fases ordenan el trabajo y permiten validar temprano, pero el alcance final es el producto completo. La primera entrega operativa **no** se considera el producto terminado.

| Fase | Resultado esperado | Tareas principales | Criterio de salida |
|---|---|---|---|
| 0. Planificación | Decisiones y alcance discutibles | Auditar legado y fuentes LaTeX; revisar comparaciones; cerrar preguntas de producto; aprobar pila tecnológica | Plan maestro aprobado; decisiones críticas registradas |
| 1. Núcleo verificable | Entorno contenedor, motores Mamdani y TSK y casos de prueba sin UI | Crear Compose/Dockerfiles con Docker o Podman; definir vocabulario; implementar funciones de membresía, operadores, Mamdani y TSK; construir oráculos y casos numéricos; definir simulación | Entorno reproducible con Docker o Podman; casos analíticos y comparativos aprobados; sin dependencias de interfaz |
| 2. Primera entrega operativa | Primer recorrido completo de proyecto a resultado | Persistencia SQLite; API; trabajador; planta TF; Mamdani y TSK; UI inicial del flujo; historial y exportación | Una simulación se crea, ejecuta, guarda, recupera y exporta de punta a punta; no implica alcance final |
| 3. Cobertura completa del laboratorio | Todas las capacidades funcionales del legado y TSK | Análisis clásico, sintonización, todos los esquemas, estado, retardos, discretización, FIS/JSON, ejemplos, comparación y superficies | Matriz de cobertura aprobada; pruebas de paridad y regresión |
| 4. Mejora final de UI/UX | Aplicación agradable, agrupada y coherente para usuarios | Revisión de arquitectura de información y navegación; sistema visual; agrupación de áreas; estados, mensajes y accesibilidad; pruebas de uso | Criterios de salida de [Interfaz web](05-ui-ux-web.md) cumplidos; revisión heurística y de accesibilidad documentadas; sin funciones nuevas fuera de alcance |
| 5. Versión 1.0 | Producto completo, endurecido y documentado | Accesibilidad, seguridad, rendimiento, copias de seguridad, empaquetado, documentación, E2E y validación numérica completa | Criterios de aceptación de 1.0 cumplidos; instalación reproducible |
| 6. Evolución | Extensiones y escala | Multiusuario/roles si aplica, PostgreSQL, almacenamiento de objetos, más tipos de inferencia | Migraciones ensayadas; operación monitoreada; deuda técnica controlada |

## Hitos y entregables

1. **M0 — Plan aprobado (cumplido):** este conjunto de documentos y las decisiones bloqueantes aprobadas; la consola Jupyter excluida. El detalle de casos y tolerancias se cierra en M1.
2. **M1 — Entorno y contrato de motores:** entorno contenedor reproducible, interfaces, semántica, tolerancias y casos de aceptación de Mamdani y TSK.
3. **M2 — Primera entrega operativa:** recorrido completo con persistencia real; sirve para validar arquitectura y experiencia, no para recortar el alcance.
4. **M3 — Cobertura funcional completa:** todas las capacidades del laboratorio y TSK integradas.
5. **M4 — Mejora final de UI/UX (cumplido 2026-12-17, con validación con usuarios pendiente):** revisión global de agrupación, navegación, presentación, accesibilidad y experiencia de uso; no añade funciones nuevas.
6. **M5 — Versión 1.0:** calidad, accesibilidad, seguridad, rendimiento, documentación y empaquetado; el producto se considera completo.

## Tareas inmediatas de la Fase 1

- Usar las fuentes LaTeX de la tesis como referencia principal de ecuaciones y tablas; el PDF queda como comprobación visual.
- Crear el entorno contenedor con Docker o Podman y Compose; fijar Python/Node/uv/pnpm dentro de las imágenes y persistir SQLite y artefactos en volúmenes.
- Preparar un corpus de validación curado a partir de la tesis, `comparisonFiles` y `Ejemplo de controladores difusos`, sin copiar el repositorio completo.
- Definir el contrato de dominio —Mamdani y TSK— antes de escribir la primera ruta HTTP o la primera tabla.
- Crear casos de simulación de referencia con solución analítica o numérica independiente.
- Acordar la política de licencias para cualquier reutilización de datos del legado.
- Cerrar en M1 los casos y tolerancias iniciales de validación.

## Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El motor nuevo se desvía en semántica del legado sin explicación | Resultados incomparables y pérdida de confianza | Contrato matemático explícito; oráculos independientes; casos de convergencia; no usar el código legado como única verdad |
| Se heredan defectos silenciosos del legado | Salidas erróneas presentadas como válidas | Prohibir excepciones silenciosas; registrar todas las decisiones numéricas; pruebas de regresión de defectos conocidos |
| La paridad con MATLAB/SciLab se convierte en un objetivo inalcanzable | Bloqueo del proyecto | Definir matriz de compatibilidad por función; distinguir error de implementación de diferencia de herramienta |
| La interfaz de edición de reglas, funciones y consecuentes TSK es demasiado compleja | Baja adopción; errores del usuario | Prototipos con usuarios; formularios numéricos accesibles; validación inmediata; editores guiados por tipo de inferencia |
| SQLite se satura con múltiples escrituras o resultados grandes | Bloqueos y pérdida de rendimiento | Transacciones cortas; WAL; trabajos fuera de transacción; resultados como artefactos; límites y medición |
| El alcance completo se percibe como un clon de MATLAB | Retraso y deuda de alcance | Alcance funcional explícito; hitos con puertas; no confundir "completo" con "idéntico a MATLAB"; revisar alcance en cada hito |
| Presiones posteriores para incorporar ejecución de código arbitrario | Riesgo de seguridad y fuga de datos | La consola está excluida por ADR; cualquier cambio requiere revisar el alcance y crear una nueva decisión de seguridad, no añadirla como parche |
| Reutilización no permitida por licencias | Riesgo legal | Inventario de licencias; no copiar código incorporado; documentar procedencia de datos de prueba |
| Falta de decisiones sobre usuarios y despliegue | Rediseño tardío de autenticación y datos | Diseño que permita añadir propietario; autenticación diferida explícitamente; revisar antes del hito 5 |
| Rendimiento insuficiente en barrido de reglas o simulación | Mala experiencia | Vectorización; presupuesto de rendimiento; medición temprana; motores puros testeables |
| Diferencias no explicadas entre Mamdani y TSK | Confusión de usuario y validación circular | Motores separados con contratos propios; casos comunes de antecedentes; oráculos y tolerancias específicas |

## Preguntas abiertas y supuestos

### Decisiones ya cerradas en M0

- Modo local monousuario para la versión 1.0, con camino de migración a cuentas.
- Consola Jupyter excluida completamente del producto; tampoco se importan los prototipos PyVista o notebooks de `Main Console`.
- Pila tecnológica elegida: FastAPI, React/TypeScript/Vite, SQLite con SQLAlchemy y Alembic, trabajador separado, uv y pnpm.
- Motores propios para Mamdani y TSK, con TSK de orden 0 y 1, promedio ponderado y la semántica de operadores especificada.
- FIS/JSON incluidos en la versión 1.0 con vista previa y reporte de pérdidas.
- Sin reutilización de código del legado; los datos del legado se revisan por licencia antes de incorporarse.

### Preguntas abiertas no bloqueantes

1. ¿Debe haber cuentas de usuario y compartición en una fase posterior? ¿Qué normativa de privacidad aplica?
2. ¿Se soportarán varios idiomas o el producto será solo en español?
3. ¿Qué licencia tendrá el nuevo proyecto y qué derechos aplican sobre los datos de comparación? *(Resuelta para el proyecto: **Apache-2.0** en [ADR 0013](../adr/0013-licencia-apache-2-0.md); los derechos sobre datos de comparación siguen abiertos en `B-02`.)*
4. ¿Cuál será la plataforma de alojamiento, el navegador objetivo y el mecanismo de respaldo?
5. ¿Se dispondrá de MATLAB/SciLab y de un entorno legado ejecutable para validar, o se usará solo el material guardado?
6. ¿Qué retención y cuota de resultados necesita el usuario?

### Supuestos de trabajo

- **Supuesto:** el público inicial son estudiantes y profesionales de ingeniería de control que conocen el concepto de conjunto difuso y necesitan una herramienta más clara que el escritorio original.
- **Supuesto:** la versión 1.0 cubre las funcionalidades de `Main aplication` y añade TSK; `Main Console` y su consola Jupyter quedan fuera, sin importar sus prototipos.
- **Supuesto:** el proyecto no debe comunicarse con hardware externo ni SCADA en el horizonte de la versión 1.0.
- **Supuesto:** los datos experimentales del legado pueden usarse como datos de prueba de validación, pero no se copiarán masivamente en el nuevo repositorio.
- **Supuesto:** el despliegue inicial puede ser local, con API y trabajador en contenedores y SQLite/artefactos en un volumen persistente.
- **Supuesto:** se prefiere una solución explícita y verificable a una compatibilidad aparente con bibliotecas cuya versión haya cambiado de comportamiento.

## Criterios de aceptación de esta fase

1. Existe un repositorio local inicializado con README, `.gitignore` y `docs/plans/`.
2. Existen el plan maestro y los planes específicos en Markdown, en español, con alcance, objetivos, decisiones alternativas, fases, tareas, riesgos y criterios de verificación.
3. El plan maestro distingue hechos verificados, propuestas, supuestos y pendientes.
4. Se documentan los hallazgos clave del legado, incluidos los materiales del root y la variante `Main Console`, y las limitaciones del análisis.
5. No se ha añadido código de aplicación, base de datos, API ni interfaz funcional.
6. El documento de tesis se registra como disponible, con evidencia de su correspondencia con el repositorio legado y de sus fuentes LaTeX; no se inventan detalles ausentes.
7. La ampliación a TSK está recogida en el dominio, la persistencia, la interfaz, las pruebas y la arquitectura, no solo como una nota aspiracional.

## Criterios de aceptación para abrir la implementación (puerta M0)

- Las decisiones de marco, interfaz, motores de inferencia y persistencia están aprobadas o explícitamente sustituidas.
- El alcance funcional completo y las extensiones fuera de la versión 1.0 están congelados.
- Las preguntas bloqueantes de M0 están resueltas y las restantes son detalles no bloqueantes.
- El plan de validación está aprobado; los casos y tolerancias iniciales se cierran en M1 antes de implementar los motores.
- La política es no reutilizar código del legado y revisar la licencia de cada dato antes de incorporarlo.

## Trazabilidad de los requisitos del encargo

| Requisito del encargo | Dónde se cubre |
|---|---|
| Inspección del repositorio legado y sus dependencias | [01-auditoria-legado.md](./01-auditoria-legado.md) |
| Revisión de tesis y fuentes LaTeX del root | [01](./01-auditoria-legado.md), [06](./06-pruebas-verificacion-matematica.md) |
| Separación lógica difusa / UI y hallazgos de cálculo | [01](./01-auditoria-legado.md), [02](./02-dominio-motor-difuso.md) |
| Repositorio local y `docs/plans/` | Este repositorio |
| Plan principal y planes específicos | Este documento y el índice de `docs/plans/` |
| Dominio difuso Mamdani y TSK | [02](./02-dominio-motor-difuso.md) |
| Auditoría y verificación matemática | [01](./01-auditoria-legado.md), [06](./06-pruebas-verificacion-matematica.md) |
| Arquitectura backend, DRY, tipado y configuración | [03](./03-arquitectura-backend.md) |
| SQLite, esquema y migración | [04](./04-persistencia-sqlite.md) |
| UI/UX web y accesibilidad | [05](./05-ui-ux-web.md) |
| Dependencias, entorno, pruebas, linting y despliegue | [06](./06-pruebas-verificacion-matematica.md), [07](./07-infraestructura-despliegue-evolucion.md) |
| Migración/no migración y alcance del producto | Secciones anteriores y [04](./04-persistencia-sqlite.md) |
| Preguntas abiertas y tesis | Esta sección y [01](./01-auditoria-legado.md) |
