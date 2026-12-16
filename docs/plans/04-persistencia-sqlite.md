# 04 · Persistencia con SQLite y evolución del modelo

- **Estado:** aprobado en Fase 0 (M0); esquema, migración Alembic, cola, artefactos, edición API y respaldo/restauración implementados en la Fase 2 (ver [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md) y [docs/respaldo-restauracion.md](../respaldo-restauracion.md))
- **Fecha:** 2026-12-15
- **Decisión de base:** SQLite como motor inicial, por requisito del proyecto
- **Documentos relacionados:** [03-arquitectura](./03-arquitectura-backend.md), [06-pruebas](./06-pruebas-verificacion-matematica.md)

## Alcance

Propone el modelo de datos, las reglas de integridad, la forma de guardar resultados y el camino de migración a otro motor. Incluye lo necesario para proyectos, plantas, configuraciones difusas, reglas, ejecuciones y resultados. No se implementa el esquema en esta fase.

## Objetivos

- Empezar con SQLite sin convertir el dominio ni la API en código específico de SQLite.
- Conservar configuraciones reproducibles aunque el usuario edite una planta o un controlador.
- Evitar tablas gigantes de series temporales dentro de la base de datos operativa.
- Hacer posible exportar, respaldar y auditar proyectos y resultados.
- Definir qué se migra del legado y qué no.

## Supuestos y límites de SQLite

- El producto se concibe para instalación local monousuario en la versión 1.0 y para un modo servidor posterior; la base de datos debe soportar ambos sin cambiar el dominio.
- SQLite y los artefactos viven en un volumen persistente compartido por los servicios API y trabajador; no se usa un contenedor de base de datos.
- Las escrituras simultáneas serán pocas, pero puede haber una lectura de UI mientras el trabajador escribe.
- SQLite aporta un archivo portátil, transacciones y un modo de operación simple; no está pensado para escrituras concurrentes intensas ni para almacenar cientos de megabytes de series por ejecución.
- Se usarán SQLAlchemy 2 y Alembic desde el inicio. SQLite es el dialecto inicial, no el contrato del dominio.

### Configuración operativa propuesta

- `PRAGMA foreign_keys = ON` por conexión.
- Modo WAL para permitir lectores concurrentes con un escritor.
- Tiempo de espera de bloqueo configurado para evitar fallos inmediatos.
- Transacciones cortas; ninguna transacción abierta mientras se calcula una simulación.
- `synchronous` seguro por defecto; el valor final se decidirá midiendo el impacto en la primera entrega y en cargas representativas.
- Copias mediante el mecanismo de respaldo de SQLite y copia consistente del directorio de artefactos.
- Una sola cola de trabajos basada en la misma base de datos mientras exista un solo servidor. Si crecen la concurrencia o el número de trabajadores, se migra la cola.

### Volúmenes y contenedores

El entorno contenedor ([ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md)) no cambia el esquema, pero sí dónde viven los datos:

- SQLite y artefactos comparten un volumen persistente montado en un mismo directorio de datos para API y trabajador.
- En desarrollo local se recomienda un directorio enlazado del host, fuera de Git, para poder inspeccionar y respaldar los datos con facilidad; en un servicio puede usarse un volumen nominado. El código recibe la misma ruta lógica en ambos casos.
- No se coloca la base SQLite en un sistema de archivos de red: el modo WAL depende de bloqueos locales.
- El usuario de ejecución debe poder escribir en el volumen; no se resuelve con permisos de root ni montando el socket del motor.
- Recrear o actualizar contenedores no debe eliminar el volumen. Las copias de seguridad y restauraciones se hacen sobre la base y el directorio de artefactos, no copiando el contenedor.
- Las pruebas de integración deben verificar que los datos y artefactos sobreviven a la recreación de los servicios.

## Modelo conceptual

