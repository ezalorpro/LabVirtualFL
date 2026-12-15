# 00 · Plan maestro

- **Estado:** propuesta para revisión (Fase 0)
- **Fecha de redacción:** 2026-12-15
- **Nombre de trabajo:** Laboratorio Virtual de Control con Lógica Difusa
- **Alcance de este documento:** visión, límites, decisiones propuestas, hoja de ruta y criterios de aceptación.
- **Planes derivados:** [01-auditoría](./01-auditoria-legado.md), [02-dominio y motor](./02-dominio-motor-difuso.md), [03-arquitectura](./03-arquitectura-backend.md), [04-persistencia](./04-persistencia-sqlite.md), [05-UI/UX](./05-ui-ux-web.md), [06-pruebas y verificación](./06-pruebas-verificacion-matematica.md), [07-infraestructura](./07-infraestructura-despliegue-evolucion.md).

## Resumen ejecutivo

El proyecto legado es una aplicación de escritorio para análisis de sistemas de control, sintonización PID, diseño de controladores difusos Mamdani y simulación en lazo cerrado. Fue desarrollada en 2020 con Python, NumPy/SciPy, PySide2 (Qt5) y copias vendorizadas de bibliotecas de control, gráficos y lógica difusa. Su tesis aporta el marco matemático, la descripción funcional y un conjunto de comparaciones con MATLAB y SciLab, pero el código mezcla interfaz, estado de Qt, cálculo y persistencia en archivos, no tiene pruebas de aplicación y no separa el motor difuso del programa de escritorio.

La reimaginación propuesta no es un port de Qt a web. Es un producto nuevo, centrado en el flujo **definir sistema difuso → probar inferencia → simular lazo cerrado → conservar y comparar resultados**, con un dominio de cálculo independiente, servicios de aplicación, SQLite inicialmente y una interfaz web accesible. El proyecto se ejecutará en fases: primero un corte vertical pequeño y verificable; después, la paridad funcional ampliada con el laboratorio clásico y los formatos heredados.

La tesis **sí estuvo disponible** para esta planificación: el PDF adjunto y `Archivos latex - tesis/principalTesis.pdf` del repositorio legado tienen el mismo SHA-256 (`4fc2e107...ffb7bb7`). No se ha inventado su contenido. La afirmación inicial de que estaba ausente se aclara en la sección de trazabilidad de fuentes.

## Hechos verificados que condicionan el plan

