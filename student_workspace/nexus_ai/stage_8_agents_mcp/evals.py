"""Stage 8 Boss Deliverable: Automated RAG Evaluation Suite."""

from __future__ import annotations

from typing import Callable, Iterable


def context_precision(retrieved_ids: list[str], relevant_ids: Iterable[str]) -> float:
    """Fraction of unique retrieved_ids present in relevant_ids."""
    raise NotImplementedError("TODO: implement context_precision")


def context_recall(retrieved_ids: list[str], relevant_ids: Iterable[str]) -> float:
    """Fraction of relevant_ids present in retrieved_ids."""
    raise NotImplementedError("TODO: implement context_recall")


def evaluate_faithfulness(
    question: str,
    context: str,
    answer: str,
    judge_fn: Callable[[str], str],
) -> dict:
    """Run LLM-as-a-Judge faithfulness check and validate JSON verdict."""
    raise NotImplementedError("TODO: implement evaluate_faithfulness")
