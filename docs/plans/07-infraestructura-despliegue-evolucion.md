# 07 · Infraestructura, calidad, despliegue y evolución

- **Estado:** aprobado en Fase 0 (M0); entorno contenedor aprobado en [ADR 0007](../adr/0007-entorno-contenedor-desde-el-inicio.md), implementado en M1 y ampliado en Fase 2 con persistencia, artefactos y trabajador y en Fase 3 con migración de análisis persistidos, servicio E2E de Playwright sobre perfil de Compose y script `scripts/test-ui.sh` (ver [docs/m1-implementacion.md](../m1-implementacion.md), [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md) y [docs/fase3-pruebas-ui.md](../fase3-pruebas-ui.md))
- **Fecha:** 2026-12-15
- **Actualización:** 2026-12-15
- **Documentos relacionados:** [03-arquitectura](./03-arquitectura-backend.md), [06-pruebas](./06-pruebas-verificacion-matematica.md)

## Alcance

Define cómo se preparará, ejecutará, verificará y empaquetará el proyecto, y cómo evolucionará sin convertirlo en una plataforma innecesariamente compleja. Incluye entorno contenedor, gestión de dependencias, calidad de código, documentación, empaquetado, despliegue, respaldo y camino hacia fases posteriores. El objetivo es entregar la aplicación completa; las compuertas de calidad acompañan el alcance, no lo recortan.

## Objetivos

- Tener un entorno reproducible para desarrollo y pruebas.
- Evitar dependencias vendorizadas, versiones flotantes y rutas personales.
- Automatizar las compuertas de calidad sin hacer el ciclo de desarrollo lento.
- Hacer que la aplicación se pueda instalar y ejecutar de forma comprensible en un solo servidor.
- Proteger los datos del usuario con un procedimiento de respaldo y restauración probado.
- Permitir que la arquitectura crezca a multiusuario y más escala solo cuando exista una necesidad real.

## Entorno contenedor

### Componentes

- **Anfitrión:** Git y un motor de contenedores con Compose (Docker o Podman, el disponible). El host no necesita Python, Node, `uv` ni `pnpm` para el proyecto.
- **Backend:** contenedor con Python moderno. Se propone Python 3.12 o superior, con una versión exacta fijada en el `Dockerfile` y documentada; no se usará una versión "flotante" sin pruebas. La versión final se confirmará al iniciar la implementación por compatibilidad de NumPy, SciPy, `python-control` y el resto de dependencias.
- **Frontend:** contenedor con versión LTS de Node.js y `pnpm`, fijada mediante archivo de configuración y archivo de bloqueo.
- **Base de datos:** SQLite en un archivo dentro de un volumen persistente; no hay contenedor de base de datos ni servicio externo.
- **Trabajador:** contenedor separado del mismo proyecto Python, con el mismo código y volumen de datos que la API. No requiere Redis.
- **Datos:** volumen persistente configurable, fuera del ciclo de vida de las imágenes, con base de datos y artefactos.
- **Navegador:** navegadores modernos actualizados; la matriz exacta se acordará con UX.

### Recomendación de entorno

| Necesidad | Alternativa | Recomendación |
|---|---|---|
| Motor de contenedores | Docker; Podman; ambos | **Docker o Podman, el que esté disponible**, con Compose |
| Entorno y dependencias Python | pip/venv; Poetry; uv | **uv + `pyproject.toml` + archivo de bloqueo, dentro de la imagen** |
| Gestor frontend | npm; yarn; pnpm | **pnpm** |
| Configuración local | variables del shell; archivo `.env`; archivo de settings | `.env` no versionado + `.env.example`, leído por Compose; secretos fuera de la imagen |
| Ejecución local | procesos del host; Compose con Docker/Podman | **Compose desde la Fase 1** con API, trabajador y frontend |

`uv` acelera instalación y resolución y produce un archivo de bloqueo reproducible dentro de la imagen de backend; si el equipo prefiere Poetry, la decisión debe tomarse una sola vez y documentarse. Lo importante es no volver a instalar dependencias a mano a partir de una lista incompleta como en el legado. La imagen de frontend instala Node y `pnpm`; no se usan los del host.

### Variables de configuración

La lista final se definirá durante la implementación. Debe cubrir como mínimo:

