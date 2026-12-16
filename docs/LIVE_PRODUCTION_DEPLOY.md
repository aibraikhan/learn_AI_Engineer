# Боевой деплой NexusAI, живого Telegram-бота и GitHub-портфолио (Production Playbook)

Этот плейбук закрывает разрыв между локальными автотестами тренажёра и **настоящим коммерческим продакшном**: как перевести `NexusAI` на `SQLAlchemy 2.0 Async + Alembic`, задеплоить живого Telegram-бота за автоматическим HTTPS (`Caddy` на VPS или `Fly.io`), настроить трейсинг (`Langfuse` / OpenTelemetry), бэкапы и оформить публичный GitHub-репозиторий так, чтобы он приносил офферы.

> Если вам нужно задеплоить **сам тренажёр AI Engineer Forge** для занятий с рабочего ПК, см. [`DEPLOY.md`](../DEPLOY.md). Если нужна логика мессенджер-агента, `amoCRM`, `Mem0`-памяти, `Multi-Agent Supervisor` и A/B-тюнинга — см. [`docs/AGENT_WORKFLOW_AND_TUNING.md`](./AGENT_WORKFLOW_AND_TUNING.md).

---

## 1. SQLAlchemy 2.0 Async + Alembic в реальном FastAPI

В тренажёре паттерны ORM и миграций разбираются детерминированно офлайн в уроках **`M7-06`** (`Unit of Work` + `SchemaMigrator`), **`M7-07`** (`EXPLAIN` и `N+1`) и **`M7-09`** (`SQLAlchemy 2.0 Async ORM, selectinload и миграции Alembic`). Ниже — точный производственный шаблон для **FastAPI + PostgreSQL 17 (`asyncpg`)**.

### 1.1. Движок, фабрика сессий и FastAPI Dependency (`app/db/session.py`)

```python
from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Единый реестр метаданных для моделей и Alembic autogenerate."""


engine = create_async_engine(
    "postgresql+asyncpg://nexus:strong_password@postgres:5432/nexus_ai",
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,       # автоматически отбрасывает «протухшие» TCP-соединения
    pool_recycle=1800,
)

# КРИТИЧНО для asyncio: expire_on_commit=False предотвращает MissingGreenlet
# при чтении полей ORM-объекта после await session.commit()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
```

### 1.2. Типизированные модели и борьба с `N+1` через `selectinload`

В асинхронной `SQLAlchemy 2.0` **ленивая загрузка (`lazy="select"`) запрещена** — обращение к незагруженной связи бросает `MissingGreenlet`. Для коллекций one-to-many используйте `selectinload`, а не `joinedload`: он делает ровно **2 предсказуемых SQL-запроса** (`SELECT parents` → `SELECT children WHERE parent_id IN (...)`) без декартова размножения строк и без ручного `.unique()`.

```python
from __future__ import annotations

from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship, selectinload

from .session import Base


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    external_chat_id: Mapped[str] = mapped_column(String(128), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="raise",  # жёстко страхует от случайного N+1 в async-коде
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_session_created", "session_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    tokens_used: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    session: Mapped["ChatSession"] = relationship(back_populates="messages")


async def list_tenant_chats_with_messages(
    session: AsyncSession, tenant_id: str, limit: int = 20
) -> list[ChatSession]:
    stmt = (
        select(ChatSession)
        .where(ChatSession.tenant_id == tenant_id)
        .options(selectinload(ChatSession.messages))
        .order_by(ChatSession.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
```

### 1.3. Инициализация и настройка Async Alembic

```bash
# Генерирует migrations/env.py с async_engine_from_config и connection.run_sync()
alembic init -t async migrations

# Генерация ревизии по diff между Base.metadata и реальной БД
alembic revision --autogenerate -m "add_chat_sessions_and_messages"

# Применение миграций в проде (строго как отдельный release-шаг до старта новых подов)
alembic upgrade head
```

В `migrations/env.py` обязательно:
1. Импортируйте **все** модули с ORM-моделями перед строкой `target_metadata = Base.metadata` (иначе `autogenerate` решит, что таблицы удалены, и сгенерирует `op.drop_table`).
2. Подставляйте `DATABASE_URL` из переменной окружения (`config.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])`), а не хардкодьте пароль в `alembic.ini`.
3. В `run_async_migrations()` используйте `poolclass=pool.NullPool` и `await connection.run_sync(do_run_migrations)`.