1. El repositorio legado se inspeccionó en el commit `ac286214f9a4b32298aa1caec808717f4b2d9a29` (2020-03-15). La carpeta `Main aplication` contiene 358 archivos `.py`; 338 pertenecen a bibliotecas vendorizadas (`controlmdf`, `skfuzzymdf`, `pyqtgraphmdf`) y los módulos propios principales son 14: `main.py`, cinco *handlers* y ocho módulos de rutinas.
2. La interfaz es Qt5 mediante **PySide2**, no PyQt5. `requirements.txt` fija `PySide2==5.13.0`, `networkx==2.3`, `scipy==1.3.1`, `parse==1.12.1`, y deja rangos abiertos para NumPy y Matplotlib. No declara versiones de NumPy/Matplotlib compatibles entre sí, ni `numba`, aunque los generadores de código lo usan. Hay binarios compilados para `cp37-win32` de Python 3.7.
3. La lógica no está separada de la interfaz: los *handlers* leen y escriben widgets de Qt y guardan estado en la ventana; `rutinas_fuzzy.py` importa PyQtGraph y contiene métodos que dibujan en la UI; `rutinas_simulacion.py` hereda de `QThread`. La consecuencia es que el cálculo no se puede probar ni reutilizar sin Qt.
4. El motor difuso propio es una capa de adaptación sobre una copia local de scikit-fuzzy 0.4.1: Mamdani, inferencia por mínimos/máximos, implicación por mínimo, agregación por máximo, variables discretizadas en 501 puntos y defuzzificación por área entre otros métodos. La tesis describe el centro de área como una suma discreta, mientras la biblioteca vendorizada lo calcula por integración trapezoidal sobre la malla; **son semánticas que deben distinguirse y validarse**, no asumir equivalencia.
5. La persistencia identificada es de controladores en archivos JSON propios y FIS; no se encontró una base de datos ni historial de simulaciones. Los resultados se mantienen en memoria y se grafican/exportan desde la interfaz.
6. Hay defectos observables en el código: `FuzzyController.cambiar_metodo()` escribe el método de defuzzificación sobre `fuzz_inputs[o]` en vez de `fuzz_outputs[o]`, aunque el *handler* actualiza la lista de salidas; varias rutas capturan excepciones sin diagnóstico y la simulación devuelve ceros si falla la inferencia. El análisis detallado está en [01-auditoria-legado.md](./01-auditoria-legado.md).
7. La tesis documenta diferencias no explicadas frente a MATLAB/SciLab en el PI difuso con retardo de 0,5 s y en otras configuraciones, y señala que el origen de al menos una discrepancia era desconocido. Además advierte que MATLAB produjo resultados erróneos en la defuzzificación SOM del segundo controlador de comparación. Por tanto, **ningún software externo aislado es un oráculo absoluto**.
8. La tesis y el repositorio incluyen material de comparación: tablas numéricas, archivos FIS, modelos Simulink, datos de MatLab/SciLab y resultados de simulación. Es un activo valioso para validación, pero debe seleccionarse, documentarse y tratarse como evidencia, no como verdad automática.

## Problema y propósito

El código original resolvió un problema real de laboratorio, pero su diseño dificulta mantenerlo, probar sus cálculos, ejecutarlo fuera del escritorio y evolucionar hacia una experiencia de aprendizaje más clara. El propósito de este proyecto es ofrecer un laboratorio web que haga explícito el modelo de control difuso, permita experimentar de forma reproducible y presente los resultados con trazabilidad suficiente para confiar en ellos.

## Objetivos

- Modelar y ejecutar sistemas de inferencia difusa Mamdani con semántica explícita, documentada y verificable.
- Permitir diseñar controladores, probar su inferencia y simular su comportamiento en lazo cerrado.
- Persistir proyectos, configuraciones y resultados de forma recuperable y auditable.
- Separar el dominio matemático de la API, la persistencia y la interfaz web.
- Ofrecer una experiencia orientada al aprendizaje y al análisis, no una réplica de las pestañas de Qt.
- Establecer un camino de evolución hacia multiusuario y otros motores de base de datos sin acoplar el dominio a SQLite.

### No objetivos de la Fase 0

- No implementar backend, motor, API, base de datos, interfaz ni código de aplicación.
- No portar la UI de Qt5 ni copiar literalmente el código legado.
- No prometer paridad exacta con MATLAB/SciLab antes de validar la semántica.
- No decidir un modelo de negocio, licencia o despliegue institucional sin el usuario.

## Alcance funcional por fases

La siguiente es una propuesta de alcance. `MVP` designa el primer corte vertical que un usuario puede completar de principio a fin; no incluye toda la paridad del legado.

### MVP propuesto (Fases 1–3)

- Aplicación local para un usuario, sin autenticación.
- Gestión de proyectos.
- Definición de una planta en función de transferencia, continua o discreta.
- Diseño de un sistema difuso Mamdani con variables de entrada/salida, funciones de membresía y reglas con conectores AND/OR, negación de antecedentes y pesos por consecuente.
- Conjunto mínimo de funciones de membresía: triangular, trapezoidal, gaussiana y sigmoide; se puede ampliar sin cambiar el núcleo.
- Inferencia con operadores configurados y explícitos; valores por defecto clásicos: mínimo/máximo, implicación mínimo, agregación máximo.
- Defuzzificación por centroide, bisector, media de máximos, primero a la izquierda y primero a la derecha.
- Prueba interactiva de inferencia con traza de activación de reglas.
- Simulación en lazo cerrado con PID clásico como línea base y un controlador difuso configurable de tipo PD.
- Planta continua sin retardo mediante integrador adaptativo de SciPy y planta discreta de paso fijo; retardo entero y saturación simples en el caso discreto.
- Resultados persistidos, gráfica de evolución temporal y exportación CSV/JSON.
- Estados de ejecución, errores explícitos, cancelación y recuperación tras reinicio.

