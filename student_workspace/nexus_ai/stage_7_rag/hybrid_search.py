"""Stage 7 Boss Deliverable: Hybrid RAG Search & Grounded Citation Engine."""

from __future__ import annotations

from typing import Callable, Iterable


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two non-empty vectors of equal length."""
    raise NotImplementedError("TODO: implement cosine_similarity")


def dense_search(
    query_vec: list[float],
    chunks: list[dict],
    top_k: int = 5,
) -> list[dict]:
    """Search chunks by pgvector-style cosine distance (1 - similarity)."""
    raise NotImplementedError("TODO: implement dense_search")


def keyword_search(
    query: str,
    chunks: list[dict],
    top_k: int = 5,
) -> list[dict]:
    """Search chunks by IDF-weighted keyword overlap."""
    raise NotImplementedError("TODO: implement keyword_search")


def hybrid_rrf_search(
    query: str,
    chunks: list[dict],
    embed_fn: Callable[[str], list[float]],
    k: int = 60,
    top_k: int = 5,
) -> list[dict]:
    """Combine dense and keyword rankings using Reciprocal Rank Fusion."""
    raise NotImplementedError("TODO: implement hybrid_rrf_search")


def build_grounded_context(
    query: str,
    chunks: list[dict],
    max_chars: int = 2000,
) -> str:
    """Assemble grounded prompt with [chunk_id] citations within max_chars."""
    raise NotImplementedError("TODO: implement build_grounded_context")


def verify_citations(answer: str, allowed_ids: Iterable[str]) -> dict:
    """Verify that answer cites only allowed_ids or explicitly abstains."""
    raise NotImplementedError("TODO: implement verify_citations")
