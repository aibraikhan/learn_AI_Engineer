from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Callable, Optional


class MockLLM:
    """Deterministic offline LLM mock for sandboxed tests and exercises."""

    def __init__(
        self,
        responses: Optional[dict[str, str] | list[str]] = None,
        default_response: str = "Mock LLM response",
        responder: Optional[Callable[[str, str], str]] = None,
    ) -> None:
        self.responses = responses
        self.default_response = default_response
        self.responder = responder
        self.calls: list[dict[str, Any]] = []
        self._index = 0

    def generate(self, prompt: str, system_prompt: str = "", **kwargs: Any) -> str:
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt, "kwargs": kwargs})
        if self.responder is not None:
            return self.responder(prompt, system_prompt)
        if isinstance(self.responses, list):
            if not self.responses:
                return self.default_response
            resp = self.responses[self._index % len(self.responses)]
            self._index += 1
            return resp
        if isinstance(self.responses, dict):
            lowered = prompt.lower()
            for key, value in self.responses.items():
                if key.lower() in lowered:
                    return value
        return self.default_response

    def complete(self, prompt: str, system_prompt: str = "", **kwargs: Any) -> str:
        return self.generate(prompt, system_prompt=system_prompt, **kwargs)

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> dict[str, Any]:
        system_parts = [m.get("content", "") for m in messages if m.get("role") == "system"]
        user_parts = [m.get("content", "") for m in messages if m.get("role") != "system"]
        system_prompt = "\n".join(system_parts)
        prompt = "\n".join(user_parts)
        content = self.generate(prompt, system_prompt=system_prompt, **kwargs)
        prompt_tokens = max(1, len(prompt.split()) + len(system_prompt.split()))
        completion_tokens = max(1, len(content.split()))
        return {
            "content": content,
            "model": "mock-llm-2027",
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    def __call__(self, prompt: str, system_prompt: str = "", **kwargs: Any) -> str:
        return self.generate(prompt, system_prompt=system_prompt, **kwargs)


class MockEmbedder:
    """Deterministic normalized embedding generator for offline RAG testing."""

    _SEMANTIC_CLUSTERS = [
        ("python", "async", "asyncio", "coroutine", "pydantic", "fastapi"),
        ("sql", "postgres", "pgvector", "database", "query", "index"),
        ("rag", "chunk", "embedding", "bm25", "rerank", "citation"),
        ("llm", "gguf", "gemini", "prompt", "token", "tool"),
        ("agent", "mcp", "eval", "guardrail", "docker", "redis"),
    ]

    def __init__(self, dim: int = 16) -> None:
        if dim < 8:
            raise ValueError("dim must be >= 8")
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        tokens = set(re.findall(r"[a-z0-9_]+", text.lower()))
        vec = [0.0] * self.dim

        # Semantic cluster signal on first len(_SEMANTIC_CLUSTERS) dimensions
        for idx, cluster in enumerate(self._SEMANTIC_CLUSTERS):
            overlap = sum(1 for kw in cluster if kw in tokens)
            if overlap:
                vec[idx] += float(overlap) * 1.5

        # Deterministic hash-derived residual across remaining dimensions
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        for i in range(self.dim):
            byte_val = digest[i % len(digest)]
            vec[i] += ((byte_val / 255.0) - 0.5) * 0.4

        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            vec[0] = 1.0
            return vec
        return [round(v / norm, 6) for v in vec]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]
