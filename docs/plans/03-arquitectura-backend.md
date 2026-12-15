# 03 · Arquitectura del backend

- **Estado:** aprobado en Fase 0 (M0); dominio de control y simulación implementado en la Fase 1, API, trabajador y capas de aplicación/persistencia en la Fase 2, y dominio/servicio/endpoints de análisis clásico en el primer corte de la Fase 3 (ver [docs/fase1-simulacion.md](../fase1-simulacion.md), [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md) y [docs/fase3-analisis-clasico.md](../fase3-analisis-clasico.md))
- **Fecha:** 2026-12-15
- **Actualización:** 2026-12-15, entorno contenedor aprobado en [ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md)
- **Documentos relacionados:** [02-dominio](./02-dominio-motor-difuso.md), [04-persistencia](./04-persistencia-sqlite.md), [06-pruebas](./06-pruebas-verificacion-matematica.md)

## Alcance

Define la arquitectura objetivo para el cálculo, los servicios de aplicación, la API web, la ejecución de simulaciones y la separación respecto de la persistencia y la interfaz. No prescribe todavía nombres de todos los endpoints ni clases concretas; esas decisiones se concretarán durante la implementación.

## Objetivos

- Hacer que el dominio difuso y el simulador sean independientes de FastAPI, SQLAlchemy, Qt y del sistema de archivos.
- Soportar Mamdani y TSK detrás de un contrato común sin convertir un tipo de inferencia en un caso especial del otro.
- Evitar la duplicación de reglas de negocio entre *handlers*, motor, base de datos y frontend.
- Ejecutar simulaciones costosas sin bloquear la interfaz y sin perder trabajo ante un reinicio.
- Tener un único camino de validación y de manejo de errores.
- Preparar el cambio de SQLite a otro motor y de un solo usuario a varios sin reescribir el dominio.
- Mantener la configuración fuera del código y de rutas personales.

## Principios rectores

1. **Dependencia unidireccional.** La dependencia apunta hacia el dominio: infraestructura/API → aplicación → dominio. El dominio no importa capas superiores. La UI no importa módulos del motor.
2. **Un solo dueño del comportamiento.** Las reglas de validación e inferencia viven en el dominio; API, UI y persistencia las invocan, no las reimplementan.
3. **Explícito antes que mágico.** Operadores, resolución, tolerancias, rutas de datos y versión del motor se registran; no se confía en valores por defecto ocultos.
4. **Simplicidad suficiente.** Se usan interfaces en los bordes necesarios (persistencia, ejecución, almacenamiento), no una abstracción por clase ni una arquitectura de microservicios.
5. **Los trabajos no bloquean.** Las peticiones HTTP no ejecutan simulaciones largas. El procesamiento se hace en un trabajador.
6. **Reproducibilidad.** Cada ejecución conserva la configuración resuelta que se usó, no solo referencias mutables a configuraciones que podrían cambiar después.
7. **Errores observables.** Un fallo de cálculo no se traduce en una salida plausible ni en un código genérico.

## Decisiones aprobadas

| Decisión | Alternativas | Decisión aprobada | Contrapartida |
|---|---|---|---|
| Estilo de backend | Microservicios; monolito modular; proceso único con lógica mezclada | Monolito modular con API y trabajador separados | Menos operación que microservicios y más aislamiento que un proceso único; exige disciplina de límites |
| Marco HTTP | FastAPI; Django; Flask | FastAPI | API tipada y documentación automática; menos baterías integradas que Django |
| Ejecución de simulación | En la petición; hilo; trabajador con cola persistente | Trabajador separado con cola en SQLite | Recuperación y no bloqueo; hay que gestionar latidos y trabajos huérfanos |
| Contrato de API | Acoplado a la base de datos; recursos orientados a casos de uso | REST versionado con esquemas separados del dominio | Más trabajo de mapeo; evita exponer tablas y permite evolucionar |
| Validación | Solo cliente; duplicada manualmente; dominio autoritativo | Validación de formato en bordes y de dominio en servidor | Más capas de mensajes; una única fuente de verdad |
| Trabajo largo | Ejecutarlo síncrono; streaming de progreso en la petición; cola | Cola con estados y consulta posterior | Simplicidad de peticiones cortas; requiere una máquina de estados |
| Motores de inferencia | Un motor Mamdani adaptado; dos motores con contratos separados | Dos implementaciones detrás de un contrato común de evaluación | Más código de dominio; evita mezclar la defuzzificación con el promedio ponderado de TSK |
| Consola de código | En el proceso de la API; servicio aislado; excluirla | **Excluida completamente; no se implementa** | Elimina la ejecución remota de código y su superficie de seguridad |
| Entorno de desarrollo y ejecución | Herramientas en el host; contenedores opcionales; contenedores desde el inicio | **Docker o Podman + Compose desde la Fase 1** | El host solo necesita Git y el motor; Python, Node y las herramientas viven en las imágenes |