- Ruta de la base de datos y del directorio de artefactos.
- Entorno de ejecución y nivel de registro.
- Servidor/puerto de la API y origen permitido del frontend en desarrollo.
- Límites de trabajadores, duración y tamaño de resultados.
- Rutas o URL desde las que se sirven los archivos estáticos.
- Parámetros de retención o limpieza, cuando existan.

No debe haber credenciales ni rutas de usuario en el código, en archivos versionados ni en registros.

## Gestión de dependencias

### Reglas

1. Las dependencias se declaran, no se copian dentro del repositorio.
2. Toda dependencia de ejecución se fija mediante archivo de bloqueo; las versiones exactas se prueban.
3. Se separan dependencias de ejecución, desarrollo y pruebas.
4. Las dependencias numéricas se fijan de forma coherente; actualizar una y dejar otra flotante puede romper la reproducibilidad.
5. Las licencias se revisan antes de incorporar una dependencia o datos externos.
6. Las actualizaciones son cambios revisados y probados, no una tarea automática ciega.
7. No se usan bibliotecas abandonadas como base principal sin una evaluación explícita.

### Inventario inicial orientativo

El inventario definitivo se aprobará con la pila tecnológica. Las familias previstas son:

- Cálculo: NumPy, SciPy.
- Sistemas lineales: `python-control` detrás del adaptador de dominio.
- Backend: FastAPI, Pydantic, SQLAlchemy, Alembic, servidor ASGI.
- Base de datos: soporte SQLite del driver incluido en SQLAlchemy; sin ORM adicional.
- Pruebas: pytest, Hypothesis, Playwright, herramienta de accesibilidad.
- Calidad: Ruff, verificador de tipos estático, herramientas de frontend.
- Frontend: React, TypeScript, Vite y las librerías de UI/gráficas que se elijan, sin mezclar varias soluciones equivalentes sin necesidad.

No se congelan versiones en este documento porque todavía no se ha iniciado la implementación; sí se exige que queden congeladas antes de la primera entrega.

## Decisiones aprobadas

| Decisión | Alternativas | Decisión aprobada | Contrapartida |
|---|---|---|---|
| Gestor de dependencias Python | pip/venv; Poetry; uv | uv con `pyproject.toml` y archivo de bloqueo | Rápido y reproducible; requiere adoptar una herramienta adicional |
| Versión de Python | 3.7 como el legado; versión actual; versión soportada estable | Versión moderna fijada y probada, al menos 3.12 | Deja atrás binarios antiguos; exige validar dependencias |
| Entorno de desarrollo y ejecución | Herramientas en el host; contenedores opcionales; contenedores desde el inicio | **Docker o Podman + Compose desde la Fase 1** | El host solo necesita Git y el motor; las herramientas viven en imágenes reproducibles |
| CI | Plataforma del repositorio; servidor propio; ejecución local | Plataforma del repositorio si existe; las compuertas corren dentro de las imágenes | Más automatización; depende del alojamiento elegido |
| Empaquetado | Solo código fuente; contenedor; instalador | **Imágenes OCI (backend y frontend) y `compose.yaml`; el paquete de código se instala dentro de la imagen** | Requiere construir y mantener imágenes; elimina diferencias de entorno del host |
| Topología de despliegue | Servicio único todo-en-uno; API + trabajador | API, trabajador y frontend como servicios del mismo Compose, con SQLite y artefactos en un volumen compartido | Aísla CPU y permite recuperación; requiere gestionar servicios y volúmenes |
| Copias de seguridad | Copia manual; automática con retención; no hacer | Automatizada, con restauración probada y retención definida | Consume espacio y operación; evita pérdidas |
| Consola Jupyter | Incluirla; módulo aislado; excluirla | **Excluida completamente del producto**; no requiere dependencias ni perfil de despliegue | Elimina la ejecución remota de código y su superficie de seguridad |
| Evolución a escala | Migrar desde el inicio a PostgreSQL/Redis; esperar señales | Esperar señales de producto/operación y preparar interfaces | Evita complejidad innecesaria; hay que vigilar que la deuda no crezca |

## Calidad de código y documentación

### Backend

- **Formateo y linting:** Ruff, con una configuración acordada desde el inicio.
- **Tipado:** anotaciones y verificador estático en dominio, aplicación y API; modo estricto en el núcleo como objetivo.
- **Pruebas:** pytest; cobertura como métrica de apoyo, no como sustituto de casos significativos.
- **Documentación:** docstrings en interfaces públicas y decisiones en ADR; no comentarios que repitan el código.
- **Arquitectura:** prueba o configuración que impida imports prohibidos desde el dominio.
- **Seguridad:** escaneo de dependencias y revisión de entradas en los bordes.