### Fuera del MVP inicial

- Registro de usuarios, permisos, compartición y aulas.
- Análisis clásico (escalón, impulso, Bode, Nyquist, lugar de raíces, Nichols) y sintonización Ziegler-Nichols/Cohen-Coon.
- Esquemas híbridos completos, programador de ganancias, señales de referencia avanzadas y biblioteca exhaustiva de esquemas legados.
- Importación/exportación FIS y de archivos JSON del legado.
- Retardos continuos, sistemas con representación de estado, discretización avanzada y filtros de derivada como bloques de usuario.
- Takagi-Sugeno, Tsukamoto, Larsen y control difuso adaptativo.
- Consola Python, SCADA o comunicación con equipos.
- Multiusuario en servidor o migración a PostgreSQL.

La ampliación hacia los puntos anteriores se planifica en la Fase 4 y siguientes, después de estabilizar el motor y el flujo principal.

## Decisiones que deben confirmarse

Las tecnologías no se eligen por inercia. Cada recomendación tiene alternativa, contrapartida y responsable de confirmación pendiente. Las decisiones se desarrollan en los planes específicos y deben quedar registradas como ADR cuando se aprueben.

| Tema | Opciones evaluadas | Recomendación (por confirmar) | Motivo principal | Plan |
|---|---|---|---|---|
| Marco web | FastAPI; Django; Flask | **FastAPI + Pydantic** | API explícita, validación tipada, buen encaje con cálculo Python y trabajos en segundo plano | [03](./03-arquitectura-backend.md) |
| Enfoque de interfaz web | SPA React/TypeScript; plantillas con HTMX; Next.js | **React + TypeScript + Vite** | Editores interactivos, reglas y gráficas; separación clara de la API | [05](./05-ui-ux-web.md) |
| Motor difuso | scikit-fuzzy; motor propio; servicio externo | **Motor propio tipado, con scikit-fuzzy solo como oráculo de pruebas** | Control de semántica, rendimiento en simulación y ausencia de dependencia de una copia vendorizada | [02](./02-dominio-motor-difuso.md) |
| Sistemas lineales | python-control; SciPy.signal; implementación propia | **python-control detrás de un adaptador, SciPy para EDO** | Evita reimplementar conversiones y análisis de control; mantiene el dominio aislado | [02](./02-dominio-motor-difuso.md) |
| Persistencia | SQLite + SQLAlchemy/Alembic; SQLite crudo; PostgreSQL desde el inicio | **SQLite + SQLAlchemy 2 + Alembic** | Cumple el requisito inicial y prepara migración sin acoplar el dominio | [04](./04-persistencia-sqlite.md) |
| Ejecución de simulaciones | hilo de la API; proceso trabajador con cola en SQLite; Celery/Redis | **Proceso trabajador separado y cola persistida en SQLite para el MVP** | Aísla CPU, sobrevive reinicios y evita infraestructura extra | [03](./03-arquitectura-backend.md) |
| Pruebas | unittest; pytest; pruebas manuales | **pytest + Hypothesis + Playwright** | Cobertura unitaria, propiedades numéricas e integración de UI | [06](./06-pruebas-verificacion-matematica.md) |
| Entorno y dependencias | pip/venv; Poetry; uv | **uv + pyproject.toml** para Python; pnpm para frontend | Resolución reproducible y rapidez; alternativa: Poetry si el equipo lo prefiere | [07](./07-infraestructura-despliegue-evolucion.md) |