## Vista de componentes

```mermaid
flowchart TB
    subgraph Cliente
        UI["Frontend web React/TypeScript"]
    end

    subgraph Proceso_API["Proceso API"]
        ROUTES["Rutas HTTP y validación de transporte"]
        APPSVC["Servicios de aplicación"]
        REPO["Repositorios / unidad de trabajo"]
        ARTAPI["Servicio de lectura de artefactos"]
    end

    subgraph Proceso_trabajador["Proceso trabajador"]
        QUEUE["Reclamo de trabajos (simulaciones en cola)"]
        RUNNER["Orquestador de ejecución"]
        DOMAIN["Dominio: motores Mamdani/TSK y simulador"]
        ARTSTORE["Almacén de artefactos"]
    end

    DB[("SQLite")]
    FILES[("Directorio de resultados")]
    WEBCTRL["Control de sistemas lineales<br/>python-control / SciPy"]

    UI -->|REST/JSON| ROUTES
    ROUTES --> APPSVC
    APPSVC --> REPO
    APPSVC --> DB
    APPSVC --> QUEUE
    QUEUE --> DB
    ROUTES --> ARTAPI
    ARTAPI --> FILES
    QUEUE --> RUNNER
    RUNNER --> DB
    RUNNER --> DOMAIN
    DOMAIN --> WEBCTRL
    RUNNER --> ARTSTORE
    ARTSTORE --> FILES
```

La API y el trabajador pueden ser procesos distintos del mismo proyecto Python con el mismo paquete de dominio, ejecutados como servicios separados del mismo entorno contenedor. No se propone un bus de mensajes ni microservicios en la versión 1.0. La cola persistente se apoya en los registros de simulación con estado y sus campos de reclamación; no se duplica en una tabla de trabajos independiente. Si el volumen o la concurrencia crecen, se sustituye por un broker sin cambiar el dominio ([04](./04-persistencia-sqlite.md)).

## Estructura propuesta del repositorio

```text
compose.yaml          # API, trabajador y frontend; SQLite/artefactos en volumen
backend/
  Dockerfile          # imagen de desarrollo/ejecución del backend
  pyproject.toml
  src/labvirtual/
    domain/
      fuzzy/          # variables, términos, reglas, Mamdani, TSK y defuzzificación
      control/        # plantas, bloques, lazos, controladores
      simulation/     # escenario, resultados, errores, métricas
    application/
      projects.py
      fuzzy_design.py
      simulations.py
      artifacts.py
    infrastructure/
      persistence/    # SQLAlchemy, repositorios, migraciones
      jobs/           # cola SQLite, reclamación, latidos
      artifacts/      # escritura/lectura de NPZ, CSV, JSON
      control/        # adaptador python-control/SciPy
    api/              # rutas, esquemas Pydantic, errores HTTP
    trabajador/       # arranque del consumidor de trabajos
  tests/
frontend/
  Dockerfile          # build y servidor de desarrollo del frontend
  src/
  package.json
docs/
  adr/
  plans/
```

La estructura exacta puede ajustarse. Lo que no debe perderse es la dirección de dependencias: `domain` no conoce las demás capas y `application` no conoce FastAPI ni SQLAlchemy. Si se adopta una arquitectura más simple con menos carpetas, la regla se mantiene.

### Entorno contenedor

