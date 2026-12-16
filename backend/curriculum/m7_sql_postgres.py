from __future__ import annotations

MODULE: dict = {
    "id": "m7-sql-postgres",
    "order": 7,
    "code": "M7",
    "tier": "strong_junior",
    "title": "SQL, PostgreSQL, Транзакции и Паттерны ORM/Миграций",
    "subtitle": "JOIN/GROUP BY, CTE, оконные функции, защита от SQL Injection, SQLAlchemy 2.0 Async ORM (selectinload), Unit of Work и zero-downtime миграции Alembic",
    "grade_unlocked": "L4: Strong Junior: SQL & FastAPI",
    "skills": [
        "Multi-table JOIN & HAVING",
        "CTE (WITH) & CASE WHEN Analytics",
        "Window Functions (ROW_NUMBER, LAG, Running Sum)",
        "Subqueries & Duplicate Detection",
        "Parameterized Repository & Transactions",
        "Unit of Work & Schema Migrations (Alembic/ORM Mechanics)",
        "SQLAlchemy 2.0 Async ORM (expire_on_commit, selectinload vs joinedload)",
        "Alembic Revision DAG & Zero-Downtime Expand-Contract Migrations",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m7",
        "title": "NexusAI Stage 3: Chat & Token Billing Repository",
        "workspace_dir": "student_workspace/nexus_ai/stage_3_db",
        "xp_reward": 300,
        "description_markdown": """## Босс-проект M7 (Stage 3 NexusAI): Хранилище чатов и биллинга токенов NexusAI

Спроектируй и реализуй слой хранения данных для **NexusAI** в `student_workspace/nexus_ai/stage_3_db/`:

1. **`schema.sql`** — SQL-схема (совместимая с SQLite для локальных тестов и с PostgreSQL DDL-подходом):
   - Таблица `users(id, email UNIQUE, plan, created_at)`
   - Таблица `chats(id, user_id REFERENCES users(id), title, created_at)`
   - Таблица `messages(id, chat_id REFERENCES chats(id), role, content, created_at)`
   - Таблица `token_ledger(id, chat_id REFERENCES chats(id), model, prompt_tokens CHECK >= 0, completion_tokens CHECK >= 0, cost_usd CHECK >= 0, created_at)`
   - Индекс `idx_messages_chat_id` по `messages(chat_id)` и `idx_ledger_chat_id` по `token_ledger(chat_id)`.

2. **`repository.py`** — класс `NexusStorage(conn: sqlite3.Connection)`:
   - `apply_schema(schema_path: str | Path) -> None` — применяет `schema.sql` и включает `PRAGMA foreign_keys = ON`.
   - `create_user(email: str, plan: str = "free") -> int` — параметризованный `INSERT`, возвращает `id`.
   - `create_chat(user_id: int, title: str) -> int` — создаёт чат для пользователя.
   - `record_turn(chat_id: int, user_text: str, assistant_text: str, model: str, prompt_tokens: int, completion_tokens: int, cost_usd: float) -> dict` — **атомарная транзакция**: записывает сообщение `user`, сообщение `assistant` и запись в `token_ledger`. При любой ошибке (отрицательные токены/стоимость, несуществующий `chat_id`) делает `ROLLBACK` и пробрасывает исключение — в БД не должно остаться «полузаписанных» сообщений!
   - `get_user_usage_summary(user_id: int) -> dict` — возвращает `{"user_id": ..., "total_chats": ..., "total_messages": ..., "total_tokens": ..., "total_cost_usd": ...}`.
   - `get_latest_message_per_chat(user_id: int) -> list[dict]` — через оконную функцию `ROW_NUMBER() OVER (PARTITION BY m.chat_id ORDER BY m.id DESC)` возвращает последнее сообщение каждого чата пользователя (`chat_id`, `chat_title`, `role`, `content`, `message_id`), отсортированное по `chat_id ASC`.
""",
        "deliverables": ["schema.sql", "repository.py"],
        "notebook_blueprint": (
            "Нарисуй ER-диаграмму из 4 таблиц (users -> chats -> messages & token_ledger), "
            "покажи стрелками Foreign Keys и обведи единую рамку Transaction Boundary вокруг record_turn()."
        ),
        "test_code": """import sqlite3
from pathlib import Path
import pytest
import repository


def _schema_path() -> Path:
    return Path(repository.__file__).resolve().parent / "schema.sql"


def _make_storage():
    conn = sqlite3.connect(":memory:")
    storage = repository.NexusStorage(conn)
    storage.apply_schema(_schema_path())
    return storage, conn


def test_schema_creates_tables_and_indexes():
    storage, conn = _make_storage()
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    assert {"users", "chats", "messages", "token_ledger"}.issubset(tables)

    indexes = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index'"
        ).fetchall()
    }
    assert "idx_messages_chat_id" in indexes
    assert "idx_ledger_chat_id" in indexes


def test_record_turn_atomic_success_and_summary():
    storage, _ = _make_storage()
    uid = storage.create_user("architect@nexus.ai", plan="pro")
    cid = storage.create_chat(uid, "RAG Design")

    result = storage.record_turn(
        chat_id=cid,
        user_text="Explain RRF",
        assistant_text="Reciprocal Rank Fusion merges rankings.",
        model="gemini-2.5-flash",
        prompt_tokens=120,
        completion_tokens=80,
        cost_usd=0.0025,
    )
    assert result["chat_id"] == cid
    assert result["total_tokens"] == 200

    summary = storage.get_user_usage_summary(uid)
    assert summary["user_id"] == uid
    assert summary["total_chats"] == 1
    assert summary["total_messages"] == 2
    assert summary["total_tokens"] == 200
    assert summary["total_cost_usd"] == pytest.approx(0.0025, rel=1e-6)


def test_record_turn_rolls_back_on_error():
    storage, conn = _make_storage()
    uid = storage.create_user("safe@nexus.ai", plan="free")
    cid = storage.create_chat(uid, "Rollback Test")

    with pytest.raises((ValueError, sqlite3.IntegrityError)):
        storage.record_turn(
            chat_id=cid,
            user_text="Hello",
            assistant_text="World",
            model="qwen-35b",
            prompt_tokens=50,
            completion_tokens=-10,
            cost_usd=0.001,
        )

    msg_count = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    ledger_count = conn.execute("SELECT COUNT(*) FROM token_ledger").fetchone()[0]
    assert msg_count == 0
    assert ledger_count == 0


def test_latest_message_per_chat_and_sql_injection_safety():
    storage, _ = _make_storage()
    uid = storage.create_user("win@nexus.ai", plan="enterprise")
    c1 = storage.create_chat(uid, "Chat One'); DROP TABLE users; --")
    c2 = storage.create_chat(uid, "Chat Two")

    storage.record_turn(c1, "Q1", "A1", "m1", 10, 10, 0.001)
    storage.record_turn(c1, "Q2", "A2-final", "m1", 10, 20, 0.002)
    storage.record_turn(c2, "Ping", "Pong-final", "m2", 5, 5, 0.0005)

    latest = storage.get_latest_message_per_chat(uid)
    assert len(latest) == 2
    assert latest[0]["chat_id"] == c1
    assert latest[0]["content"] == "A2-final"
    assert latest[1]["chat_id"] == c2
    assert latest[1]["content"] == "Pong-final"
""",
    },
    "lessons": [
        {
            "id": "m7-l1-joins-grouping",
            "order": 1,
            "title": "JOIN, GROUP BY и HAVING: биллинг токенов по пользователям",
            "lesson_type": "sql",
            "xp": 120,
            "estimated_minutes": 15,
            "difficulty": "intermediate",
            "theory_markdown": """### Зачем AI-инженеру аналитический SQL

В реальном LLM-бэкенде ты не складываешь логи биллинга в Python-список в памяти — за этим идёт прямой запрос в **PostgreSQL**:
- **`INNER JOIN`** оставляет только строки с совпадениями в обеих таблицах (например, пользователи, у которых реально были запросы).
- **`LEFT JOIN`** сохраняет все строки левой таблицы (например, всех `pro`-клиентов, даже если у них 0 запросов — тогда поля правой таблицы будут `NULL`).
- **`WHERE` vs `HAVING`**:
  - `WHERE` фильтрует **сырые строки ДО группировки** (использует B-Tree индексы!).
  - `HAVING` фильтрует **готовые агрегаты ПОСЛЕ `GROUP BY`**.

### Продакшн-заметка про PostgreSQL
Локальная песочница выполняет стандартный SQL в SQLite, а в продакшн-PostgreSQL те же запросы работают с `UUID`, точным типом `NUMERIC(12, 6)` для денег (вместо `FLOAT`) и анализируются через **`EXPLAIN (ANALYZE, BUFFERS)`**, чтобы проверять, используются ли индексы по `user_id` и `created_at` вместо `Seq Scan`.
""",
            "worked_example_markdown": """### Мини-пример: как запрос проходит по этапам (вход → шаги → вывод)

Допустим, есть таблицы `clients` и `api_calls` (цена модели `mini-llm` = `0.005` за 1k токенов):

| call_id | email | plan | status | tokens |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `neo@ai.dev` | `pro` | `ok` | 2000 |
| 2 | `neo@ai.dev` | `pro` | `ok` | 6000 |
| 3 | `neo@ai.dev` | `pro` | `error` | 9000 |
| 4 | `guest@ai.dev` | `free` | `ok` | 10000 |

**Пошаговая трассировка запроса** с порогом `HAVING ... >= 0.02`:
1. **`FROM` + `INNER JOIN`**: связывает каждый вызов с пользователем и тарифом модели (4 строки).
2. **`WHERE c.status = 'ok' AND u.plan IN ('pro', 'enterprise')`** (работает **до** `GROUP BY`):
   - строка `#3` отброшена из-за `status = 'error'`;
   - строка `#4` отброшена из-за `plan = 'free'`;
   - остаются строки `#1` (`0.01`) и `#2` (`0.03`).
3. **`GROUP BY u.email, m.name`**: склеивает `#1` и `#2` в одну группу `('neo@ai.dev', 'mini-llm')`:
   - `COUNT(*) = 2`, `SUM(tokens) = 8000`, `SUM(cost) = 0.04`.
4. **`HAVING SUM(...) >= 0.02`** (работает **после** `GROUP BY`): `0.04 >= 0.02` → группа проходит.
5. **`SELECT` + `ORDER BY`**: выдаёт итоговую таблицу:

| email | model | request_count | total_tokens | total_cost |
| :--- | :--- | :--- | :--- | :--- |
| `neo@ai.dev` | `mini-llm` | 2 | 8000 | 0.04 |

> **Почему именно так:** `WHERE` нельзя заменить на `HAVING` для `status = 'ok'`, потому что после `GROUP BY` отдельные строки уже схлопнуты; а агрегат `SUM(...) >= 0.02` нельзя писать в `WHERE`, потому что сумма ещё не вычислена.
""",
            "official_docs": {
                "title": "PostgreSQL Docs: SELECT — GROUP BY & HAVING",
                "url": "https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-GROUP",
                "signature": "SELECT cols, AGG(expr) FROM t1 JOIN t2 ON ... WHERE ... GROUP BY cols HAVING cond ORDER BY ...",
                "ru_explanation": "Порядок логического выполнения SQL: FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT. Поэтому в HAVING нельзя ссылаться на алиасы, но можно повторять агрегаты.",
            },
            "notebook_prompt": {
                "note_number": "M7-01",
                "title": "Конвейер выполнения SQL (WHERE vs HAVING)",
                "what_to_draw": "Нарисуй вертикальный пайплайн из 6 блоков: FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY.",
                "why_it_matters": "90% ошибок в SQL на собеседованиях связаны с попыткой фильтровать агрегаты в WHERE или непониманием, почему LEFT JOIN превращается в INNER JOIN при фильтре по правой таблице в WHERE.",
            },
            "interview_trap": {
                "question": "Почему фильтр `WHERE r.status = 'ok'` превращает `LEFT JOIN api_requests r` в `INNER JOIN`?",
                "ideal_answer": "Потому что для строк без совпадения в правой таблице `r.status` равен `NULL`, а условие `NULL = 'ok'` даёт `UNKNOWN` (ложно) и выбрасывает строку в `WHERE`. Условие на правую таблицу при `LEFT JOIN` нужно писать внутри `ON r.user_id = u.id AND r.status = 'ok'`.",
            },
            "task_markdown": """Построй отчёт по расходам токенов и стоимости для пользователей и моделей.

**Требуемый результат:**
Выведи для каждой пары `(пользователь, модель)` суммарное число запросов, токенов и стоимость:
1. Соедини `usage_logs l` с `users u` и `models m` через `INNER JOIN`.
2. Учитывай только успешные вызовы (`l.status = 'ok'`) и пользователей с планом `'pro'` или `'enterprise'` (`u.plan IN ('pro', 'enterprise')`).
3. Сгруппируй по `u.email`, `m.name`.
4. Оставь только те связки, где суммарная стоимость `>= 0.05` (`HAVING`).
5. Выбери ровно 5 колонок:
   - `email` (`u.email`)
   - `model` (`m.name`)
   - `request_count` (`COUNT(*)`)
   - `total_tokens` (`SUM(l.prompt_tokens + l.completion_tokens)`)
   - `total_cost` (`ROUND(SUM((l.prompt_tokens + l.completion_tokens) * m.price_per_1k / 1000.0), 4)`)
6. Отсортируй по `total_cost DESC, email ASC, model ASC`.
""",
            "starter_code": """-- Шаг 1: Добавь агрегаты request_count, total_tokens и total_cost (с ROUND(..., 4))
SELECT
    u.email AS email,
    m.name AS model
FROM usage_logs l
INNER JOIN users u ON u.id = l.user_id
INNER JOIN models m ON m.id = l.model_id
-- Шаг 2: Отфильтруй status = 'ok' и plan IN ('pro', 'enterprise') в WHERE
-- Шаг 3: Сгруппируй по u.email, m.name и отфильтруй суммарную стоимость >= 0.05 в HAVING
-- Шаг 4: Отсортируй результат по total_cost DESC, email ASC, model ASC
;
""",
            "reference_solution": """SELECT
    u.email AS email,
    m.name AS model,
    COUNT(*) AS request_count,
    SUM(l.prompt_tokens + l.completion_tokens) AS total_tokens,
    ROUND(SUM((l.prompt_tokens + l.completion_tokens) * m.price_per_1k / 1000.0), 4) AS total_cost
FROM usage_logs l
INNER JOIN users u ON u.id = l.user_id
INNER JOIN models m ON m.id = l.model_id
WHERE l.status = 'ok'
  AND u.plan IN ('pro', 'enterprise')
GROUP BY u.email, m.name
HAVING SUM((l.prompt_tokens + l.completion_tokens) * m.price_per_1k / 1000.0) >= 0.05
ORDER BY total_cost DESC, email ASC, model ASC;
""",
            "test_code": "",
            "sql_setup": {
                "schema_sql": """
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL,
    plan TEXT NOT NULL
);
CREATE TABLE models (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    price_per_1k REAL NOT NULL
);
CREATE TABLE usage_logs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    model_id INTEGER NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    status TEXT NOT NULL
);
INSERT INTO users VALUES
    (1, 'alice@acme.ai', 'pro'),
    (2, 'bob@acme.ai', 'free'),
    (3, 'carol@corp.io', 'enterprise');
INSERT INTO models VALUES
    (1, 'gpt-4o', 0.01),
    (2, 'qwen-35b-local', 0.002);
INSERT INTO usage_logs VALUES
    (1, 1, 1, 3000, 1000, 'ok'),
    (2, 1, 1, 2000, 1000, 'ok'),
    (3, 1, 1, 9000, 1000, 'error'),
    (4, 1, 2, 1000, 500, 'ok'),
    (5, 2, 1, 10000, 5000, 'ok'),
    (6, 3, 1, 4000, 2000, 'ok'),
    (7, 3, 2, 20000, 10000, 'ok');
""",
                "expected_query": """SELECT
    u.email AS email,
    m.name AS model,
    COUNT(*) AS request_count,
    SUM(l.prompt_tokens + l.completion_tokens) AS total_tokens,
    ROUND(SUM((l.prompt_tokens + l.completion_tokens) * m.price_per_1k / 1000.0), 4) AS total_cost
FROM usage_logs l
INNER JOIN users u ON u.id = l.user_id
INNER JOIN models m ON m.id = l.model_id
WHERE l.status = 'ok'
  AND u.plan IN ('pro', 'enterprise')
GROUP BY u.email, m.name
HAVING SUM((l.prompt_tokens + l.completion_tokens) * m.price_per_1k / 1000.0) >= 0.05
ORDER BY total_cost DESC, email ASC, model ASC;""",
                "order_matters": True,
                "tables_hint": "users(id, email, plan)\nmodels(id, name, price_per_1k)\nusage_logs(id, user_id, model_id, prompt_tokens, completion_tokens, status)",
            },
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Фильтрация до группировки",
                    "content": "Отфильтруй `l.status = 'ok'` и `u.plan IN ('pro', 'enterprise')` в `WHERE`, чтобы ошибочные вызовы и `free`-план не попали в подсчёт.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Формула стоимости и HAVING",
                    "content": "Стоимость одной строки: `(l.prompt_tokens + l.completion_tokens) * m.price_per_1k / 1000.0`. Повтори `SUM(...) >= 0.05` в `HAVING`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Порядок колонок и сортировка",
                    "content": "Колонки: `email, model, request_count, total_tokens, total_cost`. Сортировка: `ORDER BY total_cost DESC, email ASC, model ASC`.",
                },
            ],
        },
        {
            "id": "m7-l2-cte-conditional-agg",
            "order": 2,
            "title": "CTE (WITH) и CASE WHEN: аналитика латентности и ошибок",
            "lesson_type": "sql",
            "xp": 130,
            "estimated_minutes": 15,
            "difficulty": "intermediate",
            "theory_markdown": """### Читаемый SQL через CTE и Conditional Aggregation

Вместо вложенных подзапросов на 5 уровней используй **Common Table Expressions (`WITH`)**:
1. Первый CTE собирает базовые агрегаты (число вызовов, число ошибок, среднюю латентность успешных ответов).
2. Внешний `SELECT` рассчитывает производные метрики (`error_rate_pct`) без дублирования формул.

**Conditional Aggregation (`SUM(CASE WHEN ... THEN 1 ELSE 0 END)`)** позволяет за **один проход по таблице** посчитать сразу несколько условных метрик (успешные vs ошибки vs таймауты). Важно: `AVG(CASE WHEN status = 'ok' THEN latency_ms END)` игнорирует `NULL` (ошибочные запросы не искажают среднее время ответа!). В PostgreSQL также используют синтаксис `COUNT(*) FILTER (WHERE status != 'ok')`.
""",
            "worked_example_markdown": """### Мини-пример: 1 проход с CASE WHEN и фильтрация в CTE

Пусть таблица `trace_logs` содержит 4 вызова:

| id | trace_id | status | ms |
| :--- | :--- | :--- | :--- |
| 1 | `tr-1` | `ok` | 100 |
| 2 | `tr-1` | `ok` | 200 |
| 3 | `tr-1` | `timeout` | 3000 |
| 4 | `tr-2` | `ok` | 120 |

**Шаг 1 (внутри CTE `stats`):** SQL группирует по `trace_id` и вычисляет три выражения за один проход:
- Для `tr-1`:
  - `total = COUNT(*) = 3`
  - `errors = SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END)` → `0 + 0 + 1 = 1`
  - `avg_ok_ms = ROUND(AVG(CASE WHEN status = 'ok' THEN ms END), 1)` → значения для `AVG`: `[100, 200, NULL]`. Так как `AVG` пропускает `NULL`, среднее = `(100 + 200) / 2 = 150.0` (ошибочный таймаут `3000` не попал, а `ELSE 0` занизил бы среднее до `100.0`!).
- Для `tr-2`: `total = 1, errors = 0, avg_ok_ms = 120.0`.

**Шаг 2 (внешний `SELECT`):**
- Фильтр `WHERE total >= 2` убирает `tr-2`.
- `ROUND(100.0 * errors / total, 1)` даёт `ROUND(100.0 * 1 / 3, 1) = 33.3` (именно `100.0`, иначе `100 * 1 / 3` в SQLite/Postgres даст целое `33` или `0` при делении до умножения!).

**Итог:**

| trace_id | total | errors | error_rate_pct | avg_ok_ms |
| :--- | :--- | :--- | :--- | :--- |
| `tr-1` | 3 | 1 | 33.3 | 150.0 |
""",
            "official_docs": {
                "title": "PostgreSQL Docs: WITH Queries (Common Table Expressions)",
                "url": "https://www.postgresql.org/docs/current/queries-with.html",
                "signature": "WITH cte_name AS (SELECT ...) SELECT ... FROM cte_name;",
                "ru_explanation": "CTE разбивает сложный аналитический запрос на именованные шаги. Начиная с PostgreSQL 12, не-рекурсивные CTE по умолчанию инлайнятся оптимизатором (или материализуются через AS MATERIALIZED).",
            },
            "notebook_prompt": {
                "note_number": "M7-02",
                "title": "Условная агрегация за 1 проход",
                "what_to_draw": "Нарисуй таблицу из 4 строк с разными status и покажи, как CASE WHEN превращает их в 0/1 или NULL для COUNT/AVG без повторного чтения таблицы.",
                "why_it_matters": "В PostgreSQL это экономит целые Seq Scan на миллионах строк LLM-трейсов и делает дашборды SLO (error rate + p50 latency) мгновенными.",
            },
            "interview_trap": {
                "question": "В чём разница между `AVG(CASE WHEN status = 'ok' THEN latency_ms ELSE 0 END)` и `AVG(CASE WHEN status = 'ok' THEN latency_ms END)`?",
                "ideal_answer": "Вариант с `ELSE 0` занижает среднюю латентность, учитывая ошибочные запросы как 0 мс! Без `ELSE` возвращается `NULL`, а SQL-функция `AVG` пропускает `NULL`-значения.",
            },
            "task_markdown": """Проанализируй качество LLM-сессий по таблице `llm_calls`.

**Требуемый результат:**
Используя `WITH` CTE (`session_stats`):
1. Для каждого `session_id` посчитай:
   - `total_calls`: общее количество вызовов
   - `error_calls`: число вызовов со статусом `status != 'ok'`
   - `avg_ok_latency_ms`: средняя `latency_ms` ТОЛЬКО для `status = 'ok'`, округлённая до 1 знака (`ROUND(..., 1)`).
2. Во внешнем `SELECT` выведи сессии, где `total_calls >= 2`:
   - `session_id`
   - `total_calls`
   - `error_calls`
   - `error_rate_pct`: `ROUND(100.0 * error_calls / total_calls, 1)`
   - `avg_ok_latency_ms`
3. Отсортируй по `error_rate_pct DESC, session_id ASC`.
""",
            "starter_code": """WITH session_stats AS (
    SELECT
        session_id,
        COUNT(*) AS total_calls
        -- Шаг 1: Добавь error_calls через SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END)
        -- Шаг 2: Добавь avg_ok_latency_ms через ROUND(AVG(CASE WHEN status = 'ok' THEN latency_ms END), 1)
    FROM llm_calls
    GROUP BY session_id
)
-- Шаг 3: Выведи все 5 колонок (включая error_rate_pct = ROUND(100.0 * error_calls / total_calls, 1)),
-- отфильтруй total_calls >= 2 и отсортируй по error_rate_pct DESC, session_id ASC
SELECT session_id, total_calls
FROM session_stats;
""",
            "reference_solution": """WITH session_stats AS (
    SELECT
        session_id,
        COUNT(*) AS total_calls,
        SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END) AS error_calls,
        ROUND(AVG(CASE WHEN status = 'ok' THEN latency_ms END), 1) AS avg_ok_latency_ms
    FROM llm_calls
    GROUP BY session_id
)
SELECT
    session_id,
    total_calls,
    error_calls,
    ROUND(100.0 * error_calls / total_calls, 1) AS error_rate_pct,
    avg_ok_latency_ms
FROM session_stats
WHERE total_calls >= 2
ORDER BY error_rate_pct DESC, session_id ASC;
""",
            "test_code": "",
            "sql_setup": {
                "schema_sql": """
CREATE TABLE llm_calls (
    id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL,
    model TEXT NOT NULL,
    status TEXT NOT NULL,
    latency_ms INTEGER NOT NULL
);
INSERT INTO llm_calls VALUES
    (1, 's-alpha', 'gemini-2.5-flash', 'ok', 200),
    (2, 's-alpha', 'gemini-2.5-flash', 'ok', 300),
    (3, 's-alpha', 'gemini-2.5-flash', 'timeout', 5000),
    (4, 's-beta',  'qwen-35b', 'ok', 150),
    (5, 's-beta',  'qwen-35b', 'ok', 250),
    (6, 's-gamma', 'gemini-2.5-flash', 'rate_limit', 50),
    (7, 's-gamma', 'gemini-2.5-flash', 'ok', 400),
    (8, 's-gamma', 'gemini-2.5-flash', 'timeout', 5000),
    (9, 's-single','qwen-35b', 'ok', 100);
""",
                "expected_query": """WITH session_stats AS (
    SELECT
        session_id,
        COUNT(*) AS total_calls,
        SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END) AS error_calls,
        ROUND(AVG(CASE WHEN status = 'ok' THEN latency_ms END), 1) AS avg_ok_latency_ms
    FROM llm_calls
    GROUP BY session_id
)
SELECT
    session_id,
    total_calls,
    error_calls,
    ROUND(100.0 * error_calls / total_calls, 1) AS error_rate_pct,
    avg_ok_latency_ms
FROM session_stats
WHERE total_calls >= 2
ORDER BY error_rate_pct DESC, session_id ASC;""",
                "order_matters": True,
                "tables_hint": "llm_calls(id, session_id, model, status, latency_ms)",
            },
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Подсчёт ошибок через CASE WHEN",
                    "content": "Используй `SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END) AS error_calls` внутри CTE.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Средняя латентность без искажений",
                    "content": "Для `avg_ok_latency_ms` пиши `ROUND(AVG(CASE WHEN status = 'ok' THEN latency_ms END), 1)` — без `ELSE`, чтобы `NULL` игнорировались.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Процент ошибок (float деление)",
                    "content": "В SQL деление `int / int` целочисленное! Умножай на `100.0`: `ROUND(100.0 * error_calls / total_calls, 1) AS error_rate_pct` и добавь `WHERE total_calls >= 2`.",
                },
            ],
        },
        {
            "id": "m7-l3-window-functions",
            "order": 3,
            "title": "Оконные функции: ROW_NUMBER, LAG и Running Total",
            "lesson_type": "sql",
            "xp": 140,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": """### Оконные функции: аналитика без схлопывания строк

Обычный `GROUP BY` схлопывает строки в одну. **Window Functions (`OVER (...)`)** вычисляют значение для **каждой строки**, глядя на соседние строки внутри её окна (`PARTITION BY`):
- `ROW_NUMBER() OVER (PARTITION BY chat_id ORDER BY created_at DESC, id DESC)` — нумерует сообщения в каждом чате с конца (идеально для паттерна «последнее сообщение каждого чата»).
- `LAG(cost_usd, 1, 0.0) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC)` — берёт значение предыдущего шага в том же чате (значение по умолчанию `0.0` для 1-й строки).
- `SUM(cost_usd) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC)` — **running total** (нарастающий итог бюджета внутри диалога).

Важно: оконные функции нельзя писать в `WHERE` напрямую — их оборачивают в `WITH` CTE и фильтруют `WHERE rn = 1` во внешнем запросе.
""",
            "worked_example_markdown": """### Мини-пример: как окна считают сдвиг и итог без схлопывания строк

Исходная таблица `events` (2 разных чата):

| id | chat_id | role | cost | ts |
| :--- | :--- | :--- | :--- | :--- |
| 1 | 7 | `user` | 0.001 | `10:00` |
| 2 | 7 | `assistant` | 0.005 | `10:01` |
| 3 | 8 | `user` | 0.002 | `11:00` |

**Шаг 1 (CTE `windowed`):** `PARTITION BY chat_id` делит таблицу на два независимых окна (`chat_id=7` и `chat_id=8`). Для каждой строки вычисляются окна:

| id | chat_id | prev_cost (`LAG ASC`) | running_cost (`SUM ASC`) | rn_desc (`ROW_NUMBER DESC`) |
| :--- | :--- | :--- | :--- | :--- |
| 1 | 7 | `0.0` (дефолт 1-й строки) | `0.001` | 2 |
| 2 | 7 | `0.001` (из строки id=1) | `0.006` (`0.001 + 0.005`) | **1** |
| 3 | 8 | `0.0` (новое окно!) | `0.002` | **1** |

**Шаг 2 (внешний `SELECT` с `WHERE rn_desc = 1`):**
Оставляет только последние сообщения каждого чата (`id=2` и `id=3`) и вычисляет `cost_delta = ROUND(cost - prev_cost, 4)`:

| chat_id | latest_msg_id | role | cost_delta | running_cost |
| :--- | :--- | :--- | :--- | :--- |
| 7 | 2 | `assistant` | `0.004` (`0.005 - 0.001`) | `0.006` |
| 8 | 3 | `user` | `0.002` (`0.002 - 0.0`) | `0.002` |

> **Почему нужен CTE:** SQL выполняет `WHERE` раньше оконных функций `SELECT`, поэтому условие `WHERE rn_desc = 1` возможно только поверх вычисленного CTE.
""",
            "official_docs": {
                "title": "PostgreSQL Docs: Window Functions",
                "url": "https://www.postgresql.org/docs/current/tutorial-window.html",
                "signature": "FUNC(...) OVER (PARTITION BY col ORDER BY sort_col [ROWS BETWEEN ...])",
                "ru_explanation": "PARTITION BY делит строки на независимые окна (по chat_id), а ORDER BY задаёт порядок обхода для ранжирования, сдвигов (LAG/LEAD) и накопительных сумм.",
            },
            "notebook_prompt": {
                "note_number": "M7-03",
                "title": "GROUP BY vs Window Function OVER()",
                "what_to_draw": "Покажи 2 чата по 3 сообщения слева и два результата справа: схлопнутый GROUP BY (2 строки) vs Window OVER(PARTITION BY chat_id) (6 строк с rn и running_cost).",
                "why_it_matters": "Классическая задача «Top-1 / Latest N per group» решается через ROW_NUMBER() + CTE в 3 раза чище и быстрее коррелированных подзапросов.",
            },
            "interview_trap": {
                "question": "Чем отличаются `ROW_NUMBER()`, `RANK()` и `DENSE_RANK()` при одинаковых значениях в `ORDER BY`?",
                "ideal_answer": "`ROW_NUMBER()` всегда выдаёт уникальные 1, 2, 3 (при равенстве порядок недетерминирован без tie-breaker вроде `id`). `RANK()` даёт 1, 1, 3 (с пропуском). `DENSE_RANK()` даёт 1, 1, 2 (без пропуска).",
            },
            "task_markdown": """Для каждого чата в таблице `chat_messages` найди **самое последнее сообщение**, а также изменение стоимости по сравнению с предыдущим сообщением и накопленную стоимость всего чата.

**Требуемый результат:**
Используя `WITH` CTE и оконные функции по `PARTITION BY chat_id`:
1. В порядке `ORDER BY created_at ASC, id ASC` вычисли:
   - `prev_cost = LAG(cost_usd, 1, 0.0) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC)`
   - `running_cost = ROUND(SUM(cost_usd) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC), 4)`
2. Также вычисли обратный ранг:
   - `rn_desc = ROW_NUMBER() OVER (PARTITION BY chat_id ORDER BY created_at DESC, id DESC)`
3. Во внешнем `SELECT` оставь только `WHERE rn_desc = 1` с колонками:
   - `chat_id`
   - `latest_msg_id` (`id`)
   - `role`
   - `cost_delta` (`ROUND(cost_usd - prev_cost, 4)`)
   - `running_cost`
4. Отсортируй по `chat_id ASC`.
""",
            "starter_code": """WITH windowed AS (
    SELECT
        id,
        chat_id,
        role,
        cost_usd
        -- Шаг 1: Добавь prev_cost через LAG(cost_usd, 1, 0.0) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC)
        -- Шаг 2: Добавь running_cost (ROUND(SUM(...) OVER (...), 4)) и rn_desc (ROW_NUMBER() OVER (... DESC))
    FROM chat_messages
)
-- Шаг 3: Выбери chat_id, id AS latest_msg_id, role, cost_delta, running_cost с WHERE rn_desc = 1 и ORDER BY chat_id ASC
SELECT chat_id, id AS latest_msg_id, role
FROM windowed;
""",
            "reference_solution": """WITH windowed AS (
    SELECT
        id,
        chat_id,
        role,
        cost_usd,
        LAG(cost_usd, 1, 0.0) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC) AS prev_cost,
        ROUND(SUM(cost_usd) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC), 4) AS running_cost,
        ROW_NUMBER() OVER (PARTITION BY chat_id ORDER BY created_at DESC, id DESC) AS rn_desc
    FROM chat_messages
)
SELECT
    chat_id,
    id AS latest_msg_id,
    role,
    ROUND(cost_usd - prev_cost, 4) AS cost_delta,
    running_cost
