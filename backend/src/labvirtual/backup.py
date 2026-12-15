"""CLI para respaldar y restaurar los datos locales del laboratorio."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path

from labvirtual.config import Settings
from labvirtual.infrastructure.backup import BackupError, create_backup, restore_backup


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m labvirtual.backup",
        description="Respaldo y restauración de la base SQLite y los artefactos.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    create = subparsers.add_parser("create", help="Crea un respaldo .tar.gz")
    create.add_argument(
        "--output",
        type=Path,
        help="Archivo de destino; por defecto data/backups/labvirtual-<fecha>.tar.gz",
    )
    restore = subparsers.add_parser("restore", help="Restaura un respaldo .tar.gz")
    restore.add_argument("archive", type=Path)
    restore.add_argument(
        "--force",
        action="store_true",
        help="Sobrescribe la base y los artefactos existentes",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = Settings.from_env()
    try:
        if args.command == "create":
            settings.ensure_directories()
            destination = args.output
            if destination is None:
                stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
                destination = settings.data_dir / "backups" / f"labvirtual-{stamp}.tar.gz"
            path = create_backup(settings, destination)
            print(f"Respaldo creado: {path}")
            return 0
        restore_backup(settings, args.archive, force=args.force)
        print(f"Respaldo restaurado desde: {args.archive}")
        return 0
    except BackupError as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