El desarrollo y la ejecución se montan con Docker o Podman y Compose desde la Fase 1 ([ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md)):

- Servicios API, trabajador y frontend; SQLite y artefactos en un volumen persistente.
- El backend y el frontend fijan sus herramientas y dependencias en las imágenes; no se instalan Python, `uv`, Node ni `pnpm` en el host.
- Se usan `compose.yaml` y `Dockerfile` estándar, sin funciones exclusivas de un motor, para que funcionen con Docker o Podman.
- El código fuente se monta para desarrollo; las dependencias y cachés se manejan dentro del contenedor.
- El motor de contenedores y su versión se registran en el handoff de cada sesión.
- No se monta el socket del motor dentro de los contenedores ni se ejecutan como privilegiados.

La contenedorización es un mecanismo de entorno y operación; no convierte el monolito modular en microservicios ni modifica la dirección de dependencias del dominio.

## Capa de dominio

### Motor difuso

Contiene los tipos y operaciones de [02-dominio-motor-difuso.md](./02-dominio-motor-difuso.md). Su interfaz conceptual es:

- Validar un sistema difuso —Mamdani o TSK— y devolver errores estructurados.
- Evaluar una entrada nítida y devolver una o más salidas con la semántica del tipo de inferencia.
- Evaluar opcionalmente con traza.
- Exponer la versión de semántica implementada para cada tipo.

Se contemplan dos implementaciones de inferencia —Mamdani y TSK— detrás de un contrato de evaluación común. El contrato no obliga a compartir la representación del consecuente ni la forma de obtener la salida. La simulación solo necesita un bloque que reciba entradas y devuelva salidas; no debe preguntar si el bloque es Mamdani o TSK para operar.

No debe contener:

- Objetos de base de datos.
- Esquemas de petición HTTP.
- Llamadas a archivos o a reloj.
- Dependencias de dibujo.
- Acceso a variables globales o a la ventana.

### Simulación

Contiene el modelo de planta, escenario, lazo de control, estado y el contrato de integración. Debe separar:

- La definición de la planta (representación lineal y dominio temporal).
- La composición del controlador.
- El escenario (referencia, horizonte, paso, condiciones iniciales, bloques).
- El solucionador y sus tolerancias.
- El resultado (series temporales, estado final, métricas, diagnósticos).

El solucionador se invoca detrás de un adaptador. La versión 1.0 incluye integración continua basada en SciPy y simulación discreta de paso fijo. El lazo de control no debe estar implementado nueve veces, una por nombre de esquema; cada composición usa los mismos bloques.

### Reglas de pureza

- El dominio recibe valores y devuelve valores o errores.
- No modifica objetos de entrada.
- No usa el reloj del sistema para cálculos; si necesita tiempo, lo recibe.
- No lee variables de entorno.
- No escribe en disco.
- Las operaciones numéricas usan `float64` y entradas explícitamente convertidas.

Estas reglas permiten probar el dominio con casos unitarios y de propiedad sin levantar la aplicación.

## Capa de aplicación

Los servicios de aplicación orquestan casos de uso, transacciones y puertos. Se proponen los siguientes ámbitos, no necesariamente una clase por archivo:

- **Proyectos:** alta, consulta, edición, archivo y listado.
- **Plantas:** guardar y validar representaciones lineales.
- **Diseño difuso:** validar y guardar sistemas Mamdani/TSK, listar plantillas, importar y exportar con reporte de pérdidas.
- **Simulaciones:** crear un trabajo con un escenario validado, consultar estado, solicitar cancelación y recuperar resultados.
- **Ejecución:** reclamar un trabajo, resolver la configuración, ejecutar y persistir.
- **Artefactos:** guardar, verificar y servir resultados con control de acceso en el futuro.

La capa de aplicación no calcula inferencias ni integrales. Prepara datos, coordina puertos y aplica transacciones. En particular:

- La API no reconstruye un controlador paso a paso; pide al dominio que valide el agregado.
- El trabajador no accede directamente a los widgets ni a peticiones; usa los repositorios.
- Una simulación se encola con una instantánea validada, no con una referencia a un controlador que podría cambiar mientras espera.

## API web

### Estilo