FROM windowed
WHERE rn_desc = 1
ORDER BY chat_id ASC;
""",
            "test_code": "",
            "sql_setup": {
                "schema_sql": """
CREATE TABLE chat_messages (
    id INTEGER PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    cost_usd REAL NOT NULL,
    created_at TEXT NOT NULL
);
INSERT INTO chat_messages VALUES
    (1, 10, 'user',      0.0010, '2026-12-01T10:00:00'),
    (2, 10, 'assistant', 0.0045, '2026-12-01T10:00:05'),
    (3, 10, 'assistant', 0.0030, '2026-12-01T10:01:00'),
    (4, 20, 'user',      0.0020, '2026-12-01T11:00:00'),
    (5, 20, 'assistant', 0.0075, '2026-12-01T11:00:03'),
    (6, 30, 'user',      0.0012, '2026-12-01T12:00:00');
""",
                "expected_query": """WITH windowed AS (
    SELECT
        id,
        chat_id,
        role,
        cost_usd,
        LAG(cost_usd, 1, 0.0) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC) AS prev_cost,
        ROUND(SUM(cost_usd) OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC), 4) AS running_cost,
        ROW_NUMBER() OVER (PARTITION BY chat_id ORDER BY created_at DESC, id DESC) AS rn_desc
    FROM chat_messages
)
SELECT
    chat_id,
    id AS latest_msg_id,
    role,
    ROUND(cost_usd - prev_cost, 4) AS cost_delta,
    running_cost
