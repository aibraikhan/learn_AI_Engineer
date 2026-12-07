from __future__ import annotations

import time
from typing import Any, Callable


class SlidingWindowLimiter:
    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        raise NotImplementedError

    def allow(self, key: str) -> dict:
        raise NotImplementedError


class TTLCache:
    def __init__(
        self,
        max_size: int,
        default_ttl: float,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        raise NotImplementedError

    def set(self, key: str, value: Any, ttl: float | None = None) -> None:
        raise NotImplementedError

    def get(self, key: str) -> Any | None:
        raise NotImplementedError

    def stats(self) -> dict:
        raise NotImplementedError
