#!/bin/sh
# Ejecuta las compuertas de calidad dentro de los contenedores.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

echo "== Compuertas del backend (ruff, mypy, pytest) =="
./scripts/compose.sh run --rm --no-deps api sh -c '
    ruff check src tests &&
    ruff format --check src tests &&
    mypy &&
    pytest
'

echo "== Compilación del frontend =="
./scripts/compose.sh run --rm --no-deps frontend pnpm build
