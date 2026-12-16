from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

NEXUS_ROOT = Path(__file__).resolve().parent

STAGE_REGISTRY: tuple[dict[str, Any], ...] = (
    {"stage": 1, "module": "M5", "dir": "stage_1_core", "files": ("schemas.py", "parser.py", "retry.py")},
    {"stage": 2, "module": "M6", "dir": "stage_2_async", "files": ("ingestor.py", "streamer.py")},
    {"stage": 3, "module": "M7", "dir": "stage_3_db", "files": ("schema.sql", "repository.py")},
    {"stage": 4, "module": "M8", "dir": "stage_4_api", "files": ("auth.py", "app.py")},
    {"stage": 5, "module": "M9", "dir": "stage_5_docker", "files": ("config.py", "rate_limiter.py", "Dockerfile", "docker-compose.yml")},
    {"stage": 6, "module": "M10", "dir": "stage_6_llm", "files": ("gateway.py", "tools.py")},
    {"stage": 7, "module": "M11", "dir": "stage_7_rag", "files": ("chunker.py", "hybrid_search.py")},
    {"stage": 8, "module": "M12", "dir": "stage_8_agents_mcp", "files": ("agent.py", "mcp_server.py", "evals.py", "messenger_crm.py")},
    {"stage": 9, "module": "M13", "dir": "stage_9_vllm_harness", "files": ("harness.py", "batch_ugc.py")},
    {"stage": 10, "module": "M14", "dir": "stage_10_lora_dpo", "files": ("lora_math.py", "dataset_pipeline.py")},
    {"stage": 11, "module": "M15", "dir": "stage_11_red_team", "files": ("redteam_scanner.py", "gpu_router.py")},
)


def _file_looks_implemented(path: Path) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not text.strip():
        return False
    return "raise NotImplementedError" not in text and "TODO" not in text


def check_stage_readiness(root: Path | None = None) -> list[dict[str, Any]]:
    """Inspect all 11 NexusAI stage folders and report scaffold vs implemented status."""
    base = root or NEXUS_ROOT
    report: list[dict[str, Any]] = []
    for spec in STAGE_REGISTRY:
        stage_dir = base / spec["dir"]
        files_present = [f for f in spec["files"] if (stage_dir / f).is_file()]
        files_ready = [f for f in spec["files"] if _file_looks_implemented(stage_dir / f)]
        report.append(
            {
                "stage": spec["stage"],
                "module": spec["module"],
                "dir": spec["dir"],
                "files_expected": len(spec["files"]),
                "files_present": len(files_present),
                "files_implemented": len(files_ready),
                "ready": len(files_ready) == len(spec["files"]),
            }
        )
    return report


@dataclass
class PipelineResponse:
    allowed: bool
    status: str
    answer: str = ""
    citations_valid: bool = True
    retrieved_ids: list[str] = field(default_factory=list)
    redacted_query: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


class NexusAIService:
    """
    Unified integration orchestrator connecting NexusAI Stages 1-11 via Dependency Injection.

    Each stage callable can either be imported from your completed `stage_*` folders
    (via `from_workspace()`) or injected directly in tests to verify end-to-end contracts.
    """

    def __init__(
        self,
        *,
        rate_allow_fn: Callable[[str], dict[str, Any]],
        guardrail_fn: Callable[[str], dict[str, Any]],
        redact_pii_fn: Callable[[str], dict[str, Any]],
        chunk_fn: Callable[[str, str], list[dict[str, Any]]],
        retrieve_fn: Callable[[str, list[dict[str, Any]], int], list[dict[str, Any]]],
        build_context_fn: Callable[[list[dict[str, Any]]], str],
        llm_complete_fn: Callable[[str], dict[str, Any]],
        verify_citations_fn: Callable[[str, list[str]], dict[str, Any]],
    ) -> None:
        self._rate_allow = rate_allow_fn
        self._guardrail = guardrail_fn
        self._redact_pii = redact_pii_fn
        self._chunk = chunk_fn
        self._retrieve = retrieve_fn
        self._build_context = build_context_fn
        self._llm_complete = llm_complete_fn
        self._verify_citations = verify_citations_fn
        self._chunks: list[dict[str, Any]] = []

    @classmethod
    def from_workspace(
        cls,
        *,
        rate_limiter: Any,
        embed_fn: Callable[[str], list[float]],
        llm_complete_fn: Callable[[str], dict[str, Any]],
    ) -> "NexusAIService":
        """Wire real student implementations from stage_7_rag & stage_8_agents_mcp."""
        chunker = importlib.import_module("nexus_ai.stage_7_rag.chunker")
        rag = importlib.import_module("nexus_ai.stage_7_rag.hybrid_search")
        agent = importlib.import_module("nexus_ai.stage_8_agents_mcp.agent")

        return cls(
            rate_allow_fn=rate_limiter.allow,
            guardrail_fn=agent.detect_prompt_injection,
            redact_pii_fn=agent.redact_pii,
            chunk_fn=lambda text, doc_id: chunker.chunk_markdown(text, doc_id),
            retrieve_fn=lambda q, chunks, k: rag.hybrid_rrf_search(q, chunks, embed_fn, top_k=k),
            build_context_fn=rag.build_grounded_context,
            llm_complete_fn=llm_complete_fn,
            verify_citations_fn=rag.verify_citations,
        )

    def ingest_document(self, doc_id: str, markdown_text: str) -> int:
        new_chunks = self._chunk(markdown_text, doc_id)
        self._chunks.extend(new_chunks)
        return len(new_chunks)

    def answer_query(
        self,
        *,
        user_key: str,
        query: str,
        top_k: int = 3,
    ) -> PipelineResponse:
        # 1. Stage 5: Rate limiting
        rl = self._rate_allow(user_key)
        if not rl.get("allowed", False):
            return PipelineResponse(
                allowed=False,
                status="rate_limited",
                meta={"rate_limit": rl},
            )

        # 2. Stage 8: OWASP Guardrail & PII redaction
        guard = self._guardrail(query)
        if guard.get("blocked") or guard.get("is_injection"):
            return PipelineResponse(
                allowed=False,
                status="blocked_injection",
                meta={"guardrail": guard},
            )

        pii = self._redact_pii(query)
        clean_query = str(pii.get("redacted_text") or pii.get("text") or query)

        # 3. Stage 7: Hybrid RAG retrieval + grounded prompt
        retrieved = self._retrieve(clean_query, self._chunks, top_k)
        allowed_ids = [str(c.get("chunk_id") or c.get("id") or "") for c in retrieved if c]
        context = self._build_context(retrieved)
        prompt = f"Context:\n{context}\n\nQuestion: {clean_query}\nCite sources using [chunk_id]."

        # 4. Stage 6 / Stage 9 / Stage 11: LLM completion
        llm_res = self._llm_complete(prompt)
        answer = str(llm_res.get("text") or llm_res.get("response") or "")

        # 5. Stage 7: Grounded citation verification
        cit = self._verify_citations(answer, allowed_ids)
        valid = bool(cit.get("valid", cit.get("is_valid", False)))
        return PipelineResponse(
            allowed=True,
            status="ok" if valid else "ungrounded_citations",
            answer=answer,
            citations_valid=valid,
            retrieved_ids=allowed_ids,
            redacted_query=clean_query,
            meta={"citations": cit, "llm": llm_res},
        )