FROM windowed
WHERE rn_desc = 1
ORDER BY chat_id ASC;""",
                "order_matters": True,
                "tables_hint": "chat_messages(id, chat_id, role, cost_usd, created_at)",
            },
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Окна по chat_id",
                    "content": "Для `LAG` и `SUM` используй `OVER (PARTITION BY chat_id ORDER BY created_at ASC, id ASC)`, а для последнего сообщения — `ROW_NUMBER() OVER (PARTITION BY chat_id ORDER BY created_at DESC, id DESC)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Фильтрация rn_desc = 1",
                    "content": "Оконную функцию нельзя фильтровать в том же `SELECT`. Вынеси вычисления в CTE `windowed` и во внешнем запросе напиши `WHERE rn_desc = 1`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Округление и алиасы",
                    "content": "Итоговые колонки: `chat_id`, `id AS latest_msg_id`, `role`, `ROUND(cost_usd - prev_cost, 4) AS cost_delta`, `running_cost`.",
                },
            ],
        },
        {
            "id": "m7-l4-subqueries-duplicates",
            "order": 4,
            "title": "Подзапросы и дедупликация документов в RAG-базе",
            "lesson_type": "sql",
            "xp": 130,
            "estimated_minutes": 15,
            "difficulty": "intermediate",
            "theory_markdown": """### Поиск дубликатов и фильтрация подзапросами

При загрузке документов в RAG-хранилище (`pgvector`) часто прилетают дубликаты одного и того же файла с одинаковым `content_hash`. Чтобы не платить дважды за эмбеддинги и не засорять Top-K выдачу, дубликаты находят SQL-запросом:
- **`GROUP BY tenant_id, content_hash HAVING COUNT(*) > 1`** находит все дублирующиеся пары, а `MIN(id)` указывает, какую запись оставить (каноническую).
- **Подзапросы (`IN` / `EXISTS`)** позволяют отфильтровать только активных тенантов или тех, кто превышает средний объём документов.

В PostgreSQL при поиске по `IN (subquery)` важно помнить о ловушке с `NULL` (если подзапрос вернёт `NULL`, `NOT IN` вернёт 0 строк!), поэтому для отрицаний в проде используют `NOT EXISTS`.
""",
            "worked_example_markdown": """### Мини-пример: фильтрация активных тенантов и поиск дубликатов

Пусть в таблице `orgs` активен только `org_id = 1` (`is_active = 1`), а `org_id = 2` архивный (`is_active = 0`). Таблица `files`:

| id | org_id | hash | size |
| :--- | :--- | :--- | :--- |
| 10 | 1 | `h1` | 300 |
| 11 | 1 | `h1` | 300 |
| 12 | 1 | `h2` | 500 |
| 20 | 2 | `h9` | 100 |
| 21 | 2 | `h9` | 100 |

**Пошаговое выполнение:**
1. Подзапрос `(SELECT id FROM orgs WHERE is_active = 1)` возвращает `{1}`.
2. `WHERE org_id IN (...)` **до группировки** отсекает файлы архивного клиента (`id` 20 и 21). Остаются строки 10, 11, 12.
3. `GROUP BY org_id, hash` формирует две группы:
   - `(1, 'h1')` → `COUNT(*) = 2`, `MIN(id) = 10`, `SUM(size) = 600`
   - `(1, 'h2')` → `COUNT(*) = 1`, `MIN(id) = 12`, `SUM(size) = 500`
4. `HAVING COUNT(*) > 1` удаляет уникальную группу `(1, 'h2')`.
5. **Итог:** `keep_id = 10` (самая ранняя копия, которую оставляем, а остальные с `id > keep_id` можно удалить):

| org_id | hash | dup_count | keep_id | total_bytes |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `h1` | 2 | 10 | 600 |
""",
            "official_docs": {
                "title": "PostgreSQL Docs: Subquery Expressions (EXISTS / IN)",
                "url": "https://www.postgresql.org/docs/current/functions-subquery.html",
                "signature": "WHERE col IN (SELECT ...) / WHERE EXISTS (SELECT 1 FROM ... WHERE ...)",
                "ru_explanation": "EXISTS останавливается на первом найденном совпадении (short-circuit) и не ломается от NULL-значений, в отличие от NOT IN.",
            },
            "notebook_prompt": {
                "note_number": "M7-04",
                "title": "Ловушка NOT IN + NULL vs NOT EXISTS",
                "what_to_draw": "Нарисуй `x NOT IN (1, 2, NULL)` -> `x != 1 AND x != 2 AND x != NULL` -> `UNKNOWN` (пустой результат) и рядом безопасный `NOT EXISTS`.",
                "why_it_matters": "Классический вопрос на Senior SQL интервью: один случайный NULL в колонке может молча обнулить весь отчёт, если использован NOT IN.",
            },
            "interview_trap": {
                "question": "Почему `SELECT * FROM a WHERE a.id NOT IN (SELECT b.a_id FROM b)` может вернуть 0 строк, даже если в `a` есть несвязанные записи?",
                "ideal_answer": "Если хотя бы одна строка в `b.a_id` равна `NULL`, выражение `id NOT IN (1, NULL)` разворачивается в `id <> 1 AND id <> NULL`, что даёт `UNKNOWN` для каждой строки таблицы `a`. Используйте `NOT EXISTS` или `WHERE b.a_id IS NOT NULL`.",
            },
            "task_markdown": """Найди дублирующиеся документы внутри **активных тенантов** (`tenants.is_active = 1`), у которых общее количество документов **выше или равно 2** (подзапрос или фильтрация по активным тенантам).

**Требуемый результат:**
1. Выбери только документы, чей `tenant_id` принадлежит активным тенантам (`tenant_id IN (SELECT id FROM tenants WHERE is_active = 1)`).
2. Сгруппируй по `tenant_id`, `content_hash`.
3. Оставь только дубликаты (`HAVING COUNT(*) > 1`).
4. Верни колонки:
   - `tenant_id`
   - `content_hash`
   - `dup_count` (`COUNT(*)`)
   - `keep_id` (`MIN(id)` — ID самой первой копии, которую нужно сохранить)
   - `total_bytes` (`SUM(bytes)`)
5. Отсортируй по `dup_count DESC, tenant_id ASC, content_hash ASC`.
""",
            "starter_code": """-- Шаг 1: Добавь колонки keep_id (MIN(id)) и total_bytes (SUM(bytes))
SELECT
    tenant_id,
    content_hash,
    COUNT(*) AS dup_count
FROM documents
-- Шаг 2: В WHERE оставь только документы активных тенантов через подзапрос IN (SELECT id FROM tenants WHERE is_active = 1)
GROUP BY tenant_id, content_hash
-- Шаг 3: В HAVING оставь только дубликаты (COUNT(*) > 1) и добавь ORDER BY dup_count DESC, tenant_id ASC, content_hash ASC
;
""",
            "reference_solution": """SELECT
    tenant_id,
    content_hash,
    COUNT(*) AS dup_count,
    MIN(id) AS keep_id,
    SUM(bytes) AS total_bytes
FROM documents
WHERE tenant_id IN (SELECT id FROM tenants WHERE is_active = 1)
GROUP BY tenant_id, content_hash
HAVING COUNT(*) > 1
ORDER BY dup_count DESC, tenant_id ASC, content_hash ASC;
""",
            "test_code": "",
            "sql_setup": {
                "schema_sql": """
CREATE TABLE tenants (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    is_active INTEGER NOT NULL
);
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    tenant_id INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    title TEXT NOT NULL,
    bytes INTEGER NOT NULL
);
INSERT INTO tenants VALUES
    (1, 'Acme AI', 1),
    (2, 'Beta Labs', 1),
    (3, 'Archived Corp', 0);
INSERT INTO documents VALUES
    (101, 1, 'hash_a', 'policy_v1.md', 1200),
    (102, 1, 'hash_a', 'policy_copy.md', 1200),
    (103, 1, 'hash_a', 'policy_copy2.md', 1200),
    (104, 1, 'hash_b', 'unique.md', 800),
    (201, 2, 'hash_c', 'rag_guide.md', 500),
    (202, 2, 'hash_c', 'rag_guide_dup.md', 500),
    (301, 3, 'hash_z', 'old1.md', 400),
    (302, 3, 'hash_z', 'old2.md', 400);
""",
                "expected_query": """SELECT
    tenant_id,
    content_hash,
    COUNT(*) AS dup_count,
    MIN(id) AS keep_id,
    SUM(bytes) AS total_bytes
FROM documents
WHERE tenant_id IN (SELECT id FROM tenants WHERE is_active = 1)
GROUP BY tenant_id, content_hash
HAVING COUNT(*) > 1
ORDER BY dup_count DESC, tenant_id ASC, content_hash ASC;""",
                "order_matters": True,
                "tables_hint": "tenants(id, name, is_active)\ndocuments(id, tenant_id, content_hash, title, bytes)",
            },
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Фильтрация активных тенантов",
                    "content": "Добавь `WHERE tenant_id IN (SELECT id FROM tenants WHERE is_active = 1)` до `GROUP BY`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Поиск дубликатов",
                    "content": "После `GROUP BY tenant_id, content_hash` добавь `HAVING COUNT(*) > 1`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Полный набор колонок",
                    "content": "Выбери `tenant_id, content_hash, COUNT(*) AS dup_count, MIN(id) AS keep_id, SUM(bytes) AS total_bytes` и отсортируй `ORDER BY dup_count DESC, tenant_id ASC, content_hash ASC`.",
                },
            ],
        },
        {
            "id": "m7-l5-repository-pattern",
            "order": 5,
            "title": "Repository Pattern: параметризованные запросы и транзакции",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 20,
            "difficulty": "intermediate",
            "theory_markdown": """### Никаких f-строк в SQL: Parameterized Queries & Transactions

В Python-бэкенде (`sqlite3`, `psycopg`, `asyncpg`) действует золотое правило безопасности:
- **Никогда не подставляй пользовательский ввод через f-строку или `+`!** Даже в `LIKE '%...%'` параметр передаётся через placeholder (`?` в SQLite, `$1` в `asyncpg`, `%s` в `psycopg`). Драйвер отделяет SQL-синтаксис от данных, полностью исключая **SQL Injection**.
- **Паттерн Repository** инкапсулирует SQL-детали за чистым Python-интерфейсом (`create_chat`, `add_message`, `get_chat_billing`).
- **Transaction Context Manager** гарантирует ACID-атомарность: если внутри блока `with repo.transaction():` возникло исключение, выполняется `ROLLBACK` и ни одно промежуточное изменение не попадёт в базу.
""",
            "worked_example_markdown": """### Мини-пример: bind-параметры против инъекций и откат транзакции

Рассмотрим мини-репозиторий заметок над `sqlite3.connect(":memory:", isolation_level=None)`:

