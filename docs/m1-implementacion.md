# M1 · Entorno contenedor y contrato de motores

- **Estado:** implementado y verificado el 2026-12-15; el inventario formal de licencias sigue bloqueado por decisión externa (ver [inventario de pendientes](inventario-pendientes.md))
- **Alcance dentro de la Fase 1:** primera etapa de la Fase 1 (`M1 — Entorno y contrato de motores` del [plan maestro](plans/00-plan-maestro.md)), con el núcleo difuso ejecutable y sus pruebas de aceptación.
- **No incluido:** persistencia SQLite, API de negocio, trabajador con cola, interfaz funcional, simulación, plantas, análisis clásico ni importación/exportación FIS/JSON. Nada de la Fase 2 está iniciado.

## Interpretación de la primera etapa

[docs/plans/README.md](plans/README.md) no numera sub-etapas de la Fase 1; enlaza el plan maestro y los planes específicos. Se siguió la numeración del plan maestro y del [handoff](agent-handoff.md):

1. La Fase 1 (Fase 1 de entrega) es «Núcleo verificable».
2. Su primer hito es **M1 — Entorno y contrato de motores**: entorno contenedor reproducible, interfaces, semántica, tolerancias y casos de aceptación de Mamdani y TSK.
3. El orden recomendado en el handoff coincide: detectar el motor disponible, crear Compose y Dockerfiles, fijar versiones dentro de las imágenes, crear el esqueleto del backend y las pruebas, y cerrar el contrato de dominio y los casos iniciales.

Para que los criterios de aceptación del contrato fueran verificables de verdad, esta etapa incluye la implementación ejecutable del núcleo de dominio (funciones de membresía, operadores, defuzzificación, Mamdani y TSK). No se implementaron las capas posteriores. La Fase 1 no se declara cerrada: el corpus comparativo del legado (sujeto a licencias) y el contrato de simulación siguen pendientes antes de M2.

## Entorno contenedor

- **Motores verificados:** Docker 29.7.2 con Docker Compose v5.5.0 y Podman 5.7.0 sin root con `podman-compose` 1.5.0. Siguiendo la ADR 0007, `scripts/compose.sh` prefiere Podman sin root con `podman-compose` si está disponible; si no, usa Docker. Se puede forzar un motor con `CONTAINER_ENGINE=docker` o `CONTAINER_ENGINE=podman`. Con Podman sin root el script usa `podman-compose --in-pod false` y añade `compose.podman.yaml`, que aplica `userns_mode: keep-id` para conservar el UID del host en los bind mounts; es la única diferencia específica de motor.
- **Versiones fijadas en las imágenes:** `python:3.12.16-slim-bookworm`, `node:22.24.0-alpine3.25`, `uv==0.13.15`, `pnpm@12.29.0`.
- **Dependencias Python:** `backend/pyproject.toml` y `backend/uv.lock`. `scipy` se declara en el grupo de desarrollo porque `scikit-fuzzy` 0.5.0 no publica sus dependencias en los metadatos; se usa solo como oráculo de pruebas.
- **Dependencias frontend:** `frontend/package.json`, `frontend/pnpm-lock.yaml` y `frontend/pnpm-workspace.yaml` (aprobación explícita del script de `esbuild`).
- **Servicios Compose:** `api`, `worker` y `frontend`, con los volúmenes persistentes `labvirtual-data` (`/data`) y `labvirtual-frontend-node-modules`.
- **Seguridad operativa:** contenedores sin privilegios, usuario UID/GID 1000 por defecto (`LABVIRTUAL_UID`/`LABVIRTUAL_GID`), sin socket del motor montado y sin secretos en las imágenes. La API publica el puerto solo en `127.0.0.1`. Los puertos por defecto son `18080` (API) y `15173` (frontend), poco habituales y configurables en `.env`, para evitar choques con otras aplicaciones locales.
- **Dependencias y licencias:** no se incorporaron código ni datos del legado. Las dependencias añadidas son paquetes públicos de la pila aprobada en la ADR 0003; la licencia del proyecto quedó definida posteriormente como **Apache-2.0** ([ADR 0013](adr/0013-licencia-apache-2-0.md)), y solo siguen pendientes las autorizaciones de eventuales datos del legado (`B-01`/`B-02`).
- **Esqueletos de servicio:** la API expone únicamente `GET /health` con estado y versiones de semántica; el trabajador mantiene el proceso a la espera de la cola de la Fase 2; el frontend sirve una página mínima de Vite/React sin cálculos. No hay persistencia ni lógica de negocio en estos esqueletos.

