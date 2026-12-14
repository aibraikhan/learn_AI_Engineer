from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db
from app.main import app
from app.services import error_explainer, gamification
from app.services.sql_runner import run_sql_lesson
from curriculum import get_all_modules
from curriculum.schema import ModuleSpec, SqlSetupSpec


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_db = tmp_path / "test_progress.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    db.init_db(test_db)

    # Fallback synthetic module only if no curriculum files exist yet
    if not get_all_modules():
        sample_mod = ModuleSpec.model_validate(
            {
                "id": "m1-python-core",
                "order": 1,
                "code": "M1",
                "title": "Python Core",
                "subtitle": "Foundations",
                "grade_unlocked": "L1: Core Python Developer",
                "skills": ["Python"],
                "ai_setup_required": "none",
                "boss": {
                    "id": "boss-m1",
                    "title": "Boss 1",
                    "workspace_dir": "student_workspace/nexus_ai/stage_1_core",
                    "xp_reward": 300,
                    "description_markdown": "Boss",
                    "deliverables": ["parser.py"],
                    "notebook_blueprint": "Draw parser",
                    "test_code": "def test_fail():\n    assert False\n",
                },
                "lessons": [
                    {
                        "id": "m1-l1-sample",
                        "order": 1,
                        "title": "Sample Lesson",
                        "lesson_type": "python",
                        "difficulty": "beginner",
                        "xp": 100,
                        "estimated_minutes": 10,
                        "theory_markdown": "Theory",
                        "worked_example_markdown": "Пример: `add(2, 3)` → `5`.",
                        "official_docs": {
                            "title": "Docs",
                            "url": "https://docs.python.org",
                            "signature": "def add(a: int, b: int) -> int",
                            "ru_explanation": "Сложение",
                        },
                        "notebook_prompt": {
                            "note_number": "M1-01",
                            "title": "Note",
                            "what_to_draw": "Diagram",
                            "why_it_matters": "Matters",
                        },
                        "interview_trap": {
                            "question": "Why?",
                            "ideal_answer": "Because.",
                        },
                        "task_markdown": "Write add(a, b)",
                        "starter_code": "def add(a, b):\n    return 0\n",
                        "reference_solution": "def add(a, b):\n    return a + b\n",
                        "test_code": "from solution import add\ndef test_add():\n    assert add(2, 3) == 5\n",
                        "sql_setup": None,
                        "hints": [
                            {"level": 1, "penalty_pct": 15, "title": "H1", "content": "Use +"},
                            {"level": 2, "penalty_pct": 30, "title": "H2", "content": "a + b"},
                            {"level": 3, "penalty_pct": 50, "title": "H3", "content": "return a + b"},
                        ],
                    },
                    {
                        "id": "m1-l2-sample",
                        "order": 2,
                        "title": "Sample Lesson 2",
                        "lesson_type": "python",
                        "xp": 100,
                        "estimated_minutes": 10,
                        "theory_markdown": "Theory 2",
                        "official_docs": {
                            "title": "Docs",
                            "url": "https://docs.python.org",
                            "signature": "def mul(a: int, b: int) -> int",
                            "ru_explanation": "Умножение",
                        },
                        "notebook_prompt": {
                            "note_number": "M1-02",
                            "title": "Note 2",
                            "what_to_draw": "Diagram 2",
                            "why_it_matters": "Matters 2",
                        },
                        "interview_trap": {
                            "question": "Why 2?",
                            "ideal_answer": "Because 2.",
                        },
                        "task_markdown": "Write mul(a, b)",
                        "starter_code": "def mul(a, b):\n    return 0\n",
                        "reference_solution": "def mul(a, b):\n    return a * b\n",
                        "test_code": "from solution import mul\ndef test_mul():\n    assert mul(2, 3) == 6\n",
                        "sql_setup": None,
                        "hints": [
                            {"level": 1, "penalty_pct": 15, "title": "H1", "content": "Use *"},
                            {"level": 2, "penalty_pct": 30, "title": "H2", "content": "a * b"},
                            {"level": 3, "penalty_pct": 50, "title": "H3", "content": "return a * b"},
                        ],
                    },
                ],
            }
        )
        import app.main as main_mod
        import app.services.gamification as gam_mod

        monkeypatch.setattr(main_mod, "get_all_modules", lambda: [sample_mod])
        monkeypatch.setattr(gam_mod, "get_all_modules", lambda: [sample_mod])
        monkeypatch.setattr(
            main_mod,
            "get_lesson_by_id",
            lambda lid: next(
                ((sample_mod, l) for l in sample_mod.lessons if l.id == lid), None
            ),
        )
        monkeypatch.setattr(
            main_mod,
            "get_boss_by_id",
            lambda bid: (sample_mod, sample_mod.boss) if bid == sample_mod.boss.id else None,
        )

    with TestClient(app) as c:
        yield c


