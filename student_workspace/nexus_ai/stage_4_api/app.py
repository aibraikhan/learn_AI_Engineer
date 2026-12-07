from __future__ import annotations

import time
from typing import AsyncIterator, Callable

from fastapi import FastAPI


def create_nexus_app(
    secret: str = "nexus-secret",
    token_generator: Callable[[str], AsyncIterator[str]] | None = None,
    now_fn: Callable[[], float] = time.time,
) -> FastAPI:
    """Build the NexusAI FastAPI gateway with Auth, RBAC, Middleware, and SSE streaming."""
    app = FastAPI(title="NexusAI Gateway")

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    # TODO: Add X-Request-ID / X-Process-Time-Ms middleware
    # TODO: Add /api/v1/chats, /api/v1/chats/{chat_id}, /api/v1/chats/{chat_id}/stream, /api/v1/admin/stats
    return app
