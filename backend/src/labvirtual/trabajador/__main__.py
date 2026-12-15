"""Trabajador mínimo que mantiene el proceso vivo hasta recibir una señal."""

from __future__ import annotations

import logging
import os
import signal
import threading


def _configure_logging() -> None:
    level_name = os.environ.get("LABVIRTUAL_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, None)
    if not isinstance(level, int):
        raise SystemExit(f"Nivel de registro no soportado: {level_name!r}.")
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def main() -> None:
    _configure_logging()
    logger = logging.getLogger("labvirtual.trabajador")
    stop = threading.Event()

    def request_stop(signum: int, _frame: object) -> None:
        logger.info("Señal %s recibida; cerrando el trabajador.", signum)
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    logger.info(
        "Trabajador iniciado en modo de espera; la cola persistente se implementará en la Fase 2."
    )
    while not stop.wait(30.0):
        logger.debug("Sin trabajos encolados en este hito.")
    logger.info("Trabajador detenido.")


if __name__ == "__main__":
    main()
