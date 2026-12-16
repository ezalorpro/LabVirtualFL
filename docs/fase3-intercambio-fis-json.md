# Fase 3 · Intercambio FIS/JSON

- **Estado:** implementado con vista previa, confirmación explícita y reporte de pérdidas.
- **Formatos:** JSON de intercambio del laboratorio (sin pérdidas) y FIS de MATLAB/Fuzzy Logic Toolbox (subconjunto documentado, Mamdani y Sugeno).
- **JSON heredado:** el adaptador importa `[entradas, salidas, reglas]` como sistema Mamdani con pérdidas declaradas. La estructura se contrastó con muestras públicas del repositorio legado sin copiarlas al laboratorio.

## API y UI

- `GET /api/v1/fuzzy-systems/{id}/export?format=json|fis`: descarga el archivo con `Content-Disposition`.
- `GET /api/v1/fuzzy-systems/{id}/export/preview?format=...`: devuelve nombre de archivo y lista de pérdidas sin descargar.
- `POST /api/v1/projects/{id}/fuzzy-systems/import`: con `confirm=false` valida y devuelve una vista previa y las pérdidas; no persiste. Con `confirm=true` crea un sistema nuevo (nunca sobrescribe uno existente) y devuelve el recurso creado. Un nombre duplicado responde 409.

La UI de sistemas difusos añade exportación JSON/FIS, informe de pérdidas por sistema e importación desde archivo `.json` o `.fis` con vista previa antes de confirmar. Los errores de formato se presentan en español y no se persiste nada hasta la confirmación.

## JSON heredado soportado

- Formato de tres listas: entradas, salidas y reglas. Cada variable declara `nombre`, `etiquetas` (con `nombre`, `mf` y `definicion`) y `rango`; las salidas añaden `metodo` de defuzzificación.
- Se importa como Mamdani con los operadores por defecto del legado: AND `min`, OR `max`, negación estándar, implicación `min`, agregación `max`, resolución `501` y política `clip` para entradas fuera de rango. Estas decisiones se informan en `losses`.
- Los parámetros `gaussmf` y `gauss2mf` se convierten del orden heredado `(sigma, media)` al orden del laboratorio `(media, sigma)`; también se informa en `losses`.
- Cada regla heredada es `[antecedentes, consecuentes, lógica]`: los antecedentes son `[etiqueta, índice_entrada, negado]`, los consecuentes `[etiqueta, índice_salida, peso]` y `lógica` booleana (`true` = AND, `false` = OR). Los índices son cero-based.
- Funciones de membresía no soportadas (`piecemf`, `sigmoid` u otras), índices fuera de rango, términos inexistentes, métodos de defuzzificación desconocidos o estructuras vacías producen errores estables (`funcion_membresia_no_soportada`, `json_legado_invalido`, `termino_inexistente`, `metodo_defuzzificacion_no_soportado`).
- La UI admite `.json` (nativo o heredado) y `.fis`, muestra la vista previa con las pérdidas y solo persiste al confirmar.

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

- `backend/tests/test_fuzzy_exchange.py`: JSON nativo sin pérdidas, rechazo de listas heredadas vacías, FIS Mamdani y Sugeno con comparación de evaluaciones antes/después, reporte de pérdidas y rechazo de contenido inválido o no soportado.
- `backend/tests/test_legacy_json_import.py`: importación del JSON heredado con conversión gaussiana, AND/OR, negación, pesos, configuración 501/clip, pérdidas, errores de estructura y flujo API de vista previa/confirmación.
- `backend/tests/test_api_fuzzy_exchange.py`: descarga JSON/FIS, vista previa de exportación, vista previa de importación sin persistir, confirmación, conflicto de nombre, FIS inválido y JSON heredado.