```mermaid
erDiagram
    PROJECTS ||--o{ PLANTS : contiene
    PROJECTS ||--o{ CONTROLLERS : contiene
    PROJECTS ||--o{ FUZZY_SYSTEMS : contiene
    PROJECTS ||--o{ SIMULATIONS : ejecuta
    CONTROLLERS ||--o{ CONTROLLER_FUZZY_SYSTEMS : referenciar
    FUZZY_SYSTEMS ||--o{ CONTROLLER_FUZZY_SYSTEMS : usado_en
    FUZZY_SYSTEMS ||--o{ FUZZY_VARIABLES : declara
    FUZZY_SYSTEMS ||--o{ RULES : define
    FUZZY_VARIABLES ||--o{ MEMBERSHIP_FUNCTIONS : contiene
    RULES ||--o{ RULE_ANTECEDENTS : tiene
    RULES ||--o{ MAMDANI_CONSEQUENTS : tiene
    RULES ||--o{ TSK_CONSEQUENTS : tiene
    FUZZY_VARIABLES ||--o{ RULE_ANTECEDENTS : referenciada
    FUZZY_VARIABLES ||--o{ MAMDANI_CONSEQUENTS : referenciada
    FUZZY_VARIABLES ||--o{ TSK_CONSEQUENTS : referenciada
    MEMBERSHIP_FUNCTIONS ||--o{ RULE_ANTECEDENTS : termino
    MEMBERSHIP_FUNCTIONS ||--o{ MAMDANI_CONSEQUENTS : termino
    SIMULATIONS ||--o| SIMULATION_RESULTS : produce
    SIMULATION_RESULTS ||--o{ RESULT_ARTIFACTS : guarda
    PLANTS |o--o{ SIMULATIONS : usa
    CONTROLLERS |o--o{ SIMULATIONS : usa
```

La relación entre controlador y sistema difuso es explícita porque un controlador híbrido puede usar más de un sistema. La composición y el cableado de bloques se guardan en la definición validada del controlador; las referencias a sistemas difusos son claves foráneas.

## Tablas propuestas

Los nombres y campos son una propuesta de diseño, no DDL definitivo. Todos los identificadores son UUID generados por la aplicación y almacenados como texto portable. Las fechas son UTC.

### `projects`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `name` | texto | Obligatorio, longitud limitada, no vacío |
| `description` | texto | Opcional |
| `created_at`, `updated_at` | fecha/hora | UTC |
| `archived_at` | fecha/hora | Nulo si está activo |

La versión 1.0, en modo local, no tiene propietario. Al habilitar usuarios se añadirá `owner_id` y la tabla `users`; el nombre solo será único por propietario cuando exista.

### `plants`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `project_id` | UUID/texto | FK a `projects` |
| `name`, `description` | texto | Nombre único en el proyecto |
| `representation` | texto/enumerado | Por ejemplo, función de transferencia; el modelo queda extensible |
| `time_domain` | enumerado | `continuous` o `discrete` |
| `definition_json` | JSON validado | Coeficientes, matrices, periodo de muestreo y otros datos de la representación |
| `delay` | número/JSON | Retardo declarado; su interpretación depende del dominio temporal |
| `created_at`, `updated_at` | fecha/hora | UTC |
| `archived_at` | fecha/hora | Opcional |

La representación concreta se valida en el dominio. No se guardan expresiones arbitrarias de Python; solo datos serializables.

### `fuzzy_systems`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `project_id` | UUID/texto | FK a `projects` |
| `name`, `description` | texto | Nombre único en el proyecto |
| `inference_type` | enumerado | `mamdani` o `tsk`; obligatorio |
| `and_method` | enumerado | Operador de conjunción |
| `or_method` | enumerado | Operador de disyunción |
| `negation_method` | enumerado | Negación estándar |
| `implication_method` | enumerado/nullable | Solo Mamdani; nulo en TSK |
| `aggregation_method` | enumerado/nullable | Solo Mamdani; nulo en TSK |
| `output_resolution` | entero positivo/nullable | Solo Mamdani; nulo en TSK |
| `tsk_aggregation` | enumerado/nullable | Solo TSK; `weighted_average` en la versión 1.0; nulo en Mamdani |
| `out_of_range_policy` | enumerado | `error` o `clip`; por defecto `error` |
| `definition_version` | entero/texto | Versión del formato y semántica |
| `created_at`, `updated_at` | fecha/hora | UTC |
| `archived_at` | fecha/hora | Opcional |

Los enumerados de operadores deben ser estables y validados en dominio. Un cambio de operador o resolución modifica la semántica y se refleja en la siguiente ejecución; las ejecuciones anteriores conservan su instantánea. Las restricciones condicionales por `inference_type` se validan en dominio y, cuando sea posible, con restricciones de base comprobadas.