### 1.4. Чеклист Zero-Downtime миграций (паттерн Expand–Contract)

Никогда не катите `alembic revision --autogenerate` вслепую — при rolling-деплое старая и новая версии FastAPI работают одновременно с одной базой.

| Фаза | Что делаем в миграции и коде | Чего избегаем |
|---|---|---|
| **1. Expand** | Добавляем новую колонку как `NULL` (или с `server_default`), создаём индексы через `CREATE INDEX CONCURRENTLY` (вне транзакции `autocommit_block`). | `ADD COLUMN ... NOT NULL` без дефолта; обычный `CREATE INDEX`, блокирующий запись (`SHARE` lock) на большой таблице. |
| **2. Dual-Write & Backfill** | Новый код пишет в обе колонки; фоновый скрипт заполняет исторические строки батчами по `1 000–5 000` записей с паузами. | Одиночный `UPDATE big_table SET ...` на миллионы строк, создающий bloat и таймауты блокировок. |
| **3. Switch & Validate** | Переводим чтение на новую колонку, добавляем `CHECK (col IS NOT NULL) NOT VALID` → затем `VALIDATE CONSTRAINT` (не блокирует `INSERT`/`UPDATE`). | Прямой `ALTER COLUMN SET NOT NULL` с полным `ACCESS EXCLUSIVE` сканом таблицы под трафиком. |
| **4. Contract** | В **следующем** релизе (когда старые реплики гарантированно выключены) удаляем устаревшую колонку/индекс. | Переименование (`RENAME COLUMN`) или `DROP COLUMN` в том же релизе, что и изменение ORM-модели. |

**Ручное ревью файла миграции перед коммитом:**
- Проверьте, что `autogenerate` не принял переименование колонки за `drop_column` + `add_column` (это уничтожит данные).
- Проверьте `downgrade()` — откат должен быть рабочим или явно поднимать `NotImplementedError` для необратимых миграций.
- Прогоните `alembic upgrade head && alembic downgrade -1 && alembic upgrade head` на тестовой копии БД в CI.

---

## 2. Боевой деплой NexusAI + живого Telegram-бота (VPS с Caddy HTTPS / Fly.io)

### 2.1. Целевая топология в продакшне

```mermaid
flowchart LR
    TG["Telegram Bot API\nHTTPS POST Webhook"]
    Caddy["Caddy 2 Reverse Proxy\nAuto HTTPS (Let's Encrypt) + TLS 1.3"]
    API["FastAPI Webhook & API\nSecret Token + Fast 200 ACK (<200ms)"]
    Redis["Redis 7 (AOF)\nDedup (SET NX) · Streams · Per-Chat Lock"]
    Worker["Async NexusAI Worker\nLangGraph · Mem0 · Hybrid RAG · Tools"]
    PG["PostgreSQL 17 + pgvector\nSQLAlchemy 2.0 · Alembic · Checkpoints"]
    LLM["LLM Providers\nGemini / OpenAI / Local vLLM"]
    Obs["Observability\nLangfuse / OTel · JSON Logs · Prometheus"]

    TG -->|POST /webhooks/telegram| Caddy
    Caddy -->|HTTP internal| API
    API -->|200 OK <200ms| TG
    API -->|SET NX + XADD| Redis
    Redis -->|XREADGROUP| Worker
    Worker <--> PG
    Worker <--> LLM
    Worker -->|sendMessage| TG
    API -.-> Obs
    Worker -.-> Obs
```

### 2.2. Продакшн `docker-compose.nexus.yml` и `Caddyfile` для VPS

Для одного VPS (`2 vCPU / 4 GB RAM`, Ubuntu 24.04, открыты порты `80/tcp` и `443/tcp`, `A`-запись домена `bot.example.com` указывает на IP сервера):

