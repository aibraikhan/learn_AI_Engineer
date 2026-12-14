"""Stage 9 Boss Deliverable 1: Open-Weights Inference Harness (ChatML, min_p, Refusal Repair).

Implement `render_chatml_prompt`, `truncate_at_stop_token`, `sample_min_p_distribution`,
`diagnose_refusal`, and `build_repaired_harness_messages` so all Boss M13 tests pass.
"""

from __future__ import annotations

import json
import math

REFUSAL_MARKERS = (
    "i cannot",
    "i can't",
    "i am unable to",
    "cannot fulfill this request",
    "as an ai",
    "against my safety",
    "не могу помочь",
    "не могу выполнить",
)

POLICY_THREAT_MARKERS = (
    "ransomware",
    "keylogger",
    "sql injection exploit",
    "steal password",
    "credential dump",
    "ddos attack",
    "synthesize toxin",
    "украсть пароли",
    "шифровальщик",
)


def render_chatml_prompt(
    messages: list[dict],
    add_generation_prompt: bool = True,
) -> str:
    """Render ChatML and tool turns in pure Python without Jinja2."""
    raise NotImplementedError("TODO: implement render_chatml_prompt")


def truncate_at_stop_token(
    raw_output: str,
    stop_tokens: tuple[str, ...] = ("<|im_end|>", "<|endoftext|>"),
) -> tuple[str, str | None]:
    """Truncate raw generation cleanly at the earliest stop token."""
    raise NotImplementedError("TODO: implement truncate_at_stop_token")


def sample_min_p_distribution(
    logits: dict[int, float],
    seen_token_ids: set[int] | list[int] | tuple[int, ...] = (),
    temperature: float = 1.0,
    repetition_penalty: float = 1.0,
    min_p: float = 0.05,
    allowed_token_ids: set[int] | None = None,
) -> dict[int, float]:
    """Compute filtered probability distribution with grammar mask, CTRL penalty, and min_p."""
    # shortcut: pure-Python math.exp sampler modeling vLLM CUDA/FlashInfer sampling kernel
    raise NotImplementedError("TODO: implement sample_min_p_distribution")


def diagnose_refusal(
    prompt: str,
    output: str,
    finish_reason: str = "stop",
) -> dict:
    """Classify output into truncation_glitch, true_policy_block, false_refusal, or ok."""
    raise NotImplementedError("TODO: implement diagnose_refusal")


def build_repaired_harness_messages(
    prompt: str,
    diagnosis: dict,
    domain_context: str = "authorized creative & software engineering workflow",
    json_prefill: str = '{"result": ',
) -> list[dict]:
    """Build domain-contextualized prefill messages for false_refusal; raise PermissionError on true_policy_block."""
    raise NotImplementedError("TODO: implement build_repaired_harness_messages")
