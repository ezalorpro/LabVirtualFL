# Fase 3 · Catálogo de ejemplos

- **Estado:** catálogo con tres proyectos de ejemplo propios, sin copiar datos del legado.
- **Ejemplos:** PID para planta de primer orden, control Mamdani básico y control TSK básico.
- **API:**
  - `GET /api/v1/examples`: resumen, etiquetas y conteo de recursos.
  - `POST /api/v1/examples/{id}/instantiate`: crea un proyecto nuevo con los recursos del ejemplo; acepta un `name` opcional para el proyecto. Un id inexistente devuelve 404 `ejemplo_no_encontrado`.
- **UI:** el panel «Catálogo de ejemplos» muestra los ejemplos y crea el proyecto seleccionándolo automáticamente.
- **Bloqueo declarado:** los ejemplos son plantillas didácticas propias. El catálogo curado del legado (22 JSON y 8 FIS) está **bloqueado** por licencia y clasificación pendientes; no se copiaron datos. Ver bloqueo B-01 en [inventario de pendientes](inventario-pendientes.md).

## Pruebas

- `backend/tests/test_api_examples.py`: catálogo, instanciación PID con nombre personalizado, instanciación Mamdani/TSK, recursos persistidos y ejemplo inexistente.