```yaml
# docker-compose.nexus.yml
services:
  caddy:
    image: caddy:2-alpine
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
      - "443:443/udp"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy_data:/data      # ОБЯЗАТЕЛЬНО персистентно: здесь живут TLS-сертификаты Let's Encrypt
      - caddy_config:/config
    depends_on:
      api:
        condition: service_healthy
    networks:
      - nexus_net

  api:
    build:
      context: .
      dockerfile: Dockerfile
    command: ["uvicorn", "nexus_ai.web:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
    restart: unless-stopped
    env_file: .env.prod
    read_only: true
    tmpfs: ["/tmp:rw,nosuid,nodev,size=128m"]
    cap_drop: ["ALL"]
    security_opt: ["no-new-privileges:true"]
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/ready', timeout=3)"]
      interval: 20s
      timeout: 4s
      retries: 3
    networks:
      - nexus_net

  worker:
    build:
      context: .
      dockerfile: Dockerfile
    command: ["python", "-m", "nexus_ai.worker"]
    restart: unless-stopped
    env_file: .env.prod
    read_only: true
    tmpfs: ["/tmp:rw,nosuid,nodev,size=128m"]
    cap_drop: ["ALL"]
    security_opt: ["no-new-privileges:true"]
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - nexus_net

  postgres:
    image: pgvector/pgvector:pg17
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB:-nexus_ai}
    volumes:
      - pg_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB:-nexus_ai}"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - nexus_net

  redis:
    image: redis:7-alpine
    restart: unless-stopped
    command: ["redis-server", "--appendonly", "yes", "--requirepass", "${REDIS_PASSWORD}"]
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD}", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
    networks:
      - nexus_net

volumes:
  caddy_data:
  caddy_config:
  pg_data:
  redis_data:

networks:
  nexus_net:
    driver: bridge
```

Минимальный **`Caddyfile`** с автоматическим HTTPS, безопасными заголовками и поддержкой SSE-стриминга токенов (`flush_interval -1`):

```caddyfile
bot.example.com {
    encode zstd gzip

    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
        -Server
    }

    reverse_proxy api:8000 {
        flush_interval -1
    }
}
```

> **Принцип минимальной поверхности атаки:** `postgres`, `redis`, `api` и `worker` **не публикуют порты наружу** (`ports:` нет). В интернет смотрят только порты `80/443` контейнера `caddy`.

### 2.3. Неблокирующий Telegram Webhook ACK + воркер на Redis Streams

Telegram повторяет доставку апдейта, если не получил `2xx` быстро. Поэтому HTTP-хендлер **никогда не вызывает LLM**: он проверяет `X-Telegram-Bot-Api-Secret-Token` в constant-time, дедуплицирует `update_id` и кладёт событие в `Redis Streams`.

```python
from __future__ import annotations

import hmac
import json
import os
from fastapi import APIRouter, Header, HTTPException, Request, status
from redis.asyncio import Redis

router = APIRouter()
WEBHOOK_SECRET = os.environ["TELEGRAM_WEBHOOK_SECRET"]  # [A-Za-z0-9_-]{32,256}
STREAM_KEY = "nexus:tg:updates"


@router.post("/webhooks/telegram", status_code=status.HTTP_200_OK)
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, bool]:
    if not x_telegram_bot_api_secret_token or not hmac.compare_digest(
        x_telegram_bot_api_secret_token, WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=403, detail="Invalid webhook secret token")

    payload = await request.json()
    update_id = payload.get("update_id")
    if update_id is None:
        raise HTTPException(status_code=400, detail="Missing update_id")

    redis: Redis = request.app.state.redis
    # 1) Идемпотентная дедупликация (at-least-once защита на 24 часа)
    is_new = await redis.set(f"tg:dedup:{update_id}", "1", nx=True, ex=86400)
    if not is_new:
        return {"ok": True}

    # 2) Мгновенная постановка в Redis Stream (воркер заберёт асинхронно)
    await redis.xadd(
        STREAM_KEY,
        {"update_id": str(update_id), "payload": json.dumps(payload, ensure_ascii=False)},
        maxlen=50_000,
        approximate=True,
    )
    return {"ok": True}
```

В воркере (`nexus_ai/worker.py`) используйте Consumer Group (`XGROUP CREATE ... MKSTREAM`, `XREADGROUP`), короткий per-chat lock (`SET lock:chat:{chat_id} ... NX EX 60`), debounce-склейку (как в `M12-07`), `XACK` только после успешного ответа пользователю и перекладку «ядовитых» сообщений в `nexus:tg:dlq` после 3 неудачных попыток.

