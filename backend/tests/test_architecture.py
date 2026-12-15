"""Comprueba que el dominio permanece puro y aislado de capas superiores."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

FORBIDDEN_IMPORTS = {
    "alembic",
    "fastapi",
    "flask",
    "http",
    "httpx",
    "io",
    "os",
    "pathlib",
    "pydantic",
    "PyQt5",
    "PyQt6",
    "PySide2",
    "PySide6",
    "qtpy",
    "requests",
    "socket",
    "sqlalchemy",
    "sqlite3",
    "starlette",
    "subprocess",
    "urllib",
}

ALLOWED_EXTERNAL_IMPORTS = {
    "__future__",
    "collections",
    "dataclasses",
    "enum",
    "math",
    "numbers",
    "numpy",
    "types",
    "typing",
}


def _domain_files() -> list[Path]:
    root = Path(__file__).resolve().parents[1] / "src" / "labvirtual" / "domain"
    return sorted(path for path in root.rglob("*.py"))


def test_domain_has_no_forbidden_imports_or_side_effect_names() -> None:
    files = _domain_files()
    assert files, "No se encontraron módulos de dominio"
    violations: list[str] = []
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in FORBIDDEN_IMPORTS:
                        violations.append(f"{path}: importa {alias.name}")
                    elif root not in ALLOWED_EXTERNAL_IMPORTS:
                        violations.append(f"{path}: import externo no permitido {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level and node.module is None:
                    continue
                root = (node.module or "").split(".")[0]
                if root in FORBIDDEN_IMPORTS:
                    violations.append(f"{path}: importa de {node.module}")
                elif not node.level and root and root not in ALLOWED_EXTERNAL_IMPORTS:
                    violations.append(f"{path}: import externo no permitido {node.module}")
            elif isinstance(node, ast.Name) and node.id in {"open", "eval", "exec"}:
                violations.append(f"{path}: usa {node.id}")
            elif isinstance(node, ast.Attribute) and node.attr in {"environ", "getenv"}:
                violations.append(f"{path}: accede a {node.attr}")
    assert violations == []


def test_domain_is_importable_without_upper_layers() -> None:
    code = (
        "import sys\n"
        "import labvirtual.domain.fuzzy as fuzzy\n"
        "assert fuzzy.MAMDANI_SEMANTICS_VERSION == '1.0.0'\n"
        "forbidden = [name for name in "
        "('fastapi', 'sqlalchemy', 'pydantic', 'PySide2', 'PyQt5', 'sqlite3') "
        "if name in sys.modules]\n"
        "assert not forbidden, forbidden\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
