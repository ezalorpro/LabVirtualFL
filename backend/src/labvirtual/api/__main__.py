"""Arranque de la API de desarrollo leyendo configuración del entorno."""

from __future__ import annotations

import os

import uvicorn


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise SystemExit(f"La variable {name} debe ser un entero; se recibió {raw!r}.") from exc
    if value < 1 or value > 65535:
        raise SystemExit(f"La variable {name} debe estar entre 1 y 65535; se recibió {value}.")
    return value


def main() -> None:
    host = os.environ.get("LABVIRTUAL_API_HOST", "127.0.0.1")
    port = _env_int("LABVIRTUAL_API_PORT", 18080)
    log_level = os.environ.get("LABVIRTUAL_LOG_LEVEL", "info").lower()
    if log_level not in {"critical", "error", "warning", "info", "debug", "trace"}:
        raise SystemExit(f"Nivel de registro no soportado: {log_level!r}.")
    uvicorn.run(
        "labvirtual.api.app:app",
        host=host,
        port=port,
        log_level=log_level,
    )


if __name__ == "__main__":
    main()
