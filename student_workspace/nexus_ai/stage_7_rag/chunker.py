"""Stage 7 Boss Deliverable: Markdown-Aware Semantic Chunker."""

from __future__ import annotations


def chunk_markdown(
    text: str,
    doc_id: str,
    chunk_size: int = 300,
    overlap: int = 50,
) -> list[dict]:
    """Split markdown text into section-aware chunks with overlap and metadata."""
    raise NotImplementedError("TODO: implement chunk_markdown")
