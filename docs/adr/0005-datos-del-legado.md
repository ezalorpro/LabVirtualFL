# 0005 · Datos, formatos y código del legado

- **Estado:** aprobada (la cláusula sobre la licencia del nuevo proyecto queda resuelta por [ADR 0013](0013-licencia-apache-2-0.md))
- **Fecha:** 2026-12-15
- **Ámbito:** migración, interoperabilidad, licencias

## Contexto

El legado no tiene una base de datos ni un historial de simulaciones; solo tiene controladores en JSON/FIS, ejemplos, tablas de comparación y código acoplado a Qt y a bibliotecas copiadas. Importar automáticamente esos archivos permitiría reutilizar diseños, pero también arrastraría selecciones de operadores, resoluciones y pérdidas de información no documentadas. Copiar código o datos sin revisar licencias añade un riesgo legal.

## Alternativas

1. **Migrar automáticamente todos los JSON/FIS:** rápido para reutilizar ejemplos, pero opaco y propenso a errores.
2. **No admitir formatos del legado:** reduce alcance, pero pierde interoperabilidad valiosa.
3. **No migración automática; importación/exportación asistida como capacidad del producto:** convierte cada archivo en un diseño nuevo con validación, vista previa y reporte de pérdidas.

## Decisión

Se aprueba la alternativa 3:

- No se migran datos automáticamente en la versión 1.0.
- No se reutiliza código del legado; el nuevo dominio se implementa desde las definiciones y la evidencia de la tesis.
- Se incluye importación/exportación FIS y JSON en la versión 1.0, con validación, vista previa y reporte de pérdidas; también se admiten FIS TSK cuando el formato lo permita.
- Los ejemplos de `Ejemplo de controladores difusos` y el material de `comparisonFiles` son candidatos a plantillas y datos de prueba, pero requieren clasificación, procedencia y revisión de licencia antes de incorporarse al repositorio.
- La licencia del nuevo proyecto y los derechos sobre los datos del legado siguen pendientes de definición; no bloquean el núcleo de dominio mientras no se incorporen esos datos.

## Consecuencias

- Los controladores heredados no aparecen automáticamente en la aplicación.
- El importador debe informar negaciones de salida, pesos por salida, métodos de defuzzificación y conversiones TSK no representables.
- Se evita perpetuar los defectos del legado y se mantiene un rastro de procedencia.
- Toda incorporación de archivos de MATLAB/SciLab o ejemplos requiere revisión de licencia.

## Referencias

- [Auditoría del legado](../plans/01-auditoria-legado.md)
- [Persistencia y migración](../plans/04-persistencia-sqlite.md)
- [ADR 0013 · Licencia Apache 2.0](0013-licencia-apache-2-0.md)
- [Pruebas y datos de referencia](../plans/06-pruebas-verificacion-matematica.md)
