from __future__ import annotations

import os

from .base import SandboxBusyError, SandboxExecutor
from .docker import DockerSandboxExecutor
from .local import LocalSubprocessExecutor

_local_executor = LocalSubprocessExecutor()


def get_sandbox_executor() -> SandboxExecutor:
    backend = os.environ.get("FORGE_SANDBOX_BACKEND", "local").strip().lower()
    if backend == "docker":
        return DockerSandboxExecutor()
    return _local_executor


__all__ = [
    "DockerSandboxExecutor",
    "LocalSubprocessExecutor",
    "SandboxBusyError",
    "SandboxExecutor",
    "get_sandbox_executor",
]