- REST/JSON, versionada bajo `/api/v1`.
- Recursos orientados a proyectos, plantas, controladores, sistemas difusos, simulaciones y resultados.
- OpenAPI como contrato generado desde el backend; el frontend consume tipos generados para evitar divergencias.
- Las operaciones largas responden `202 Accepted` con un identificador de trabajo; el cliente consulta el estado.
- Los errores siguen una estructura común compatible con Problem Details: tipo/código estable, título, detalle, ruta/campo y metadatos de contexto. No se devuelven trazas internas al usuario.
- La paginación se define desde el inicio para listados que puedan crecer.

### Límites de la API

La API puede cargar datos del sistema difuso, la planta y el escenario; no contiene constantes de operadores ni fórmulas. La validación de formato (JSON, tipos, rangos básicos) puede hacerse en el borde, pero la validación de dominio se llama siempre en servidor y es la autoritativa.

### Endpoints conceptuales (no definitivos)

- `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}`.
- `GET/POST /projects/{id}/plants`.
- `GET/POST /projects/{id}/controllers`.
- `GET/POST /projects/{id}/fuzzy-systems` y recursos para variables, términos y reglas.
- `POST /fuzzy-systems/{id}/evaluate`: evaluación puntual para la UI, sin persistir una simulación.
- `POST /projects/{id}/simulations`: crea un trabajo.
- `GET /simulations/{id}`: estado y resumen.
- `GET /simulations/{id}/result`: metadatos y series.
- `POST /simulations/{id}/cancel`.
- `GET /simulations/{id}/artifacts/{artifact}` o una ruta equivalente: descarga controlada.

No se propone implementar todos estos recursos en el primer hito. El orden inicial de avance es proyecto → planta/controlador → sistema difuso → simulación → resultado; el alcance final incluye el resto.

## Ejecución de simulaciones

### Máquina de estados

Un trabajo propuesto atraviesa:

`queued → running → succeeded | failed | cancelled`

Con reglas:

- `queued` se crea en la misma transacción que valida el escenario.
- El trabajador reclama con una transacción y un identificador de propietario; no puede reclamar dos veces el mismo trabajo.
- `running` registra inicio, progreso opcional y latido.
- Un trabajo cuyo latido caduca puede recuperarse si la ejecución es idempotente; el resultado anterior se descarta o se marca.
- La cancelación se solicita en la base de datos y se comprueba en puntos seguros del cálculo.
- `failed` conserva un error tipificado y un mensaje útil; no se guarda una salida parcial como si fuera completa.
- `succeeded` solo se marca después de escribir y verificar los artefactos y el resumen.

### Por qué un proceso trabajador

| Alternativa | Ventaja | Coste/riesgo | Decisión |
|---|---|---|---|
| Simulación en la petición HTTP | Simple | Bloquea, consume un proceso web y se pierde al cortar la conexión | Rechazada |
| Hilo dentro de la API | Menos procesos | No sobrevive reinicios, compite por el GIL, difícil de cancelar | No recomendada |
| Proceso trabajador con cola en SQLite | Persistencia y aislamiento sin infraestructura extra | Requiere implementar reclamación, latidos y recuperación | **Recomendada para la base del producto** |
| Celery/Redis u otro broker | Escala y madurez operativa | Más servicios que administrar; no se necesita con un solo servidor | Diferida |

La primera entrega puede ejecutar un solo trabajador. La cola no es un contrato de dominio; es un adaptador.

### Recursos y aislamiento

- El cálculo no se hace dentro de una transacción de base de datos.
- El trabajador lee la configuración resuelta, libera conexiones y ejecuta.
- La escritura de artefactos es atómica: escribir temporal, verificar y renombrar.
- Se definen límites de tiempo, número de pasos y tamaño de resultado; superarlos produce un error de recurso, no un bloqueo indefinido.
- El progreso no se guarda en cada iteración si encarece el cálculo; se acota su frecuencia.

## Configuración y secretos

