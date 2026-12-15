# Fase 3 · Intercambio FIS/JSON

- **Estado:** implementado con vista previa, confirmación explícita y reporte de pérdidas.
- **Formatos:** JSON de intercambio del laboratorio (sin pérdidas) y FIS de MATLAB/Fuzzy Logic Toolbox (subconjunto documentado, Mamdani y Sugeno).
- **Pendiente declarado:** el JSON heredado `[entradas, salidas, reglas]` no se importa todavía; se rechaza con el código `json_legado_no_soportado` para no adivinar el esquema sin muestras licenciadas.

## API y UI

- `GET /api/v1/fuzzy-systems/{id}/export?format=json|fis`: descarga el archivo con `Content-Disposition`.
- `GET /api/v1/fuzzy-systems/{id}/export/preview?format=...`: devuelve nombre de archivo y lista de pérdidas sin descargar.
- `POST /api/v1/projects/{id}/fuzzy-systems/import`: con `confirm=false` valida y devuelve una vista previa y las pérdidas; no persiste. Con `confirm=true` crea un sistema nuevo (nunca sobrescribe uno existente) y devuelve el recurso creado. Un nombre duplicado responde 409.

La UI de sistemas difusos añade exportación JSON/FIS, informe de pérdidas por sistema e importación desde archivo `.json` o `.fis` con vista previa antes de confirmar. Los errores de formato se presentan en español y no se persiste nada hasta la confirmación.

## FIS soportado

- Secciones `[System]`, `[InputN]`, `[OutputN]` y `[Rules]`.
- Funciones de membresía del laboratorio: `trimf`, `trapmf`, `gaussmf`, `gauss2mf`, `sigmf`, `dsigmf`, `psigmf`, `smf`, `zmf`, `pimf`, `gbellmf`.
- Operadores `AndMethod` `min`/`prod` (`product` tolerado), `OrMethod` `max`, `ImpMethod` `min`/`prod`, `AggMethod` `max`; defuzzificación `centroid`, `bisector`, `mom`, `som`, `lom` y TSK `wtaver`.
- Reglas con índice de término por entrada y por salida, negación mediante índice negativo, pesos de consecuente y peso de regla combinado en los consecuentes. Un índice `0` omite esa variable; una regla sin antecedentes o consecuentes activos es inválida.
- TSK: funciones de salida `constant` y `linear`; los parámetros lineales se interpretan como coeficientes de las entradas en orden seguidos de la constante.

## Pérdidas declaradas

La exportación FIS informa cuando se pierden o transforman datos:

- unidades de variables;
- etiquetas de reglas;
- reglas deshabilitadas (no se exportan);
- conectores OR con varios antecedentes (se exportan como AND);
- métodos de defuzzificación distintos por salida (FIS solo admite uno por sistema);
- resolución de malla Mamdani distinta de 1001;
- política de entrada fuera de rango distinta de `error`.

Al importar, el sistema resultante usa resolución 1001 y política de error cuando el formato no puede conservarlas. El reporte de importación también indica cuando el método de defuzzificación único de FIS se aplica a varias salidas Mamdani. La ida y vuelta conserva el comportamiento salvo esas pérdidas declaradas.

## Pruebas

- `backend/tests/test_fuzzy_exchange.py`: JSON nativo sin pérdidas, rechazo del JSON heredado, FIS Mamdani y Sugeno con comparación de evaluaciones antes/después, reporte de pérdidas y rechazo de contenido inválido o no soportado.
- `backend/tests/test_api_fuzzy_exchange.py`: descarga JSON/FIS, vista previa de exportación, vista previa de importación sin persistir, confirmación, conflicto de nombre, FIS inválido y JSON heredado.
