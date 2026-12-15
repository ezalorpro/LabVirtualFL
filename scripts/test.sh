#!/bin/sh
# Ejecuta la suite de pruebas dentro del contenedor del backend.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
exec ./scripts/compose.sh run --rm --no-deps api pytest "$@"
