from __future__ import annotations

import time
from typing import Callable


def create_access_token(
    user_id: str,
    role: str,
    secret: str,
    ttl_seconds: int = 3600,
    now_fn: Callable[[], float] = time.time,
) -> str:
    """Sign a compact HMAC-SHA256 access token."""
    raise NotImplementedError


def verify_access_token(
    token: str,
    secret: str,
    now_fn: Callable[[], float] = time.time,
) -> dict:
    """Verify signature and expiration using hmac.compare_digest."""
    raise NotImplementedError
