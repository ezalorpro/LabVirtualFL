# 0013 · Licencia Apache 2.0 para el proyecto

- **Estado:** aprobada
- **Fecha:** 2026-12-19
- **Ámbito:** licencias, distribución

## Contexto

Al hacer público el repositorio, el código carecía de un archivo `LICENSE`, quedando bajo todos los derechos reservados por defecto (bloqueo `B-03` del inventario de pendientes). Además, la [ADR 0005](0005-datos-del-legado.md) y la [ADR 0012](0012-rediseno-workbench-ide-y-ampliacion-ingenieria.md) mantenían la licencia del proyecto como pendiente antes de considerar cualquier distribución o incorporación de ejemplos del legado.

Las dependencias de ejecución revisadas (`alembic`, `control`, `fastapi`, `numpy`, `pydantic`, `scipy`, `sqlalchemy`, `uvicorn`, `react`, `react-dom`) usan licencias permisivas (`MIT` y `BSD-3-Clause`); en desarrollo aparecen también `Apache-2.0` y `MPL-2.0`. No existen incompatibilidades con una licencia permisiva moderna.

## Alternativas

1. **Mantener sin licencia (todos los derechos reservados):** bloquea adopción, docencia y contribuciones externas.
2. **MIT:** muy simple, pero sin cláusula explícita de concesión de patentes ni requisito de marcar cambios.
3. **GPL-3.0 / AGPL-3.0:** copyleft estricto que dificulta la integración en entornos académicos o empresariales con restricciones internas.
4. **Apache License 2.0:** permisiva, compatible con uso académico y comercial, exige atribución/aviso de cambios e incluye concesión explícita de patentes y exención de garantía.

## Decisión

Se aprueba la alternativa 4 (**Apache License 2.0**):

- Se publica el texto oficial íntegro en [LICENSE](../../LICENSE) y el aviso de autoría en [NOTICE](../../NOTICE).
- Se declara `Apache-2.0` en `backend/pyproject.toml` y `frontend/package.json`.
- Las imágenes de contenedor (`backend/Dockerfile` y `frontend/Dockerfile`) copian `LICENSE` y `NOTICE` en `/usr/share/licenses/labvirtual/` y en `/app/` para que toda distribución incluya copia de la licencia.
- Queda cerrado el bloqueo **`B-03`** (`P-14`) y resuelta la cláusula de licencia del propio proyecto mencionada en las ADR 0005 y 0012.
- Los bloqueos **`B-01`** (catálogo curado del legado) y **`B-02`** (corpus comparativo/validación de paridad) **siguen abiertos**: no se incorpora ningún archivo del legado sin acordar su selección y licencia específica.

## Consecuencias

- El código propio de LabVirtualFL puede usarse, estudiarse, modificarse y distribuirse bajo Apache 2.0 manteniendo `LICENSE` y `NOTICE`.
- Los planes y documentos previos que dejaban la licencia pendiente se actualizan o enlazan a esta ADR como decisión vigente.
- Antes de distribuir imágenes públicas en Fase 5 conviene completar un inventario automatizado de avisos de terceros (SBOM / `THIRD_PARTY_NOTICES`) para las dependencias empaquetadas.

## Referencias

- [LICENSE](../../LICENSE)
- [NOTICE](../../NOTICE)
- [ADR 0005 · Datos, formatos y código del legado](0005-datos-del-legado.md)
- [ADR 0012 · Rediseño Workbench IDE y ampliación de ingeniería](0012-rediseno-workbench-ide-y-ampliacion-ingenieria.md)
- [Inventario de pendientes](../inventario-pendientes.md)