### Frontend

- TypeScript en modo estricto.
- Linter y formateador acordados; un solo estilo.
- Pruebas de componentes y de contrato cuando aporten valor; E2E para los flujos críticos.
- Accesibilidad automatizada y revisión manual.
- No duplicar en el cliente la lógica ni las constantes matemáticas del servidor.

### Documentación mínima permanente

- README con instalación, ejecución y alcance actual.
- Este conjunto de planes y, después, ADR aprobadas.
- Glosario de dominio y convenciones numéricas.
- Documentación de la API generada desde el contrato.
- Manual de operación: arranque, parada, copias de seguridad, restauración, diagnóstico.
- Guía de pruebas y cómo regenerar los datos de prueba.
- Registro de cambios y versión del motor y del esquema.

## Integración continua

La plataforma concreta se decidirá según el alojamiento. Si el código se publica en GitHub, GitHub Actions es una opción natural; no debe asumirse sin confirmar el destino del repositorio.

### Compuertas de calidad

1. Construcción de las imágenes con Docker o Podman y ejecución de las compuertas dentro de ellas.
2. Lint, formato y verificación de tipos del backend y frontend.
3. Pruebas unitarias, de propiedad y de referencia numérica, incluidas las de Mamdani y TSK.
4. Pruebas de integración con SQLite temporal y trabajador.
5. Migraciones desde cero y desde la versión anterior.
6. Compilación del frontend y del paquete backend.
7. Auditoría de dependencias y de licencias.
8. En hitos: E2E, accesibilidad, pruebas de restauración de copia de seguridad y mediciones comparativas.

Los resultados deben ser reproducibles y no depender de URLs o servicios no controlados. Las pruebas numéricas usan tolerancias, no comparación de bits, salvo que una operación exacta lo justifique.

## Empaquetado

### Backend

- Una imagen OCI construida a partir de `backend/Dockerfile`, con Python, `uv`, dependencias y herramientas de ejecución.
- Un paquete Python instalable con `pyproject.toml`.
- Un comando de servidor para la API y otro para el trabajador.
- Configuración por entorno, sin rutas fijas.
- Versión de aplicación, versión de esquema y versión de semántica de los motores visibles y coherentes.

### Frontend

- Una imagen OCI construida a partir de `frontend/Dockerfile`, con Node, `pnpm` y el build o servidor de desarrollo.
- Compilación estática reproducible con Vite.
- Servido por la API o por un servidor estático en la misma máquina, según convenga. Si se separa, hay que configurar CORS de forma restrictiva.
- No se distribuye el código fuente de desarrollo ni `node_modules`.
- Los recursos estáticos se versionan para evitar cachés obsoletas.

### Formas de ejecución

| Forma | Cuándo conviene | Comentario |
|---|---|---|
| Compose con Docker o Podman (API, trabajador, frontend) | Desarrollo, pruebas y despliegue de un solo servidor | **Camino documentado desde la Fase 1**; SQLite y artefactos en volumen persistente; no incluir secretos en la imagen |
| Imágenes individuales en un orquestador | Escala futura | Diferido; no se necesita Kubernetes para el alcance actual |
| Procesos del host | Solo diagnóstico excepcional | No es el flujo soportado: reintroduce la deriva de dependencias que se quiere evitar |

**Decisión:** el flujo documentado es el contenedor desde la Fase 1, con Docker o Podman. No se necesita Kubernetes ni orquestación para un laboratorio de un solo servidor.

## Despliegue

### Perfil de despliegue de la versión 1.0

- Un servidor con Docker o Podman y Compose.
- Contenedores para API, trabajador y frontend.
- SQLite y artefactos en un volumen persistente compartido.
- Frontend estático servido desde su contenedor o por la API.
- Sin Python ni Node instalados en el host para ejecutar la aplicación.
- Sin Redis, sin PostgreSQL y sin almacenamiento de objetos.

### Requisitos operativos

- La API y el trabajador deben iniciar con la configuración validada; si falta una ruta o una versión incompatible, se falla temprano y con mensaje claro.
- El servicio debe reiniciarse de forma segura: los trabajos interrumpidos se recuperan o se marcan según el estado.
- Salud de la aplicación: endpoint o mecanismo que compruebe proceso, base de datos y espacio de trabajo.
- Registros en consola o archivo con rotación; sin datos sensibles.
- Directorio de datos con permisos restringidos.
- Límites de disco y aviso cuando el espacio sea bajo.
- Actualizaciones con migraciones probadas y posibilidad de volver atrás.