```python
# 1. ОПАСНО (f-строка): злоумышленник передаёт title = "x'); DROP TABLE notes; --"
# SQL превращается в две команды, и таблица удаляется!

# 2. БЕЗОПАСНО (placeholder `?`):
cur = conn.execute("INSERT INTO notes (title) VALUES (?)", (title,))
```
SQLite компилирует шаблон `INSERT ... VALUES (?)` заранее, а строку `"x'); DROP TABLE notes; --"` вставляет **как обычный текст** в поле `title`. Для `LIKE` шаблон собирается в Python: `conn.execute("SELECT * FROM notes WHERE title LIKE ?", (f"%{q}%",))`.

**Почему в `add_message` важно проверять `if not self.conn.in_transaction:`:**
1. Внутри `with repo.transaction():` вызывается `BEGIN` (`conn.in_transaction` становится `True`).
2. 1-й `add_message(...)` вставляет строку в БД, **не вызывая `commit()`**.
3. 2-й `add_message(...)` выбрасывает `ValueError` → блок `except` вызывает `self.conn.rollback()` → 1-я строка **полностью исчезает**, и база остаётся консистентной.
""",
            "official_docs": {
                "title": "Python sqlite3 Docs: How to use placeholders to bind values",
                "url": "https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries",
                "signature": "cursor.execute('SELECT * FROM chats WHERE title LIKE ?', (f'%{query}%',))",
                "ru_explanation": "Второй аргумент execute() — кортеж или словарь параметров. Даже для LIKE шаблон `%query%` формируется в Python-переменной и передаётся как единый bind-параметр.",
            },
            "notebook_prompt": {
                "note_number": "M7-05",
                "title": "Анатомия SQL Injection vs Bind Parameter",
                "what_to_draw": "Сравни два потока: слева f-string склеивает код и данные до парсера SQL; справа AST-парсер компилирует SQL с `?`, а затем безопасно подставляет строку как литерал.",
                "why_it_matters": "Одна f-строка в поиске по чатам позволяет злоумышленнику прочитать всю таблицу API-ключей или удалить базу.",
            },
            "interview_trap": {
                "question": "Можно ли передать имя таблицы или направление сортировки (`ASC`/`DESC`) через SQL-параметр `?` / `$1`?",
                "ideal_answer": "Нет! Bind-параметры работают только для значений (литералов), а не для идентификаторов или ключевых слов SQL. Имена колонок и направление сортировки валидируют через строгий whitelist (`if order not in {'ASC', 'DESC'}: raise ValueError`).",
            },
            "task_markdown": """Реализуй безопасный `ChatRepository` в `solution.py`, работающий поверх `sqlite3.Connection`:

1. `__init__(self, conn: sqlite3.Connection)` — сохраняет соединение и настраивает `self.conn.row_factory = sqlite3.Row`.
2. `init_schema(self) -> None` — включает `PRAGMA foreign_keys = ON` и создаёт таблицы:
   - `chats(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, title TEXT NOT NULL)`
   - `messages(id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL REFERENCES chats(id), role TEXT NOT NULL, content TEXT NOT NULL, tokens INTEGER NOT NULL, cost_usd REAL NOT NULL)`
3. `@contextmanager def transaction(self)` — открывает транзакцию (`BEGIN`), делает `yield self.conn`, при успехе `self.conn.commit()`, при любом исключении — `self.conn.rollback()` и пробрасывает ошибку дальше.
4. `create_chat(self, user_id: str, title: str) -> dict` — параметризованный `INSERT`, возвращает `{"id": row_id, "user_id": user_id, "title": title}`.
5. `add_message(self, chat_id: int, role: str, content: str, tokens: int, cost_usd: float) -> int` — проверяет `role in {"user", "assistant", "system"}` и `tokens >= 0` и `cost_usd >= 0` (иначе `ValueError`), вставляет параметризованно и возвращает `lastrowid`.
6. `find_chats_by_title(self, query: str) -> list[dict]` — безопасный поиск по подстроке (`LIKE ?`) с параметром `f"%{query}%"`, отсортированный по `id ASC`.
7. `get_chat_billing(self, chat_id: int) -> dict` — возвращает `{"chat_id": chat_id, "message_count": int, "total_tokens": int, "total_cost": float}` (если сообщений нет — нули).
""",
            "starter_code": """from __future__ import annotations

from contextlib import contextmanager
import sqlite3


class ChatRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        # Шаг 1: Настрой self.conn.row_factory = sqlite3.Row для преобразования строк в dict

    def init_schema(self) -> None:
        # Шаг 1: Включи PRAGMA foreign_keys = ON
        # Шаг 2: Создай таблицы chats и messages через executescript и сделай commit()
        raise NotImplementedError

    @contextmanager
    def transaction(self):
        # Шаг 1: Открой транзакцию через self.conn.execute("BEGIN")
        # Шаг 2: yield self.conn -> commit() при успехе, rollback() + raise в except
        raise NotImplementedError
        yield

    def create_chat(self, user_id: str, title: str) -> dict:
        # Шаг 1: Выполни параметризованный INSERT INTO chats (user_id, title) VALUES (?, ?)
        # Шаг 2: Верни {"id": int(cur.lastrowid), "user_id": user_id, "title": title}
        raise NotImplementedError

    def add_message(
        self,
        chat_id: int,
        role: str,
        content: str,
        tokens: int,
        cost_usd: float,
    ) -> int:
        # Шаг 1: Провалидируй role in {"user", "assistant", "system"}, tokens >= 0, cost_usd >= 0
        # Шаг 2: Вставь запись через VALUES (?, ?, ?, ?, ?), коммить только если not self.conn.in_transaction
        raise NotImplementedError

    def find_chats_by_title(self, query: str) -> list[dict]:
        # Шаг 1: Выполни SELECT ... WHERE title LIKE ? ORDER BY id ASC с параметром (f"%{query}%",)
        raise NotImplementedError

    def get_chat_billing(self, chat_id: int) -> dict:
        # Шаг 1: Посчитай COUNT(*), COALESCE(SUM(tokens), 0), ROUND(COALESCE(SUM(cost_usd), 0.0), 6)
        raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

from contextlib import contextmanager
import sqlite3


