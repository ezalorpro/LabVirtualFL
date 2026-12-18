# Fase 3 · Catálogo de ejemplos

- **Estado:** catálogo con cuatro proyectos de ejemplo propios, sin copiar datos del legado.
- **Ejemplos:** PID para planta de primer orden, control Mamdani básico, control TSK básico y **Mamdani PD avanzado con superficie 3D**.
- **Ejemplo avanzado (`mamdani-pd-advanced`):**
  - Planta de segundo orden nominal y la misma planta con retardo de 0,2 s.
  - Sistema Mamdani de dos entradas (`error` y derivada del error) con cinco términos por variable, 25 reglas y salida de control en `[-4, 4]`.
  - Controlador híbrido PID difuso: derivada filtrada, bloque difuso, integrador del error, suma y saturación a `±3`; además un PID clásico de referencia.
  - Cuatro simulaciones preconfiguradas que se encolan y ejecutan al crear el proyecto: escalón unitario con el controlador difuso, escalón con el PID de referencia, planta con retardo y referencia aplicada en `t = 1,5 s`.
  - La superficie `error × derivada → control` se explora en 3D desde «Sistemas difusos»; las cuatro ejecuciones se comparan y grafican desde «Simulaciones» y «Comparación».
- **API:**
  - `GET /api/v1/examples`: resumen, etiquetas y conteo de recursos.
  - `POST /api/v1/examples/{id}/instantiate`: crea un proyecto nuevo con plantas, sistemas difusos, controladores y, si el ejemplo los declara, simulaciones encoladas para el trabajador; acepta un `name` opcional para el proyecto. Un id inexistente devuelve 404 `ejemplo_no_encontrado`.
- **UI:** el panel «Catálogo de ejemplos» muestra los ejemplos, el conteo de recursos y, cuando corresponde, el número de simulaciones que se ejecutarán automáticamente; al crear el proyecto lo selecciona y abre el resumen.
- **Bloqueo declarado:** los ejemplos son plantillas didácticas propias. El catálogo curado del legado (22 JSON y 8 FIS) está **bloqueado** por licencia y clasificación pendientes; no se copiaron datos. Ver bloqueo B-01 en [inventario de pendientes](inventario-pendientes.md).

## Pruebas

- `backend/tests/test_api_examples.py`: catálogo, instanciación PID con nombre personalizado, instanciación Mamdani/TSK, ejemplo avanzado con 2 plantas, 2 controladores, 4 simulaciones encoladas, 25 reglas, superficie 2D calculable, recursos persistidos y ejemplo inexistente.
- `frontend/tests/e2e/ui.spec.ts`: crea el ejemplo avanzado desde el catálogo, espera las cuatro simulaciones en estado `succeeded` y calcula la superficie 3D del sistema Mamdani.
