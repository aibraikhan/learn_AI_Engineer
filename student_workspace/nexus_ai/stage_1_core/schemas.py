"""NexusAI Stage 1 — Pydantic v2 Schemas for Document Chunks."""

from typing import Any
from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    # TODO: добавь валидаторы для doc_id, text (strip + non-empty),
    # tags (lowercase, strip, remove empty, dedup) и ограничения на chunk_index >= 0, token_count > 0.
    doc_id: str
    chunk_index: int
    text: str
    source: str = "unknown"
    tags: list[str] = Field(default_factory=list)
    token_count: int


class IngestionBatchResult(BaseModel):
    # TODO: убедись, что поля и ограничения соответствуют спецификации Stage 1
    valid_chunks: list[DocumentChunk] = Field(default_factory=list)
    errors: list[dict[str, Any]] = Field(default_factory=list)
    total_processed: int = 0
