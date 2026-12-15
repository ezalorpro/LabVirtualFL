# 0002 · Exclusión completa de la consola Jupyter y de los prototipos de Main Console

- **Estado:** aprobada
- **Fecha:** 2026-12-15
- **Ámbito:** producto, seguridad, alcance

## Contexto

El repositorio legado incluye una variante `Main Console` con una pestaña `Terminal` basada en Jupyter, además de widgets experimentales de visualización. La consola permite ejecutar código Python arbitrario, modificar `sys.path` y operar con el entorno del usuario. El propio código advierte que el widget no funciona con el ejecutable empaquetado. Llevar esa capacidad a una aplicación web introduce ejecución de código remoto, acceso a archivos, escape del entorno y requisitos de aislamiento y auditoría que no forman parte del núcleo del laboratorio de control.

## Alternativas

1. **Incluir la consola en la versión 1.0:** requiere un sandbox de kernels, autenticación, cuotas, auditoría y un plan de seguridad completo.
2. **Mantenerla como módulo aislado opcional:** reduce el riesgo del proceso principal, pero conserva una superficie de ataque y un requisito de mantenimiento.
3. **Excluirla completamente del producto:** el laboratorio no ejecuta código del usuario y se concentra en el diseño y la simulación de control.
4. **Reemplazarla por una consola de comandos del dominio:** enseñar a operar el laboratorio mediante acciones estructuradas, sin ejecución de Python libre.

## Decisión

Se aprueba la alternativa 3. La consola Jupyter queda **completamente fuera del producto**: no se implementa, no se planifica como extensión y no se incorporan los prototipos PyVista o notebooks de `Main Console`. `Main Console` se conserva únicamente como evidencia histórica y fuente de inventario en la auditoría.

## Consecuencias

- El producto no ofrece ejecución de código Python libre ni una terminal.
- Se elimina el riesgo de ejecución remota de código desde la interfaz web y se simplifica el despliegue.
- Queda fuera una forma de experimentación abierta con Python; quien la necesite podrá usar su propio entorno o Jupyter externo, sin integración con la aplicación.
- No se incluye en el roadmap ni se planifica como extensión. Un cambio futuro de alcance exigiría una nueva ADR con análisis de seguridad; no se presume aprobado.

## Referencias

- [Auditoría del legado, D10](../plans/01-auditoria-legado.md)
- [Plan maestro](../plans/00-plan-maestro.md)