- Configuración de entorno validada al arrancar (rutas de datos, límites, nivel de registro, URL del frontend, opciones de trabajador).
- `.env.example` documenta variables; `.env` real no se versiona.
- No se incluyen rutas de usuario ni credenciales en el código.
- Los valores por defecto son seguros y explícitos.
- Las versiones de motor, esquema de datos y dependencias numéricas quedan registradas en la ejecución.

## Manejo de errores

Se propone una jerarquía de errores distinta para:

- **Validación:** datos incompletos, referencias rotas, rangos inválidos.
- **Evaluación:** sin reglas activadas, entrada fuera de rango, área nula.
- **Simulación:** solucionador no convergió, paso inválido, límite de tiempo, configuración no soportada.
- **Recurso:** artefacto faltante, disco lleno, trabajo cancelado.
- **Infraestructura:** base de datos no disponible, escritura fallida.

Los errores de dominio no conocen HTTP. La API los traduce a códigos y estados; el trabajador los persiste con un código estable y un mensaje. En ningún caso se usa un `except` vacío ni un valor cero como valor de respaldo no declarado.

## Tipado, validación y DRY

- El dominio usa anotaciones de tipos y tipos de resultado/error propios.
- Los esquemas Pydantic viven en la API y no se trasladan al dominio.
- El frontend valida para dar retroalimentación rápida, pero el servidor valida siempre.
- La validación de un sistema difuso se expresa una vez y se comparte entre la prueba de inferencia y la simulación.
- La generación de tipos de API evita mantener a mano dos descripciones del mismo contrato.
- Se comprueba la dirección de dependencias con una regla de importación o una prueba de arquitectura.
- DRY se aplica a reglas y cálculos, no a forzar abstracciones prematuras.

## Seguridad y privacidad

En modo local monousuario, sin autenticación:

- La API se escucha por defecto solo en la interfaz local, salvo configuración explícita.
- No se acepta ejecución de código Python proporcionado por el usuario. La consola Jupyter y los prototipos de `Main Console` están excluidos del producto por [ADR 0002](../adr/0002-excluir-consola-jupyter.md).
- Las rutas de archivos no se construyen con entrada sin validar.
- CORS se limita al origen de desarrollo o al frontend configurado.
- Los registros no incluyen secretos ni contenido completo de archivos.

Antes de habilitar multiusuario:

- Autenticación y autorización por proyecto.
- Protección de sesiones o tokens.
- Validación de tamaño y tipo de archivos importados.
- Cuotas y aislamiento de trabajos por usuario.
- Revisión de acceso a artefactos.

## Observabilidad

- Registros estructurados con identificador de correlación, identificador de trabajo y versión del motor.
- Errores de inferencia con contexto suficiente para reproducir (sin volcar datos sensibles).
- Medición de duración de trabajos, pasos, uso de memoria y tamaño de artefactos.
- Versión de configuración y esquema consultable desde la aplicación.
- En fases posteriores, métricas y alertas operativas.

## Alternativas de marco web

| Opción | Ventajas | Inconvenientes | Recomendación |
|---|---|---|---|
| **FastAPI** | Tipado, OpenAPI, buena integración con Python científico, dependencias explícitas, trabajadores sencillos | Menos baterías incluidas que Django; hay que componer autenticación/ORM | **Recomendada para la base del producto** |
| Django | ORM, admin, autenticación y migraciones integradas | Más peso para una API centrada en cálculo; el admin no resuelve el editor difuso | Alternativa si el producto se vuelve una aplicación institucional con muchas funciones administrativas |
| Flask | Mínimo y conocido | Más decisiones manuales de validación, documentación y estructura | No recomendada como base principal |

La recomendación es técnica y reversible: el dominio no depende de FastAPI. Si se confirma un requisito fuerte de administración de usuarios, Django puede reabrirse como decisión.

## Hitos y fases

1. **Contrato de dominio:** interfaces de Mamdani, TSK y simulación aprobadas; errores definidos.
2. **Servicios de aplicación:** casos de uso con repositorios en memoria para pruebas.
3. **Persistencia e API:** SQLite y endpoints base; validación autoritativa.
4. **Trabajador:** cola persistente, ejecución, artefactos, cancelación y recuperación.
5. **Integración web:** frontend consume los mismos servicios y tipos.
6. **Cobertura funcional:** análisis clásico, sintonización, todos los esquemas, TSK, FIS/JSON, ejemplos y comparación.
7. **Versión 1.0:** accesibilidad, seguridad, límites, rendimiento, copias de seguridad, empaquetado y pruebas de concurrencia.