def _get_python_lessons(client: TestClient):
    roadmap = client.get("/api/roadmap").json()
    lessons = []
    for mod in roadmap["modules"]:
        for l in mod["lessons"]:
            if l["lesson_type"] == "python":
                lessons.append(l)
    return lessons


def test_dashboard_roadmap_and_lesson_detail(client: TestClient):
    assert client.get("/api/health").json() == {"status": "ok"}

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    d = dash.json()
    assert d["profile"]["xp"] == 0
    assert d["profile"]["rank_code"] == "L0"
    assert d["profile"]["rank_title"] == "Python Apprentice"
    assert d["recommended_next"] is not None

    roadmap = client.get("/api/roadmap")
    assert roadmap.status_code == 200
    modules = roadmap.json()["modules"]
    assert len(modules) >= 1
    for m in modules:
        assert m["tier"] in {"junior", "strong_junior", "middle", "senior"}

    first_lesson = modules[0]["lessons"][0]
    assert first_lesson["difficulty"] in {"beginner", "intermediate", "advanced"}
    first_lesson_id = first_lesson["id"]
    detail = client.get(f"/api/lessons/{first_lesson_id}")
    assert detail.status_code == 200
    ld = detail.json()
    assert ld["id"] == first_lesson_id
    assert ld["module_tier"] == modules[0]["tier"]
    assert ld["difficulty"] in {"beginner", "intermediate", "advanced"}
    assert isinstance(ld["worked_example_markdown"], str)
    assert ld["ai_setup_required"] == modules[0]["ai_setup_required"]
    assert ld["max_xp_multiplier"] == 1.5
    assert ld["reference_solution"] is None
    assert ld["can_unlock_solution"] is False


def test_pure_brain_xp_and_draft_save(client: TestClient):
    py_lessons = _get_python_lessons(client)
    lesson_id = py_lessons[0]["id"]
    base_xp = py_lessons[0]["xp"]

    # Save draft
    draft_resp = client.post(f"/api/lessons/{lesson_id}/draft", json={"code": "# draft"})
    assert draft_resp.status_code == 200
    assert draft_resp.json()["status"] == "in_progress"

    # Read reference solution directly from curriculum loader for testing run
    modules = get_all_modules()
    ref_code = None
    for m in modules:
        for l in m.lessons:
            if l.id == lesson_id:
                ref_code = l.reference_solution
    if ref_code is None:
        # Synthetic fallback
        ref_code = "def add(a, b):\n    return a + b\n"

    run_resp = client.post(f"/api/lessons/{lesson_id}/run", json={"code": ref_code})
    assert run_resp.status_code == 200
    res = run_resp.json()
    assert res["passed"] is True
    assert res["pure_brain_bonus"] is True
    assert res["xp_awarded"] == round(base_xp * 1.5)
    assert res["profile"]["pure_brain_count"] == 1
    assert any(a["id"] == "first_blood" for a in res["new_achievements"])

    # Re-running does not double-award XP
    rerun = client.post(f"/api/lessons/{lesson_id}/run", json={"code": ref_code}).json()
    assert rerun["passed"] is True
    assert rerun["xp_awarded"] == 0


