#!/bin/sh
# Ejecuta Docker o Podman con Compose usando el motor disponible en el host.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
ENGINE=${CONTAINER_ENGINE:-}

if [ -z "$ENGINE" ]; then
    if command -v podman >/dev/null 2>&1 \
        && command -v podman-compose >/dev/null 2>&1 \
        && [ "$(podman info --format '{{.Host.Security.Rootless}}' 2>/dev/null || true)" = "true" ]; then
        ENGINE=podman
    elif command -v docker >/dev/null 2>&1; then
        ENGINE=docker
    elif command -v podman >/dev/null 2>&1; then
        ENGINE=podman
    else
        echo "No se encontró Docker ni Podman. Instala un motor de contenedores con Compose." >&2
        exit 1
    fi
fi

cd "$ROOT"

if [ "$ENGINE" = podman ] && command -v podman-compose >/dev/null 2>&1; then
    # Podman sin root mapea el UID del contenedor a un subuid; keep-id conserva
    # el UID del host para los bind mounts. --in-pod false evita el conflicto
    # entre pod y userns que introduce podman-compose por defecto.
    exec podman-compose --in-pod false \
        -f "$ROOT/compose.yaml" -f "$ROOT/compose.podman.yaml" "$@"
fi

if ! "$ENGINE" compose version >/dev/null 2>&1; then
    echo "El motor '$ENGINE' no tiene el subcomando compose disponible." >&2
    exit 1
fi

exec "$ENGINE" compose "$@"