## Tareas accionables

- Escribir la regla de dependencias y comprobarla en CI o con una prueba de importaciones.
- Definir los puertos de repositorio, almacenamiento y ejecución antes de elegir implementaciones concretas.
- Separar los contratos de Mamdani y TSK y verificar que la simulación los consume por una interfaz común.
- Diseñar los errores de dominio y su traducción a la API.
- Especificar el contrato de un trabajo y su instantánea de configuración.
- Prototipar el ciclo de vida de un trabajo con un caso trivial, incluido reinicio y cancelación.
- Definir el esquema OpenAPI inicial y generar el cliente tipado del frontend.
- Establecer límites de recursos y política de reintentos.
- Implementar una única composición de simulación reutilizable, no un bucle nuevo por cada nombre de esquema.
- Revisar que ningún módulo de dominio importe infraestructura.
- Documentar el procedimiento de arranque local y la configuración.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Sobreingeniería de capas para el producto | Interfaces solo en bordes reales; evitar patrones ceremoniales |
| Trabajos perdidos o duplicados al reiniciar | Reclamación transaccional, latidos, estados idempotentes y pruebas de fallo |
| Acoplamiento oculto entre API y dominio por esquemas | Esquemas Pydantic solo en el borde; dominio independiente |
| Base de datos bloqueada por trabajos largos | No mantener transacciones durante el cálculo; WAL y transacciones cortas |
| Divergencia de contratos frontend/backend | OpenAPI y generación de tipos |
| Demasiadas abstracciones para soportar SQLite y PostgreSQL a la vez | SQLAlchemy estándar; evitar SQL específico; migrar solo cuando se necesite |
| Simulaciones no reproducibles | Instantánea de configuración y versión de motor |
| Errores del usuario mal comunicados | Códigos estables y mensajes orientados a la causa y a la acción |
| Dependencia accidental de Docker o Podman | Usar solo funciones comunes de Compose e imágenes OCI; registrar el motor usado y probar el otro en hitos cuando esté disponible |
| Permisos de volúmenes distintos entre motores | Documentar UID/usuario de ejecución y usar rutas relativas configurables; probar escritura de SQLite y artefactos |

## Criterios de verificación y aceptación

- La dirección de dependencias se cumple y puede comprobarse automáticamente.
- El motor difuso se prueba sin API, sin base de datos y sin interfaz.
- Mamdani y TSK se ejecutan como bloques intercambiables en la misma simulación sin ramas acopladas a la API.
- Una petición de simulación devuelve un trabajo aceptado y nunca ejecuta el cálculo largo en el manejador HTTP.
- Un trabajo sobrevive a un reinicio del proceso y puede recuperarse o marcarse de forma consistente.
- Cancelar un trabajo no deja un resultado parcial presentado como exitoso.
- Los errores de dominio llegan al usuario con códigos distintos y mensajes accionables.
- Los repositorios permiten cambiar SQLite por PostgreSQL sin tocar el dominio.
- La API publica OpenAPI y el frontend usa tipos coherentes.
- No hay rutas personales, secretos ni configuración local en el repositorio.
- El plan de pruebas de integración cubre API, base de datos, trabajador y artefactos.
- API, trabajador y frontend se levantan con el mismo `compose.yaml` usando Docker o Podman, sin Python ni Node en el host.
- SQLite y los artefactos sobreviven a la recreación de los contenedores mediante un volumen persistente.

## Preguntas abiertas no bloqueantes

1. ¿Un único proceso trabajador es suficiente para el despliegue previsto?
2. ¿Los resultados se servirán a través de la API o desde un almacenamiento estático controlado?
3. ¿Qué límites de duración, pasos y tamaño de resultados son aceptables para el usuario?
4. ¿Se necesita ejecución programada o una API pública para experimentos?
5. ¿Qué nivel de observabilidad y soporte operativo se espera en la versión 1.0?
