from __future__ import annotations

import ast
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[2]
SANDBOX_LIBS_DIR = BACKEND_DIR / "sandbox_libs"
VENV_PYTHON = BACKEND_DIR / ".venv" / "bin" / "python"

_CONFTEST_SOURCE = '''import json
from pathlib import Path

_RESULTS = []
_OUT_FILE = Path(__file__).resolve().parent / ".forge_results.json"


def pytest_collectreport(report):
    if report.failed:
        _RESULTS.append({
            "name": report.nodeid or "collection",
            "passed": False,
            "message": str(report.longreprtext).strip(),
        })


def pytest_runtest_logreport(report):
    if report.when == "call":
        name = report.nodeid.split("::")[-1] if "::" in report.nodeid else report.nodeid
        msg = str(report.longreprtext).strip() if report.failed else ""
        _RESULTS.append({
            "name": name,
            "passed": bool(report.passed),
            "message": msg,
        })
    elif report.when == "setup" and report.failed:
        name = report.nodeid.split("::")[-1] if "::" in report.nodeid else report.nodeid
        _RESULTS.append({
            "name": name,
            "passed": False,
            "message": str(report.longreprtext).strip(),
        })


def pytest_sessionfinish(session, exitstatus):
    _OUT_FILE.write_text(json.dumps(_RESULTS), encoding="utf-8")
'''

_BLOCKED_MODULES = {
    "subprocess",
    "socket",
    "ctypes",
    "pty",
    "fcntl",
    "multiprocessing",
    "webbrowser",
    "ftplib",
    "smtplib",
    "telnetlib",
    "mmap",
    "resource",
    "signal",
    "importlib",
}

_BLOCKED_CALLS = {
    "__import__",
    "eval",
    "exec",
    "compile",
    "breakpoint",
}


def _is_strict_sandbox() -> bool:
    return (
        os.environ.get("FORGE_ENV", "local").strip().lower() == "production"
        or os.environ.get("FORGE_SANDBOX_STRICT", "0").strip() == "1"
    )


def validate_sandbox_ast(code: str) -> str | None:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        # Let pytest report syntax errors cleanly to the student
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_pkg = alias.name.split(".")[0]
                if root_pkg in _BLOCKED_MODULES:
                    return f"Sandbox policy blocked restricted module import: '{root_pkg}'"
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_pkg = node.module.split(".")[0]
                if root_pkg in _BLOCKED_MODULES:
                    return f"Sandbox policy blocked restricted module import: '{root_pkg}'"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _BLOCKED_CALLS:
                return f"Sandbox policy blocked restricted builtin call: '{node.func.id}()'"
    return None


def _resolve_python_executable() -> str:
    if VENV_PYTHON.exists():
        return str(VENV_PYTHON)
    return sys.executable


def _apply_sandbox_limits() -> None:
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024 * 1024, 8 * 1024 * 1024))
        if sys.platform.startswith("linux"):
            resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))
            resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    except (ImportError, ValueError, OSError):
        pass


def _build_clean_env(tmp_path: Path, python_paths: list[str], py_exec: str) -> dict[str, str]:
    py_bin_dir = str(Path(py_exec).resolve().parent)
    return {
        "PATH": f"{py_bin_dir}:/usr/local/bin:/usr/bin:/bin",
        "PYTHONPATH": os.pathsep.join(python_paths),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "HOME": str(tmp_path),
        "TMPDIR": str(tmp_path),
        "LANG": "C.UTF-8",
    }


def execute_pytest_suite(
    files: dict[str, str],
    test_filename: str,
    extra_pythonpath: list[Path] | None = None,
    timeout_seconds: int = 8,
) -> dict[str, Any]:
    """Execute a pytest suite inside an isolated temporary directory with scrubbed env."""
    start = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        for rel_name, content in files.items():
            target = tmp_path / rel_name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

        (tmp_path / "conftest.py").write_text(_CONFTEST_SOURCE, encoding="utf-8")

        python_paths = [str(tmp_path)]
        if extra_pythonpath:
            python_paths.extend(str(p) for p in extra_pythonpath)
        python_paths.append(str(SANDBOX_LIBS_DIR))

        py_exec = _resolve_python_executable()
        clean_env = _build_clean_env(tmp_path, python_paths, py_exec)

        cmd = [
            py_exec,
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

        proc = subprocess.Popen(
            cmd,
            cwd=str(tmp_path),
            env=clean_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
            preexec_fn=_apply_sandbox_limits,
        )

        try:
            stdout, stderr = proc.communicate(timeout=timeout_seconds)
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
                err_msg = (stderr or stdout or f"pytest exited with code {proc.returncode}").strip()
                tests = [{"name": "execution", "passed": False, "message": err_msg}]

            return {
                "passed": passed,
                "execution_ms": elapsed_ms,
                "stdout": stdout,
                "stderr": stderr,
                "tests": tests,
                "sandbox_blocked": False,
            }
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = proc.communicate()
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            timeout_msg = f"Execution timed out after {timeout_seconds}s"
            return {
                "passed": False,
                "execution_ms": elapsed_ms,
                "stdout": stdout or "",
                "stderr": f"{stderr or ''}\n{timeout_msg}".strip(),
                "tests": [{"name": "timeout", "passed": False, "message": timeout_msg}],
                "sandbox_blocked": False,
            }


def run_python_lesson(student_code: str, test_code: str, timeout_seconds: int = 8) -> dict[str, Any]:
    if _is_strict_sandbox():
        ast_err = validate_sandbox_ast(student_code)
        if ast_err:
            return {
                "passed": False,
                "execution_ms": 1,
                "stdout": "",
                "stderr": ast_err,
                "tests": [{"name": "sandbox_policy", "passed": False, "message": ast_err}],
                "sandbox_blocked": True,
            }

    return execute_pytest_suite(
        files={
            "solution.py": student_code,
            "test_solution.py": test_code,
        },
        test_filename="test_solution.py",
        timeout_seconds=timeout_seconds,
    )