class ChatRepository:
    VALID_ROLES = {"user", "assistant", "system"}

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    def init_schema(self) -> None:
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.conn.executescript(
            \"\"\"
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL REFERENCES chats(id),
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tokens INTEGER NOT NULL,
                cost_usd REAL NOT NULL
            );
            \"\"\"
        )
        self.conn.commit()

    @contextmanager
    def transaction(self):
        try:
            self.conn.execute("BEGIN")
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def create_chat(self, user_id: str, title: str) -> dict:
        cur = self.conn.execute(
            "INSERT INTO chats (user_id, title) VALUES (?, ?)",
            (user_id, title),
        )
        self.conn.commit()
        return {"id": int(cur.lastrowid), "user_id": user_id, "title": title}

    def add_message(
        self,
        chat_id: int,
        role: str,
        content: str,
        tokens: int,
        cost_usd: float,
    ) -> int:
        if role not in self.VALID_ROLES:
            raise ValueError(f"Invalid role: {role}")
        if tokens < 0 or cost_usd < 0:
            raise ValueError("tokens and cost_usd must be non-negative")

        cur = self.conn.execute(
            \"\"\"
            INSERT INTO messages (chat_id, role, content, tokens, cost_usd)
            VALUES (?, ?, ?, ?, ?)
            \"\"\",
            (chat_id, role, content, tokens, cost_usd),
        )
        if not self.conn.in_transaction:
            self.conn.commit()
        return int(cur.lastrowid)

    def find_chats_by_title(self, query: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, user_id, title FROM chats WHERE title LIKE ? ORDER BY id ASC",
            (f"%{query}%",),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_chat_billing(self, chat_id: int) -> dict:
        row = self.conn.execute(
            \"\"\"
            SELECT
                COUNT(*) AS message_count,
                COALESCE(SUM(tokens), 0) AS total_tokens,
                ROUND(COALESCE(SUM(cost_usd), 0.0), 6) AS total_cost
            FROM messages
            WHERE chat_id = ?
            \"\"\",
            (chat_id,),
        ).fetchone()
        return {
            "chat_id": chat_id,
            "message_count": int(row["message_count"]),
            "total_tokens": int(row["total_tokens"]),
            "total_cost": float(row["total_cost"]),
        }
""",
            "test_code": """import sqlite3
import pytest
from solution import ChatRepository


def _repo() -> ChatRepository:
    conn = sqlite3.connect(":memory:", isolation_level=None)
    repo = ChatRepository(conn)
    repo.init_schema()
    return repo


def test_sql_injection_is_neutralized():
    repo = _repo()
    malicious_title = "rag'); DROP TABLE chats; --"
    created = repo.create_chat("u1", malicious_title)
    assert created["title"] == malicious_title

    # Injection payload in search must return 0 matches, not all rows
    repo.create_chat("u2", "Normal Chat")
    assert repo.find_chats_by_title("' OR '1'='1") == []
    found = repo.find_chats_by_title("Normal")
    assert len(found) == 1
    assert found[0]["user_id"] == "u2"


def test_transaction_rolls_back_on_exception():
    repo = _repo()
    chat = repo.create_chat("u1", "Atomic Chat")

    with pytest.raises(ValueError):
        with repo.transaction():
            repo.add_message(chat["id"], "user", "hi", 10, 0.001)
            repo.add_message(chat["id"], "invalid_role", "boom", 5, 0.001)

    billing = repo.get_chat_billing(chat["id"])
    assert billing["message_count"] == 0
    assert billing["total_tokens"] == 0


def test_add_message_validation_and_billing():
    repo = _repo()
    chat = repo.create_chat("u1", "Billing")

    with pytest.raises(ValueError):
        repo.add_message(chat["id"], "user", "bad", -1, 0.0)

    repo.add_message(chat["id"], "user", "Q1", 100, 0.001)
    repo.add_message(chat["id"], "assistant", "A1", 250, 0.0025)

    billing = repo.get_chat_billing(chat["id"])
    assert billing == {
        "chat_id": chat["id"],
        "message_count": 2,
        "total_tokens": 350,
        "total_cost": pytest.approx(0.0035, rel=1e-6),
    }


def test_empty_chat_billing_returns_zeros():
    repo = _repo()
    assert repo.get_chat_billing(999) == {
        "chat_id": 999,
        "message_count": 0,
        "total_tokens": 0,
        "total_cost": 0.0,
    }
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "sqlite3.Row и row_factory",
                    "content": "Установи `self.conn.row_factory = sqlite3.Row` в `__init__`, чтобы удобно превращать строки в словари через `dict(row)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Безопасный transaction()",
                    "content": "В `transaction()` используй `self.conn.execute('BEGIN')`, `yield self.conn`, `self.conn.commit()` в `try` и `self.conn.rollback(); raise` в `except Exception:`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Не коммить внутри активной транзакции",
                    "content": "В `add_message()` проверяй `if not self.conn.in_transaction: self.conn.commit()`, иначе ранний commit сломает откат внешнего `with repo.transaction():`.",
                },
            ],
        },
        {
            "id": "m7-l6-orm-unit-of-work-migrations",
            "order": 6,
            "title": "Механика ORM и миграций: Unit of Work и SchemaMigrator (Alembic)",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 20,
            "difficulty": "intermediate",
            "theory_markdown": """### Как внутри устроены SQLAlchemy `Session.begin()` и миграции Alembic

В коммерческой разработке схему БД никогда не правят руками через консоль на проде, а бизнес-операции из нескольких SQL-запросов не коммитят поштучно. За этим стоят два фундаментальных паттерна:

1. **Unit of Work (`with Session.begin():` в SQLAlchemy 2.0)**:
   - Контекстный менеджер открывает единую транзакцию (`BEGIN`) в `__enter__`, накапливает все изменения бизнес-операции и делает **`COMMIT` только при чистом выходе** из блока `with`.
   - Если внутри блока возникло любое исключение, `__exit__` автоматически вызывает **`ROLLBACK`** и пробрасывает ошибку дальше (возвращая `False`) — в базе не остаётся «осиротевших» строк.
2. **Версионированные миграции (`SchemaMigrator` / Alembic)**:
   - В самой БД создаётся служебная таблица версий (`schema_migrations` или `alembic_version`).
   - Каждая миграция хранит упорядоченный идентификатор ревизии (`"001_init"`, `"002_add_tokens"`), скрипт наката **`up_sql`** и скрипт отката **`down_sql`**.
   - **Атомарность миграции (Transactional DDL):** в PostgreSQL и SQLite DDL-команды (`CREATE TABLE`, `ALTER TABLE`) транзакционны! Если `up_sql` упал на середине, откатывается и изменение схемы, и запись в `schema_migrations`.
""",
            "worked_example_markdown": """### Мини-пример: атомарный накат миграций и откат сломанной ревизии

Пусть у нас есть две миграции:
- `("001_users", "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL);", "DROP TABLE users;")`
- `("002_broken", "ALTER TABLE users ADD COLUMN plan TEXT; INSERT INTO missing_table VALUES (1);", "...")`

**Пошаговая трассировка `migrator.upgrade([m2, m1])`:**
1. **Сортировка и фильтрация:** `SchemaMigrator` сортирует ревизии по `version ASC` (`001_users` → `002_broken`) и сверяет их с `schema_migrations` (`applied_versions()`).
2. **Миграция `001_users` внутри `with UnitOfWork(conn) as uow:`**:
   - `__enter__` открывает `BEGIN`.
   - Выполняется `CREATE TABLE users ...` и `INSERT INTO schema_migrations (version) VALUES ('001_users')`.
   - Ошибок нет → `__exit__` вызывает `conn.commit()`, `uow.committed = True`. Ревизия `001_users` надёжно сохранена!
3. **Миграция `002_broken` внутри нового `with UnitOfWork(conn) as uow:`**:
   - `__enter__` открывает `BEGIN`.
   - `ALTER TABLE users ADD COLUMN plan TEXT` выполняется в рамках открытой транзакции.
   - Следующая команда `INSERT INTO missing_table ...` падает с `sqlite3.OperationalError`!
   - `__exit__` видит `exc_val is not None` → вызывает **`conn.rollback()`** (`uow.rolled_back = True`) и возвращает `False`.
4. **Итог в БД:** таблица `users` из `001_users` цела, полуприменённая колонка `plan` из `002_broken` **полностью откатилась**, а `applied_versions()` возвращает `["001_users"]`!

> **Важная деталь `sqlite3`:** чтобы Python не делал скрытый авто-коммит перед DDL, переводи соединение в `conn.isolation_level = None` и выполняй команды по одной (разбивая `sql.split(";")`) внутри явного `BEGIN` ... `commit()` / `rollback()`.
""",
            "official_docs": {
                "title": "SQLAlchemy 2.0 Session Transactions & Alembic Migration Mechanics",
                "url": "https://docs.sqlalchemy.org/en/20/orm/session_transaction.html",
                "signature": "with UnitOfWork(conn) as uow: ...  |  migrator.upgrade([(ver, up_sql, down_sql)])",
                "ru_explanation": "SQLAlchemy Session.begin() реализует паттерн Unit of Work (commit на выходе, rollback при ошибке), а Alembic отслеживает применённые ревизии в служебной таблице БД.",
            },
            "notebook_prompt": {
                "note_number": "M7-06",
                "title": "Unit of Work (__enter__/__exit__) & Transactional Schema Migrations",
                "what_to_draw": "Нарисуй временную шкалу миграций: `001_init` (BEGIN -> DDL + INSERT schema_migrations -> COMMIT) и `002_bad` (BEGIN -> ALTER TABLE -> Error -> ROLLBACK возвращает схему к 001).",
                "why_it_matters": "На собеседованиях Strong Junior / Middle обязательно спрашивают, как работает Alembic под капотом, зачем нужен downgrade и почему нельзя коммитить внутри методов репозитория мимо Unit of Work.",
            },
            "interview_trap": {
                "question": "Что произойдёт при падении миграции посередине из двух DDL-команд в PostgreSQL vs MySQL?",
                "ideal_answer": "PostgreSQL (как и SQLite) поддерживает Transactional DDL: при ошибке внутри транзакции откатятся все `CREATE/ALTER TABLE` этой миграции и запись в `alembic_version`. В MySQL большинство DDL-команд вызывают неявный `COMMIT`, поэтому упавшая посередине миграция оставляет схему в полуразрушенном состоянии.",
            },
            "task_markdown": """Реализуй в `solution.py` два связанных инфраструктурных класса на чистом `sqlite3`:

1. **`class UnitOfWork`** (контекстный менеджер транзакции в стиле `Session.begin()`):
   - `__init__(self, conn: sqlite3.Connection) -> None`: сохраняет `self.conn = conn`, выставляет `self.conn.isolation_level = None` и `self.conn.row_factory = sqlite3.Row`, инициализирует `self.committed: bool = False` и `self.rolled_back: bool = False`.
   - `__enter__(self) -> UnitOfWork`: сбрасывает `self.committed = False` и `self.rolled_back = False`, открывает транзакцию (`if not self.conn.in_transaction: self.conn.execute("BEGIN")`) и возвращает `self`.
   - `execute(self, sql: str, params: tuple | list = ()) -> sqlite3.Cursor`: выполняет `self.conn.execute(sql, tuple(params))` без коммита.
   - `__exit__(self, exc_type, exc_val, exc_tb) -> bool`:
     - если `exc_val is None`: коммитит активную транзакцию (`self.conn.commit()`), ставит `self.committed = True`;
     - если `exc_val is not None`: откатывает активную транзакцию (`self.conn.rollback()`), ставит `self.rolled_back = True`;
     - возвращает `False` (не подавляет исключения).

2. **`class SchemaMigrator`** (менеджер миграций в стиле Alembic):
   - `__init__(self, conn: sqlite3.Connection) -> None`: сохраняет `self.conn = conn`, выставляет `self.conn.isolation_level = None` и создаёт таблицу `schema_migrations(version TEXT PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)`.
   - `applied_versions(self) -> list[str]`: возвращает список уже применённых `version` по возрастанию (`ORDER BY version ASC`).
   - `upgrade(self, migrations: list[tuple[str, str, str]]) -> list[str]`:
     - принимает список `(version, up_sql, down_sql)`; если в списке есть дублирующиеся `version`, сразу выбрасывает `ValueError`;
     - сортирует миграции по `version ASC` и пропускает уже применённые;
     - каждую новую миграцию выполняет атомарно внутри `with UnitOfWork(self.conn) as uow:`: по очереди исполняет все непустые команды из `up_sql.split(";")` и записывает `version` в `schema_migrations`;
     - возвращает список версий, применённых за этот вызов `upgrade(...)`.
   - `downgrade_last(self, migrations: list[tuple[str, str, str]]) -> str | None`:
     - если применённых миграций нет — возвращает `None`;
     - находит последнюю применённую версию (`applied_versions()[-1]`); если её нет в `migrations` — выбрасывает `ValueError`;
     - атомарно внутри `with UnitOfWork(self.conn) as uow:` выполняет команды из `down_sql.split(";")` и удаляет версию из `schema_migrations`, возвращая откатанную `version`.
""",
            "starter_code": """from __future__ import annotations

import sqlite3

# shortcut: sqlite3 models SQLAlchemy Unit-of-Work & Alembic migration mechanics offline, swap in asyncpg/SQLAlchemy 2.0 in prod


class UnitOfWork:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        # Шаг 1: выстави self.conn.isolation_level = None, row_factory = sqlite3.Row и флаги committed / rolled_back
        self.committed: bool = False
        self.rolled_back: bool = False

    def __enter__(self) -> "UnitOfWork":
        # Шаг 2: сбрось флаги, открой транзакцию через BEGIN (если not self.conn.in_transaction) и верни self
        raise NotImplementedError

    def execute(self, sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
        # Шаг 3: выполни параметризованный запрос self.conn.execute(sql, tuple(params)) без commit
        raise NotImplementedError

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        # Шаг 4: при exc_val is None сделай commit() и committed = True; иначе rollback() и rolled_back = True; верни False
        raise NotImplementedError


class SchemaMigrator:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        # Шаг 1: выстави isolation_level = None и создай таблицу schema_migrations (version TEXT PRIMARY KEY, applied_at ...)
        raise NotImplementedError

    def applied_versions(self) -> list[str]:
        # Шаг 2: верни список version из schema_migrations ORDER BY version ASC
        raise NotImplementedError

    def upgrade(self, migrations: list[tuple[str, str, str]]) -> list[str]:
        # Шаг 3: проверь уникальность version (ValueError при дублях), отсортируй по version ASC
        # Шаг 4: для каждой неприменённой ревизии внутри with UnitOfWork(self.conn) as uow выполни команды up_sql.split(";") и INSERT в schema_migrations
        raise NotImplementedError

    def downgrade_last(self, migrations: list[tuple[str, str, str]]) -> str | None:
        # Шаг 5: возьми последнюю применённую версию (или None), найди down_sql (иначе ValueError) и атомарно откати её через UnitOfWork
        raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import sqlite3

# shortcut: sqlite3 models SQLAlchemy Unit-of-Work & Alembic migration mechanics offline, swap in asyncpg/SQLAlchemy 2.0 in prod


def _iter_sql_statements(sql_script: str) -> list[str]:
    return [stmt.strip() for stmt in sql_script.split(";") if stmt.strip()]


class UnitOfWork:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.isolation_level = None
        self.conn.row_factory = sqlite3.Row
        self.committed: bool = False
        self.rolled_back: bool = False

    def __enter__(self) -> "UnitOfWork":
        self.committed = False
        self.rolled_back = False
        if not self.conn.in_transaction:
            self.conn.execute("BEGIN")
        return self

    def execute(self, sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, tuple(params))

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if exc_val is None:
            if self.conn.in_transaction:
                self.conn.commit()
            self.committed = True
        else:
            if self.conn.in_transaction:
                self.conn.rollback()
            self.rolled_back = True
        return False


class SchemaMigrator:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.isolation_level = None
        self.conn.execute(
            \"\"\"
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            \"\"\"
        )

    def applied_versions(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT version FROM schema_migrations ORDER BY version ASC"
        ).fetchall()
        return [str(r[0]) for r in rows]

    def upgrade(self, migrations: list[tuple[str, str, str]]) -> list[str]:
        versions = [m[0] for m in migrations]
        if len(versions) != len(set(versions)):
            raise ValueError("Duplicate migration version detected")

        already = set(self.applied_versions())
        newly_applied: list[str] = []

        for version, up_sql, _down_sql in sorted(migrations, key=lambda m: m[0]):
            if version in already:
                continue
            with UnitOfWork(self.conn) as uow:
                for stmt in _iter_sql_statements(up_sql):
                    uow.execute(stmt)
                uow.execute(
                    "INSERT INTO schema_migrations (version) VALUES (?)",
                    (version,),
                )
            newly_applied.append(version)

        return newly_applied

    def downgrade_last(self, migrations: list[tuple[str, str, str]]) -> str | None:
        applied = self.applied_versions()
        if not applied:
            return None

        last_version = applied[-1]
        lookup = {v: (up, down) for v, up, down in migrations}
        if last_version not in lookup:
            raise ValueError(f"Unknown migration version: {last_version}")

        _up_sql, down_sql = lookup[last_version]
        with UnitOfWork(self.conn) as uow:
            for stmt in _iter_sql_statements(down_sql):
                uow.execute(stmt)
            uow.execute(
                "DELETE FROM schema_migrations WHERE version = ?",
                (last_version,),
            )
        return last_version
""",
            "test_code": """import sqlite3
import pytest
from solution import SchemaMigrator, UnitOfWork


def test_unit_of_work_commits_and_rolls_back_atomically():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE accounts (id INTEGER PRIMARY KEY, balance INTEGER NOT NULL)")

    uow_ok = UnitOfWork(conn)
    with uow_ok as uow:
        uow.execute("INSERT INTO accounts (id, balance) VALUES (?, ?)", (1, 100))
        uow.execute("INSERT INTO accounts (id, balance) VALUES (?, ?)", (2, 50))
    assert uow_ok.committed is True
    assert uow_ok.rolled_back is False

    uow_fail = UnitOfWork(conn)
    with pytest.raises(RuntimeError, match="abort"):
        with uow_fail as uow:
            uow.execute("UPDATE accounts SET balance = balance - 80 WHERE id = ?", (1,))
            raise RuntimeError("abort transfer")

    assert uow_fail.committed is False
    assert uow_fail.rolled_back is True
    bal = conn.execute("SELECT balance FROM accounts WHERE id = 1").fetchone()[0]
    assert bal == 100


def test_schema_migrator_orders_tracks_and_is_idempotent():
    conn = sqlite3.connect(":memory:")
    migrator = SchemaMigrator(conn)

    migrations = [
        (
            "002_add_tokens_col",
            "ALTER TABLE prompts ADD COLUMN max_tokens INTEGER NOT NULL DEFAULT 256;",
            "CREATE TABLE prompts_backup AS SELECT id, name FROM prompts; DROP TABLE prompts; ALTER TABLE prompts_backup RENAME TO prompts;",
        ),
        (
            "001_create_prompts",
            "CREATE TABLE prompts (id INTEGER PRIMARY KEY, name TEXT NOT NULL);",
            "DROP TABLE prompts;",
        ),
    ]

    applied_now = migrator.upgrade(migrations)
    assert applied_now == ["001_create_prompts", "002_add_tokens_col"]
    assert migrator.applied_versions() == ["001_create_prompts", "002_add_tokens_col"]

    # Idempotent re-run applies nothing
    assert migrator.upgrade(migrations) == []

    conn.execute("INSERT INTO prompts (id, name) VALUES (1, 'rag')")
    row = conn.execute("SELECT name, max_tokens FROM prompts WHERE id = 1").fetchone()
    assert (row[0], row[1]) == ("rag", 256)


def test_schema_migrator_rolls_back_failed_migration_ddl():
    conn = sqlite3.connect(":memory:")
    migrator = SchemaMigrator(conn)

    migrations = [
        (
            "001_init",
            "CREATE TABLE docs (id INTEGER PRIMARY KEY, title TEXT NOT NULL);",
            "DROP TABLE docs;",
        ),
        (
            "002_broken_migration",
            "ALTER TABLE docs ADD COLUMN slug TEXT; INSERT INTO non_existent_table VALUES (1);",
            "SELECT 1;",
        ),
    ]

    with pytest.raises(sqlite3.OperationalError):
        migrator.upgrade(migrations)

    # 001_init succeeded, 002_broken_migration rolled back INCLUDING the ALTER TABLE
    assert migrator.applied_versions() == ["001_init"]
    cols = [r[1] for r in conn.execute("PRAGMA table_info(docs)").fetchall()]
    assert cols == ["id", "title"]


def test_schema_migrator_downgrade_and_duplicate_check():
    conn = sqlite3.connect(":memory:")
    migrator = SchemaMigrator(conn)
    assert migrator.downgrade_last([]) is None

    dups = [
        ("001_a", "CREATE TABLE a (id INT);", "DROP TABLE a;"),
        ("001_a", "CREATE TABLE b (id INT);", "DROP TABLE b;"),
    ]
    with pytest.raises(ValueError):
        migrator.upgrade(dups)

    migrations = [
        ("001_t1", "CREATE TABLE t1 (id INT);", "DROP TABLE t1;"),
        ("002_t2", "CREATE TABLE t2 (id INT);", "DROP TABLE t2;"),
    ]
    migrator.upgrade(migrations)

    reverted = migrator.downgrade_last(migrations)
    assert reverted == "002_t2"
    assert migrator.applied_versions() == ["001_t1"]
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert "t1" in tables and "t2" not in tables

    with pytest.raises(ValueError):
        migrator.downgrade_last([])
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Явные транзакции в sqlite3 (isolation_level = None)",
                    "content": "Установи `self.conn.isolation_level = None`, чтобы Python не коммитил DDL автоматически, и открывай транзакцию через `if not self.conn.in_transaction: self.conn.execute('BEGIN')` в `UnitOfWork.__enter__`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Пошаговое выполнение SQL без executescript",
                    "content": "Не используй `executescript()` внутри транзакции — разбивай `up_sql.split(';')` на непустые команды `stmt.strip()` и вызывай `uow.execute(stmt)` по очереди.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Атомарность upgrade и downgrade_last",
                    "content": "Оборачивай каждую миграцию в `with UnitOfWork(self.conn) as uow:`, где вместе с DDL выполняется `INSERT INTO schema_migrations` (или `DELETE` при `downgrade_last`).",
                },
            ],
        },
        {
            "id": "m7-l7-sql-explain-n-plus-one",
            "order": 7,
            "title": "SQL Performance Lab: EXPLAIN QUERY PLAN, составной индекс и N+1",
            "lesson_type": "python",
            "difficulty": "intermediate",
            "xp": 155,
            "estimated_minutes": 20,
            "theory_markdown": """### Почему «работающий» SQL кладёт прод под нагрузкой

Две самые частые причины тормозов Python-бэкенда:
1. **Full Table Scan (`SCAN TABLE`):** запрос `WHERE chat_id = ? ORDER BY created_at DESC LIMIT 5` без индекса перебирает все миллионы строк таблицы и сортирует их во временном B-дереве (`USE TEMP B-TREE`). **Составной индекс** `(chat_id, created_at DESC)` (порядок колонок: сначала равенство `=`, затем сортировка/диапазон!) превращает его в мгновенный `SEARCH ... USING INDEX`.
2. **Проблема N+1 запросов:** код делает 1 запрос `SELECT * FROM chats WHERE user_id = ?`, а затем в Python-цикле для каждого из `N` чатов дергает `SELECT COUNT(*) FROM messages WHERE chat_id = ?`. При 200 чатах — 201 сетевой round-trip к PostgreSQL. Лечится одним `LEFT JOIN ... GROUP BY` (именно `LEFT JOIN`, чтобы не потерять пустые чаты с `0` сообщений!).
""",
            "worked_example_markdown": """### Разобранный пример: устранение N+1 и `SCAN` на заказах

**Плохой код (N+1):**
```python
orders = conn.execute("SELECT id, title FROM orders WHERE user_id = ?", (uid,)).fetchall()
for o in orders:  # +N отдельных SQL-запросов!
    cnt = conn.execute("SELECT COUNT(*) FROM items WHERE order_id = ?", (o[0],)).fetchone()[0]
```

**Хороший код (1 запрос + составной индекс):**
```sql
CREATE INDEX IF NOT EXISTS idx_items_order_created ON items(order_id, created_at DESC);

SELECT o.id, o.title, COUNT(i.id) AS item_count
FROM orders o
LEFT JOIN items i ON i.order_id = o.id
WHERE o.user_id = ?
GROUP BY o.id, o.title
ORDER BY o.id ASC;
```

**Трассировка `EXPLAIN QUERY PLAN`:**
* До индекса: `SCAN items` + `USE TEMP B-TREE FOR ORDER BY`.
* После индекса: `SEARCH items USING INDEX idx_items_order_created (order_id=?)` — временная сортировка исчезает!
* **Частая ошибка:** написать `COUNT(*)` вместо `COUNT(i.id)` при `LEFT JOIN` — тогда пустой чат вернёт `1` вместо `0`!
""",
            "official_docs": {
                "title": "SQLite Query Planner & EXPLAIN QUERY PLAN",
                "url": "https://www.sqlite.org/eqp.html",
                "signature": "EXPLAIN QUERY PLAN SELECT ... / CREATE INDEX idx ON tbl(col1, col2 DESC)",
                "ru_explanation": "Команда EXPLAIN QUERY PLAN (в PostgreSQL — EXPLAIN ANALYZE) показывает, использует ли планировщик индекс (SEARCH) или читает всю таблицу (SCAN).",
            },
            "notebook_prompt": {
                "note_number": "M7-07",
                "title": "Правило левого префикса индекса и схема лечения N+1",
                "what_to_draw": "Нарисуй 201 стрелку (N+1 цикл) vs 1 стрелку (LEFT JOIN + GROUP BY с COUNT(m.id)) и правило порядка колонок в составном индексе: Equality (=) -> Sort/Range (ORDER BY).",
                "why_it_matters": "На собеседовании Middle Backend почти всегда просят найти N+1 и объяснить, почему индекс (created_at, chat_id) не поможет запросу WHERE chat_id = ? ORDER BY created_at.",
            },
            "interview_trap": {
                "question": "Почему при LEFT JOIN нужно писать COUNT(m.id), а не COUNT(*)?",
                "ideal_answer": "При отсутствии совпадений LEFT JOIN всё равно возвращает строку чата с NULL в колонках правой таблицы. `COUNT(*)` считает строки (вернёт `1`), а `COUNT(m.id)` игнорирует `NULL` и честно вернёт `0`.",
            },
            "task_markdown": """Реализуйте две функции для оптимизации БД (`chats(id, user_id, title)` и `messages(id, chat_id, content, created_at)`):

1. **`ensure_composite_index(conn: sqlite3.Connection) -> None`**:
   - Создайте составной индекс с точным именем `idx_messages_chat_created` на `messages(chat_id, created_at DESC)` (`IF NOT EXISTS`).
2. **`get_chats_with_counts_single_query(conn: sqlite3.Connection, user_id: int) -> list[dict]`**:
   - Выполните ровно **1 SQL-запрос** (`LEFT JOIN` + `GROUP BY`), возвращающий список словарей `{"id": int, "title": str, "message_count": int}` для данного `user_id`, отсортированный по `id ASC`.
   - Чаты без сообщений обязаны присутствовать в результате с `message_count == 0`.
""",
            "starter_code": """import sqlite3


def ensure_composite_index(conn: sqlite3.Connection) -> None:
    # Шаг 1: создай составной индекс idx_messages_chat_created на messages(chat_id, created_at DESC)
    raise NotImplementedError


def get_chats_with_counts_single_query(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    # Шаг 1: напиши ОДИН SQL-запрос с LEFT JOIN messages и COUNT(m.id)
    # Шаг 2: отфильтруй по c.user_id = ?, сгруппируй по c.id, c.title и отсортируй по c.id ASC
    # Шаг 3: верни список словарей {"id": ..., "title": ..., "message_count": ...}
    raise NotImplementedError
""",
            "reference_solution": """import sqlite3


def ensure_composite_index(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_messages_chat_created "
        "ON messages(chat_id, created_at DESC)"
    )


def get_chats_with_counts_single_query(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = conn.execute(
        \"\"\"
        SELECT c.id, c.title, COUNT(m.id) AS message_count
        FROM chats c
        LEFT JOIN messages m ON m.chat_id = c.id
        WHERE c.user_id = ?
        GROUP BY c.id, c.title
        ORDER BY c.id ASC
        \"\"\",
        (user_id,),
    ).fetchall()
    return [
        {"id": int(r[0]), "title": str(r[1]), "message_count": int(r[2])}
        for r in rows
    ]
""",
            "test_code": """import sqlite3
from solution import ensure_composite_index, get_chats_with_counts_single_query


def _make_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        \"\"\"
        CREATE TABLE chats (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL);
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL,
            content TEXT NOT NULL, created_at TEXT NOT NULL
        );
        INSERT INTO chats VALUES (1, 10, 'RAG'), (2, 10, 'Empty Chat'), (3, 20, 'Other User');
        INSERT INTO messages VALUES
            (1, 1, 'hi', '2026-01-01T10:00:00Z'),
            (2, 1, 'hello', '2026-01-01T11:00:00Z'),
            (3, 3, 'other', '2026-01-01T12:00:00Z');
        \"\"\"
    )
    return conn


def test_explain_query_plan_uses_composite_index():
    conn = _make_db()
    ensure_composite_index(conn)
    plan_rows = conn.execute(
        "EXPLAIN QUERY PLAN SELECT content FROM messages WHERE chat_id = 1 ORDER BY created_at DESC LIMIT 5"
    ).fetchall()
    plan_text = " ".join(str(r[-1]) for r in plan_rows)
    assert "idx_messages_chat_created" in plan_text
    assert "TEMP B-TREE" not in plan_text.upper()


def test_single_query_no_n_plus_one_and_zero_count_chat():
    conn = _make_db()
    ensure_composite_index(conn)
    queries = []
    conn.set_trace_callback(queries.append)
    res = get_chats_with_counts_single_query(conn, user_id=10)
    conn.set_trace_callback(None)

    assert len(queries) == 1, f"Expected 1 SQL query (no N+1!), got {len(queries)}"
    assert res == [
        {"id": 1, "title": "RAG", "message_count": 2},
        {"id": 2, "title": "Empty Chat", "message_count": 0},
    ]
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Имя и порядок колонок индекса",
                    "content": "Выполни `CREATE INDEX IF NOT EXISTS idx_messages_chat_created ON messages(chat_id, created_at DESC)` — тогда планировщик сразу читает сообщения нужного чата в уже отсортированном порядке.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "LEFT JOIN + COUNT(m.id)",
                    "content": "Соедини `chats c LEFT JOIN messages m ON m.chat_id = c.id` и считай `COUNT(m.id)` — для пустых чатов `m.id` будет `NULL`, и счётчик вернёт `0`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Группировка и сортировка",
                    "content": "Добавь `WHERE c.user_id = ? GROUP BY c.id, c.title ORDER BY c.id ASC` и преобразуй `fetchall()` в список словарей с ключами `id`, `title`, `message_count`.",
                },
            ],
        },
        {
            "id": "m7-l8-optimistic-locking-idempotency",
            "order": 8,
            "title": "Concurrency Lab: Optimistic Locking и Idempotency Keys",
            "lesson_type": "python",
            "difficulty": "advanced",
            "xp": 165,
            "estimated_minutes": 22,
            "theory_markdown": """### Гонки списания (Lost Update) и двойные платежи

В биллинге токенов LLM два параллельных воркера могут одновременно прочитать `balance = 100`, оба решить, что денег хватает на списание `80`, и оба выполнить `UPDATE SET balance = 20` — произойдёт **Lost Update** (утечка баланса). А если клиент не дождался ответа из-за сетевого таймаута и повторил `POST /charge`, произойдёт **двойное списание**.

В коммерческом бэкенде это решается двумя паттернами:
1. **Optimistic Locking (оптимистичная блокировка):** в строке хранится счётчик `version`. Обновление делается условным:
   `UPDATE wallets SET balance = balance - ?, version = version + 1 WHERE user_id = ? AND version = ? AND balance >= ?`
   Если `cursor.rowcount == 0`, значит кто-то уже обновил строку (`version_conflict`) или не хватило средств (`insufficient_balance`).
2. **Idempotency Keys:** каждый запрос несёт уникальный `idempotency_key`. При успешном списании ответ сохраняется в таблице `idempotency_keys` в той же транзакции; повторный запрос с тем же ключом мгновенно возвращает сохранённый ответ (`replayed=True`) без повторного списания!
""",
            "worked_example_markdown": """### Разобранный пример: два параллельных списания с `version = 1`

Начальное состояние: `wallets('u1') -> balance=100, version=1`.

1. Воркер A и Воркер B оба прочитали `version = 1`.
2. **Воркер A** запускает `debit_tokens_safe(conn, 'u1', 60, expected_version=1, idempotency_key='req-A')`:
   - В `idempotency_keys` ключа `'req-A'` нет.
   - `UPDATE ... WHERE user_id='u1' AND version=1 AND balance >= 60` меняет **1 строку** → `balance=40, version=2`.
   - Записывает `'req-A'` в `idempotency_keys` → возвращает `{"ok": True, "new_balance": 40, "new_version": 2, "replayed": False}`.
3. **Воркер B** (с устаревшим `expected_version=1`) запускает `debit_tokens_safe(conn, 'u1', 30, expected_version=1, idempotency_key='req-B')`:
   - `UPDATE` меняет **0 строк**! Проверяем текущую строку: `balance=40 >= 30`, но `version=2 != 1` → выбрасываем `RuntimeError("version_conflict")`!
4. **Повторный запрос от клиента A** с тем же `idempotency_key='req-A'`:
   - Ключ найден в `idempotency_keys` → сразу возвращаем `{"ok": True, "new_balance": 40, "new_version": 2, "replayed": True}`, баланс остаётся `40`!
""",
            "official_docs": {
                "title": "PostgreSQL Concurrency Control & Stripe Idempotency Pattern",
                "url": "https://www.postgresql.org/docs/current/mvcc.html",
                "signature": "UPDATE wallets SET balance = balance - ?, version = version + 1 WHERE user_id = ? AND version = ? AND balance >= ?",
                "ru_explanation": "Атомарный условный UPDATE по версии (Compare-And-Swap) защищает от гонок без удержания долгих блокировок строк, а таблица idempotency_keys защищает от сетевых ретраев.",
            },
            "notebook_prompt": {
                "note_number": "M7-08",
                "title": "Compare-And-Swap (Optimistic Lock) + Idempotency Flow",
                "what_to_draw": "Нарисуй 2 параллельных потока A и B, читающих version=1: поток A инкрементирует version->2 и пишет idempotency_key, поток B получает rowcount=0 (version_conflict), а ретрай A читает кэш из idempotency_keys.",
                "why_it_matters": "Классический вопрос системного дизайна биллинга на Middle/Senior собеседованиях в финтехе (Kaspi, T-Bank, Stripe) и AI-платформах с биллингом токенов.",
            },
            "interview_trap": {
                "question": "Когда лучше Optimistic Locking (version), а когда Pessimistic Locking (`SELECT ... FOR UPDATE`)?",
                "ideal_answer": "Optimistic Locking выигрывает при низкой вероятности конфликта (читаем много, конфликты редки — нет блокировки строк в БД и риска deadlock). При очень высокой конкуренции на одну горячую строку (много одновременных списаний с одного корпоративного счёта) лучше `SELECT ... FOR UPDATE` или атомарный `UPDATE ... RETURNING` без чтения версии заранее.",
            },
            "task_markdown": """Реализуйте две функции для безопасного биллинга токенов:

1. **`init_billing_tables(conn: sqlite3.Connection) -> None`**:
   - Создайте таблицы (если не существуют):
     - `wallets(user_id TEXT PRIMARY KEY, balance INTEGER NOT NULL CHECK(balance >= 0), version INTEGER NOT NULL DEFAULT 1)`
     - `idempotency_keys(key TEXT PRIMARY KEY, user_id TEXT NOT NULL, response_json TEXT NOT NULL)`
2. **`debit_tokens_safe(conn: sqlite3.Connection, user_id: str, amount: int, expected_version: int, idempotency_key: str) -> dict`**:
   - Если `amount <= 0` — выбросьте `ValueError("amount must be positive")`.
   - **Шаг 1 (Идемпотентность):** если `idempotency_key` уже есть в `idempotency_keys` для этого `user_id`, распарсите `response_json` и верните словарь с `"replayed": True`.
   - **Шаг 2 (Атомарный Optimistic Lock):** выполните `UPDATE wallets SET balance = balance - ?, version = version + 1 WHERE user_id = ? AND version = ? AND balance >= ?`.
   - **Шаг 3 (Диагностика при `rowcount == 0`):** прочитайте кошелёк `SELECT balance, version FROM wallets WHERE user_id = ?`:
     - если кошелька нет → `raise KeyError(user_id)`;
     - если `version != expected_version` → `raise RuntimeError("version_conflict")`;
     - иначе (`balance < amount`) → `raise ValueError("insufficient_balance")`.
   - **Шаг 4 (Сохранение ключа):** запишите JSON-ответ `{"ok": True, "new_balance": ..., "new_version": ...}` в `idempotency_keys` и верните его с `"replayed": False`.
""",
            "starter_code": """import json
import sqlite3


def init_billing_tables(conn: sqlite3.Connection) -> None:
    # Шаг 1: создай таблицы wallets и idempotency_keys
    raise NotImplementedError


def debit_tokens_safe(
    conn: sqlite3.Connection,
    user_id: str,
    amount: int,
    expected_version: int,
    idempotency_key: str,
) -> dict:
    # Шаг 1: проверь amount > 0 и наличие idempotency_key в idempotency_keys (если есть — верни с replayed=True)
    # Шаг 2: выполни условный UPDATE по user_id, expected_version и balance >= amount
    # Шаг 3: если cur.rowcount == 0 — различи KeyError / RuntimeError('version_conflict') / ValueError('insufficient_balance')
    # Шаг 4: сохрани результат в idempotency_keys и верни {"ok": True, "new_balance": ..., "new_version": ..., "replayed": False}
    raise NotImplementedError
""",
            "reference_solution": """import json
import sqlite3


def init_billing_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        \"\"\"
        CREATE TABLE IF NOT EXISTS wallets (
            user_id TEXT PRIMARY KEY,
            balance INTEGER NOT NULL CHECK(balance >= 0),
            version INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS idempotency_keys (
            key TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            response_json TEXT NOT NULL
        );
        \"\"\"
    )


def debit_tokens_safe(
    conn: sqlite3.Connection,
    user_id: str,
    amount: int,
    expected_version: int,
    idempotency_key: str,
) -> dict:
    if amount <= 0:
        raise ValueError("amount must be positive")

    cached = conn.execute(
        "SELECT response_json FROM idempotency_keys WHERE key = ? AND user_id = ?",
        (idempotency_key, user_id),
    ).fetchone()
    if cached is not None:
        data = json.loads(cached[0])
        data["replayed"] = True
        return data

    cur = conn.execute(
        \"\"\"
        UPDATE wallets
        SET balance = balance - ?, version = version + 1
        WHERE user_id = ? AND version = ? AND balance >= ?
        \"\"\",
        (amount, user_id, expected_version, amount),
    )
    if cur.rowcount == 0:
        row = conn.execute(
            "SELECT balance, version FROM wallets WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            raise KeyError(user_id)
        if int(row[1]) != expected_version:
            raise RuntimeError("version_conflict")
        raise ValueError("insufficient_balance")

    updated = conn.execute(
        "SELECT balance, version FROM wallets WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    result = {
        "ok": True,
        "new_balance": int(updated[0]),
        "new_version": int(updated[1]),
        "replayed": False,
    }
    conn.execute(
        "INSERT INTO idempotency_keys (key, user_id, response_json) VALUES (?, ?, ?)",
        (idempotency_key, user_id, json.dumps(result)),
    )
    return result
""",
            "test_code": """import sqlite3
import pytest
from solution import debit_tokens_safe, init_billing_tables


def _setup():
    conn = sqlite3.connect(":memory:")
    init_billing_tables(conn)
    conn.execute("INSERT INTO wallets (user_id, balance, version) VALUES ('u1', 100, 1)")
    return conn


def test_optimistic_lock_prevents_lost_update():
    conn = _setup()
    r1 = debit_tokens_safe(conn, "u1", 60, expected_version=1, idempotency_key="k-1")
    assert r1 == {"ok": True, "new_balance": 40, "new_version": 2, "replayed": False}

    # Stale expected_version=1 must raise RuntimeError("version_conflict")
    with pytest.raises(RuntimeError, match="version_conflict"):
        debit_tokens_safe(conn, "u1", 20, expected_version=1, idempotency_key="k-2")


def test_idempotency_key_prevents_double_charge():
    conn = _setup()
    first = debit_tokens_safe(conn, "u1", 40, expected_version=1, idempotency_key="retry-key")
    replay = debit_tokens_safe(conn, "u1", 40, expected_version=1, idempotency_key="retry-key")
    assert first["new_balance"] == 60 and first["replayed"] is False
    assert replay["new_balance"] == 60 and replay["replayed"] is True


def test_insufficient_balance_and_missing_wallet():
    conn = _setup()
    with pytest.raises(ValueError, match="insufficient_balance"):
        debit_tokens_safe(conn, "u1", 150, expected_version=1, idempotency_key="k-big")
    with pytest.raises(KeyError):
        debit_tokens_safe(conn, "ghost", 10, expected_version=1, idempotency_key="k-ghost")
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Проверка idempotency_keys до UPDATE",
                    "content": "Первым делом проверь `SELECT response_json FROM idempotency_keys WHERE key = ? AND user_id = ?`. Если строка нашлась — верни JSON с `replayed=True` без обращения к `wallets`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Разбор причины при rowcount == 0",
                    "content": "После `cur = conn.execute('UPDATE wallets ...')`, если `cur.rowcount == 0`, сделай `SELECT balance, version FROM wallets WHERE user_id = ?`: нет строки → `KeyError`, не совпала версия → `RuntimeError('version_conflict')`, иначе → `ValueError('insufficient_balance')`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Сохранение результата в idempotency_keys",
                    "content": "Прочитай обновлённые `balance, version`, собери словарь `result` и сохрани `json.dumps(result)` в `idempotency_keys`.",
                },
            ],
        },
        {
            "id": "m7-l9-sqlalchemy2-alembic-patterns",
            "order": 9,
            "title": "SQLAlchemy 2.0 (Async ORM), selectinload и миграции Alembic",
            "lesson_type": "python",
            "difficulty": "intermediate",
            "xp": 145,
            "estimated_minutes": 26,
            "theory_markdown": """### Production-паттерны SQLAlchemy 2.0 (Asyncio) и Alembic

На коммерческом Python-бэкенде (FastAPI + PostgreSQL + `asyncpg`) связка **SQLAlchemy 2.0 Async ORM + Alembic** — индустриальный стандарт. Три механики, на которых чаще всего падает прод и валятся собеседования:

#### 1. Почему `expire_on_commit=False` обязателен в `async_sessionmaker`
По умолчанию в синхронном SQLAlchemy `expire_on_commit=True`: сразу после `session.commit()` все атрибуты ORM-объектов помечаются как истёкшие (expired), чтобы следующее чтение `user.email` автоматически сделало `SELECT` из БД.
В **асинхронном** SQLAlchemy 2.0 обращение к свойству Python (`user.email`) синхронно и не может выполнить `await`. Любая попытка неявного I/O выбрасывает **`MissingGreenlet`** (`greenlet_spawn has not been called; can't call await_only() here`).
- **Стандартное решение:** `async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)`.
- **Альтернатива:** при сохранении `expire_on_commit=True` использовать миксин `AsyncAttrs` и явно вызывать `await user.awaitable_attrs.email`.

#### 2. Eager Loading: `selectinload` vs `joinedload` против N+1 и `MissingGreenlet`
Неявная ленивая загрузка связей (`lazy="select"`) в async ORM запрещена (снова `MissingGreenlet`), а в sync ORM порождает **1 + N запросов**. В SQLAlchemy 2.0 связи подгружаются явно через `.options(...)` ([Relationship Loading Techniques](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)):
- **`selectinload(User.chats)`** — выбор №1 для коллекций (**1:N** и **M:N**). Делает ровно **2 SQL-запроса**: сначала читает родителей (`SELECT ... FROM users`), затем собирает их первичные ключи и одним батч-запросом загружает детей (`SELECT ... FROM chats WHERE user_id IN (?, ?, ...)`). Нет декартова раздувания строк, 2 round-trip при любом `N`.
- **`joinedload(Chat.user)`** — выбор для **M:1** и **1:1** (1 запрос через `LEFT OUTER JOIN`). Для 1:N коллекций дублирует строки родителя и требует `.unique()` на результате.

#### 3. Alembic: `alembic_version`, линейный DAG и Zero-Downtime (Expand-Contract)
Alembic ([официальный туториал](https://alembic.sqlalchemy.org/en/latest/tutorial.html)) хранит текущую ревизию схемы в таблице **`alembic_version(version_num)`**. Каждый файл миграции задаёт `revision` и `down_revision` (`None` у корневой ревизии), образуя DAG. В линейной истории это строгая цепочка без циклов и разветвлений (multiple heads), по которой выполняются транзакционные `upgrade(target)` и `downgrade(target)`.

Чтобы миграция не положила работающий прод при rolling deploy (старый и новый код одновременно ходят в одну БД), используют **Expand → Migrate → Contract** и автоматический DDL-линтер:
1. **`ADD COLUMN ... NOT NULL` без `DEFAULT`** — ломает `INSERT` со старых инстансов приложения (и требует аккуратного бэкфилла); безопасно добавлять `NULL` или с `DEFAULT`.
2. **`DROP COLUMN` до фазы Contract** — старые реплики ещё делают `SELECT old_col` и мгновенно падают с ошибкой.
3. **`CREATE INDEX` без `CONCURRENTLY`** — в PostgreSQL берёт `SHARE`-блокировку таблицы, замораживая запись (`INSERT`/`UPDATE`/`DELETE`) на всё время построения индекса.
""",
            "worked_example_markdown": """### Разобранный пример: SQLAlchemy 2.0 + `selectinload` + Alembic

**1. Безопасная фабрика асинхронной сессии (FastAPI + PostgreSQL):**
```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

engine = create_async_engine("postgresql+asyncpg://user:pass@localhost/nexus")
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # атрибуты доступны после await session.commit()
)

async with AsyncSessionLocal() as session:
    stmt = select(User).options(selectinload(User.chats)).order_by(User.id)
    users = (await session.execute(stmt)).scalars().all()
```

**2. Что реально уходит в БД при `selectinload` (2 запроса вместо `1 + N`):**
- Запрос 1: `SELECT id, email FROM users ORDER BY id ASC` → вернул ID `[1, 2, 3]`.
- Запрос 2: `SELECT id, user_id, title FROM chats WHERE user_id IN (?, ?, ?) ORDER BY id ASC` с параметрами `(1, 2, 3)`.
- В Python чаты раскладываются по `chats_by_user[chat.user_id]` за `O(M)`. Пользователь без чатов получает `"chats": []`.

**3. Линейная цепочка Alembic и проверка DDL-линтером:**
- `0001_users` (`down_revision=None`) → `0002_chats` (`down_revision="0001_users"`).
- `engine.upgrade("head")` применяет `["0001_users", "0002_chats"]`, `alembic_version.version_num == "0002_chats"`.
- `engine.downgrade("0001_users")` откатывает `["0002_chats"]`, `alembic_version.version_num == "0001_users"`.
- `lint_migration_safety("ALTER TABLE users ADD COLUMN role TEXT NOT NULL; CREATE INDEX idx_u ON users(email);")` → `["blocking_index_without_concurrently", "not_null_without_default"]`.
""",
            "official_docs": {
                "title": "SQLAlchemy 2.0 Docs — Asynchronous I/O (asyncio) & Loader Options",
                "url": "https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html",
                "signature": "async_sessionmaker(engine, expire_on_commit=False) / select(User).options(selectinload(User.chats))",
                "ru_explanation": "В асинхронном SQLAlchemy 2.0 неявный I/O запрещён (иначе MissingGreenlet): expire_on_commit=False сохраняет атрибуты после commit(), а selectinload подгружает коллекции вторым батч-запросом с IN (...).",
            },
            "notebook_prompt": {
                "note_number": "M7-09",
                "title": "SQLAlchemy 2.0 Async ORM (selectinload) и Expand-Contract в Alembic",
                "what_to_draw": "Слева: AsyncSession(expire_on_commit=False) + 2 стрелки selectinload (SELECT users + SELECT chats WHERE user_id IN (...)) против N+1. Справа: цепочка ревизий Alembic (base -> 0001 -> 0002) и 3 фазы zero-downtime миграции Expand -> Migrate -> Contract.",
                "why_it_matters": "MissingGreenlet после commit(), N+1 из-за lazy-loading и блокирующие DDL-миграции на проде — три главных вопроса на собеседовании Python Backend Engineer.",
            },
            "interview_trap": {
                "question": "Зачем в async_sessionmaker ставить expire_on_commit=False и почему для 1:N коллекций в SQLAlchemy 2.0 обычно выбирают selectinload, а не joinedload?",
                "ideal_answer": "При expire_on_commit=True после await session.commit() все атрибуты ORM-объекта истекают; последующее синхронное чтение user.email пытается выполнить неявный SELECT без await и падает с MissingGreenlet. Для 1:N коллекций selectinload выполняет ровно 2 чистых запроса (родители + батч WHERE parent_id IN (...)) без декартова умножения строк, тогда как joinedload дублирует родительские строки на каждого ребёнка и требует .unique() — его лучше оставлять для M:1 и 1:1.",
            },
            "task_markdown": """Реализуйте 4 production-компонента SQLAlchemy 2.0 & Alembic в чистом Python + `sqlite3`:

1. **`check_async_orm_safety(expire_on_commit: bool, relationship_loader: str, post_commit_attr_access: bool = True) -> dict`**:
   - Приведите `relationship_loader` к `strip().lower()`. Допустимые значения: `"selectinload"`, `"joinedload"`, `"subqueryload"`, `"raiseload"`, `"select"`, `"lazy"` (иначе `raise ValueError`).
   - Соберите список `hazards`:
     - если `expire_on_commit` и `post_commit_attr_access` → добавьте `"missing_greenlet_on_commit"`;
     - если `relationship_loader` в `("select", "lazy")` → добавьте `"missing_greenlet_lazy_load"`.
   - Верните `{"safe": len(hazards) == 0, "hazards": hazards}`.

2. **`selectinload_users_with_chats(conn: sqlite3.Connection, user_ids: list[int] | None = None) -> list[dict]`**:
   - Схема БД: `users(id INTEGER PRIMARY KEY, email TEXT NOT NULL)` и `chats(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL)`.
   - Если `user_ids is not None` и `len(user_ids) == 0` → сразу верните `[]` (**0 SQL-запросов**).
   - **Запрос 1:** выберите пользователей `ORDER BY id ASC` (если передан `user_ids`, используйте параметризованный `WHERE id IN (?, ...)`). Если пользователей не найдено — верните `[]` без второго запроса.
   - **Запрос 2 (`selectinload`):** одним параметризованным батч-запросом выберите чаты `WHERE user_id IN (?, ...) ORDER BY id ASC` для найденных пользователей.
   - Верните список словарей `{"id": int, "email": str, "chats": [{"id": int, "user_id": int, "title": str}, ...]}` (при отсутствии чатов `"chats": []`). При непустом результате должно быть ровно **2 SQL-запроса** (проверяется через `conn.set_trace_callback`).

3. **`lint_migration_safety(sql: str) -> list[str]`**:
   - Разбейте `sql` по `";"`, для каждой непустой команды нормализуйте пробелы и регистр (`" ".join(stmt.upper().split())`) и соберите уникальные коды опасностей:
     - `"not_null_without_default"`: есть `"ADD COLUMN"` и `"NOT NULL"`, но нет `"DEFAULT"`;
     - `"destructive_drop_column"`: есть `"DROP COLUMN"`;
     - `"blocking_index_without_concurrently"`: есть `"CREATE INDEX"` или `"CREATE UNIQUE INDEX"`, но нет `"CONCURRENTLY"`.
   - Верните `sorted(set(hazards))`.

4. **`class AlembicMigrationEngine(conn: sqlite3.Connection, revisions: list[dict])`**:
   - Каждая ревизия: `{"revision": str, "down_revision": str | None, "up_sql": str, "down_sql": str}`.
   - В `__init__`: установите `self.conn.isolation_level = None`, провалидируйте линейный DAG (`down_revision -> revision`: запрещены дубликаты `revision`, неизвестный `down_revision`, ветвление / несколько потомков у одного родителя, циклы и число корней `!= 1` при непустом списке — иначе `raise ValueError`), упорядочьте цепочку от корня к `head` и создайте таблицу `alembic_version(version_num TEXT PRIMARY KEY)`.
   - `current_revision() -> str | None`: текущая `version_num` из `alembic_version` или `None` (`"base"`).
   - `upgrade(target: str = "head") -> list[str]`: транзакционно (`BEGIN` ... `COMMIT`, при ошибке `ROLLBACK` и проброс исключения) применяет ревизии пошагово (`stmt` из `up_sql.split(";")`, НЕ `executescript`) и обновляет `alembic_version`. Если `target` неизвестен или позади текущей версии — `raise ValueError`. Возвращает список применённых ID.
   - `downgrade(target: str = "base") -> list[str]`: транзакционно откатывает ревизии в обратном порядке до `target` (при `"base"` очищает `alembic_version`). Если `target` неизвестен или впереди текущей версии — `raise ValueError`. Возвращает список откаченных ID.
""",
            "starter_code": """from __future__ import annotations

import sqlite3


def check_async_orm_safety(
    expire_on_commit: bool,
    relationship_loader: str,
    post_commit_attr_access: bool = True,
) -> dict:
    # Шаг 1: проверь relationship_loader и собери список hazards (missing_greenlet_on_commit / missing_greenlet_lazy_load)
    raise NotImplementedError


def selectinload_users_with_chats(
    conn: sqlite3.Connection,
    user_ids: list[int] | None = None,
) -> list[dict]:
    # Шаг 1: обработай пустой user_ids и загрузи пользователей первым SQL-запросом (ORDER BY id ASC)
    # Шаг 2: вторым батч-запросом SELECT ... FROM chats WHERE user_id IN (?, ...) загрузи все чаты
    # Шаг 3: сгруппируй чаты по user_id в Python и верни [{"id", "email", "chats": [...]}]
    raise NotImplementedError


def lint_migration_safety(sql: str) -> list[str]:
    # Шаг 1: разбей sql по ';', нормализуй регистр/пробелы и проверь 3 zero-downtime правила
    raise NotImplementedError


class AlembicMigrationEngine:
    def __init__(self, conn: sqlite3.Connection, revisions: list[dict]) -> None:
        # Шаг 1: включи isolation_level = None, провалидируй линейный DAG ревизий и создай alembic_version
        raise NotImplementedError

    def current_revision(self) -> str | None:
        # Шаг 2: прочитай version_num из alembic_version (или верни None)
        raise NotImplementedError

    def upgrade(self, target: str = "head") -> list[str]:
        # Шаг 3: транзакционно примени ревизии до target и обнови alembic_version
        raise NotImplementedError

    def downgrade(self, target: str = "base") -> list[str]:
        # Шаг 4: транзакционно откати ревизии в обратном порядке до target
        raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import sqlite3

_VALID_LOADERS = {"selectinload", "joinedload", "subqueryload", "raiseload", "select", "lazy"}


def check_async_orm_safety(
    expire_on_commit: bool,
    relationship_loader: str,
    post_commit_attr_access: bool = True,
) -> dict:
    loader = relationship_loader.strip().lower()
    if loader not in _VALID_LOADERS:
        raise ValueError(f"Unknown relationship loader: {relationship_loader!r}")

    hazards: list[str] = []
    if expire_on_commit and post_commit_attr_access:
        hazards.append("missing_greenlet_on_commit")
    if loader in ("select", "lazy"):
        hazards.append("missing_greenlet_lazy_load")
    return {"safe": len(hazards) == 0, "hazards": hazards}


def selectinload_users_with_chats(
    conn: sqlite3.Connection,
    user_ids: list[int] | None = None,
) -> list[dict]:
    if user_ids is not None:
        if len(user_ids) == 0:
            return []
        placeholders = ",".join("?" for _ in user_ids)
        user_rows = conn.execute(
            f"SELECT id, email FROM users WHERE id IN ({placeholders}) ORDER BY id ASC",
            tuple(user_ids),
        ).fetchall()
    else:
        user_rows = conn.execute(
            "SELECT id, email FROM users ORDER BY id ASC"
        ).fetchall()

    if not user_rows:
        return []

    fetched_ids = [int(row[0]) for row in user_rows]
    chat_placeholders = ",".join("?" for _ in fetched_ids)
    chat_rows = conn.execute(
        f"SELECT id, user_id, title FROM chats WHERE user_id IN ({chat_placeholders}) ORDER BY id ASC",
        tuple(fetched_ids),
    ).fetchall()

    chats_by_user: dict[int, list[dict]] = {uid: [] for uid in fetched_ids}
    for chat_id, uid, title in chat_rows:
        chats_by_user[int(uid)].append(
            {"id": int(chat_id), "user_id": int(uid), "title": str(title)}
        )

    return [
        {"id": int(uid), "email": str(email), "chats": chats_by_user[int(uid)]}
        for uid, email in user_rows
    ]


def lint_migration_safety(sql: str) -> list[str]:
    hazards: set[str] = set()
    for raw_stmt in sql.split(";"):
        stmt = " ".join(raw_stmt.upper().split())
        if not stmt:
            continue
        if "ADD COLUMN" in stmt and "NOT NULL" in stmt and "DEFAULT" not in stmt:
            hazards.add("not_null_without_default")
        if "DROP COLUMN" in stmt:
            hazards.add("destructive_drop_column")
        if ("CREATE INDEX" in stmt or "CREATE UNIQUE INDEX" in stmt) and "CONCURRENTLY" not in stmt:
            hazards.add("blocking_index_without_concurrently")
    return sorted(hazards)


class AlembicMigrationEngine:
    def __init__(self, conn: sqlite3.Connection, revisions: list[dict]) -> None:
        self.conn = conn
        self.conn.isolation_level = None
        self._chain = self._build_linear_chain(revisions)
        self._index_by_rev = {rev["revision"]: idx for idx, rev in enumerate(self._chain)}
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS alembic_version (version_num TEXT PRIMARY KEY)"
        )

    @staticmethod
    def _build_linear_chain(revisions: list[dict]) -> list[dict]:
        if not revisions:
            return []

        by_rev: dict[str, dict] = {}
        child_by_parent: dict[str | None, str] = {}
        roots: list[str] = []

        for item in revisions:
            rev_id = str(item.get("revision", "")).strip()
            down_rev = item.get("down_revision")
            if not rev_id:
                raise ValueError("Revision ID must be non-empty")
            if rev_id in by_rev:
                raise ValueError(f"Duplicate revision: {rev_id}")
            by_rev[rev_id] = item
            if down_rev is None:
                roots.append(rev_id)
            else:
                down_rev = str(down_rev).strip()
                if down_rev in child_by_parent:
                    raise ValueError(f"Branching history detected at down_revision: {down_rev}")
                child_by_parent[down_rev] = rev_id

        if len(roots) != 1:
            raise ValueError(f"Linear history requires exactly 1 root revision, found {len(roots)}")

        for rev_id, item in by_rev.items():
            down_rev = item.get("down_revision")
            if down_rev is not None and str(down_rev).strip() not in by_rev:
                raise ValueError(f"Missing down_revision {down_rev!r} for {rev_id}")

        chain: list[dict] = []
        cursor: str | None = roots[0]
        visited: set[str] = set()
        while cursor is not None:
            if cursor in visited:
                raise ValueError(f"Cycle detected at revision: {cursor}")
            visited.add(cursor)
            chain.append(by_rev[cursor])
            cursor = child_by_parent.get(cursor)

        if len(chain) != len(revisions):
            raise ValueError("Disconnected or cyclic revision graph detected")
        return chain

    def current_revision(self) -> str | None:
        row = self.conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
        return str(row[0]) if row is not None else None

    def _current_index(self) -> int:
        cur = self.current_revision()
        if cur is None:
            return -1
        if cur not in self._index_by_rev:
            raise ValueError(f"Database revision {cur!r} is not in migration graph")
        return self._index_by_rev[cur]

    def _run_step(self, sql: str, next_version: str | None) -> None:
        self.conn.execute("BEGIN")
        try:
            for raw_stmt in sql.split(";"):
                stmt = raw_stmt.strip()
                if stmt:
                    self.conn.execute(stmt)
            self.conn.execute("DELETE FROM alembic_version")
            if next_version is not None:
                self.conn.execute(
                    "INSERT INTO alembic_version (version_num) VALUES (?)",
                    (next_version,),
                )
            self.conn.execute("COMMIT")
        except Exception:
            if self.conn.in_transaction:
                self.conn.execute("ROLLBACK")
            raise

    def upgrade(self, target: str = "head") -> list[str]:
        if not self._chain:
            if target == "head":
                return []
            raise ValueError(f"Unknown target revision: {target}")

        target_idx = len(self._chain) - 1 if target == "head" else self._index_by_rev.get(target)
        if target_idx is None:
            raise ValueError(f"Unknown target revision: {target}")

        cur_idx = self._current_index()
        if target_idx < cur_idx:
            raise ValueError(f"Target {target!r} is behind current revision; use downgrade()")
        if target_idx == cur_idx:
            return []

        applied: list[str] = []
        for idx in range(cur_idx + 1, target_idx + 1):
            rev = self._chain[idx]
            self._run_step(rev["up_sql"], rev["revision"])
            applied.append(rev["revision"])
        return applied

    def downgrade(self, target: str = "base") -> list[str]:
        if target == "base":
            target_idx = -1
        else:
            target_idx = self._index_by_rev.get(target)
            if target_idx is None:
                raise ValueError(f"Unknown target revision: {target}")

        cur_idx = self._current_index()
        if target_idx > cur_idx:
            raise ValueError(f"Target {target!r} is ahead of current revision; use upgrade()")
        if target_idx == cur_idx:
            return []

        reverted: list[str] = []
        for idx in range(cur_idx, target_idx, -1):
            rev = self._chain[idx]
            prev_version = rev["down_revision"]
            self._run_step(rev["down_sql"], prev_version)
            reverted.append(rev["revision"])
        return reverted
""",
            "test_code": """import sqlite3
import pytest
from solution import (
    AlembicMigrationEngine,
    check_async_orm_safety,
    lint_migration_safety,
    selectinload_users_with_chats,
)


def _seed_orm_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        \"\"\"
        CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL);
        CREATE TABLE chats (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL);
        INSERT INTO users VALUES
            (1, 'alice@nexus.ai'),
            (2, 'bob@nexus.ai'),
            (3, 'carol@nexus.ai'),
            (4, 'dave@nexus.ai');
        INSERT INTO chats VALUES
            (10, 1, 'RAG Specs'),
            (11, 1, 'SQL Tuning'),
            (12, 3, 'Alembic Plan'),
            (13, 4, 'LoRA Budget');
        \"\"\"
    )
    return conn


