#!/bin/sh
# Levanta el entorno, ejecuta las pruebas E2E de interfaz y lo detiene.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

cleanup() {
    ./scripts/compose.sh down >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

./scripts/compose.sh up -d --build

wait_for() {
    description=$1
    shift
    attempts=0
    while ! "$@" >/dev/null 2>&1; do
        attempts=$((attempts + 1))
        if [ "$attempts" -ge 60 ]; then
            echo "No se pudo esperar a ${description}." >&2
            exit 1
        fi
        sleep 1
    done
}

wait_for "la API" ./scripts/compose.sh exec -T api python -c \
    "import urllib.request; urllib.request.urlopen('http://127.0.0.1:18080/health')"
wait_for "el frontend" ./scripts/compose.sh exec -T frontend node -e \
    "Promise.all([fetch('http://127.0.0.1:5173/'), fetch('http://127.0.0.1:5173/src/main.tsx'), fetch('http://127.0.0.1:5173/src/App.tsx')]).then((responses) => process.exit(responses.every((response) => response.ok) ? 0 : 1)).catch(() => process.exit(1))"

./scripts/compose.sh --profile e2e build e2e
./scripts/compose.sh --profile e2e run --rm --no-deps e2e pnpm exec playwright test "$@"
