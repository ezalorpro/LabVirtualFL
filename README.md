# Laboratorio Virtual de Control con Lógica Difusa

Repositorio de trabajo para la reimaginación del antiguo *Laboratorio Virtual de sistemas de control clásicos y difusos* (Python + NumPy + Qt5/PySide2) como una aplicación web moderna de laboratorio de control con lógica difusa, Mamdani y Takagi-Sugeno-Kang, base de datos y todas las capacidades del legado ampliadas.

> **Estado: M0 cerrado — Fase 0 aprobada.** Las decisiones de producto y arquitectura están aprobadas y registradas en [docs/adr/](docs/adr/README.md). La Fase 1 de implementación aún no ha comenzado; este repositorio contiene por ahora únicamente documentación.

## Contexto

- Proyecto legado: [ezalorpro/LaboratorioDeControl](https://github.com/ezalorpro/LaboratorioDeControl), carpeta `Main aplication`, revisado en el commit `ac286214f9a4b32298aa1caec808717f4b2d9a29` (15 de marzo de 2020).
- Tesis: *Laboratorio virtual de sistemas de control clásicos y difusos utilizando software libre* (marzo de 2020, 153 páginas). El PDF adjunto al encargo coincide, por SHA-256, con `Archivos latex - tesis/principalTesis.pdf` del repositorio legado. El root también contiene las fuentes LaTeX, la bibliografía, los anexos y figuras, además de los archivos de comparación y ejemplos de controladores.
- Punto de partida técnico: Python, NumPy, SciPy, Qt5 mediante PySide2, controladores difusos Mamdani construidos sobre una copia vendorizada de scikit-fuzzy 0.4.1, persistencia de controladores en archivos JSON/FIS y una variante `Main Console` con consola Jupyter.
- Principio rector: **rediseñar desde el dominio**, no portar el código legado ni reproducir su interfaz. El código original se usa como inventario de conocimiento y como material de auditoría, no como arquitectura de destino.

## Qué contiene este repositorio

- `docs/plans/00-plan-maestro.md`: visión, alcance completo del producto, decisiones aprobadas, fases y criterios de aceptación.
- `docs/plans/01-auditoria-legado.md`: hechos verificados del código y la tesis, defectos observados y qué se puede/no se puede reutilizar.
- `docs/plans/02-dominio-motor-difuso.md`: modelo del dominio difuso, Mamdani, Takagi-Sugeno-Kang y semántica matemática propuesta.
- `docs/plans/03-arquitectura-backend.md`: separación de dominio, servicios, persistencia e interfaz.
- `docs/plans/04-persistencia-sqlite.md`: esquema propuesto y camino de migración.
- `docs/plans/05-ui-ux-web.md`: arquitectura de información, flujos, pantallas y accesibilidad.
- `docs/plans/06-pruebas-verificacion-matematica.md`: estrategia de pruebas y validación numérica.
- `docs/plans/07-infraestructura-despliegue-evolucion.md`: entorno, calidad, empaquetado y evolución.

Índice con enlaces y convenciones de lectura: [docs/plans/README.md](docs/plans/README.md).

Las decisiones bloqueantes de M0 ya están aprobadas y registradas como [ADR](docs/adr/README.md); las preguntas que quedan abiertas son detalles no bloqueantes. Los planes distinguen:

- **Hecho verificado:** observado directamente en el repositorio o en la tesis.
- **Propuesta:** recomendación del plan, sujeta a aprobación.
- **Supuesto:** hipótesis de trabajo que debe validarse.
- **Pendiente:** información o decisión que falta.

## Siguiente paso

El plan maestro y las decisiones de M0 están aprobados. El siguiente paso es iniciar la Fase 1 con el contrato de los motores Mamdani/TSK y los casos de validación iniciales. No se plantea un producto mínimo: las fases son incrementos de entrega, no un recorte del alcance final. La consola Jupyter quedó completamente excluida del producto.

## Licencia

Pendiente de definir. Cualquier reutilización futura de código o datos del proyecto legado deberá revisar antes las licencias de los componentes originales y de las librerías vendorizadas.
