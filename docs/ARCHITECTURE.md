# Архитектура платформы AI Engineer Forge (AS-IS → Production TO-BE)

Этот документ фиксирует фактическую архитектуру **AI Engineer Forge** и целевой коммерческий Blueprint для Фазы 2 и Фазы 3. Он служит сразу двум целям: (1) контракт для безопасного рефакторинга платформы без потери данных и (2) живой эталон **System Design** для обучения Python Backend / AI Engineer.

---

## 1. Честная карта текущего состояния (`AS-IS`)

На момент окончания Фазы 1 платформа полностью работоспособна для локального и single-owner облачного использования (`15` модулей `M1–M15`, `90` уроков, `15` Boss-проектов, OWASP Top 10:2025 + Chain-of-Custody), но имеет **5 осознанных архитектурных ограничений**:

| Узел | Факт (`AS-IS`) | Ограничение в коммерческом проде |
|---|---|---|
| API-слой | [`backend/app/main.py`](../backend/app/main.py) — монолит на ~1096 строк | Сложно тестировать домены изолированно и подключать RBAC-зависимости |
| База данных | [`backend/app/db.py`](../backend/app/db.py) — `sqlite3`, `profile (id = 1)`, `CREATE TABLE IF NOT EXISTS` | Нет версионированных миграций, нет multi-user изоляции по `user_id` |
| Аутентификация | [`backend/app/services/security.py`](../backend/app/services/security.py) — один `FORGE_OWNER_PASSWORD` | Нельзя выдать доступ ментору, автору уроков или гостю без передачи полного контроля |
| Песочница | [`backend/app/services/runner.py`](../backend/app/services/runner.py) — синхронный `subprocess` + AST + `setrlimit` | Блокирует HTTP-воркер при нагрузке; Python AST-фильтр недостаточен против враждебного multi-tenant кода |
| Фронтенд | [`frontend/src/components/PracticeStudio.tsx`](../frontend/src/components/PracticeStudio.tsx) — ~1363 строки | Высокая связность редактора, тестов, подсказок, тетради и AI Playground |

---

## 2. Целевая системная архитектура (`TO-BE` · C4 Container)

```mermaid
flowchart LR
    Client["Web SPA (React + Monaco)\nPaper & Graphite UI"]
    Edge["Reverse Proxy / TLS\nNginx · Caddy · Fly Edge"]
    API["FastAPI Application\ncore / routers / schemas / services / repositories"]
    Auth["RBAC / ABAC Policy Engine\nPermissions + Cohort Scope"]
    Queue["Bounded Execution Queue\nasyncio.Semaphore (dev) / Redis Queue (prod)"]
    Sandbox["SandboxExecutor\nLocalSubprocess (dev) | Docker non-root (prod)"]
    DB["Relational DB\nSQLite (local) -> PostgreSQL 17 + pgvector (prod)"]
    AI["AI Gateway\nMock | Gemini AI Studio | vLLM / GGUF"]
    Audit["HMAC-SHA256 Audit Chain\nChain-of-Custody"]

    Client -->|HTTPS + HttpOnly Cookie + CSRF| Edge
    Edge --> API
    API --> Auth
    API --> DB
    API --> Audit
    API --> Queue
    Queue --> Sandbox
    API -->|SSRF-checked outbound| AI
```

---

## 3. Слоистая структура Backend (`backend/app/`)

Рефакторинг Фазы 2 раскладывает монолитный `main.py` по стандартным слоям продакшн-сервиса на FastAPI (без лишних фреймворков и магических метаклассов):