def test_hints_penalties_and_solution_clean_slate(client: TestClient):
    py_lessons = _get_python_lessons(client)
    assert len(py_lessons) >= 2
    lesson_id = py_lessons[1]["id"]
    base_xp = py_lessons[1]["xp"]

    detail = client.get(f"/api/lessons/{lesson_id}").json()
    starter = detail["starter_code"]

    # Solution locked before 3 attempts
    sol_locked = client.post(f"/api/lessons/{lesson_id}/solution")
    assert sol_locked.status_code == 403

    # Unlock hint level 1 (-15%) -> 0.85x
    h1 = client.post(f"/api/lessons/{lesson_id}/hint", json={"level": 1}).json()
    assert h1["max_xp_multiplier"] == 0.85

    # Unlock hint level 2 (-30%) -> 0.70x
    h2 = client.post(f"/api/lessons/{lesson_id}/hint", json={"level": 2}).json()
    assert h2["max_xp_multiplier"] == 0.7

    # Fail 3 times with starter code
    for idx in range(3):
        fail_res = client.post(f"/api/lessons/{lesson_id}/run", json={"code": starter}).json()
        assert fail_res["passed"] is False
        assert fail_res["can_unlock_solution"] is (idx == 2)

    # Now solution can be unlocked
    sol_res = client.post(f"/api/lessons/{lesson_id}/solution")
    assert sol_res.status_code == 200
    sol_data = sol_res.json()
    assert sol_data["clean_slate_required"] is True
    ref_code = sol_data["reference_solution"]

    # Running passing code BEFORE reset-clean-slate must NOT award XP
    blocked = client.post(f"/api/lessons/{lesson_id}/run", json={"code": ref_code}).json()
    assert blocked["passed"] is True
    assert blocked["xp_awarded"] == 0
    assert blocked["clean_slate_cleared"] is False

    # Reset clean slate
    reset = client.post(f"/api/lessons/{lesson_id}/reset-clean-slate").json()
    assert reset["clean_slate_required"] is False
    assert reset["saved_code"] == starter

    # Now pass from clean slate -> 0.5x XP (solution unlocked) & clean_slate_cleared == True
    cleared = client.post(f"/api/lessons/{lesson_id}/run", json={"code": ref_code}).json()
    assert cleared["passed"] is True
    assert cleared["pure_brain_bonus"] is False
    assert cleared["clean_slate_cleared"] is True
    assert cleared["xp_awarded"] == round(base_xp * 0.5)