### `fuzzy_variables`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `fuzzy_system_id` | UUID/texto | FK a `fuzzy_systems` |
| `role` | enumerado | `input` o `output` |
| `name` | texto | Único dentro del sistema |
| `unit` | texto | Opcional |
| `universe_min`, `universe_max` | número | `min < max` |
| `defuzz_method` | enumerado/nullable | Obligatorio en salidas Mamdani; nulo en entradas y en salidas TSK |
| `position` | entero | Orden de presentación |

En TSK, las variables de salida no tienen funciones de membresía; su `universe_min` y `universe_max` representan el dominio de presentación y validación. En Mamdani, toda salida debe tener al menos un término y un método de defuzzificación válido.

### `membership_functions`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `variable_id` | UUID/texto | FK a `fuzzy_variables` |
| `label` | texto | Etiqueta lingüística única en la variable |
| `kind` | enumerado | Tipo de función de membresía |
| `parameters_json` | JSON | Lista de parámetros numéricos con el orden del tipo |
| `position` | entero | Orden |

Restricciones: parámetros finitos, cantidad correcta para el tipo, etiqueta no vacía. Las reglas que referencian un término impiden eliminarlo sin actualizar o eliminar esas reglas.

### `rules`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `fuzzy_system_id` | UUID/texto | FK a `fuzzy_systems` |
| `label` | texto | Opcional o legible; puede generarse |
| `connector` | enumerado | `and` u `or` |
| `enabled` | booleano | Permite desactivar sin borrar |
| `position` | entero | Orden estable para presentación y trazas |

### `rule_antecedents`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `rule_id` | UUID/texto | FK a `rules` |
| `variable_id` | UUID/texto | Debe ser una entrada del mismo sistema |
| `term_id` | UUID/texto | Término de esa variable |
| `negated` | booleano | Negación del antecedente |
| `position` | entero | Orden |

### `mamdani_consequents`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `rule_id` | UUID/texto | FK a `rules` |
| `variable_id` | UUID/texto | Debe ser una salida Mamdani del mismo sistema |
| `term_id` | UUID/texto | Término de esa variable |
| `weight` | número | Rango propuesto `[0, 1]` |
| `position` | entero | Orden |

### `tsk_consequents`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `rule_id` | UUID/texto | FK a `rules` |
| `variable_id` | UUID/texto | Debe ser una salida TSK del mismo sistema |
| `kind` | enumerado | `constant` u `linear` |
| `constant` | número | Término independiente `c₀` |
| `coefficients_json` | JSON | Mapa `id_variable_entrada → coeficiente`; vacío en orden 0 |
| `weight` | número | Rango propuesto `[0, 1]` |
| `position` | entero | Orden |

Las restricciones de que variable, término y regla pertenezcan al mismo sistema no se pueden garantizar solo con claves foráneas simples. Se validan en el dominio/servicio y, si hace falta, con restricciones compuestas o triggers probados. No se aceptará una regla que cruce sistemas, que mezcle consecuentes Mamdani y TSK, ni una salida TSK con términos o defuzzificación. Los coeficientes de `tsk_consequents` solo pueden referenciar variables de entrada del mismo sistema; las variables eliminadas deben resolverse antes de guardar.

### `controllers`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `project_id` | UUID/texto | FK a `projects` |
| `name`, `description` | texto | Nombre único en el proyecto |
| `kind` | enumerado | PID clásico, difuso, híbrido u otro tipo aprobado |
| `definition_json` | JSON validado | Parámetros clásicos, topología y referencias lógicas a bloques difusos |
| `created_at`, `updated_at` | fecha/hora | UTC |
| `archived_at` | fecha/hora | Opcional |

### `controller_fuzzy_systems`

| Campo | Tipo | Notas |
|---|---|---|
| `controller_id` | UUID/texto | FK a `controllers` |
| `fuzzy_system_id` | UUID/texto | FK a `fuzzy_systems` |
| `block_role` | texto | Identificador del bloque en la topología |
| `position` | entero | Orden |

Clave compuesta o restricción equivalente para evitar duplicados. La validación de dominio comprueba que cada referencia de la topología tenga su correspondiente relación.

