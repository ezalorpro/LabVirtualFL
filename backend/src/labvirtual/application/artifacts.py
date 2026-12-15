"""Puerto y contrato del almacén de artefactos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class WrittenArtifact:
    relative_path: str
    sha256: str
    size_bytes: int


class ArtifactStore(Protocol):
    """Almacén de bytes con rutas relativas al directorio de datos."""

    def write_bytes(self, relative_path: str, content: bytes) -> WrittenArtifact: ...

    def write_text(self, relative_path: str, content: str) -> WrittenArtifact: ...

    def read_bytes(
        self,
        relative_path: str,
        *,
        expected_sha256: str | None = None,
        expected_size: int | None = None,
    ) -> bytes: ...
