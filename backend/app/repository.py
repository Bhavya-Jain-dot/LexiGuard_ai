"""Small durable development repository. Replace with the Mongo adapter in deployment."""
from __future__ import annotations

import json
from pathlib import Path

from .config import settings
from .schemas import DocumentAnalysis


class DocumentRepository:
    def __init__(self, path: Path | None = None) -> None:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = path or settings.data_dir / "documents.json"

    def _read(self) -> list[DocumentAnalysis]:
        if not self.path.exists():
            return []
        try:
            return [DocumentAnalysis.model_validate(item) for item in json.loads(self.path.read_text(encoding="utf-8"))]
        except (json.JSONDecodeError, ValueError):
            return []

    def _write(self, documents: list[DocumentAnalysis]) -> None:
        self.path.write_text(json.dumps([document.model_dump(mode="json") for document in documents], indent=2), encoding="utf-8")

    def save(self, analysis: DocumentAnalysis) -> None:
        documents = [item for item in self._read() if item.id != analysis.id]
        documents.append(analysis)
        self._write(documents)

    def list(self) -> list[DocumentAnalysis]:
        return sorted(self._read(), key=lambda item: item.created_at, reverse=True)

    def get(self, document_id: str) -> DocumentAnalysis | None:
        return next((item for item in self._read() if item.id == document_id), None)