### `simulations` (ejecuciones)

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `project_id` | UUID/texto | FK a `projects` |
| `plant_id`, `controller_id` | UUID/texto | FK; pueden quedar nulas si se archiva la definición, pero la instantánea sigue existiendo |
| `name` | texto | Opcional |
| `status` | enumerado | `queued`, `running`, `succeeded`, `failed`, `cancelled` |
| `engine_version` | texto | Versión de semántica del motor |
| `solver_json` | JSON | Solucionador, tolerancias y parámetros efectivos |
| `scenario_json` | JSON | Referencia, horizonte, paso y condiciones |
| `resolved_snapshot_json` | JSON | **Configuración completa resuelta**: planta, controlador, sistemas difusos, reglas, resolución y operadores que se usaron |
| `progress` | número | 0–1 o porcentaje, actualizado con moderación |
| `worker_id`, `heartbeat_at` | texto/fecha | Reclamación y recuperación |
| `created_at`, `queued_at`, `started_at`, `finished_at` | fecha/hora | UTC |
| `error_code`, `error_message` | texto | Diagnóstico estable |

Índices propuestos: `(project_id, created_at)` para listados, `(status, queued_at)` para la cola y `(status, heartbeat_at)` para detectar trabajos abandonados.

La instantánea es indispensable: si el usuario cambia una regla, una planta o la resolución después de ejecutar, el resultado histórico debe seguir siendo explicable por la configuración que realmente se usó. Las referencias por ID sirven para navegar y relacionar; no sustituyen a la instantánea.

La propia tabla `simulations` es la cola en la versión 1.0: sus estados, marcas de tiempo y campos de reclamación identifican el trabajo. No se propone una tabla `jobs` separada hasta que se externalice la ejecución; si eso ocurre, el adaptador de cola podrá añadirla sin cambiar el dominio.

### `simulation_results`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `simulation_id` | UUID/texto | FK única a `simulations` |
| `summary_json` | JSON | Métricas, valores finales, dimensiones y avisos |
| `sample_count` | entero | Número de muestras del resultado principal |
| `created_at` | fecha/hora | UTC |

### `result_artifacts`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID/texto | Clave primaria |
| `result_id` | UUID/texto | FK a `simulation_results` |
| `kind` | enumerado | Serie temporal, traza, métricas, registro u otro |
| `format` | enumerado | NPZ interno, CSV, JSON, etc. |
| `relative_path` | texto | Ruta relativa al directorio de datos, nunca absoluta del servidor |
| `sha256` | texto | Integridad |
| `size_bytes` | entero | Control de tamaño |
| `created_at` | fecha/hora | UTC |

**Ampliación 2026-12-16:** `plants.representation` admite `transfer_function` y `state_space`; `definition_json` guarda las matrices `a`/`b`/`c`/`d` o los coeficientes y el retardo continuo `delay_seconds`/discreto `delay_samples`. Se añade la tabla `analysis_runs` (migración `f3a9c2b7d1e4_analysis_runs.py`) para análisis y sintonizaciones persistidos con parámetros, resultado, versión y metadatos del artefacto JSON; ver [ADR 0010](../adr/0010-analisis-persistidos-como-artefactos.md) y [ADR 0011](../adr/0011-plantas-espacio-estados-retardo-discretizacion.md).

## Decisiones de diseño

### Resultados: archivos y metadatos, no filas por muestra

| Alternativa | Ventajas | Inconvenientes | Decisión |
|---|---|---|---|
| Una fila por muestra | Consultas SQL directas | Millones de filas, escritura lenta, copias de seguridad enormes | No usar |
| Blobs comprimidos dentro de SQLite | Un solo archivo; copia simple | Base de datos pesada; bloqueos de escritura; difícil inspección y migración | Alternativa para una instalación mínima |
| Artefactos en directorio + metadatos en SQLite | Base ligera, escritura atómica, migración a objetos sencilla | Hay que coordinar respaldo y limpieza de huérfanos | **Recomendada** |
| Almacenamiento de objetos desde el inicio | Escalable | Infraestructura adicional innecesaria | Diferida |

Se propone guardar series numéricas en un formato binario comprimido (por ejemplo NPZ) bajo un directorio de datos configurado, y generar CSV/JSON como exportaciones. La base de datos conserva el resumen, el checksum y la ruta relativa. Las escrituras se hacen a un temporal, se verifica el checksum y se renombra de forma atómica.

### Identificadores y fechas

- UUID generado en la aplicación; no depender de `AUTOINCREMENT`.
- Fechas almacenadas y presentadas en UTC; la zona horaria es una decisión de presentación.
- Nombres únicos en su ámbito, no necesariamente globales.

### Borrado y archivo

