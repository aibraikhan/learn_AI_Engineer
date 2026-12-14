from __future__ import annotations

import asyncio
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from curriculum.schema import BossSpec

from .. import runner


class DockerSandboxExecutor:
    """Hardened ephemeral container executor for multi-user production deployments."""

    def __init__(self, image: str | None = None) -> None:
        self.image = (image or os.environ.get("FORGE_SANDBOX_IMAGE", "ai-engineer-forge-sandbox:latest")).strip()

    def build_docker_command(
        self,
        *,
        work_dir: Path,
        test_filename: str,
        extra_mount: Path | None = None,
    ) -> list[str]:
        cmd = [
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--pids-limit=64",
            "--memory=256m",
            "--cpus=0.5",
            "--user",
            "1001:1001",
            "-v",
            f"{work_dir.resolve()}:/sandbox:rw",
            "-v",
            f"{runner.SANDBOX_LIBS_DIR.resolve()}:/sandbox_libs:ro",
        ]
        pythonpath = "/sandbox:/sandbox_libs"
        if extra_mount is not None:
            cmd.extend(["-v", f"{extra_mount.resolve()}:/workspace_stage:ro"])
            pythonpath = "/sandbox:/workspace_stage:/sandbox_libs"
        cmd.extend(
            [
                "-e",
                f"PYTHONPATH={pythonpath}",
                "-e",
                "PYTHONDONTWRITEBYTECODE=1",
                "-e",
                "HOME=/tmp",
                "-w",
                "/sandbox",
                self.image,
                "python",
                "-m",
                "pytest",
                test_filename,
                "-q",
                "--tb=short",
                "-o",
                "asyncio_mode=auto",
                "-p",
                "no:cacheprovider",
            ]
        )
        return cmd

    def _run_sync(
        self,
        files: dict[str, str],
        test_filename: str,
        extra_mount: Path | None,
        timeout_seconds: int,
    ) -> dict[str, Any]:
        start = time.perf_counter()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            for rel, content in files.items():
                target = tmp_path / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            (tmp_path / "conftest.py").write_text(runner._CONFTEST_SOURCE, encoding="utf-8")

            cmd = self.build_docker_command(
                work_dir=tmp_path,
                test_filename=test_filename,
                extra_mount=extra_mount,
            )
            try:
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    check=False,
                )
            except FileNotFoundError:
                return {
                    "passed": False,
                    "execution_ms": int((time.perf_counter() - start) * 1000),
                    "stdout": "",
                    "stderr": "Docker CLI not available on host for FORGE_SANDBOX_BACKEND=docker.",
                    "tests": [{"name": "docker_sandbox", "passed": False, "message": "Docker binary not found"}],
                    "sandbox_blocked": False,
                }
            except subprocess.TimeoutExpired:
                return {
                    "passed": False,
                    "execution_ms": int((time.perf_counter() - start) * 1000),
                    "stdout": "",
                    "stderr": f"Execution timed out after {timeout_seconds}s",
                    "tests": [{"name": "timeout", "passed": False, "message": f"Execution timed out after {timeout_seconds}s"}],
                    "sandbox_blocked": False,
                }

            elapsed_ms = int((time.perf_counter() - start) * 1000)
            results_file = tmp_path / ".forge_results.json"
            tests: list[dict[str, Any]] = []
            if results_file.exists():
                try:
                    tests = json.loads(results_file.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    tests = []
            passed = proc.returncode == 0 and bool(tests) and all(t.get("passed") for t in tests)
            if not tests and proc.returncode != 0:
                err_msg = (proc.stderr or proc.stdout or f"docker sandbox exited {proc.returncode}").strip()
                tests = [{"name": "execution", "passed": False, "message": err_msg}]
            return {
                "passed": passed,
                "execution_ms": elapsed_ms,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "tests": tests,
                "sandbox_blocked": False,
            }

    async def run_python_lesson(
        self,
        student_code: str,
        test_code: str,
        timeout_seconds: int = 8,
    ) -> dict[str, Any]:
        if runner._is_strict_sandbox():
            violation = runner.validate_sandbox_ast(student_code)
            if violation:
                return {
                    "passed": False,
                    "execution_ms": 0,
                    "stdout": "",
                    "stderr": violation,
                    "tests": [{"name": "sandbox_policy", "passed": False, "message": violation}],
                    "sandbox_blocked": True,
                }
        return await asyncio.to_thread(
            self._run_sync,
            {"solution.py": student_code, "test_solution.py": test_code},
            "test_solution.py",
            None,
            timeout_seconds,
        )

    async def run_boss_stage(
        self,
        boss: BossSpec,
        timeout_seconds: int = 15,
    ) -> dict[str, Any]:
        boss_dir = (runner.BACKEND_DIR.parent / boss.workspace_dir).resolve()
        if not boss_dir.exists() or not boss_dir.is_dir():
            msg = f"Boss workspace directory not found: {boss.workspace_dir}"
            return {
                "passed": False,
                "execution_ms": 0,
                "stdout": "",
                "stderr": msg,
                "tests": [{"name": "workspace_exists", "passed": False, "message": msg}],
            }
        return await asyncio.to_thread(
            self._run_sync,
            {"test_boss.py": boss.test_code},
            "test_boss.py",
            boss_dir,
            timeout_seconds,
        )