## Contrato de dominio implementado

Paquete: `backend/src/labvirtual/domain/fuzzy/`. El dominio no importa FastAPI, SQLAlchemy, Qt, archivos ni configuración de entorno; hay una prueba estática y otra de importación aislada que lo comprueban.

### Modelo y evaluación

- Tipos inmutables para variables, términos, reglas, configuraciones, sistemas Mamdani/TSK, traza y resultado.
- Contrato común `FuzzyEngine.evaluate(entradas, include_trace=False) -> EvaluationResult`, con implementaciones separadas `MamdaniEngine` y `TskEngine`.
- El resultado incluye tipo de inferencia, versión de semántica (`1.0.0`), configuración efectiva, resolución Mamdani cuando aplica, entradas efectivas, entradas recortadas y traza opcional.
- Las entradas se validan en el dominio: faltantes, desconocidas, no numéricas, no finitas o fuera de rango producen errores distintos. La política por defecto es `error`; `clip` es explícita y queda registrada en el resultado y en la traza.
- La traza es opcional y no altera el cálculo.

### Funciones de membresía

Se soportan `trimf`, `trapmf`, `gaussmf`, `gauss2mf`, `sigmf`, `dsigmf`, `psigmf`, `smf`, `zmf`, `pimf` y `gbellmf`. La evaluación usa `float64` y devuelve valores en `[0, 1]`.

La convención de parámetros sigue la copia de **scikit-fuzzy 0.4.1** usada por el legado, que es la referencia de nombres del plan:

- `sigmf(centro, pendiente)` y `dsigmf`/`psigmf(centro1, pendiente1, centro2, pendiente2)`.
- `pimf(a, b, c, d)` es la pi suave (equivalente al producto de `smf` y `zmf`), no una rampa trapezoidal.
- `trimf(a, b, c)`, `trapmf(a, b, c, d)`, `gaussmf(media, sigma)`, `gauss2mf(media1, sigma1, media2, sigma2)`, `smf(a, b)`, `zmf(a, b)` y `gbellmf(ancho, exponente, centro)`.

Los parámetros finitos se validan antes de evaluar; los degenerados o con cantidad incorrecta se rechazan. La prueba de referencia contrasta las once funciones contra scikit-fuzzy 0.5.0 en el contenedor.

### Mamdani

- Fuzzificación singleton; AND mínimo o producto; OR máximo; negación `1 - μ`.
- Implicación mínimo o producto; agregación máximo.
- Malla configurable con integración trapezoidal; resolución inicial y por defecto **1001**, con **501** disponible explícitamente.
- Defuzzificación: `centroid`, `bisector`, `mom`, `som` y `lom`. El bisector elige el menor punto de la malla cuya área acumulada alcanza la mitad (tolerancia relativa `1e-12`); MOM/SOM/LOM usan la meseta de máximo con tolerancia absoluta `1e-12`.
- Sin reglas activadas: `sin_reglas_activadas`. Salida activada sin área: `defuzzificacion_sin_area`. Ambas son errores distintos, nunca un cero silencioso.

### TSK

- Órdenes 0 y 1 con consecuente constante o lineal; los coeficientes referencian variables de entrada por nombre y son inmutables.
- Activación `w_r × peso`; salida por promedio ponderado; sin términos de salida, sin implicación de conjuntos y sin defuzzificación.
- Varias salidas independientes con sus propios pesos; una salida sin activaciones positivas produce `salida_tsk_no_definida`.
- Los coeficientes desconocidos, duplicados o no finitos se rechazan antes de evaluar.

