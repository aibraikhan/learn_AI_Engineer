"""Stage 10 Boss Deliverable 2: SFT/DPO Dataset Curation & Catastrophic Forgetting Gate.

Implement `char_ngrams`, `jaccard_similarity`, `curate_sft_dataset`,
`validate_dpo_triples`, `recommend_adaptation_strategy`, and `evaluate_adapter_promotion`.
"""

from __future__ import annotations


def char_ngrams(text: str, n: int = 3) -> set[str]:
    """Return normalized character n-gram set."""
    raise NotImplementedError("TODO: implement char_ngrams")


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    """Compute Jaccard similarity |a & b| / |a | b|."""
    raise NotImplementedError("TODO: implement jaccard_similarity")


def curate_sft_dataset(
    raw_examples: list[dict],
    eval_prompts: list[str],
    dedup_threshold: float = 0.80,
    leakage_threshold: float = 0.70,
) -> dict:
    """Validate chat turns, remove train/eval leakage, and deduplicate near-identical prompts."""
    raise NotImplementedError("TODO: implement curate_sft_dataset")


def validate_dpo_triples(triples: list[dict]) -> list[dict]:
    """Keep valid non-empty preference triples where normalized chosen != rejected."""
    raise NotImplementedError("TODO: implement validate_dpo_triples")


def recommend_adaptation_strategy(
    needs_fresh_facts: bool,
    labeled_sft_examples: int,
    preference_pairs: int,
    style_or_format_drift: bool,
    refusal_alignment_needed: bool = False,
) -> str:
    """Recommend 'rag', 'dpo', 'lora_sft', or 'prompt'."""
    raise NotImplementedError("TODO: implement recommend_adaptation_strategy")


def evaluate_adapter_promotion(
    base_scores: dict[str, dict[str, float]],
    adapter_scores: dict[str, dict[str, float]],
    min_domain_gain: float = 0.03,
    max_general_drop: float = 0.02,
) -> dict:
    """Approve adapter only when domain gain meets target without general benchmark forgetting."""
    raise NotImplementedError("TODO: implement evaluate_adapter_promotion")
