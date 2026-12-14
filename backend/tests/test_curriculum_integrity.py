from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.boss_verifier import verify_boss_stage
from app.services.runner import run_python_lesson
from app.services.sql_runner import run_sql_lesson
from curriculum import get_all_modules


def test_at_least_one_module_loaded():
    modules = get_all_modules()
    assert len(modules) >= 1, "No curriculum modules found in backend/curriculum/"
    orders = [m.order for m in modules]
    assert orders == list(range(1, len(modules) + 1)), (
        f"Modules must have contiguous orders 1..N, got {orders}"
    )
    assert len(set(m.id for m in modules)) == len(modules), "Duplicate module IDs"
    assert len(set(m.boss.id for m in modules)) == len(modules), "Duplicate boss IDs"
    for mod in modules:
        assert mod.tier in ("junior", "strong_junior", "middle", "senior"), (
            f"Invalid tier {mod.tier!r} on module {mod.code}"
        )


def test_curriculum_lessons_starter_fails_and_reference_passes():
    modules = get_all_modules()
    seen_lesson_ids: set[str] = set()
    seen_note_numbers: set[str] = set()
    for mod in modules:
        assert mod.tier in ("junior", "strong_junior", "middle", "senior"), (
            f"Invalid tier {mod.tier!r} on module {mod.code}"
        )
        assert len(mod.lessons) >= 5, f"Module {mod.code} must have at least 5 lessons"
        for lesson in mod.lessons:
            assert lesson.id not in seen_lesson_ids, f"Duplicate lesson ID: {lesson.id}"
            seen_lesson_ids.add(lesson.id)
            note_num = lesson.notebook_prompt.note_number
            assert note_num not in seen_note_numbers, (
                f"Duplicate notebook_prompt.note_number {note_num!r} on {lesson.id}"
            )
            seen_note_numbers.add(note_num)
            assert lesson.worked_example_markdown.strip(), (
                f"Lesson {lesson.id} must have non-empty worked_example_markdown"
            )
            hint_levels = sorted(h.level for h in lesson.hints)
            assert hint_levels == [1, 2, 3], f"{lesson.id} must have hint levels [1, 2, 3]"

            if lesson.lesson_type == "python":
                starter_res = run_python_lesson(lesson.starter_code, lesson.test_code)
                assert not starter_res["passed"], (
                    f"Python lesson {lesson.id} starter_code unexpectedly passed tests!"
                )

                ref_res = run_python_lesson(lesson.reference_solution, lesson.test_code)
                assert ref_res["passed"], (
                    f"Python lesson {lesson.id} reference_solution FAILED:\n"
                    f"stdout:\n{ref_res['stdout']}\nstderr:\n{ref_res['stderr']}\n"
                    f"tests: {ref_res['tests']}"
                )
            elif lesson.lesson_type == "sql":
                assert lesson.sql_setup is not None
                starter_res = run_sql_lesson(lesson.starter_code, lesson.sql_setup)
                assert not starter_res["passed"], (
                    f"SQL lesson {lesson.id} starter_code unexpectedly passed!"
                )

                ref_res = run_sql_lesson(lesson.reference_solution, lesson.sql_setup)
                assert ref_res["passed"], (
                    f"SQL lesson {lesson.id} reference_solution FAILED: "
                    f"{ref_res['sql_result']['diff_hint']} | {ref_res['stderr']}"
                )

                # Ensure write/DDL SQL is blocked
                malicious = run_sql_lesson("DROP TABLE IF EXISTS users;", lesson.sql_setup)
                assert not malicious["passed"]
            else:
                pytest.fail(f"Unknown lesson_type {lesson.lesson_type} in {lesson.id}")


def test_curriculum_boss_scaffolds_exist_and_fail_initially():
    modules = get_all_modules()
    for mod in modules:
        boss = mod.boss
        boss_dir = WORKSPACE_ROOT / boss.workspace_dir
        assert boss_dir.exists() and boss_dir.is_dir(), (
            f"Boss workspace_dir missing: {boss.workspace_dir}"
        )
        assert (boss_dir / "README.md").exists(), (
            f"Boss {boss.id} missing README.md in {boss.workspace_dir}"
        )
        for deliverable in boss.deliverables:
            assert (boss_dir / deliverable).exists(), (
                f"Boss {boss.id} missing starter deliverable: {deliverable}"
            )

        res = verify_boss_stage(boss)
        assert not res["passed"], f"Boss {boss.id} starter scaffold unexpectedly passed!"
        assert len(res["tests"]) >= 1, f"Boss {boss.id} did not produce runnable tests"