### Decisiones semánticas que no deben quedar implícitas

- Los operadores de conjunción, disyunción, implicación y agregación serán configuración explícita del sistema difuso, no valores ocultos de una biblioteca.
- La resolución de la malla de evaluación y el método de defuzzificación forman parte de la configuración persistida y del registro de la simulación.
- Un error de inferencia no puede convertirse en una salida cero. Si no se activa ninguna regla, el resultado debe ser una condición de error definida o una respuesta explícita del dominio, acordada con el usuario.
- El recorte de entradas fuera del universo de discurso no se hará de forma silenciosa en el dominio. Se representará como una política configurable y visible.
- La compatibilidad con el legado se declarará por características y casos de prueba, no por parecido visual.

## Arquitectura objetivo

```mermaid
flowchart LR
    Browser["Navegador"] -->|HTTP/JSON| API["API web (FastAPI)"]
    API --> APP["Servicios de aplicación"]
    API --> DB[("SQLite")]
    APP --> DB
    API --> JOBS[("Cola de simulaciones en SQLite")]
    JOBS --> WORKER["Proceso trabajador"]
    WORKER --> ENGINE["Dominio: motor difuso y simulación"]
    WORKER --> DB
    WORKER --> ART[("Artefactos de resultados")]
    API -->|descarga| ART
```

La regla de dependencia es unidireccional: la interfaz web no contiene matemáticas; la API no implementa inferencia; el dominio no conoce FastAPI, SQLAlchemy, archivos ni Qt; la persistencia adapta el dominio a SQLite. El detalle está en [03-arquitectura-backend.md](./03-arquitectura-backend.md).

El flujo principal será: proyecto → planta y controlador → prueba de inferencia → configuración de simulación → trabajo en segundo plano → resultado persistido → inspección y exportación. La interfaz no será una traducción de las pestañas `Análisis`, `Entonación`, `Diseño difuso` y `Simulación` de Qt: se organiza como un espacio de trabajo de proyectos con un flujo guiado y vistas transversales ([05-ui-ux-web.md](./05-ui-ux-web.md)).

## Hoja de ruta

Las fases son secuenciales en sus puertas de salida, pero algunas tareas de documentación y validación pueden solaparse. No se fijan fechas en esta fase.

| Fase | Resultado esperado | Tareas principales | Criterio de salida |
|---|---|---|---|
| 0. Planificación | Decisiones y alcance discutibles | Auditar legado; revisar tesis; cerrar preguntas de producto; aprobar pila tecnológica y plan | Plan maestro aprobado; decisiones críticas registradas |
| 1. Núcleo verificable | Motor difuso y casos de prueba sin UI | Definir vocabulario; implementar funciones de membresía, operadores, inferencia y defuzzificación; construir oráculos y casos numéricos | Casos analíticos y comparativos aprobados; sin dependencias de interfaz |
| 2. Corte vertical | Un usuario completa el flujo mínimo | Persistencia SQLite; API; trabajador; simulador de planta TF y controlador difuso PD; UI de proyecto, diseño, prueba y resultado | Una simulación se crea, ejecuta, guarda, recupera y exporta de punta a punta |
| 3. Endurecimiento | MVP utilizable con calidad | Accesibilidad, manejo de errores, cancelación, reintentos, copias de seguridad, E2E, documentación de uso, empaquetado local | Pruebas de aceptación del MVP; revisión de UX y seguridad; instalación reproducible |
| 4. Paridad ampliada | Recupera capacidades del legado | Análisis clásico, sintonización, más esquemas, FIS, SS, retardos continuos, filtros y medición comparativa | Matriz de paridad con Decisiones de producto y pruebas de regresión |
| 5. Evolución | Operación multiusuario y escala | Autenticación, roles, PostgreSQL, almacenamiento de objetos, colas externas, CI/CD maduro | Migración ensayada; operación monitoreada; deuda técnica controlada |

