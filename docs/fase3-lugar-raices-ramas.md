# Fase 3 · Ramas y puntos de bifurcación del lugar de las raíces

- **Estado:** el lugar de las raíces sigue las ramas por proximidad entre ganancias consecutivas y detecta puntos de bifurcación reales.
- **Algoritmo de ramas:** asignación voraz por distancia euclídea compleja entre las raíces de una ganancia y la siguiente; cada rama conserva una raíz por ganancia.
- **Puntos de bifurcación:** se resuelve el wronskiano `den'·num − den·num'`, se descartan raíces complejas y ganancias fuera de `(0, max_gain]`, se comprueba el residuo de `den + K·num` y se deduplican.
- **API:** `GET /plants/{id}/analysis/root-locus` añade `branches` (lista de ramas con pares complejos) y `branch_points` (`gain`, `root`). El campo `roots` mantiene el orden por ganancia.
- **UI:** el gráfico dibuja las ramas, marca los puntos de bifurcación con rombos y muestra su ganancia y raíz; la tabla y la leyenda se actualizan.
- **Límite:** la asignación es voraz y puede ser ambigua en cruces múltiples muy próximos; no se calculan multiplicidades ni puntos complejos.

## Pruebas

- `backend/tests/test_root_locus_branches.py`: planta integradora doble con bifurcación en `s=-1, K=1`, conservación de raíces por rama, planta de primer orden sin bifurcaciones y respuesta de la API.