- Las entidades referenciadas por ejecuciones se archivan en lugar de borrarse en cascada.
- Las ejecuciones y sus resultados no se eliminan automáticamente al archivar una planta o controlador.
- La primera entrega puede permitir borrar entidades no referenciadas.
- La eliminación de un término usado por reglas requiere actualizar esas reglas o rechazar la operación.
- La limpieza de artefactos huérfanos será una tarea administrativa explícita, nunca una consecuencia accidental de un fallo.

### Usuarios

- **No aplica en el modo local de la versión 1.0:** no hay tabla de usuarios ni autenticación.
- El modelo evita suponer un único propietario inseparable de los datos; al introducir cuentas se añadirá `users`, `projects.owner_id`, reglas de autorización y migración de datos existentes.
- No se crearán columnas de propietario vacías hasta que se implemente esa fase, salvo decisión contraria del equipo.

## Camino de migración a otro motor

### Preparación desde la primera entrega

1. Usar SQLAlchemy y Alembic; no SQL específico de SQLite fuera de la configuración/migraciones.
2. Modelar tipos con equivalencia razonable: UUID en texto o tipo UUID portable, JSON, fechas con zona horaria, booleanos.
3. No basar la lógica en el orden de `rowid` ni en funciones exclusivas de SQLite.
4. Mantener la cola de trabajos y el almacenamiento de artefactos detrás de interfaces.
5. Documentar el esquema y mantener migraciones pequeñas y reversibles cuando sea posible.

### Migración propuesta a PostgreSQL

1. **Congelar escrituras o usar una ventana de mantenimiento** para una base pequeña; exportar e importar con verificación de conteos y checksums.
2. **Migrar primero el esquema:** UUID nativos, JSON/JSONB, fechas con zona horaria; adaptar índices y restricciones.
3. **Mover artefactos** al almacenamiento elegido y actualizar rutas/checksums; conservar el formato lógico.
4. **Sustituir la cola SQLite** por un trabajador con broker solo cuando haya varios procesos/servidores o requisitos de entrega; no es obligatorio migrar la cola al mismo tiempo que la base.
5. **Ensayo de migración:** copia de datos reales o sintética, medición, vuelta atrás, verificación de resultados y de conteos.
6. **Corte y observación:** un período de solo lectura o plan de reversión; no una migración irreversible sin respaldo.

### Señales de que SQLite dejó de ser suficiente

- Errores de bloqueo frecuentes con usuarios concurrentes.
- Tiempos de escritura o de migración inaceptables.
- Necesidad de acceso remoto multiinstancia.
- Consultas analíticas o reportes que requieren un motor distinto.
- Resultados que no caben en el almacenamiento local previsto.

No se migrará por moda ni por anticipación si esas señales no aparecen.

## Migración de datos del legado

**Decisión aprobada:** no migrar datos automáticamente.

- No existe una base de datos heredada que importar.
- Los archivos JSON/FIS de controladores son formatos de intercambio.
- Un importador posterior debe: validar el formato, convertir a un sistema nuevo, mostrar diferencias de operadores/resolución y reportar cualquier pérdida.
- Los archivos de comparación se usan como datos de prueba de validación, no como datos de usuario.

### Esquema de importación futura

1. Detectar formato y versión.
2. Validar estructura y valores; rechazar lo no soportado con explicación.
3. Mapear términos, reglas, consecuentes Mamdani y consecuentes funcionales TSK; advertir sobre negaciones de salida, pesos por salida y métodos no representables.
4. Mostrar vista previa del sistema resultante.
5. Guardar como un sistema nuevo, sin sobrescribir uno existente.
6. Generar un informe de diferencias y pérdidas.

## Hitos y fases

1. **Modelo conceptual:** revisar entidades, relación controlador–sistema difuso y instantánea de ejecución.
2. **Esquema base:** proyectos, plantas, controladores, sistemas difusos Mamdani/TSK, variables, términos, reglas y consecuentes.
3. **Ejecuciones y resultados:** simulación, resultado, artefactos y instantánea.
4. **Intercambio:** mapeo y persistencia de importación/exportación FIS/JSON para Mamdani y TSK, con pérdidas documentadas.
5. **Operación SQLite:** WAL, FK, bloqueos, respaldo y recuperación.
6. **Endurecimiento:** restricciones de integridad, pruebas de migración y limpieza de huérfanos.
7. **Fase 6:** usuarios, propietario y, si se justifica, PostgreSQL/almacenamiento de objetos.