def test_notebook_and_fsrs_reviews(client: TestClient):
    py_lessons = _get_python_lessons(client)
    lesson_id = py_lessons[0]["id"]

    # Notebook log (+15 XP first time)
    nb1 = client.post(
        f"/api/lessons/{lesson_id}/notebook",
        json={"completed": True, "notebook_page": "p. 12", "personal_summary": "Key insight"},
    )
    assert nb1.status_code == 200
    assert nb1.json()["xp_awarded"] == 15
    assert nb1.json()["profile"]["notebooks_logged"] == 1

    # Second notebook save awards 0 XP
    nb2 = client.post(
        f"/api/lessons/{lesson_id}/notebook",
        json={"completed": True, "notebook_page": "p. 12-13", "personal_summary": "Updated"},
    ).json()
    assert nb2["xp_awarded"] == 0

    nb_list = client.get("/api/notebook").json()["entries"]
    matched = [e for e in nb_list if e["lesson_id"] == lesson_id][0]
    assert matched["completed"] is True
    assert matched["notebook_page"] == "p. 12-13"

    # Trigger FSRS review by backdating due_at in DB
    past_iso = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    with db.get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_reviews (user_id, lesson_id, due_at, interval_days, ease_factor, reps)
            VALUES (?, ?, ?, 1, 2.5, 1)
            ON CONFLICT(user_id, lesson_id) DO UPDATE SET due_at = excluded.due_at, interval_days = 1
            """,
            (db.DEFAULT_OWNER_ID, lesson_id, past_iso),
        )

    reviews = client.get("/api/reviews").json()
    assert reviews["total_due"] >= 1
    assert any(r["lesson_id"] == lesson_id for r in reviews["due_reviews"])

    # FSRS progression: 1 -> 3 -> 7 -> 21 -> again resets to 1
    r1 = client.post(f"/api/reviews/{lesson_id}/complete", json={"rating": "good"}).json()
    assert r1["xp_awarded"] == 25
    assert r1["review"]["interval_days"] == 3

    r2 = client.post(f"/api/reviews/{lesson_id}/complete", json={"rating": "good"}).json()
    assert r2["review"]["interval_days"] == 7

    r3 = client.post(f"/api/reviews/{lesson_id}/complete", json={"rating": "good"}).json()
    assert r3["review"]["interval_days"] == 21

    r4 = client.post(f"/api/reviews/{lesson_id}/complete", json={"rating": "again"}).json()
    assert r4["review"]["interval_days"] == 1


def test_sql_runner_validation_and_order_diff():
    setup = SqlSetupSpec(
        schema_sql="""
            CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, tokens INTEGER);
            INSERT INTO users VALUES (1, 'Alice', 100), (2, 'Bob', 250);
        """,
        expected_query="SELECT name, tokens FROM users ORDER BY tokens DESC",
        order_matters=True,
        tables_hint="users(id, name, tokens)",
    )
    ok = run_sql_lesson("SELECT name, tokens FROM users ORDER BY tokens DESC;", setup)
    assert ok["passed"] is True
    assert ok["sql_result"]["row_count"] == 2

    wrong_order = run_sql_lesson("SELECT name, tokens FROM users ORDER BY tokens ASC", setup)
    assert wrong_order["passed"] is False
    assert "порядок" in (wrong_order["sql_result"]["diff_hint"] or "").lower()

    unsafe = run_sql_lesson("DELETE FROM users;", setup)
    assert unsafe["passed"] is False


def test_ai_settings_and_playground(client: TestClient):
    s0 = client.get("/api/settings/ai").json()
    assert s0["mode"] == "mock"

    t0 = client.post("/api/settings/ai/test").json()
    assert t0["ok"] is True
    assert t0["mode"] == "mock"

    pg = client.post(
        "/api/settings/ai/playground",
        json={"system_prompt": "You are NexusAI", "user_prompt": "Explain RRF", "temperature": 0.1},
    ).json()
    assert pg["ok"] is True
    assert "Explain RRF" in pg["response"]

    upd = client.post(
        "/api/settings/ai",
        json={
            "mode": "local_gguf",
            "local_base_url": "http://localhost:11434/v1",
            "local_model": "qwen2.5:7b",
        },
    ).json()
    assert upd["mode"] == "local_gguf"
    assert upd["local_model"] == "qwen2.5:7b"


def test_boss_verify_endpoint(client: TestClient):
    roadmap = client.get("/api/roadmap").json()
    boss_id = roadmap["modules"][0]["boss"]["id"]
    resp = client.post(f"/api/boss/{boss_id}/verify")
    assert resp.status_code == 200
    data = resp.json()
    assert data["passed"] is False
    assert data["xp_awarded"] == 0

    missing = client.post("/api/boss/boss-does-not-exist/verify")
    assert missing.status_code == 404


def test_sample_fallback_module_and_error_explanations_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    test_db = tmp_path / "fallback_test.db"
    monkeypatch.setenv("FORGE_DB_PATH", str(test_db))
    db.init_db(test_db)

    fallback_mod = ModuleSpec.model_validate(
        {
            "id": "m10-sample",
            "order": 10,
            "code": "M10",
            "title": "Sample M10",
            "subtitle": "Fallback test",
            "grade_unlocked": "L9: AI Engineer 2027",
            "skills": ["Python"],
            "ai_setup_required": "none",
            "boss": {
                "id": "boss-m10-sample",
                "title": "Boss 10",
                "workspace_dir": "student_workspace/nexus_ai/stage_1_core",
                "xp_reward": 300,
                "description_markdown": "Boss",
                "deliverables": ["parser.py"],
                "notebook_blueprint": "Draw",
                "test_code": "def test_fail():\n    assert False\n",
            },
            "lessons": [
                {
                    "id": "m10-l1-sample",
                    "order": 1,
                    "title": "Fallback Add",
                    "lesson_type": "python",
                    "difficulty": "beginner",
                    "xp": 100,
                    "estimated_minutes": 10,
                    "theory_markdown": "Theory",
                    "worked_example_markdown": "Вход: `add(2, 3)` → Шаги → Вывод: `5`.",
                    "official_docs": {
                        "title": "Docs",
                        "url": "https://docs.python.org",
                        "signature": "def add(a: int, b: int) -> int",
                        "ru_explanation": "Сложение",
                    },
                    "notebook_prompt": {
                        "note_number": "M10-01",
                        "title": "Note",
                        "what_to_draw": "Diagram",
                        "why_it_matters": "Matters",
                    },
                    "interview_trap": {
                        "question": "Why?",
                        "ideal_answer": "Because.",
                    },
                    "task_markdown": "Write add(a, b)",
                    "starter_code": "def add(a, b):\n    pass\n",
                    "reference_solution": "def add(a, b):\n    return a + b\n",
                    "test_code": "from solution import add\ndef test_add():\n    assert add(2, 3) == 5\n",
                    "hints": [
                        {"level": 1, "penalty_pct": 15, "title": "H1", "content": "H1"},
                        {"level": 2, "penalty_pct": 30, "title": "H2", "content": "H2"},
                        {"level": 3, "penalty_pct": 50, "title": "H3", "content": "H3"},
                    ],
                },
                {
                    "id": "m10-l2-defaults",
                    "order": 2,
                    "title": "Defaults Check",
                    "lesson_type": "python",
                    "xp": 100,
                    "estimated_minutes": 10,
                    "theory_markdown": "Theory 2",
                    "official_docs": {
                        "title": "Docs",
                        "url": "https://docs.python.org",
                        "signature": "def id_fn(x)",
                        "ru_explanation": "Возврат",
                    },
                    "notebook_prompt": {
                        "note_number": "M10-02",
                        "title": "Note 2",
                        "what_to_draw": "Diagram",
                        "why_it_matters": "Matters",
                    },
                    "interview_trap": {"question": "Q", "ideal_answer": "A"},
                    "task_markdown": "Return x",
                    "starter_code": "def id_fn(x):\n    pass\n",
                    "reference_solution": "def id_fn(x):\n    return x\n",
                    "test_code": "from solution import id_fn\ndef test_id():\n    assert id_fn(1) == 1\n",
                    "hints": [
                        {"level": 1, "penalty_pct": 15, "title": "H1", "content": "H1"},
                        {"level": 2, "penalty_pct": 30, "title": "H2", "content": "H2"},
                        {"level": 3, "penalty_pct": 50, "title": "H3", "content": "H3"},
                    ],
                },
            ],
        }
    )

    import app.main as main_mod
    import app.services.gamification as gam_mod

    monkeypatch.setattr(main_mod, "get_all_modules", lambda: [fallback_mod])
    monkeypatch.setattr(gam_mod, "get_all_modules", lambda: [fallback_mod])
    monkeypatch.setattr(
        main_mod,
        "get_lesson_by_id",
        lambda lid: next(((fallback_mod, l) for l in fallback_mod.lessons if l.id == lid), None),
    )
    monkeypatch.setattr(
        main_mod,
        "get_boss_by_id",
        lambda bid: (fallback_mod, fallback_mod.boss) if bid == fallback_mod.boss.id else None,
    )

    with TestClient(app) as c:
        rm = c.get("/api/roadmap").json()["modules"][0]
        assert rm["tier"] == "middle"
        assert rm["lessons"][0]["difficulty"] == "beginner"
        assert rm["lessons"][1]["difficulty"] == "intermediate"

        d1 = c.get("/api/lessons/m10-l1-sample").json()
        assert d1["module_tier"] == "middle"
        assert d1["difficulty"] == "beginner"
        assert d1["worked_example_markdown"] == "Вход: `add(2, 3)` → Шаги → Вывод: `5`."
        assert d1["ai_setup_required"] == "none"

        d2 = c.get("/api/lessons/m10-l2-defaults").json()
        assert d2["difficulty"] == "intermediate"
        assert d2["worked_example_markdown"] == ""

        # 1) AssertionError on None return (using print instead of return)
        none_run = c.post(
            "/api/lessons/m10-l1-sample/run",
            json={"code": "def add(a, b):\n    print(a + b)\n"},
        ).json()
        assert none_run["passed"] is False
        assert len(none_run["error_explanations"]) >= 1
        assert none_run["error_explanations"][0]["error_type"] == "AssertionError"
        assert "return" in none_run["error_explanations"][0]["explanation"].lower()
        assert "print()" in none_run["error_explanations"][0]["explanation"].lower()

        # 2) NameError
        name_run = c.post(
            "/api/lessons/m10-l1-sample/run",
            json={"code": "def add(a, b):\n    return unknown_total\n"},
        ).json()
        assert name_run["passed"] is False
        assert name_run["error_explanations"][0]["error_type"] == "NameError"
        assert "unknown_total" in name_run["error_explanations"][0]["headline"]

        # 3) SyntaxError (missing colon)
        syntax_run = c.post(
            "/api/lessons/m10-l1-sample/run",
            json={"code": "def add(a, b)\n    return a + b\n"},
        ).json()
        assert syntax_run["passed"] is False
        assert syntax_run["error_explanations"][0]["error_type"] == "SyntaxError"
        assert ":" in syntax_run["error_explanations"][0]["headline"]

        # 4) Passing run clears error_explanations
        ok_run = c.post(
            "/api/lessons/m10-l1-sample/run",
            json={"code": "def add(a, b):\n    return a + b\n"},
        ).json()
        assert ok_run["passed"] is True
        assert ok_run["error_explanations"] == []


def test_error_explainer_live_and_sql_cases(client: TestClient):
    py_lessons = _get_python_lessons(client)
    lesson_id = py_lessons[0]["id"]

    # Live endpoint check for SyntaxError
    res_syn = client.post(
        f"/api/lessons/{lesson_id}/run",
        json={"code": "def broken_fn(x)\n    return x\n"},
    ).json()
    assert res_syn["passed"] is False
    assert res_syn["error_explanations"]
    assert res_syn["error_explanations"][0]["error_type"] == "SyntaxError"
    assert set(res_syn["error_explanations"][0].keys()) == {
        "error_type",
        "headline",
        "explanation",
        "what_to_check",
    }

    # Direct unit checks for SQL and extra Python error categories
    sql_tbl = error_explainer.explain_pytest_failure(
        tests=[{"name": "sql_execution", "passed": False, "message": "SQLite error: no such table: chunks"}],
        stderr="SQLite error: no such table: chunks",
        stdout="",
        student_code="SELECT * FROM chunks",
        lesson_type="sql",
        sql_diff_hint="SQLite error: no such table: chunks",
    )
    assert len(sql_tbl) == 1
    assert sql_tbl[0]["error_type"] == "SQLTableError"
    assert "chunks" in sql_tbl[0]["headline"]

    sql_forb = error_explainer.explain_pytest_failure(
        tests=[],
        stderr="FORBIDDEN SQL: DROP TABLE users",
        stdout="",
        student_code="DROP TABLE users;",
        lesson_type="sql",
    )
    assert sql_forb[0]["error_type"] == "ForbiddenSQL"

    py_multi = error_explainer.explain_pytest_failure(
        tests=[
            {"name": "t1", "passed": False, "message": "E   ZeroDivisionError: division by zero"},
            {"name": "t2", "passed": False, "message": "E   IndexError: list index out of range"},
            {"name": "t3", "passed": False, "message": "E   KeyError: 'api_key'"},
            {"name": "t4", "passed": False, "message": "E   TypeError: unsupported operand type(s) for +: 'int' and 'str'"},
        ],
        stderr="",
        stdout="",
        student_code="",
    )
    assert len(py_multi) == 3  # capped at 3

    # Verify AssertionError value mismatch (expected vs actual)
    eq_exp = error_explainer.explain_pytest_failure(
        tests=[{"name": "t_eq", "passed": False, "message": "E   assert 2 == 5\nE    +  where 2 = add(1, 1)"}],
        stderr="",
        stdout="",
        student_code="def add(a, b):\n    return 2\n",
    )
    assert eq_exp[0]["error_type"] == "AssertionError"
    assert "2" in eq_exp[0]["explanation"] and "5" in eq_exp[0]["explanation"]

    # Verify IndentationError, TypeError, TimeoutError, and extra SQL cases
    indent_exp = error_explainer.explain_pytest_failure(
        tests=[{"name": "col", "passed": False, "message": "E   IndentationError: expected an indented block"}],
        stderr="",
        stdout="",
        student_code="def f():\nreturn 1\n",
    )
    assert indent_exp[0]["error_type"] == "IndentationError"

    type_exp = error_explainer.explain_pytest_failure(
        tests=[{"name": "t_arg", "passed": False, "message": "E   TypeError: f() missing 1 required positional argument: 'b'"}],
        stderr="",
        stdout="",
        student_code="def f(a, b): return a\n",
    )
    assert type_exp[0]["error_type"] == "TypeError"

    timeout_exp = error_explainer.explain_pytest_failure(
        tests=[{"name": "timeout", "passed": False, "message": "Execution timed out after 8s"}],
        stderr="Execution timed out after 8s",
        stdout="",
        student_code="while True: pass\n",
    )
    assert timeout_exp[0]["error_type"] == "TimeoutError"

    sql_col = error_explainer.explain_pytest_failure(
        tests=[],
        stderr="SQLite error: no such column: score",
        stdout="",
        student_code="SELECT score FROM users",
        lesson_type="sql",
    )
    assert sql_col[0]["error_type"] == "SQLColumnError"

    sql_amb = error_explainer.explain_pytest_failure(
        tests=[],
        stderr="SQLite error: ambiguous column name: id",
        stdout="",
        student_code="SELECT id FROM a JOIN b ON a.id = b.id",
        lesson_type="sql",
    )
    assert sql_amb[0]["error_type"] == "SQLAmbiguousColumn"

    sql_syn = error_explainer.explain_pytest_failure(
        tests=[],
        stderr='SQLite error: near "FROM": syntax error',
        stdout="",
        student_code="SELECT FROM users",
        lesson_type="sql",
    )
    assert sql_syn[0]["error_type"] == "SQLSyntaxError"

    sql_ord = error_explainer.explain_pytest_failure(
        tests=[],
        stderr="",
        stdout="",
        student_code="SELECT name FROM users",
        lesson_type="sql",
        sql_diff_hint="Строки совпадают по содержимому, но нарушен порядок (проверьте ORDER BY).",
    )
    assert sql_ord[0]["error_type"] == "SQLOrderMismatch"


def test_gamification_ranks_and_orphaned_rows_filtering(tmp_path: Path):
    assert gamification.compute_rank(0)["rank_code"] == "L0"
    l6 = gamification.compute_rank(6600)
    assert l6["rank_code"] == "L6"
    l9 = gamification.compute_rank(10800)
    assert l9["rank_code"] == "L9"
    assert l9["rank_title"] == "Senior AI Engineer 2027"

    test_db = tmp_path / "orphan_filter.db"
    db.init_db(test_db)
    with db.get_connection(test_db) as conn:
        # Insert orphaned records that do not match any active curriculum ID
        conn.execute(
            "INSERT INTO user_lesson_progress (user_id, lesson_id, status, best_xp) VALUES ('local-owner', 'orphan-lesson-99', 'completed', 150)"
        )
        conn.execute(
            "INSERT INTO user_notebook_entries (user_id, lesson_id, completed, xp_awarded) VALUES ('local-owner', 'orphan-lesson-99', 1, 15)"
        )
        conn.execute(
            "INSERT INTO user_boss_progress (user_id, boss_id, completed, xp_awarded) VALUES ('local-owner', 'orphan-boss-99', 1, 300)"
        )

        gamification.evaluate_and_unlock_achievements(conn)
        profile = gamification.build_profile_payload(conn)
        assert profile["lessons_completed"] == 0
        assert profile["notebooks_logged"] == 0
        assert profile["bosses_completed"] == 0
        assert not any(a["unlocked"] for a in profile["achievements"])


def test_sql_master_targets_m7_over_intro_m4_and_falls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def _mk_sql_lesson(lid: str, order: int) -> dict:
        return {
            "id": lid,
            "order": order,
            "title": lid,
            "lesson_type": "sql",
            "xp": 100,
            "estimated_minutes": 10,
            "theory_markdown": "T",
            "official_docs": {
                "title": "D",
                "url": "https://sqlite.org",
                "signature": "SELECT",
                "ru_explanation": "S",
            },
            "notebook_prompt": {
                "note_number": lid.upper(),
                "title": "N",
                "what_to_draw": "D",
                "why_it_matters": "W",
            },
            "interview_trap": {"question": "Q", "ideal_answer": "A"},
            "task_markdown": "Task",
            "starter_code": "SELECT 0;",
            "reference_solution": "SELECT 1;",
            "sql_setup": {"schema_sql": "CREATE TABLE t(x INT);", "expected_query": "SELECT 1;"},
            "hints": [{"level": 1, "penalty_pct": 15, "title": "H", "content": "C"}],
        }

    def _mk_mod(mid: str, order: int, code: str, tier: str, lessons: list[dict]) -> ModuleSpec:
        return ModuleSpec.model_validate(
            {
                "id": mid,
                "order": order,
                "code": code,
                "tier": tier,
                "title": mid,
                "subtitle": "S",
                "grade_unlocked": "L1",
                "skills": ["SQL"],
                "ai_setup_required": "none",
                "boss": {
                    "id": f"boss-{code.lower()}",
                    "title": "B",
                    "workspace_dir": "student_workspace/foundations_m1_cli_parser",
                    "xp_reward": 100,
                    "description_markdown": "D",
                    "deliverables": ["analyzer.py"],
                    "notebook_blueprint": "N",
                    "test_code": "def test_b(): assert False\n",
                },
                "lessons": lessons,
            }
        )

    m4_intro = _mk_mod("m4-git-pytest-http-sql", 4, "M4", "junior", [_mk_sql_lesson("m4-l4", 1)])
    m7_main = _mk_mod(
        "m7-sql-postgres",
        7,
        "M7",
        "strong_junior",
        [_mk_sql_lesson("m7-l1", 1), _mk_sql_lesson("m7-l2", 2)],
    )

    test_db = tmp_path / "sql_master.db"
    db.init_db(test_db)
    monkeypatch.setattr(gamification, "get_all_modules", lambda: [m4_intro, m7_main])

    with db.get_connection(test_db) as conn:
        # Completing M4's single intro SQL lesson must NOT unlock sql_master
        conn.execute(
            "INSERT INTO user_lesson_progress (user_id, lesson_id, status, best_xp) VALUES ('local-owner', 'm4-l4', 'completed', 100)"
        )
        unlocked1 = gamification.evaluate_and_unlock_achievements(conn)
        assert not any(a["id"] == "sql_master" for a in unlocked1)

        # Completing all M7 lessons unlocks sql_master with M7 description
        conn.execute(
            "INSERT INTO user_lesson_progress (user_id, lesson_id, status, best_xp) VALUES ('local-owner', 'm7-l1', 'completed', 100), ('local-owner', 'm7-l2', 'completed', 100)"
        )
        unlocked2 = gamification.evaluate_and_unlock_achievements(conn)
        sql_ach = next((a for a in unlocked2 if a["id"] == "sql_master"), None)
        assert sql_ach is not None
        assert "M7" in sql_ach["description"]

    # Fallback check: 1-module fixture with a single SQL lesson still unlocks sql_master
    fixture_db = tmp_path / "sql_fixture.db"
    db.init_db(fixture_db)
    monkeypatch.setattr(gamification, "get_all_modules", lambda: [m4_intro])
    with db.get_connection(fixture_db) as conn:
        conn.execute(
            "INSERT INTO user_lesson_progress (user_id, lesson_id, status, best_xp) VALUES ('local-owner', 'm4-l4', 'completed', 100)"
        )
        unlocked_fb = gamification.evaluate_and_unlock_achievements(conn)
        assert any(a["id"] == "sql_master" for a in unlocked_fb)