```text
backend/app/
├── core/
│   ├── config.py          # Pydantic-конфиг (Settings), валидация env, маскирование секретов
│   ├── logging.py         # Структурные JSON-логи + X-Request-ID
│   ├── deps.py            # FastAPI Depends: current_actor, require_permission(), db_session
│   └── errors.py          # Единый JSON-формат ошибок (code, message, request_id)
├── db/
│   ├── engine.py          # Контекстный менеджер транзакций + пул (SQLite -> PostgreSQL)
│   ├── migrator.py        # Версионированный раннер миграций (schema_migrations)
│   └── migrations/
│       ├── 0001_initial_single_user.sql
│       ├── 0002_users_rbac_cohorts.sql
│       └── 0003_multi_user_progress_backfill.sql
├── repositories/          # Чистый SQL / параметризованные запросы (без HTTP и бизнес-правил)
│   ├── users_repo.py
│   ├── progress_repo.py
│   ├── audit_repo.py
│   └── ai_settings_repo.py
├── schemas/               # Pydantic v2 DTO (Request / Response контракты)
├── services/              # Бизнес-логика (без импорта fastapi.Request)
│   ├── auth_service.py
│   ├── rbac_service.py    # Permission + ABAC evaluation
│   ├── sandbox/
│   │   ├── base.py        # Protocol SandboxExecutor
│   │   ├── local.py       # Существующий subprocess + setrlimit + AST
│   │   └── docker.py      # Изолированный контейнер (--network=none --read-only --cap-drop=ALL)
│   ├── gamification.py
│   ├── error_explainer.py
│   ├── ai_gateway.py
│   ├── audit.py
│   └── boss_verifier.py
├── routers/               # Тонкие FastAPI APIRouter по доменам
│   ├── health.py
│   ├── auth.py
│   ├── roadmap.py
│   ├── lessons.py
│   ├── notebook.py
│   ├── reviews.py
│   ├── boss.py
│   ├── ai.py
│   └── security.py
└── main.py                # Только фабрика create_app(), lifespan, middleware и подключение роутеров (~120 строк)
```

### Принцип зависимостей (Dependency Rule)
* `routers/` вызывает `services/` и валидирует вход/выход через `schemas/`.
* `services/` вызывает `repositories/` и внешние адаптеры (`SandboxExecutor`, `AIGateway`).
* `repositories/` не знает ни про FastAPI, ни про HTTP-статусы; все запросы строго параметризованы.
* Бизнес-решения (`RBAC`, начисление XP, FSRS, разбор ошибок) тестируются обычными unit-тестами без поднятия HTTP-сервера.

---

