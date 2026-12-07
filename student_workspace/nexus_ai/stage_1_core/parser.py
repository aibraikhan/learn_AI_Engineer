"""NexusAI Stage 1 — Lazy Document Chunk Parser."""

from collections.abc import Iterable, Iterator
from typing import Any

from schemas import DocumentChunk, IngestionBatchResult


def stream_chunks(
    doc_id: str,
    text: str,
    max_chars: int = 200,
    *,
    source: str = "unknown",
    tags: list[str] | None = None,
) -> Iterator[DocumentChunk]:
    """Lazily split text into validated DocumentChunk items."""
    # TODO: валидируй max_chars >= 1 и верни ленивый генератор DocumentChunk
    raise NotImplementedError


def parse_raw_records(records: Iterable[dict[str, Any]]) -> IngestionBatchResult:
    """Validate raw record dicts into IngestionBatchResult."""
    # TODO: провалидируй записи через DocumentChunk.model_validate, собирая ошибки
    raise NotImplementedError