## Tareas accionables

- Convertir el modelo conceptual en un diccionario de datos revisado por dominio y backend.
- Definir todos los enumerados y sus reglas de compatibilidad.
- Definir las restricciones condicionales de Mamdani y TSK y sus pruebas de integridad.
- Especificar la instantánea de una ejecución y su versión.
- Diseñar el formato de artefactos y la política de nombres/checksums.
- Implementar migraciones iniciales con Alembic y una prueba de creación desde cero.
- Probar restricciones: claves foráneas, nombres únicos, universos, roles y referencias cruzadas.
- Probar que no se puede guardar un TSK con términos de salida ni un Mamdani con consecuentes funcionales.
- Probar el mapeo de los ejemplos JSON/FIS del legado y de un FIS TSK nuevo, con reporte de pérdidas.
- Probar concurrencia básica: API escribiendo mientras el trabajador actualiza estado.
- Simular reinicio del trabajador y recuperación de latidos.
- Diseñar y ejecutar un respaldo/restauración de prueba con artefactos.
- Documentar el procedimiento de migración futura y las señales que la justifican.
- Revisar que el dominio no importe SQLAlchemy ni conozca tablas.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Bloqueos de SQLite por transacciones largas | Transacciones cortas; cálculo fuera de la transacción; WAL y timeouts |
| Resultados enormes que degradan la base | Artefactos fuera de la base; límites y compresión |
| Instantáneas inconsistentes con el resultado | Resolver y validar todo antes de encolar; guardar la instantánea usada |
| Eliminar un término deja reglas rotas | Restricciones y validación de dominio; no borrar referencias usadas |
| Ruta de artefacto inválida o archivo ausente | Rutas relativas, checksum, verificación antes de servir; manejo de error |
| Se posterga la migración hasta que sea dolorosa | Interfaces desde la primera entrega; revisión de señales en cada hito |
| La importación heredada reproduce defectos | Herramienta con vista previa, validación y reporte de pérdidas |
| Fuga de datos en respaldos | Política de almacenamiento y acceso; no versionar datos locales |
| El esquema mezcla consecuentes Mamdani y TSK | Tipo de inferencia obligatorio, tablas separadas y validación de dominio |
| El volumen del contenedor se pierde al recrear servicios | Volumen fuera del ciclo de vida de la imagen; pruebas de persistencia y respaldo documentado |
| Permisos de escritura incorrectos en SQLite/artefactos | Usuario de contenedor no root con UID documentado; prueba de escritura y recuperación |

## Criterios de verificación y aceptación

- Un proyecto, una planta, un controlador difuso y una ejecución pueden guardarse y recuperarse sin perder información.
- Las reglas no pueden referenciar términos de otro sistema.
- Las ejecuciones conservan la configuración resuelta aunque se modifiquen las entidades originales.
- Los resultados grandes no se almacenan como filas por muestra en la base operativa.
- El checksum y el tamaño de cada artefacto se verifican al recuperarlo.
- Las migraciones se aplican desde una base vacía y son reproducibles.
- El dominio no contiene imports de SQLAlchemy, Alembic ni SQL.
- El esquema funciona con SQLAlchemy y no depende de sintaxis exclusiva de SQLite para la lógica de aplicación.
- Un procedimiento de respaldo y restauración está documentado y probado.
- El procedimiento de migración a otro motor está escrito y revisado antes de que exista una necesidad urgente.
- No se migran datos del legado automáticamente en la versión 1.0 y la decisión está registrada.
- Un sistema TSK puede guardarse y recuperarse con sus consecuentes constantes/lineales, pesos y coeficientes sin pérdida.
- El esquema impide que un sistema TSK contenga términos de salida o métodos de defuzzificación, y que un sistema Mamdani use consecuentes funcionales.
- Recrear los contenedores conserva SQLite y los artefactos del volumen; una copia de seguridad se puede restaurar en otro volumen.

## Preguntas abiertas no bloqueantes

1. ¿Qué retención y cuota de resultados necesita el usuario?
2. ¿Se necesita versionado de diseños (revisiones inmutables) o basta la instantánea por ejecución?
3. ¿Cuándo se introducen usuarios y qué alcance tendrán (local, aula, institución)?
4. ¿Qué formato de exportación es prioritario para resultados: CSV, JSON, ambos?
5. ¿Se necesita búsqueda de proyectos/reglas en la versión 1.0?