### Seguridad operativa

- No exponer la instancia local a la red sin decidir antes autenticación y TLS.
- No ejecutar como usuario con privilegios innecesarios.
- No montar el socket de Docker o Podman dentro de los contenedores de la aplicación.
- Usar usuario no root en las imágenes y preferir Podman sin root cuando esté disponible.
- No aceptar archivos grandes o rutas arbitrarias sin validación.
- No permitir ejecución de Python del usuario; la consola Jupyter está excluida por [ADR 0002](../adr/0002-excluir-consola-jupyter.md).
- Mantener actualizadas las dependencias con un proceso revisado.

## Respaldo y restauración

- **Base de datos:** copia consistente mediante el mecanismo de copia de seguridad de SQLite, no copiando el archivo en caliente sin garantías.
- **Volumen:** respaldar el volumen persistente completo o los directorios que contiene, con las herramientas del motor de contenedores o desde un contenedor de respaldo; conservar la base y los artefactos juntos.
- **Artefactos:** copia del directorio con manifiesto de checksums.
- **Configuración:** conservar la configuración no secreta y documentar las variables necesarias para restaurar.
- **Frecuencia:** depende del uso; en una instalación personal, al menos antes de actualizaciones y de forma periódica.
- **Restauración de prueba:** debe ensayarse y documentarse. Una copia de seguridad no probada no es una garantía.
- **Retención:** definir cuántas copias se conservan y durante cuánto tiempo.
- No se versionan bases de datos ni resultados de usuarios en Git.

## Observabilidad

- Registros estructurados con correlación entre petición y trabajo.
- Identificador de trabajo, estado, duración y error tipificado.
- Versión del motor y de la configuración en el registro de ejecución.
- Métricas mínimas: trabajos en cola, duración, fallos, tamaño de artefactos, uso de disco.
- No se incorpora una plataforma de observabilidad pesada en la versión 1.0; basta con registros y consultas operativas, siempre que los datos existan.

## Evolución del producto

### Fase 6: multiusuario y escala

Se abordará solo si el producto lo requiere:

1. Autenticación, sesiones y autorización por proyecto.
2. Tabla de usuarios y propietario de proyectos; migración de datos existentes.
3. PostgreSQL si SQLite deja de ser suficiente.
4. Cola externa si hay varios procesos/servidores o requisitos de entrega.
5. Almacenamiento de objetos si los artefactos crecen o se comparten.
6. Auditoría de accesos y cuotas por usuario.

Cada paso debe justificarse con una señal operativa o de producto. No se hará una migración completa "porque algún día".

### Compatibilidad y versionado

- La API se versiona desde el inicio.
- El formato de datos y la semántica del motor tienen versión.
- Las migraciones de esquema se aplican con Alembic.
- Los cambios de semántica numérica que alteren resultados se documentan como cambios de versión del motor.
- Los proyectos guardados y las ejecuciones históricas deben seguir siendo legibles tras una actualización, o existir una migración/exportación explícita.
- Las funcionalidades nuevas se introducen con indicadores o configuración solo si es necesario; no se deja deuda de compatibilidad sin dueño.

### ADR y decisiones

Las decisiones tecnológicas y matemáticas relevantes se registran como Architecture Decision Records:

- Contexto y problema.
- Alternativas.
- Decisión y motivo.
- Consecuencias y fecha de revisión.

Las decisiones aprobadas del plan maestro están registradas en [docs/adr/README.md](../adr/README.md). Las preguntas abiertas no se resolverán por omisión en el código; cuando se cierren, se registrarán como nuevas ADR.

## Hitos y fases

1. **Entorno reproducible:** Compose y Dockerfiles con Docker o Podman, dependencias fijadas dentro de las imágenes, CI básica.
2. **Calidad:** lint, tipos, pruebas unitarias y de integración en compuertas, incluidas Mamdani y TSK.
3. **Empaquetado:** imágenes OCI del backend y del frontend y arranque con Compose documentado.
4. **Operación:** registros, salud, copias de seguridad y restauración.
5. **Versión 1.0 desplegable:** perfil de un servidor con Docker o Podman, Compose, volumen persistente, TSK y cobertura funcional completa, sin consola Jupyter.
6. **Evolución:** evaluación de necesidades de escala, autenticación y migración.