### 2.4. Регистрация `setWebhook` с `secret_token` и проверка `curl`

Генерируем криптостойкий секрет (разрешённый алфавит Telegram: `A-Z`, `a-z`, `0-9`, `_`, `-`, длина `1–256`):

```bash
export TG_SECRET="$(openssl rand -hex 32)"
export TG_BOT_TOKEN="123456:ABC-DEF..."
export PUBLIC_URL="https://bot.example.com/webhooks/telegram"

# 1. Регистрация webhook с secret_token и ограничением типов апдейтов
curl -sS -X POST "https://api.telegram.org/bot${TG_BOT_TOKEN}/setWebhook" \
  -H "Content-Type: application/json" \
  -d "{
    \"url\": \"${PUBLIC_URL}\",
    \"secret_token\": \"${TG_SECRET}\",
    \"allowed_updates\": [\"message\", \"callback_query\"],
    \"drop_pending_updates\": true
  }" | jq .

# 2. Проверка статуса webhook со стороны Telegram (pending_update_count, last_error_message)
curl -sS "https://api.telegram.org/bot${TG_BOT_TOKEN}/getWebhookInfo" | jq .

# 3. Негативный тест безопасности: запрос без токена обязан вернуть 403
curl -i -X POST "${PUBLIC_URL}" \
  -H "Content-Type: application/json" \
  -d '{"update_id": 1}'

# 4. Позитивный smoke-тест с верным заголовком (ожидаем 200 OK < 200ms)
curl -i -X POST "${PUBLIC_URL}" \
  -H "Content-Type: application/json" \
  -H "X-Telegram-Bot-Api-Secret-Token: ${TG_SECRET}" \
  -d '{"update_id": 999999999, "message": {"chat": {"id": 1}, "text": "/ping"}}'
```

### 2.5. Альтернатива без ручной настройки VPS: Fly.io или Render

| Платформа | Как разворачивается | Важные нюансы продакшна |
|---|---|---|
| **Fly.io** | `fly launch --no-deploy` → `fly volumes create data --region fra --size 1` → `fly secrets set ...` → `fly deploy` (см. [`fly.toml`](../fly.toml)) | **Fly Volumes** — локальный NVMe-диск, привязанный `1:1` к одной машине в регионе; если используете SQLite/Caddy `/data`, держите `count = 1`. Для масштабирования `api` + `worker` вынесите БД в Managed Postgres и Upstash Redis, а миграции запускайте в `release_command = "alembic upgrade head"` в `fly.toml`. |
| **Render.com** | Blueprint-деплой по [`render.yaml`](../render.yaml) (Web Service + Background Worker + Managed PostgreSQL + Key Value / Redis) | Автоматический TLS, превью-деплои из PR и `preDeployCommand: alembic upgrade head`. На бесплатном плане инстансы «засыпают», поэтому для живого Telegram webhook нужен минимум `Starter`-план (иначе первые вебхуки будут получать таймаут). |

---

## 3. Наблюдаемость, CI/CD и эксплуатация

### 3.1. CI/CD Gate (GitHub Actions)

В этом репозитории уже работает строгий Security & Curriculum Gate — [`.github/workflows/ci-security.yml`](../.github/workflows/ci-security.yml) (прогоняет `FORGE_SANDBOX_STRICT=1 pytest backend/tests`, `tsc --noEmit`, сборку Vite без `.map` и сборку multi-stage Docker-образа). Для боевого репозитория `NexusAI` добавьте поверх него два обязательных шага перед деплоем:
1. **Migration Smoke Gate:** запуск временного `pgvector/pgvector:pg17` service container → `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`.
2. **Offline AI Eval Gate (`M12-10`):** прогон Golden Dialog Dataset на детерминированных моках/реплеях с проверкой порогов `tool_accuracy`, `slot_f1`, `handoff_recall` — падение любой safety-метрики блокирует merge в `main`.

### 3.2. Структурные JSON-логи (`X-Request-ID`) + Langfuse / OpenTelemetry

