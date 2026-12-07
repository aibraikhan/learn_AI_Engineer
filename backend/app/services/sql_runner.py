from __future__ import annotations

import re
import sqlite3
import time
from collections import Counter
from typing import Any

from curriculum.schema import SqlSetupSpec

_SQL_COMMENT_LINE = re.compile(r"--[^\n]*")
_SQL_COMMENT_BLOCK = re.compile(r"/\*.*?\*/", re.DOTALL)


def _strip_comments_and_validate(query: str) -> tuple[str, str | None]:
    if not query or not query.strip():
        return "", "SQL-запрос пуст. Напишите SELECT или WITH запрос."

    cleaned = _SQL_COMMENT_BLOCK.sub(" ", query)
    cleaned = _SQL_COMMENT_LINE.sub(" ", cleaned).strip()

    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    if not cleaned:
        return "", "SQL-запрос пуст."

    if ";" in cleaned:
        return "", "Разрешён только один read-only SQL-запрос (обнаружено несколько инструкций через ';')."

    first_word = cleaned.split(None, 1)[0].upper()
    if first_word not in {"SELECT", "WITH"}:
        return "", f"Разрешены только read-only запросы SELECT / WITH (получено: {first_word})."

    return query.strip().rstrip(";"), None


def _read_only_authorizer(action: int, arg1: Any, arg2: Any, db_name: Any, trigger: Any) -> int:
    allowed = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
    }
    recursive = getattr(sqlite3, "SQLITE_RECURSIVE", None)
    if recursive is not None:
        allowed.add(recursive)
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


def _execute_query(schema_sql: str, query: str, read_only: bool = True) -> tuple[list[str], list[list[Any]]]:
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(schema_sql)
        if read_only:
            conn.set_authorizer(_read_only_authorizer)
        cursor = conn.execute(query)
        columns = [desc[0] for desc in (cursor.description or [])]
        raw_rows = cursor.fetchall()
        rows = [[_normalize_cell(cell) for cell in row] for row in raw_rows]
        return columns, rows
    finally:
        conn.close()


def _normalize_cell(val: Any) -> Any:
    if isinstance(val, float):
        return round(val, 6)
    return val


def _canonical_row(row: list[Any]) -> tuple[tuple[str, Any], ...]:
    return tuple((type(v).__name__, v) for v in row)


def run_sql_lesson(student_query: str, sql_setup: SqlSetupSpec) -> dict[str, Any]:
    start = time.perf_counter()
    normalized_query, validation_error = _strip_comments_and_validate(student_query)
    if validation_error:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "passed": False,
            "execution_ms": elapsed_ms,
            "stdout": "",
            "stderr": validation_error,
            "tests": [{"name": "sql_validation", "passed": False, "message": validation_error}],
            "sql_result": {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "diff_hint": validation_error,
            },
        }

    try:
        exp_cols, exp_rows = _execute_query(sql_setup.schema_sql, sql_setup.expected_query, read_only=True)
    except sqlite3.Error as exc:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        msg = f"Internal expected_query error: {exc}"
        return {
            "passed": False,
            "execution_ms": elapsed_ms,
            "stdout": "",
            "stderr": msg,
            "tests": [{"name": "sql_expected", "passed": False, "message": msg}],
            "sql_result": {"columns": [], "rows": [], "row_count": 0, "diff_hint": msg},
        }

    try:
        stu_cols, stu_rows = _execute_query(sql_setup.schema_sql, normalized_query, read_only=True)
    except sqlite3.Error as exc:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        err = f"SQLite error: {exc}"
        return {
            "passed": False,
            "execution_ms": elapsed_ms,
            "stdout": "",
            "stderr": err,
            "tests": [{"name": "sql_execution", "passed": False, "message": err}],
            "sql_result": {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "diff_hint": err,
            },
        }

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    diff_hint: str | None = None
    passed = True

    if len(stu_cols) != len(exp_cols):
        passed = False
        diff_hint = f"Ожидалось колонок: {len(exp_cols)} ({exp_cols}), получено: {len(stu_cols)} ({stu_cols})."
    elif [c.lower() for c in stu_cols] != [c.lower() for c in exp_cols]:
        passed = False
        diff_hint = f"Имена колонок не совпадают: ожидалось {exp_cols}, получено {stu_cols}."
    elif len(stu_rows) != len(exp_rows):
        passed = False
        diff_hint = f"Количество строк не совпадает: ожидалось {len(exp_rows)}, получено {len(stu_rows)}."
    else:
        if sql_setup.order_matters:
            if stu_rows != exp_rows:
                # Check whether content matches and only order differs
                if Counter(_canonical_row(r) for r in stu_rows) == Counter(_canonical_row(r) for r in exp_rows):
                    diff_hint = "Строки совпадают по содержимому, но нарушен порядок (проверьте ORDER BY)."
                else:
                    for idx, (sr, er) in enumerate(zip(stu_rows, exp_rows), start=1):
                        if sr != er:
                            diff_hint = f"Отличие в строке #{idx}: ожидалось {er}, получено {sr}."
                            break
                passed = False
        else:
            if Counter(_canonical_row(r) for r in stu_rows) != Counter(_canonical_row(r) for r in exp_rows):
                passed = False
                diff_hint = f"Значения строк не совпадают. Пример ожидаемой строки: {exp_rows[0] if exp_rows else []}"

    return {
        "passed": passed,
        "execution_ms": elapsed_ms,
        "stdout": f"Returned {len(stu_rows)} row(s)" if passed else "",
        "stderr": diff_hint or "",
        "tests": [
            {
                "name": "sql_result_check",
                "passed": passed,
                "message": "" if passed else (diff_hint or "SQL mismatch"),
            }
        ],
        "sql_result": {
            "columns": stu_cols,
            "rows": stu_rows,
            "row_count": len(stu_rows),
            "diff_hint": diff_hint,
        },
    }
