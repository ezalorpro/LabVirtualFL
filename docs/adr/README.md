# Decisiones de arquitectura

Registro de las decisiones aprobadas en la Fase 0 (M0). Una decisión aprobada no se reescribe en silencio: si cambia, se crea una nueva ADR que la reemplace y se actualiza el estado de la anterior.

| ADR | Decisión | Estado |
|---|---|---|
| [0001](./0001-producto-local-monousuario.md) | Modo local monousuario para la versión 1.0 | Aprobada |
| [0002](./0002-excluir-consola-jupyter.md) | Exclusión completa de la consola Jupyter y de los prototipos de `Main Console` | Aprobada |
| [0003](./0003-pila-tecnologica-y-ejecucion.md) | Pila tecnológica, persistencia y ejecución | Aprobada |
| [0004](./0004-motores-mamdani-tsk.md) | Motores propios Mamdani y TSK, alcance de TSK y operadores | Aprobada |
| [0005](./0005-datos-del-legado.md) | Datos, formatos y código del legado | Aprobada (licencia del proyecto resuelta por ADR 0013) |
| [0006](./0006-alcance-completo-por-fases.md) | Alcance completo por fases, sin producto mínimo | Aprobada |
| [0007](./0007-entorno-contenedor-desde-el-inicio.md) | Entorno contenedor desde el inicio con Docker o Podman | Aprobada |
| [0008](./0008-etapa-final-mejora-ui-ux.md) | Etapa final de mejora de UI/UX antes de la versión 1.0 | Aprobada (ampliada por ADR 0012) |
| [0009](./0009-bloques-hibridos-y-condicionamiento-planta.md) | Controladores híbridos por composición de bloques y bloques de planta | Aprobada |
| [0010](./0010-analisis-persistidos-como-artefactos.md) | Análisis y sintonizaciones persistidos como registros y artefactos del proyecto | Aprobada |
| [0011](./0011-plantas-espacio-estados-retardo-discretizacion.md) | Plantas en espacio de estados, retardo continuo y discretización | Aprobada |
| [0012](./0012-rediseno-workbench-ide-y-ampliacion-ingenieria.md) | Rediseño Control Workbench IDE con Canvas del Lazo, Drill-Down y ampliaciones de ingeniería | Aprobada |
| [0013](./0013-licencia-apache-2-0.md) | Licencia Apache 2.0 para el proyecto y cierre de B-03 | Aprobada |

La justificación ampliada de cada decisión está en los planes enlazados desde [docs/plans/README.md](../plans/README.md).

Para nuevas decisiones, parte de [TEMPLATE.md](./TEMPLATE.md). Una ADR aprobada no se modifica: si cambia la decisión, se crea otra que la reemplace y se actualiza su estado.