1. **HTTP-корреляция (`X-Request-ID`):** каждый входящий запрос получает безопасный `request_id` (референс-реализация — [`backend/app/core/logging.py`](../backend/app/core/logging.py)), который пишется в JSON-лог (`ts`, `level`, `request_id`, `method`, `path`, `status`, `latency_ms`, `actor_id`) и пробрасывается в payload Redis Stream и трейс воркера.
2. **LLM-трейсинг через Langfuse + OpenTelemetry:**
   - Современный Python SDK **Langfuse** работает поверх OpenTelemetry. Декорируйте граф/шаги агента через `@observe(name="nexus-agent-turn")` и пробрасывайте `user_id` / `session_id` (`chat_id`), чтобы видеть дерево спанов (`retriever → reranker → llm → tool → guardrail`), стоимость токенов и TTFT.
   - По умолчанию Langfuse отфильтровывает «шумные» инфраструктурные HTTP-спаны FastAPI, оставляя `gen_ai.*` и SDK-спаны; при необходимости их сквозного отображения настройте `should_export_span` или отправку через стандартный OTLP-эндпоинт:
     ```bash
     export OTEL_EXPORTER_OTLP_ENDPOINT="https://cloud.langfuse.com/api/public/otel"
     export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic <base64(pk:sk)>"
     ```
   - **Жёсткое правило PII:** прогоняйте вход/выход через `redact_pii` (`M12-04`) **до** отправки текста в облачный трейсинг.

### 3.3. Health / Readiness пробы и Prometheus-метрики

Разделяйте **Liveness** и **Readiness** (референс — [`backend/app/routers/health.py`](../backend/app/routers/health.py)):
- `GET /api/health` (**Liveness**): быстрый ответ `{"status": "ok"}` без походов в БД. Если падает — оркестратор перезапускает контейнер.
- `GET /api/ready` (**Readiness**): проверяет `SELECT 1` в PostgreSQL, `PING` в Redis и применённые миграции (`alembic_version`); при ошибке отдаёт `503 Service Unavailable`, чтобы балансировщик временно снял инстанс с трафика без цикличных рестартов.
- **Минимальный набор метрик Prometheus (`/metrics`, закрыт от публичного интернета на уровне Caddy):**
  - `http_request_duration_seconds_bucket` (p50/p95/p99 по маршрутам),
  - `nexus_redis_stream_pending_messages` (глубина очереди воркера — главный алерт при деградации LLM),
  - `nexus_llm_requests_total{provider,model,status}` (рост `429/503` и срабатывания fallback),
  - `nexus_llm_tokens_total{type="input|cached|output"}` и расчётная стоимость в USD,
  - `nexus_guardrail_blocks_total{reason="prompt_injection|pii|approval_required"}`.

### 3.4. Бэкапы и Disaster Recovery (`pg_dump` + HMAC-бэкап Forge)

Бэкап, который ни разу не проверяли восстановлением, — это иллюзия. Минимальный регламент для VPS:

```bash
# Ежедневный cron (03:15 UTC): сжатый custom-дамп PostgreSQL + загрузка в S3/R2
docker compose -f docker-compose.nexus.yml exec -T postgres \
  pg_dump -U "$POSTGRES_USER" -d "${POSTGRES_DB:-nexus_ai}" --format=custom --compress=9 \
  > "/var/backups/nexus_$(date +%F).dump"

# Регулярный Restore Drill (раз в месяц на тестовом контейнере)
pg_restore --clean --if-exists -U "$POSTGRES_USER" -d nexus_restore_test \
  "/var/backups/nexus_2026-12-16.dump"
```

- **Для самого тренажёра AI Engineer Forge:** используйте встроенный **HMAC-SHA256 подписанный бэкап прогресса** (кнопка **«Защита» → «Скачать бэкап»**). Он переносит прогресс, тетрадь и FSRS без утечки API-ключей и требует одинакового `FORGE_SECRET_KEY` на исходном и целевом сервере (см. [`DEPLOY.md`](../DEPLOY.md)).
- Зафиксируйте целевые **RPO / RTO** (например, для пет-прода/малого SaaS: `RPO <= 24h`, `RTO <= 30 min`) и ротацию секретов (`TELEGRAM_WEBHOOK_SECRET`, ключи БД и LLM).

---

## 4. Чеклист GitHub-портфолио, которое приносит офферы

Большинство портфолио-проектов выглядят одинаково: *«сделал RAG-бота на LangChain, вот 500 строк кода и `pip install -r requirements.txt`»*. Нанимающие тимлиды и техлиды проводят на вашем `README.md` **60–90 секунд** — за это время репозиторий должен доказать инженерную зрелость.