### Hitos y entregables

1. **M0 — Plan aprobado:** este conjunto de documentos revisado y las decisiones marcadas como pendientes resueltas o aceptadas como supuestos.
2. **M1 — Contrato del motor:** interfaces, semántica, tolerancias y casos de aceptación de inferencia.
3. **M2 — Corte vertical web:** primer recorrido completo con persistencia real.
4. **M3 — MVP:** accesibilidad, calidad y empaquetado; sin funcionalidades fuera del alcance declarado.
5. **M4 — Paridad controlada:** capacidades adicionales con evidencia de validación caso por caso.

## Tareas inmediatas posteriores a la aprobación

- Confirmar alcance del MVP y responder las preguntas abiertas de este documento.
- Convertir las recomendaciones del plan en ADR aprobadas, con fecha y responsable.
- Preparar el corpus mínimo de validación a partir de la tesis y de `comparisonFiles`, sin copiar el repositorio completo.
- Definir los contratos de dominio antes de escribir la primera ruta HTTP o la primera tabla.
- Crear un caso de simulación de referencia con solución analítica o numérica independiente.
- Acordar una política de licencias para cualquier reutilización de datos o código heredado.

## Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El motor nuevo se desvía en semántica del legado sin explicación | Resultados incomparables y pérdida de confianza | Contrato matemático explícito; oráculos independientes; casos de convergencia; no usar el código legado como única verdad |
| Se heredan defectos silenciosos del legado | Salidas erróneas presentadas como válidas | Prohibir excepciones silenciosas; registrar todas las decisiones numéricas; pruebas de regresión de defectos conocidos |
| La paridad con MATLAB/SciLab se convierte en un objetivo inalcanzable | Bloqueo del proyecto | Definir matriz de compatibilidad por función; distinguir error de implementación de diferencia de herramienta |
| La interfaz de edición de reglas y funciones es demasiado compleja | Baja adopción; errores del usuario | Prototipos con usuarios; formularios numéricos accesibles; validación inmediata; vistas guiadas; no exigir arrastrar el ratón |
| SQLite se satura con múltiples escrituras o resultados grandes | Bloqueos y pérdida de rendimiento | Transacciones cortas; WAL; trabajos fuera de transacción; resultados como artefactos; límites y medición |
| El proyecto crece hacia un clon de MATLAB | Retraso y deuda de alcance | MVP cerrado; fases con puertas; lista de no objetivos; revisar alcance en cada hito |
| Reutilización no permitida por licencias | Riesgo legal | Inventario de licencias; no copiar código vendorizado; documentar procedencia de datos de prueba |
| Falta de decisiones sobre usuarios y despliegue | Rediseño tardío de autenticación y datos | Diseño que permita añadir propietario; autenticación diferida explícitamente; revisar antes del hito 5 |
| Rendimiento insuficiente en barrido de reglas o simulación | Mala experiencia | Vectorización; presupuesto de rendimiento; medición temprana; motor puro testeable |

## Preguntas abiertas y supuestos

### Preguntas que deben responderse antes de implementar el MVP

1. ¿El MVP conserva solo el núcleo difuso o debe incluir desde el inicio el análisis clásico y la sintonización de la tesis? La propuesta es dejar estos últimos para la Fase 4.
2. ¿El producto será una herramienta local para un estudiante, una instalación docente con varios usuarios o un servicio institucional? La propuesta asume local y un usuario en el MVP, con un diseño que permita añadir propietario.
3. ¿Se necesita importar controladores JSON/FIS del legado? Si la respuesta es sí, ¿qué formatos y con qué tolerancia a pérdidas?
4. ¿Qué grado de compatibilidad con scikit-fuzzy 0.4.1 se exige? La propuesta es coincidir en el subconjunto documentado, no en detalles internos no especificados.
5. ¿Se acepta que los retardos continuos queden fuera del MVP? La propuesta es sí, mostrando la limitación en la interfaz y ofreciendo retardo discreto entero.
6. ¿Cuáles son los límites prácticos de variables, etiquetas, reglas, duración y tamaño de resultados?
7. ¿Debe haber cuentas de usuario y compartición en una fase posterior? ¿Qué normativa de privacidad aplica?
8. ¿Se soportarán varios idiomas o el producto será solo en español?
9. ¿Qué licencia tendrá el nuevo proyecto y quién conserva la titularidad del legado?
10. ¿Cuál será la plataforma de alojamiento, el navegador objetivo y el mecanismo de respaldo?

