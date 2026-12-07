"""Stage 8 Boss Deliverable: Guardrails & Stateful Agent Graph."""

from __future__ import annotations

from typing import Callable, Iterable

END = "__end__"


def detect_prompt_injection(text: str) -> dict:
    """Detect common direct/indirect prompt injection patterns."""
    raise NotImplementedError("TODO: implement detect_prompt_injection")


def redact_pii(text: str) -> dict:
    """Redact API keys, emails, and phone numbers from text."""
    raise NotImplementedError("TODO: implement redact_pii")


class AgentGraph:
    """Cyclic stateful agent graph with max_steps guard and HITL pause."""

    def __init__(self, interrupt_before: Iterable[str] | None = None) -> None:
        self.interrupt_before = set(interrupt_before or [])

    def add_node(self, name: str, fn: Callable[[dict], dict]) -> None:
        raise NotImplementedError("TODO: implement AgentGraph.add_node")

    def add_edge(self, src: str, dst: str) -> None:
        raise NotImplementedError("TODO: implement AgentGraph.add_edge")

    def add_conditional_edges(self, src: str, router_fn: Callable[[dict], str]) -> None:
        raise NotImplementedError("TODO: implement AgentGraph.add_conditional_edges")

    def set_entry_point(self, name: str) -> None:
        raise NotImplementedError("TODO: implement AgentGraph.set_entry_point")

    def run(self, initial_state: dict, max_steps: int = 10, resume: bool = False) -> dict:
        raise NotImplementedError("TODO: implement AgentGraph.run")