### Códigos de error estables

`definicion_invalida`, `funcion_membresia_desconocida`, `parametros_membresia_invalidos`, `nombre_duplicado`, `universo_invalido`, `variable_sin_terminos`, `termino_duplicado`, `termino_inexistente`, `antecedente_variable_inexistente`, `consecuente_variable_inexistente`, `regla_sin_antecedentes`, `regla_sin_consecuentes`, `peso_fuera_de_rango`, `coeficientes_invalidos`, `metodo_defuzzificacion_desconocido`, `operador_desconocido`, `resolucion_invalida`, `entrada_faltante`, `entrada_desconocida`, `entrada_invalida`, `entrada_no_finita`, `entrada_fuera_de_rango`, `sin_reglas_activadas`, `defuzzificacion_sin_area`, `salida_tsk_no_definida`, `resultado_no_finito`.

## Pruebas y compuertas

La suite (`backend/tests/`) cubre:

- Puntos característicos, validez de parámetros y consistencia escalar/vectorial de las funciones de membresía.
- Tablas y propiedades de operadores; doble negación; pesos.
- Cinco métodos de defuzzificación, empates, área nula, traslación y convergencia.
- Casos a mano de Mamdani: una regla, dos reglas, pesos, AND/OR, negación, implicación mínimo/producto, reglas deshabilitadas, entrada fuera de rango con error y con recorte, salidas múltiples y errores.
- Casos a mano y de propiedades de TSK: orden 0/1, promedio ponderado, pesos, salidas múltiples, reglas deshabilitadas y salida indefinida.
- Validación de referencias, tipos mezclados, nombres duplicados, universos y coeficientes.
- Referencia independiente con scikit-fuzzy para funciones de membresía y una composición Mamdani; para TSK, una referencia de promedio ponderado construida con las membresías de scikit-fuzzy y la fórmula explícita. En Mamdani la tolerancia de malla inicial es `1e-4` relativa.
- Pureza del dominio mediante análisis AST y subproceso aislado.
- Endpoint `/health` y versión mínima de Python.

Comandos verificados:

```sh
./scripts/compose.sh down --volumes --remove-orphans
./scripts/compose.sh up -d --build
./scripts/test.sh -q
./scripts/quality.sh
# Equivalentes con Podman sin root:
CONTAINER_ENGINE=podman ./scripts/quality.sh
```

Resultado verificado en esta sesión:

- `pytest`: **175 passed**.
- `ruff check`, `ruff format --check` y `mypy` estricto: sin errores.
- Compilación del frontend con `pnpm build`: correcta.
- `docker compose up -d --build` con volúmenes nuevos: `api` y `frontend` en estado `healthy`; `worker` en ejecución. El mismo arranque se verificó con Podman sin root.
- `GET /health` respondió `200` con `status=ok` y versiones de semántica; el frontend sirvió su título.
- Los tres servicios se ejecutaron con UID 1000 (no root) en ambos motores.
- Un marcador escrito en `/data/artifacts` sobrevivió a `docker compose down` y `up -d`; el volumen persistente funciona.

## Pendiente y siguientes pasos

1. Cerrar los casos y tolerancias comparativos de la Fase 1 con un corpus mínimo curado del legado, tras revisar licencias. No se copió ningún dato del legado; al 2026-12-16 este punto sigue **bloqueado** por licencia (B-02 en el [inventario](inventario-pendientes.md)).
2. El contrato y el núcleo de simulación/plantas ya se implementaron en la etapa siguiente de la Fase 1; ver [docs/fase1-simulacion.md](fase1-simulacion.md).
3. Las fases posteriores (persistencia, API, trabajador, UI, cobertura funcional de la Fase 3 y mejora de UI/UX de la Fase 4) se implementaron y cerraron; el proyecto está listo para la Fase 5.