### Supuestos de trabajo

- **Supuesto:** el público inicial son estudiantes y profesionales de ingeniería de control que conocen el concepto de conjunto difuso y necesitan una herramienta más clara que el escritorio original.
- **Supuesto:** el proyecto no debe comunicarse con hardware externo ni SCADA en el horizonte del MVP.
- **Supuesto:** los datos experimentales del legado pueden usarse como datos de prueba de validación, pero no se copiarán masivamente en el nuevo repositorio.
- **Supuesto:** el despliegue inicial puede ser local y un solo proceso de API plus un trabajador.
- **Supuesto:** se prefiere una solución explícita y verificable a una compatibilidad aparente con bibliotecas cuya versión haya cambiado de comportamiento.

## Criterios de aceptación de esta fase

1. Existe un repositorio local inicializado con README, `.gitignore` y `docs/plans/`.
2. Existen el plan maestro y los planes específicos en Markdown, en español, con alcance, objetivos, decisiones alternativas, fases, tareas, riesgos y criterios de verificación.
3. El plan maestro distingue hechos verificados, propuestas, supuestos y pendientes.
4. Se documentan los hallazgos clave del legado y las limitaciones de este análisis.
5. No se ha añadido código de aplicación, base de datos, API ni interfaz funcional.
6. El documento de tesis se registra como disponible, con evidencia de su correspondencia con el repo legado; no se inventan detalles ausentes.

## Criterios de aceptación para abrir la implementación (puerta M0)

- Las decisiones de marco web, interfaz, motor y persistencia están aprobadas o explícitamente sustituidas.
- El alcance del MVP y los no objetivos están congelados.
- Las preguntas 1–6 de la sección anterior tienen respuesta o un supuesto aceptado.
- Los casos de validación inicial y sus tolerancias están acordados.
- Se conoce la política de licencias y la procedencia de los datos de prueba.

## Trazabilidad de los requisitos del encargo

| Requisito del encargo | Dónde se cubre |
|---|---|
| Inspección del repositorio legado y sus dependencias | [01-auditoria-legado.md](./01-auditoria-legado.md) |
| Separación lógica difusa / UI y hallazgos de cálculo | [01](./01-auditoria-legado.md), [02](./02-dominio-motor-difuso.md) |
| Repositorio local y `docs/plans/` | Este repositorio |
| Plan principal y planes específicos | Este documento y el índice de `docs/plans/` |
| Dominio difuso e inferencia | [02](./02-dominio-motor-difuso.md) |
| Auditoría y verificación matemática | [01](./01-auditoria-legado.md), [06](./06-pruebas-verificacion-matematica.md) |
| Arquitectura backend, DRY, tipado y configuración | [03](./03-arquitectura-backend.md) |
| SQLite, esquema y migración | [04](./04-persistencia-sqlite.md) |
| UI/UX web y accesibilidad | [05](./05-ui-ux-web.md) |
| Dependencias, entorno, pruebas, linting y despliegue | [06](./06-pruebas-verificacion-matematica.md), [07](./07-infraestructura-despliegue-evolucion.md) |
| Migración/no migración y MVP por fases | Secciones anteriores y [04](./04-persistencia-sqlite.md) |
| Preguntas abiertas y tesis ausente | Esta sección y [01](./01-auditoria-legado.md) |
