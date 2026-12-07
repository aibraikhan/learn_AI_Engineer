from __future__ import annotations

MODULE: dict = {
    "id": "m5-sql-postgres",
    "order": 5,
    "code": "M5",
    "title": "SQL, Аналитика & PostgreSQL Repository",
    "subtitle": "JOIN/GROUP BY, CTE, оконные функции, защита от SQL Injection и транзакции для AI-биллинга",
    "grade_unlocked": "L5: SQL & Data Engineer",
    "skills": [
        "Multi-table JOIN & HAVING",
        "CTE (WITH) & CASE WHEN Analytics",
        "Window Functions (ROW_NUMBER, LAG, Running Sum)",
        "Subqueries & Duplicate Detection",
        "Parameterized Repository & Transactions",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m5",
        "title": "NexusAI Stage 3: Chat & Token Billing Repository",
        "workspace_dir": "student_workspace/nexus_ai/stage_3_db",
        "xp_reward": 300,
        "description_markdown": """## Босс-проект M5 (Stage 3 NexusAI): Хранилище чатов и биллинга токенов NexusAI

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
            "id": "m5-l1-joins-grouping",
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
                "note_number": "M5-01",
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
            "id": "m5-l2-cte-conditional-agg",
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
                "note_number": "M5-02",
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
            "id": "m5-l3-window-functions",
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
                "note_number": "M5-03",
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
            "id": "m5-l4-subqueries-duplicates",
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
                "note_number": "M5-04",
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
            "id": "m5-l5-repository-pattern",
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
                "note_number": "M5-05",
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
    ],
}