## 4. Целевая схема БД (ERD) и стратегия миграций

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : assigned
    roles ||--o{ role_permissions : grants
    permissions ||--o{ role_permissions : included
    users ||--o{ active_sessions : owns
    users ||--o{ cohort_members : belongs
    cohorts ||--o{ cohort_members : contains
    users ||--o{ user_lesson_progress : tracks
    users ||--o{ user_notebook_entries : logs
    users ||--o{ user_reviews : schedules
    users ||--o{ user_boss_progress : completes
    users ||--|| user_ai_settings : configures
    users ||--o{ audit_chain : acts_in

    users {
        text id PK
        text email UK
        text display_name
        text password_hash
        text password_salt
        boolean is_active
        text created_at
    }
    roles {
        text id PK
        text slug UK
        text description
    }
    permissions {
        text id PK
        text code UK
        text description
    }
    cohorts {
        text id PK
        text name
        text mentor_user_id FK
    }
    user_lesson_progress {
        text user_id PK
        text lesson_id PK
        text status
        text saved_code
        int attempts
        int best_xp
        text unlocked_hint_levels
        boolean solution_unlocked
        boolean clean_slate_required
    }
    audit_chain {
        int seq PK
        text timestamp
        text actor_user_id FK
        text actor_role
        text event_type
        text target_id
        text payload_sha256
        text prev_hash
        text entry_hmac
    }
```

### Правила безопасных миграций (Expand → Backfill → Contract)
1. **Никаких деструктивных миграций поверх существующего `progress.db`:** миграция `0002` создаёт новые таблицы и дефолтного пользователя `local-owner` (роль `admin` + `student`), а `0003` переносит текущие строки `profile`, `lesson_progress`, `notebook_entries`, `reviews`, `boss_progress`, `ai_settings` под `user_id = 'local-owner'` внутри одной транзакции.
2. **Таблица `schema_migrations(version TEXT PRIMARY KEY, applied_at TEXT NOT NULL, checksum TEXT NOT NULL)`** гарантирует идемпотентный старт и мгновенно выявляет расхождение схемы.
3. **Готовность к PostgreSQL 17:** все запросы придерживаются стандартного SQL (без SQLite-специфичных трюков в репозиториях), даты хранятся в UTC ISO-8601 (`TIMESTAMPTZ` в PostgreSQL), JSON-поля совместимы с `JSONB`.

---

## 5. Изоляция выполнения кода (`SandboxExecutor`)

Чтобы `POST /api/lessons/{id}/run` и `POST /api/boss/{id}/verify` масштабировались безопасно:
1. **Единый протокол `SandboxExecutor.run_pytest(...)`:**
   * **`LocalSubprocessExecutor` (dev / single-owner):** текущий проверенный движок (`TemporaryDirectory`, scrubbed env, `setrlimit`, `FORGE_SANDBOX_STRICT=1` AST-проверка, `SIGKILL` процесс-группы по таймауту), переведённый на `asyncio.to_thread` + ограниченный `asyncio.Semaphore(MAX_CONCURRENT_RUNS)` с быстрым `503 Retry-After`, чтобы тяжёлые запуски не замораживали event loop.
   * **`DockerSandboxExecutor` (multi-user prod):** эфемерный контейнер на каждый запуск (`--network=none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=64m`, `--cap-drop=ALL`, `--pids-limit=64`, `--memory=256m`, `--cpus=0.5`, `--user 1001:1001`). Подробный разбор границ доверия — в [`ADR/0003-sandbox-execution-boundary.md`](./ADR/0003-sandbox-execution-boundary.md).

---

## 6. Модульная декомпозиция Frontend (`PracticeStudio`)

В Фазе 2 [`PracticeStudio.tsx`](../frontend/src/components/PracticeStudio.tsx) (1363 строки) разбивается без смены визуальной системы **Paper & Graphite** на 5 сфокусированных компонентов:
* `LessonTheoryPane.tsx` — теория 20/80, разобранный пример, документация, задание, вкладки тетради и собеседования.
* `CodeEditorPane.tsx` — обёртка Monaco Editor (режим Pure Brain, режим собеседования, автосохранение черновика, горячая клавиша `Cmd/Ctrl+Enter`).
* `TestResultsPane.tsx` — карточки «Разбор ошибки на русском», таблица SQL-вывода и список pytest-кейсов.
* `HintsAndSolutionPane.tsx` — 3-уровневые подсказки с пересчётом XP, разблокировка эталона и режим «Чистый лист».
* `AiPlaygroundPane.tsx` — песочница для `M10–M15` (`Mock / Gemini / GGUF`).

---

## 7. Наблюдаемость и целевые SLO

* **Корреляция запросов:** каждый HTTP-запрос получает `X-Request-ID` (или прокидывает валидный клиентский UUID) и логируется одной JSON-строкой (`ts`, `level`, `request_id`, `method`, `path`, `status`, `latency_ms`, `actor_id`) без утечки паролей, cookie и API-ключей.
* **Healthchecks:** `GET /api/health` (liveness — процесс жив) и `GET /api/ready` (readiness — БД открыта, миграции применены, `curriculum` загружен без ошибок).
* **SLO (целевые ориентиры для прода):**
  * Доступность read-эндпоинтов (`/api/roadmap`, `/api/lessons/*`): `>= 99.5%`, `p95 < 150ms`.
  * Запуск Python-урока в песочнице: `p95 < 2.5s`, жёсткий cap `8s`.
  * Валидация цепочки `audit_chain`: `100%` целостность (`broken_at_seq = null`).
