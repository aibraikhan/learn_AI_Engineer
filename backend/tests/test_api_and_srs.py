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
                        "xp": 100,
                        "estimated_minutes": 10,
                        "theory_markdown": "Theory",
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

    first_lesson_id = modules[0]["lessons"][0]["id"]
    detail = client.get(f"/api/lessons/{first_lesson_id}")
    assert detail.status_code == 200
    ld = detail.json()
    assert ld["id"] == first_lesson_id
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
            INSERT INTO reviews (lesson_id, due_at, interval_days, ease_factor, reps)
            VALUES (?, ?, 1, 2.5, 1)
            ON CONFLICT(lesson_id) DO UPDATE SET due_at = excluded.due_at, interval_days = 1
            """,
            (lesson_id, past_iso),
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
