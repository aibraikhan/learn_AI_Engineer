"""NexusAI Stage 2 — Async Token Streamer & Queue-Backed Transformer."""

from collections.abc import AsyncIterator, Awaitable, Callable


async def stream_llm_tokens(
    raw_stream: AsyncIterator[str],
    *,
    stop_tokens: set[str] | None = None,
) -> AsyncIterator[str]:
    """Lazily yield non-empty tokens and stop immediately on stop_tokens."""
    # TODO: фильтруй пустые/пробельные токены и останавливайся по stop_tokens
    if False:
        yield ""
    raise NotImplementedError


async def stream_through_queue(
    raw_stream: AsyncIterator[str],
    transform_fn: Callable[[str], Awaitable[str]],
    *,
    max_queue_size: int = 8,
) -> AsyncIterator[str]:
    """Buffer tokens via bounded asyncio.Queue producer task, transform, and yield."""
    # TODO: запусти producer-задачу в asyncio.Queue(maxsize=max_queue_size), трансформируй и отдавай токены
    if False:
        yield ""
    raise NotImplementedError
