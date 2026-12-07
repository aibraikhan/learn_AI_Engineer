from __future__ import annotations

from pathlib import Path
from typing import Any

from curriculum.schema import BossSpec

from .runner import execute_pytest_suite

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]


def verify_boss_stage(boss: BossSpec, timeout_seconds: int = 15) -> dict[str, Any]:
    boss_dir = (WORKSPACE_ROOT / boss.workspace_dir).resolve()
    if not boss_dir.exists() or not boss_dir.is_dir():
        msg = f"Boss workspace directory not found: {boss.workspace_dir}"
        return {
            "passed": False,
            "execution_ms": 0,
            "stdout": "",
            "stderr": msg,
            "tests": [{"name": "workspace_exists", "passed": False, "message": msg}],
        }

    return execute_pytest_suite(
        files={"test_boss.py": boss.test_code},
        test_filename="test_boss.py",
        extra_pythonpath=[boss_dir],
        timeout_seconds=timeout_seconds,
    )