def test_async_orm_safety_detects_missing_greenlet_hazards():
    bad = check_async_orm_safety(expire_on_commit=True, relationship_loader="select")
    assert bad["safe"] is False
    assert set(bad["hazards"]) == {"missing_greenlet_on_commit", "missing_greenlet_lazy_load"}

    ok = check_async_orm_safety(expire_on_commit=False, relationship_loader="selectinload")
    assert ok == {"safe": True, "hazards": []}

    no_post_access = check_async_orm_safety(
        expire_on_commit=True,
        relationship_loader="joinedload",
        post_commit_attr_access=False,
    )
    assert no_post_access == {"safe": True, "hazards": []}

    with pytest.raises(ValueError):
        check_async_orm_safety(expire_on_commit=False, relationship_loader="magic_loader")


def test_selectinload_executes_exactly_two_queries_not_n_plus_one():
    conn = _seed_orm_db()
    queries: list[str] = []
    conn.set_trace_callback(queries.append)
    result = selectinload_users_with_chats(conn)
    conn.set_trace_callback(None)

    assert len(queries) == 2, f"selectinload must execute exactly 2 queries, got {len(queries)}: {queries}"
    assert " IN " in queries[1].upper(), f"Second query must batch via IN (...): {queries[1]}"
    assert len(result) == 4
    assert result[0] == {
        "id": 1,
        "email": "alice@nexus.ai",
        "chats": [
            {"id": 10, "user_id": 1, "title": "RAG Specs"},
            {"id": 11, "user_id": 1, "title": "SQL Tuning"},
        ],
    }
    assert result[1] == {"id": 2, "email": "bob@nexus.ai", "chats": []}

    # Filtered user_ids=[1, 3] also executes strictly 2 queries
    queries.clear()
    conn.set_trace_callback(queries.append)
    filtered = selectinload_users_with_chats(conn, user_ids=[1, 3])
    conn.set_trace_callback(None)
    assert len(queries) == 2
    assert [u["id"] for u in filtered] == [1, 3]
    assert len(filtered[0]["chats"]) == 2 and len(filtered[1]["chats"]) == 1

    # Empty user_ids executes 0 SQL queries
    queries.clear()
    conn.set_trace_callback(queries.append)
    assert selectinload_users_with_chats(conn, user_ids=[]) == []
    conn.set_trace_callback(None)
    assert len(queries) == 0