Используйте этот чеклист при публикации итогового `NexusAI` на GitHub:

- [ ] **1. Архитектурная схема (Mermaid) + 2–3 коротких ADR:** покажите потоки данных (`Webhook → Redis → Worker → pgvector/PostgreSQL → LLM → Observability`) и объясните компромиссы (*почему Hybrid RAG + RRF, почему MCP или прямой REST, почему Redis Streams вместо синхронного вебхука*).
- [ ] **2. Живое демо, которое можно потрогать за 10 секунд:** ссылка на работающего Telegram-бота (`@your_nexus_demo_bot` с rate-limit на пользователя) **и** 45–60-секундный GIF/видео с реальным сценарием (цитаты из PDF/таблиц, вызов инструмента, HITL-подтверждение, отказ на prompt injection).
- [ ] **3. Воспроизводимая таблица Eval Benchmark (`Before → After Tuning`):** докажите, что вы управляете качеством по метрикам, а не «на глаз»:

| Итерация | `context_recall` | `tool_accuracy` | `slot_f1` | `handoff_recall` | `p95_latency` | `cost / 100 dialogs` |
|---|---:|---:|---:|---:|---:|---:|
| `v0.1` Naive Dense RAG + Single Prompt | `0.68` | `0.79` | `0.74` | `0.81` | `4.9 s` | `$1.85` |
| `v0.2` Hybrid RRF + Reranker + Table Chunking | `0.89` | `0.86` | `0.83` | `0.88` | `3.8 s` | `$1.42` |
| `v0.3` + Prompt Caching + Mem0 + Code Guardrails | **`0.94`** | **`0.95`** | **`0.92`** | **`0.98`** | **`2.4 s`** | **`$0.64`** |

*(Подставьте собственные реальные замеры на вашем Golden Dataset из `50–200` диалогов и приложите команду `pytest` / скрипт eval-прогона в репозитории.)*

- [ ] **4. Unit-экономика токенов и задержек:** покажите расчёт стоимости 1 000 диалогов, долю кэш-хитов Prompt Caching (`M10-06`), распределение маршрутизации (`cheap model` vs `frontier` / `vLLM`) и порог перехода к `Classical ML` (`M14-06`).
- [ ] **5. Сводка Security & Red-Team аудита:** укажите, какие угрозы OWASP API / OWASP LLM закрыты кодом (constant-time проверка webhook, `RBAC`/`ABAC`, `redact_pii`, `ToolCapabilityGuard`, `non-root` Docker) и приведите `ASR` (Attack Success Rate) до и после защит (`M15`).
- [ ] **6. Безупречная инженерная гигиена репозитория:**
  - чистый `pyproject.toml`, `alembic/` миграции, `docker-compose.yml` и `.env.example` без единого закоммиченного ключа;
  - зелёный бейдж GitHub Actions CI, где все тесты (unit + API + offline AI evals) проходят **одной командой без платных API-ключей** (см. [`ADR-0004`](./ADR/0004-offline-deterministic-ai-testing.md)).

---

## Официальная документация (проверенные первоисточники)

- **SQLAlchemy 2.0 AsyncIO (`create_async_engine`, `async_sessionmaker`):** https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- **SQLAlchemy 2.0 Relationship Loading (`selectinload` vs `joinedload`):** https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html
- **Alembic Asyncio Cookbook (`alembic init -t async`):** https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic
- **Alembic Autogenerate:** https://alembic.sqlalchemy.org/en/latest/autogenerate.html
- **Telegram Bot API (`setWebhook` и `secret_token`):** https://core.telegram.org/bots/api#setwebhook
- **Caddy Automatic HTTPS:** https://caddyserver.com/docs/automatic-https
- **Caddy `reverse_proxy` Directive:** https://caddyserver.com/docs/caddyfile/directives/reverse_proxy
- **Fly.io Persistent Volumes:** https://fly.io/docs/volumes/overview/
- **Render Blueprint Spec (`render.yaml`):** https://render.com/docs/blueprint-spec
- **Langfuse OpenTelemetry Integration:** https://langfuse.com/docs/opentelemetry
