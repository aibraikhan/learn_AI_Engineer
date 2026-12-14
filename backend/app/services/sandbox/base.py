from __future__ import annotations

from typing import Any, Protocol

from curriculum.schema import BossSpec


class SandboxBusyError(RuntimeError):
    """Raised when sandbox concurrency quota is saturated."""


class SandboxExecutor(Protocol):
    async def run_python_lesson(
        self,
        student_code: str,
        test_code: str,
        timeout_seconds: int = 8,
    ) -> dict[str, Any]: ...

    async def run_boss_stage(
        self,
        boss: BossSpec,
        timeout_seconds: int = 15,
    ) -> dict[str, Any]: ...