def test_lint_migration_safety_flags_zero_downtime_hazards():
    risky_sql = \"\"\"
        ALTER TABLE users ADD COLUMN org_id INT NOT NULL;
        ALTER TABLE users DROP COLUMN legacy_role;
        CREATE INDEX idx_users_org ON users(org_id);
    \"\"\"
    assert lint_migration_safety(risky_sql) == [
        "blocking_index_without_concurrently",
        "destructive_drop_column",
        "not_null_without_default",
    ]

    safe_sql = \"\"\"
        ALTER TABLE users ADD COLUMN org_id INT NOT NULL DEFAULT 0;
        CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS idx_users_org ON users(org_id);
    \"\"\"
    assert lint_migration_safety(safe_sql) == []


def test_alembic_engine_dag_upgrade_downgrade_and_atomic_rollback():
    conn = sqlite3.connect(":memory:")
    # Provided intentionally out of order to verify down_revision -> revision ordering
    revisions = [
        {
            "revision": "0002_chats",
            "down_revision": "0001_users",
            "up_sql": "CREATE TABLE chats (id INTEGER PRIMARY KEY, user_id INT NOT NULL);",
            "down_sql": "DROP TABLE chats;",
        },
        {
            "revision": "0001_users",
            "down_revision": None,
            "up_sql": "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL);",
            "down_sql": "DROP TABLE users;",
        },
    ]
    engine = AlembicMigrationEngine(conn, revisions)
    assert engine.current_revision() is None
    assert engine.upgrade("head") == ["0001_users", "0002_chats"]
    assert engine.current_revision() == "0002_chats"
    assert engine.upgrade("head") == []

    assert engine.downgrade("0001_users") == ["0002_chats"]
    assert engine.current_revision() == "0001_users"
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert "users" in tables and "chats" not in tables

    assert engine.downgrade("base") == ["0001_users"]
    assert engine.current_revision() is None

    # Branching history (multiple heads) must be rejected
    branching = revisions + [
        {
            "revision": "0002_alt",
            "down_revision": "0001_users",
            "up_sql": "CREATE TABLE alt (id INT);",
            "down_sql": "DROP TABLE alt;",
        }
    ]
    with pytest.raises(ValueError):
        AlembicMigrationEngine(sqlite3.connect(":memory:"), branching)

    # Atomic rollback on failed DDL mid-revision
    conn_rb = sqlite3.connect(":memory:")
    broken = [
        {
            "revision": "0001_init",
            "down_revision": None,
            "up_sql": "CREATE TABLE docs (id INTEGER PRIMARY KEY);",
            "down_sql": "DROP TABLE docs;",
        },
        {
            "revision": "0002_fail",
            "down_revision": "0001_init",
            "up_sql": "ALTER TABLE docs ADD COLUMN title TEXT; INSERT INTO missing_tbl VALUES (1);",
            "down_sql": "SELECT 1;",
        },
    ]
    eng_rb = AlembicMigrationEngine(conn_rb, broken)
    with pytest.raises(sqlite3.OperationalError):
        eng_rb.upgrade("head")
    assert eng_rb.current_revision() == "0001_init"
    cols = [r[1] for r in conn_rb.execute("PRAGMA table_info(docs)").fetchall()]
    assert cols == ["id"]
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Два запроса selectinload с плейсхолдерами ?",
                    "content": "После первого `SELECT id, email FROM users ...` соберите `fetched_ids = [r[0] for r in user_rows]` и сгенерируйте `placeholders = ','.join('?' for _ in fetched_ids)` для батч-запроса `SELECT id, user_id, title FROM chats WHERE user_id IN ({placeholders}) ORDER BY id ASC`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Валидация линейного графа ревизий Alembic",
                    "content": "Постройте словарь `by_rev` и отображение `child_by_parent[down_revision] = revision`. У линейного графа ровно 1 корень (`down_revision is None`), нет дубликатов `down_revision` (иначе ветвление) и обход от корня обязан посетить все `len(revisions)` узлов (иначе цикл).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Атомарные DDL-транзакции в sqlite3",
                    "content": "Установите `self.conn.isolation_level = None`, открывайте шаг через `BEGIN`, выполняйте непустые команды `sql.split(';')` по одной через `conn.execute(...)` (не `executescript`), обновляйте `alembic_version` и делайте `COMMIT` (или `ROLLBACK` в `except`).",
                },
            ],
        },
    ],
}
