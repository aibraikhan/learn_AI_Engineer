from __future__ import annotations

import asyncio
from typing import Any

from curriculum.schema import BossSpec

from .. import boss_verifier, runner
from .base import SandboxBusyError


class LocalSubprocessExecutor:
    """Async non-blocking wrapper over the local subprocess pytest runner with bounded concurrency."""

    def __init__(self, max_concurrent: int = 4, acquire_timeout_s: float = 10.0) -> None:
        self._max_concurrent = max(1, int(max_concurrent))
        self._acquire_timeout_s = max(0.5, float(acquire_timeout_s))
        self._sem_by_loop: dict[int, asyncio.Semaphore] = {}

    def _get_semaphore(self) -> asyncio.Semaphore:
        loop_id = id(asyncio.get_running_loop())
        sem = self._sem_by_loop.get(loop_id)
        if sem is None:
            sem = asyncio.Semaphore(self._max_concurrent)
            self._sem_by_loop[loop_id] = sem
        return sem

    async def _run_bounded(self, fn, *args, **kwargs) -> dict[str, Any]:
        sem = self._get_semaphore()
        try:
            await asyncio.wait_for(sem.acquire(), timeout=self._acquire_timeout_s)
        except TimeoutError as exc:
            raise SandboxBusyError(
                "Песочница перегружена: слишком много одновременных запусков. Повторите через пару секунд."
            ) from exc
        try:
            return await asyncio.to_thread(fn, *args, **kwargs)
        finally:
            sem.release()

    async def run_python_lesson(
        self,
        student_code: str,
        test_code: str,
        timeout_seconds: int = 8,
    ) -> dict[str, Any]:
        return await self._run_bounded(
            runner.run_python_lesson,
            student_code,
            test_code,
            timeout_seconds=timeout_seconds,
        )

    async def run_boss_stage(
        self,
        boss: BossSpec,
        timeout_seconds: int = 15,
    ) -> dict[str, Any]:
        return await self._run_bounded(
            boss_verifier.verify_boss_stage,
            boss,
            timeout_seconds=timeout_seconds,
        )