## Tareas accionables

- Elegir y fijar versiones de Python, Node y dependencias.
- Crear `compose.yaml`, Dockerfiles y servicios para API, trabajador y frontend; fijar SQLite y artefactos en un volumen persistente.
- Crear `pyproject.toml`, archivo de bloqueo de Python, `package.json` y archivo de bloqueo del frontend.
- Configurar lint, formato y verificación de tipos.
- Preparar un `.env.example` sin secretos y documentar las variables.
- Configurar la CI con las compuertas de la versión 1.0.
- Documentar el arranque con Docker o Podman + Compose, sin instalar Python/Node en el host.
- Implementar un endpoint o comando de salud.
- Definir el directorio de datos y sus permisos.
- Escribir el manual de operación de copias de seguridad y restauración, y probarlo.
- Construir y verificar las imágenes de ejecución de backend y frontend.
- Revisar licencias de dependencias y datos.
- Mantener actualizado el registro de ADR y registrar nuevas decisiones cuando cambien los supuestos.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Entorno no reproducible | Imágenes fijadas, archivos de bloqueo y CI dentro de contenedores |
| Dependencias actuales incompatibles con la pila tecnológica | Prueba temprana de instalación y matriz mínima de versiones |
| Seguridad insuficiente para exponer la instancia | No exponer sin autenticación/TLS; límites; revisión antes de red |
| Pérdida de datos por copia de seguridad no probada | Manual de operación y prueba periódica de restauración |
| Diferencias entre Docker y Podman | Usar solo funciones comunes, registrar el motor usado y probar el otro en hitos cuando esté disponible |
| Permisos de volúmenes entre host y contenedor | Usuario no root con UID documentado; pruebas de escritura de SQLite y artefactos |
| Primer build lento o imágenes grandes | Cachés, etapas múltiples y revisión del tamaño en hitos; no retirar los contenedores del flujo |
| Actualizaciones que rompen resultados históricos | Versionado de motor y esquema; migraciones; compatibilidad leída/exportada |
| Deuda de dependencias no mantenidas | Revisión periódica y política de actualización |
| CI lenta que se desactiva | Separar compuertas rápidas y lentas; medir tiempos |
| Documentación desactualizada | Documentación junto al cambio y revisión en hitos |
| Licencias de datos externos | Inventario y autorización antes de redistribuir datos de prueba |

## Criterios de verificación y aceptación

- Un miembro nuevo del equipo puede levantar API, trabajador y frontend con Docker o Podman y Compose siguiendo el README, sin instalar Python ni Node en el host.
- El entorno se reproduce con las versiones fijadas.
- Las compuertas de lint, tipos, unitarias e integración están definidas y activas.
- Las compuertas de calidad se ejecutan dentro de las imágenes y el CI no instala el stack Python/Node en el host.
- Existe una compilación reproducible del backend y del frontend.
- La CI ejecuta las pruebas de Mamdani y TSK y no certifica una versión sin ambos tipos de inferencia.
- El despliegue de la versión 1.0 no requiere servicios externos más allá de un servidor y almacenamiento local.
- API, trabajador y frontend funcionan con el mismo `compose.yaml` en Docker o Podman, y SQLite/artefactos sobreviven a la recreación de servicios.
- Hay un procedimiento de copia de seguridad y restauración probado.
- Los datos y secretos no están versionados.
- Las versiones de aplicación, esquema y motor se pueden consultar.
- Las decisiones aprobadas están registradas como ADR.
- La ruta de evolución a multiusuario/PostgreSQL/objetos está documentada y condicionada a señales concretas.

## Preguntas abiertas no bloqueantes

1. ¿Cuál será la plataforma de alojamiento y el sistema operativo del servidor?
2. ¿El proyecto se alojará en un servicio que dicte el CI (por ejemplo, GitHub) o en infraestructura propia?
3. ¿Hay requisitos de disponibilidad, retención o tamaño de datos?
4. ¿Quién administrará copias de seguridad y actualizaciones?
5. ¿Qué licencia y política de contribución se adoptarán? *(Resuelta para la licencia: **Apache-2.0** en [ADR 0013](../adr/0013-licencia-apache-2-0.md).)*
6. ¿Se necesita integración con una plataforma educativa o institucional?
