-- 0001: Baseline single-user schema (idempotent for fresh and legacy DBs)
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    xp INTEGER NOT NULL DEFAULT 0,
    streak_days INTEGER NOT NULL DEFAULT 0,
    last_activity_date TEXT,
    pure_brain_count INTEGER NOT NULL DEFAULT 0
);

INSERT OR IGNORE INTO profile (id, xp, streak_days, last_activity_date, pure_brain_count)
VALUES (1, 0, 0, NULL, 0);

CREATE TABLE IF NOT EXISTS lesson_progress (
    lesson_id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'not_started',
    saved_code TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    best_xp INTEGER NOT NULL DEFAULT 0,
    unlocked_hint_levels TEXT NOT NULL DEFAULT '[]',
    solution_unlocked INTEGER NOT NULL DEFAULT 0,
    clean_slate_required INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS notebook_entries (
    lesson_id TEXT PRIMARY KEY,
    completed INTEGER NOT NULL DEFAULT 0,
    notebook_page TEXT NOT NULL DEFAULT '',
    personal_summary TEXT NOT NULL DEFAULT '',
    xp_awarded INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS reviews (
    lesson_id TEXT PRIMARY KEY,
    due_at TEXT NOT NULL,
    interval_days INTEGER NOT NULL DEFAULT 1,
    ease_factor REAL NOT NULL DEFAULT 2.5,
    reps INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS boss_progress (
    boss_id TEXT PRIMARY KEY,
    completed INTEGER NOT NULL DEFAULT 0,
    xp_awarded INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS achievements (
    id TEXT PRIMARY KEY,
    unlocked_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    mode TEXT NOT NULL DEFAULT 'mock',
    gemini_api_key TEXT NOT NULL DEFAULT '',
    gemini_model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
    local_base_url TEXT NOT NULL DEFAULT 'http://localhost:8080/v1',
    local_model TEXT NOT NULL DEFAULT 'Qwen4-35B-A3B-GGUF'
);

INSERT OR IGNORE INTO ai_settings (id, mode, gemini_api_key, gemini_model, local_base_url, local_model)
VALUES (1, 'mock', '', 'gemini-2.5-flash', 'http://localhost:8080/v1', 'Qwen4-35B-A3B-GGUF');

CREATE TABLE IF NOT EXISTS security_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS active_sessions (
    sid TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    ip_hash TEXT NOT NULL,
    user_agent TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_chain (
    seq INTEGER PRIMARY KEY,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    actor_ip_hash TEXT NOT NULL,
    target_id TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    details_json TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    entry_hmac TEXT NOT NULL
);
