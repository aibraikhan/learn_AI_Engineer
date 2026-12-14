from __future__ import annotations

MODULE: dict = {
    "id": "m9-docker-infra",
    "order": 9,
    "code": "M9",
    "tier": "middle",
    "title": "Docker, Очереди (Kafka/Streams), Redis & Kubernetes",
    "subtitle": "Multi-stage Dockerfile, топология Compose, секрет-маскирующие конфиги, Rate Limiter, TTL+LRU Cache, Consumer Groups + DLQ и Kubernetes Probes",
    "grade_unlocked": "L5: Middle: Infra, Queues & K8s",
    "skills": [
        "Multi-stage Dockerfile & Layer Caching",
        "Docker Compose Healthchecks & Topological Order",
        "Typed Config & Secret Masking",
        "Sliding-Window Rate Limiter (Redis ZSET Algorithm)",
        "TTL + LRU Semantic Cache",
        "Event Broker Consumer Groups & Dead-Letter Queue (DLQ)",
        "Kubernetes Deployment Probes & Resource Budgets",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m9",
        "title": "NexusAI Stage 5: Production Infra, Config, Limiter & Cache",
        "workspace_dir": "student_workspace/nexus_ai/stage_5_docker",
        "xp_reward": 300,
        "description_markdown": """## Босс-проект M9 (Stage 5 NexusAI): Продакшн-инфраструктура NexusAI

Подготовь инфраструктурный слой для **NexusAI** в `student_workspace/nexus_ai/stage_5_docker/`:

1. **`config.py`** — класс `NexusConfig(BaseModel)` и функция `load_config(env: Mapping[str, str]) -> NexusConfig`:
   - Обязательные поля: `database_url` (начинается с `postgresql://` или `sqlite://`), `redis_url` (`redis://`), `api_secret` (длина >= 16), `environment` (`"dev" | "staging" | "prod"`, default `"dev"`).
   - `repr(cfg)`, `str(cfg)` и `cfg.safe_dict()` обязаны маскировать `api_secret` и пароль в `database_url` строкой `***REDACTED***`.

2. **`rate_limiter.py`** — два класса с инъекцией времени `clock_fn`:
   - `SlidingWindowLimiter(max_requests: int, window_seconds: float, clock_fn=time.monotonic)` с методом `allow(key: str) -> dict` (`{"allowed": bool, "remaining": int, "retry_after": float}`).
   - `TTLCache(max_size: int, default_ttl: float, clock_fn=time.monotonic)` с методами `get(key)`, `set(key, value, ttl=None)`, `stats() -> dict` (`hits`, `misses`, `size`, `hit_rate`).

3. **`Dockerfile`** — реальный multi-stage образ:
   - Минимум два этапа (`FROM python:3.12-slim AS builder` и runtime-этап с pinned-тегом, **без `:latest`**).
   - `COPY requirements.txt` идёт **строго раньше** `COPY .`.
   - Запускается под **non-root `USER`** (например, `USER appuser`).

4. **`docker-compose.yml`** — реальный Compose-стек:
   - Сервис `db` с образом `pgvector/pgvector:pg17` и `healthcheck`.
   - Сервис `redis` с образом `redis:7-alpine` и `healthcheck`.
   - Сервис `api` с `depends_on` на `db` и `redis` с `condition: service_healthy`.
""",
        "deliverables": ["config.py", "rate_limiter.py", "Dockerfile", "docker-compose.yml"],
        "notebook_blueprint": (
            "Нарисуй 2-слойную архитектуру контейнера (builder stage -> slim runtime stage под non-root USER) "
            "и рядом схему Compose-старта: pgvector(healthy) + redis(healthy) -> api(rate_limiter + cache)."
        ),
        "test_code": r"""from pathlib import Path
import re
import pytest
import config
import rate_limiter


def _workspace_dir() -> Path:
    return Path(config.__file__).resolve().parent


def test_config_validation_and_secret_masking():
    with pytest.raises(Exception):
        config.load_config({"DATABASE_URL": "postgresql://u:p@db:5432/app"})

    cfg = config.load_config(
        {
            "DATABASE_URL": "postgresql://nexus:supersecretpass@db:5432/nexus",
            "REDIS_URL": "redis://redis:6379/0",
            "API_SECRET": "my-ultra-secret-token-2027",
            "ENVIRONMENT": "prod",
        }
    )
    assert cfg.environment == "prod"
    assert "my-ultra-secret-token-2027" not in repr(cfg)
    assert "my-ultra-secret-token-2027" not in str(cfg)
    assert "supersecretpass" not in repr(cfg)
    dumped = cfg.safe_dict()
    assert dumped["api_secret"] == "***REDACTED***"
    assert "supersecretpass" not in dumped["database_url"]


def test_sliding_window_and_ttl_cache():
    now = [100.0]
    limiter = rate_limiter.SlidingWindowLimiter(2, 10.0, clock_fn=lambda: now[0])
    assert limiter.allow("u1")["allowed"] is True
    assert limiter.allow("u1")["allowed"] is True
    denied = limiter.allow("u1")
    assert denied["allowed"] is False
    assert denied["retry_after"] == pytest.approx(10.0)

    now[0] = 110.1
    assert limiter.allow("u1")["allowed"] is True

    cache = rate_limiter.TTLCache(max_size=2, default_ttl=5.0, clock_fn=lambda: now[0])
    cache.set("k1", "v1")
    cache.set("k2", "v2")
    assert cache.get("k1") == "v1"  # k1 becomes MRU; k2 is LRU
    cache.set("k3", "v3")          # evicts k2
    assert cache.get("k2") is None
    assert cache.get("k1") == "v1"
    now[0] += 6.0
    assert cache.get("k1") is None


def test_dockerfile_production_best_practices():
    text = (_workspace_dir() / "Dockerfile").read_text(encoding="utf-8")
    from_lines = [ln.strip() for ln in text.splitlines() if ln.strip().upper().startswith("FROM ")]
    assert len(from_lines) >= 2, "Must be multi-stage Dockerfile"
    assert any(" AS builder" in ln or " as builder" in ln for ln in from_lines)
    for ln in from_lines:
        img = ln.split()[1]
        assert ":" in img and not img.endswith(":latest"), f"Unpinned or :latest image: {img}"

    req_pos = text.find("requirements.txt")
    copy_all_match = re.search(r"^COPY\s+\.\s+", text, flags=re.MULTILINE)
    assert req_pos != -1 and copy_all_match is not None
    assert req_pos < copy_all_match.start(), "COPY requirements.txt must precede COPY ."

    user_lines = [ln.strip() for ln in text.splitlines() if ln.strip().upper().startswith("USER ")]
    assert user_lines, "Dockerfile must specify non-root USER"
    assert user_lines[-1].split()[1].lower() not in {"root", "0"}


def test_docker_compose_topology():
    compose_text = (_workspace_dir() / "docker-compose.yml").read_text(encoding="utf-8")
    assert "pgvector/pgvector:pg17" in compose_text
    assert "redis:" in compose_text
    assert compose_text.count("healthcheck:") >= 2
    assert "service_healthy" in compose_text
""",
    },
    "lessons": [
        {
            "id": "m9-l1-dockerfile-multistage",
            "order": 1,
            "title": "Multi-stage Dockerfile: кэширование слоёв и Non-Root User",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 15,
            "difficulty": "intermediate",
            "theory_markdown": """### Продакшн-Dockerfile без лишних гигабайтов и root-прав

Наивный `Dockerfile` (`FROM python:latest`, `COPY . .`, запуск от `root`) приводит к трём катастрофам:
1. **Размер и утечка build-инструментов:** в runtime-образе не нужны `gcc`, `build-essential` и кэш `pip`. **Multi-stage build** (`FROM python:3.12-slim AS builder` -> копируем только `.venv` / wheels во второй `FROM python:3.12-slim`) уменьшает образ в 2–4 раза.
2. **Сломанный Build Cache:** если написать `COPY . .` до `COPY requirements.txt`, то любая правка в коде заставит Docker переустанавливать все библиотеки заново! Правильно: сначала `COPY requirements.txt .` + `RUN pip install ...`, и только потом `COPY . .`.
3. **Безопасность:** всегда указывай точный тег образа (никогда `:latest`), не храни секреты в `ENV`, и переключайся на непривилегированного пользователя **`USER appuser`**.
""",
            "worked_example_markdown": """### Мини-пример: разбор плохих и хороших строк Dockerfile

Представим, что в `audit_dockerfile(df)` передали такой файл:

```dockerfile
FROM python:latest
ENV SECRET=my-token
COPY . .
COPY requirements.txt .
```

**Пошаговая проверка аудитором:**
1. Строк `FROM` всего 1 (и нет `AS builder`) → добавляем `"NO_MULTISTAGE"`.
2. Образ `python:latest` оканчивается на `:latest` → добавляем `"UNPINNED_TAG"`.
3. `COPY . .` стоит на индексе `2`, а `COPY requirements.txt .` на индексе `3` (`copy_all_idx < req_idx`) → кэш слоёв сломан → `"BAD_CACHE_ORDER"`.
4. Нет ни одной директивы `USER ...` → контейнер стартует от `root` → `"ROOT_USER"`.
5. `ENV SECRET=my-token` содержит захардкоженный секрет → `"HARDCODED_SECRET"`.

Итог: `["NO_MULTISTAGE", "UNPINNED_TAG", "BAD_CACHE_ORDER", "ROOT_USER", "HARDCODED_SECRET"]`.

А в правильном шаблоне из `generate_production_dockerfile(...)` сначала идёт `FROM python:3.12-slim AS builder` + `COPY requirements.txt .`, затем чистый `FROM python:3.12-slim` + `COPY --from=builder /opt/venv /opt/venv` + `COPY . .` + `USER appuser` — аудит возвращает `[]`.
""",
            "official_docs": {
                "title": "Docker Docs: Multi-stage builds & Best Practices",
                "url": "https://docs.docker.com/build/building/multi-stage/",
                "signature": "FROM python:3.12-slim AS builder ... FROM python:3.12-slim",
                "ru_explanation": "Каждый FROM начинает новый чистый этап сборки. Команда COPY --from=builder переносит только собранные артефакты (например, /opt/venv), отбрасывая компиляторы и временные файлы.",
            },
            "notebook_prompt": {
                "note_number": "M9-01",
                "title": "Порядок слоёв Docker-кэша и Multi-stage",
                "what_to_draw": "Нарисуй 2 колонки: слева Stage 1 (builder: python:3.12-slim -> COPY requirements.txt -> pip install), справа Stage 2 (runtime: COPY --from=builder -> COPY . . -> USER appuser -> CMD).",
                "why_it_matters": "Правильный порядок слоёв ускоряет CI/CD деплой с 5 минут до 10 секунд, а non-root USER закрывает побег из контейнера на хост.",
            },
            "interview_trap": {
                "question": "Почему `RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*` пишут в одну команду `RUN`, а не в три отдельные?",
                "ideal_answer": "Каждый `RUN` создаёт неизменяемый слой (layer) в файловой системе образа. Если удалить кэш в следующем `RUN`, он исчезнет только в верхнем слое, но останется внутри предыдущего слоя и продолжит занимать место на диске.",
            },
            "task_markdown": """Напиши аудитор и генератор продакшн-`Dockerfile` в `solution.py`:

1. `audit_dockerfile(content: str) -> list[str]` — возвращает список кодов нарушений (пустой список, если всё идеально). Проверяй по порядку:
   - `"NO_MULTISTAGE"`: меньше 2 директив `FROM` или отсутствует `AS builder` (регистронезависимо).
   - `"UNPINNED_TAG"`: в любой строке `FROM <image> ...` у `<image>` отсутствует `:` или тег равен `:latest`.
   - `"BAD_CACHE_ORDER"`: `COPY .` встречается раньше `COPY requirements.txt` (или `requirements.txt` вообще не копируется до `COPY .`).
   - `"ROOT_USER"`: отсутствует директива `USER ...` или последний `USER` задан как `root` или `0`.
   - `"HARDCODED_SECRET"`: любая строка `ENV ...` содержит `SECRET=`, `API_KEY=` или `PASSWORD=` с непустым значением.

2. `generate_production_dockerfile(app_module: str = "app.main:app", port: int = 8000, python_tag: str = "3.12-slim") -> str`:
   - Генерирует валидный multi-stage `Dockerfile` с `FROM python:{python_tag} AS builder`, виртуальным окружением `/opt/venv`, `COPY requirements.txt`, установкой зависимостей, вторым этапом `FROM python:{python_tag}`, `COPY --from=builder /opt/venv /opt/venv`, `COPY . .`, созданием/переключением на `USER appuser` и `CMD ["uvicorn", app_module, "--host", "0.0.0.0", "--port", str(port)]`.
   - Сгенерированный файл обязан проходить `audit_dockerfile(...) == []`!
""",
            "starter_code": """from __future__ import annotations

import re


def audit_dockerfile(content: str) -> list[str]:
    # Шаг 1: Отфильтруй пустые строки и комментарии (#)
    # Шаг 2: Проверь по порядку NO_MULTISTAGE, UNPINNED_TAG, BAD_CACHE_ORDER, ROOT_USER, HARDCODED_SECRET
    raise NotImplementedError


def generate_production_dockerfile(
    app_module: str = "app.main:app",
    port: int = 8000,
    python_tag: str = "3.12-slim",
) -> str:
    # Шаг 1: Собери stage builder (FROM python:{python_tag} AS builder, venv /opt/venv, COPY requirements.txt, pip install)
    # Шаг 2: Собери runtime stage (FROM python:{python_tag}, useradd appuser, COPY --from=builder, COPY . ., USER appuser, CMD uvicorn)
    raise NotImplementedError
""",
            "reference_solution": r"""from __future__ import annotations

import re


def audit_dockerfile(content: str) -> list[str]:
    violations: list[str] = []
    lines = [ln.strip() for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("#")]

    from_lines = [ln for ln in lines if ln.upper().startswith("FROM ")]
    if len(from_lines) < 2 or not any(re.search(r"\bAS\s+builder\b", ln, re.IGNORECASE) for ln in from_lines):
        violations.append("NO_MULTISTAGE")

    for ln in from_lines:
        parts = ln.split()
        if len(parts) < 2:
            violations.append("UNPINNED_TAG")
            break
        image = parts[1]
        if ":" not in image or image.lower().endswith(":latest"):
            violations.append("UNPINNED_TAG")
            break

    req_idx = next(
        (i for i, ln in enumerate(lines) if ln.upper().startswith("COPY ") and "requirements.txt" in ln),
        None,
    )
    copy_all_idx = next(
        (i for i, ln in enumerate(lines) if re.match(r"^COPY\s+\.\s+", ln, re.IGNORECASE)),
        None,
    )
    if req_idx is None or (copy_all_idx is not None and copy_all_idx < req_idx):
        violations.append("BAD_CACHE_ORDER")

    user_lines = [ln for ln in lines if ln.upper().startswith("USER ")]
    if not user_lines or user_lines[-1].split()[1].lower() in {"root", "0"}:
        violations.append("ROOT_USER")

    for ln in lines:
        if ln.upper().startswith("ENV ") and re.search(r"\b(SECRET|API_KEY|PASSWORD)\s*=\s*\S+", ln, re.IGNORECASE):
            violations.append("HARDCODED_SECRET")
            break

    return violations


def generate_production_dockerfile(
    app_module: str = "app.main:app",
    port: int = 8000,
    python_tag: str = "3.12-slim",
) -> str:
    return (
        f"FROM python:{python_tag} AS builder\n"
        "WORKDIR /build\n"
        "RUN python -m venv /opt/venv\n"
        "ENV PATH=\"/opt/venv/bin:$PATH\"\n"
        "COPY requirements.txt .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n\n"
        f"FROM python:{python_tag}\n"
        "WORKDIR /app\n"
        "RUN useradd --create-home --shell /bin/bash appuser\n"
        "COPY --from=builder /opt/venv /opt/venv\n"
        "ENV PATH=\"/opt/venv/bin:$PATH\"\n"
        "COPY . .\n"
        "USER appuser\n"
        f"EXPOSE {port}\n"
        f"CMD [\"uvicorn\", \"{app_module}\", \"--host\", \"0.0.0.0\", \"--port\", \"{port}\"]\n"
    )
""",
            "test_code": """from solution import audit_dockerfile, generate_production_dockerfile


def test_generated_dockerfile_has_zero_violations():
    df = generate_production_dockerfile("nexus.main:app", port=8080, python_tag="3.12-slim")
    assert audit_dockerfile(df) == []
    assert "nexus.main:app" in df
    assert "8080" in df


def test_audit_catches_all_antipatterns():
    bad_df = '''
    FROM python:latest
    ENV API_KEY=sk-live-123456
    COPY . .
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    USER root
    CMD ["python", "app.py"]
    '''
    issues = audit_dockerfile(bad_df)
    assert set(issues) == {
        "NO_MULTISTAGE",
        "UNPINNED_TAG",
        "BAD_CACHE_ORDER",
        "ROOT_USER",
        "HARDCODED_SECRET",
    }


def test_audit_detects_missing_user_and_missing_tag():
    df = '''
    FROM python AS builder
    COPY requirements.txt .
    FROM python:3.12-slim
    COPY . .
    '''
    issues = audit_dockerfile(df)
    assert "UNPINNED_TAG" in issues
    assert "ROOT_USER" in issues
    assert "NO_MULTISTAGE" not in issues


def test_audit_accepts_non_root_after_root_setup():
    df = '''
    FROM python:3.12-slim AS builder
    COPY requirements.txt .
    FROM python:3.12-slim
    USER root
    RUN echo "setup"
    COPY . .
    USER appuser
    CMD ["uvicorn", "app:app"]
    '''
    assert audit_dockerfile(df) == []
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Игнорируй комментарии и пустые строки",
                    "content": "Сначала отфильтруй строки: `[ln.strip() for ln in content.splitlines() if ln.strip() and not ln.strip().startswith('#')]`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Проверка порядка COPY",
                    "content": "Найди индекс первого `COPY ... requirements.txt` и первого `COPY . `. Если `requirements.txt` нет или `copy_all_idx < req_idx`, добавь `'BAD_CACHE_ORDER'`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Последний USER определяет права контейнера",
                    "content": "Проверяй `user_lines[-1].split()[1].lower() in {'root', '0'}` — в runtime-этапе финальный `USER` не должен быть root.",
                },
            ],
        },
        {
            "id": "m9-l2-compose-topology",
            "order": 2,
            "title": "Docker Compose: pgvector, Redis, Healthchecks и граф зависимостей",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": """### Оркестрация локального и продакшн-стека в Compose

Просто написать `depends_on: [db, redis]` в `docker-compose.yml` **недостаточно**! Docker будет считать контейнер запущенным в ту же миллисекунду, как стартовал процесс, даже если PostgreSQL ещё поднимает WAL и не принимает подключения — и твой FastAPI упадет с `ConnectionRefusedError`.

Решение:
1. Каждый инфраструктурный сервис (`db` на `pgvector/pgvector:pg17` и `redis`) обязан иметь **`healthcheck`** (`pg_isready` / `redis-cli ping`).
2. Сервис `api` задаёт `depends_on: {db: {condition: service_healthy}, redis: {condition: service_healthy}}`.
3. База данных хранит данные в **named volume** (например, `pgdata:/var/lib/postgresql/data`), иначе при `docker compose down` сотрутся все векторные индексы.
4. Граф `depends_on` обязан быть **ацикличным (DAG)** — его порядок запуска вычисляется **топологической сортировкой**.
""",
            "worked_example_markdown": """### Мини-пример: алгоритм Кана для порядка запуска сервисов

Пусть в `compose["services"]` описаны 3 валидных сервиса:
- `db` (`depends_on` нет) → входящая степень `indegree["db"] = 0`
- `redis` (`depends_on` нет) → `indegree["redis"] = 0`
- `api` (`depends_on: {"db": {"condition": "service_healthy"}, "redis": {"condition": "service_healthy"}}`) → `indegree["api"] = 2`

**Трассировка топологической сортировки (алгоритм Кана + `heapq`):**
1. В куче лежат все узлы с `indegree == 0`: `["db", "redis"]`.
2. Достаём лексикографически минимальный `"db"` → `order = ["db"]`. У зависимого `"api"` уменьшаем `indegree["api"]` с `2` до `1` (ещё ждёт `redis`!).
3. Достаём `"redis"` → `order = ["db", "redis"]`. У `"api"` `indegree["api"]` падает с `1` до `0` → кладём `"api"` в кучу.
4. Достаём `"api"` → `order = ["db", "redis", "api"]`.
5. `len(order) == 3 == len(services)` → циклов нет!

Если же в `db` ошибочно дописать `depends_on: ["api"]`, то у обоих `indegree >= 1`, куча опустеет при `order = []`, `len(order) != len(services)` → функция зафиксирует ошибку цикла (`"cycle"`) и вернёт `startup_order = []`.
""",
            "official_docs": {
                "title": "Docker Compose Docs: depends_on with service_healthy",
                "url": "https://docs.docker.com/compose/how-tos/startup-order/",
                "signature": "depends_on:\n  db:\n    condition: service_healthy",
                "ru_explanation": "condition: service_healthy заставляет Compose дождаться статуса healthy от healthcheck целевого контейнера перед стартом зависимого сервиса.",
            },
            "notebook_prompt": {
                "note_number": "M9-02",
                "title": "Топология Compose и condition: service_healthy",
                "what_to_draw": "Нарисуй DAG: [pgvector:pg17 + healthcheck + volume] -->(service_healthy) [api] <--(service_healthy) [redis + healthcheck].",
                "why_it_matters": "Именно эта схема (PostgreSQL + pgvector + Redis + FastAPI) является базовым стеком большинства AI-сервисов в продакшне.",
            },
            "interview_trap": {
                "question": "В чём разница между `docker compose down` и `docker compose down -v` для сервиса с `pgvector`?",
                "ideal_answer": "`docker compose down` останавливает и удаляет контейнеры и сети, но **сохраняет** именованные volumes с данными БД. Флаг `-v` (`--volumes`) удаляет и volumes, полностью стирая таблицы и эмбеддинги.",
            },
            "task_markdown": """Реализуй валидатор и топологический резолвер Compose-конфигурации в `solution.py`:

`validate_compose_topology(compose: dict) -> dict` принимает словарь вида `{"services": {...}, "volumes": {...}}` и возвращает:
`{"valid": bool, "errors": list[str], "startup_order": list[str]}`

Правила валидации (добавляй понятные строки в `errors`):
1. В `compose.get("services", {})` обязаны присутствовать сервисы `"api"`, `"db"`, `"redis"`.
2. Сервис `"db"` обязан:
   - иметь `image`, начинающийся с `"pgvector/pgvector:"` и не заканчивающийся на `":latest"`,
   - иметь блок `"healthcheck"`,
   - иметь непустой список `"volumes"`.
3. Сервис `"redis"` обязан иметь pinned `image` (не `:latest`) и блок `"healthcheck"`.
4. Сервис `"api"` обязан иметь `"depends_on"` как `dict`, где для `"db"` и `"redis"` задано `{"condition": "service_healthy"}`.
5. Проверь граф `depends_on` (учитывай как `list[str]`, так и `dict[str, dict]`) на циклы и несуществующие зависимости:
   - если есть цикл -> добавь ошибку (содержащую слово `"cycle"`) и верни `startup_order = []`.
   - если граф ацикличный -> построй **топологическую сортировку** (алгоритм Кана с лексикографическим порядком при равных входящих степенях, чтобы результат был детерминированным: зависимости идут раньше зависимых сервисов!).
6. `valid` равно `len(errors) == 0`.
""",
            "starter_code": """from __future__ import annotations

import heapq


def validate_compose_topology(compose: dict) -> dict:
    # Шаг 1: Проверь наличие сервисов "api", "db", "redis" в compose.get("services", {})
    # Шаг 2: Проверь правила для db (pgvector:<tag>, healthcheck, volumes), redis (pinned tag, healthcheck) и api (dict depends_on с service_healthy)
    # Шаг 3: Построй граф зависимостей (поддерживая list и dict в depends_on) и выполни топологическую сортировку (алгоритм Кана + heapq)
    # Шаг 4: Если есть цикл (len(order) != len(services)), добавь ошибку со словом "cycle" и верни startup_order = []
    raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import heapq


def _extract_deps(service_cfg: dict) -> list[str]:
    raw = service_cfg.get("depends_on")
    if isinstance(raw, list):
        return [str(x) for x in raw]
    if isinstance(raw, dict):
        return [str(k) for k in raw.keys()]
    return []


def _topo_sort(services: dict[str, dict]) -> tuple[list[str], bool]:
    indegree: dict[str, int] = {name: 0 for name in services}
    dependents: dict[str, list[str]] = {name: [] for name in services}

    for name, cfg in services.items():
        for dep in _extract_deps(cfg):
            if dep in services:
                dependents[dep].append(name)
                indegree[name] += 1

    heap = [name for name, deg in indegree.items() if deg == 0]
    heapq.heapify(heap)
    order: list[str] = []

    while heap:
        curr = heapq.heappop(heap)
        order.append(curr)
        for nxt in dependents[curr]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(heap, nxt)

    has_cycle = len(order) != len(services)
    return ([] if has_cycle else order), has_cycle


def validate_compose_topology(compose: dict) -> dict:
    errors: list[str] = []
    services = compose.get("services") or {}

    for required in ("api", "db", "redis"):
        if required not in services:
            errors.append(f"Missing required service: {required}")

    db = services.get("db")
    if isinstance(db, dict):
        img = str(db.get("image", ""))
        if not img.startswith("pgvector/pgvector:") or img.endswith(":latest"):
            errors.append("Service 'db' must use pinned pgvector/pgvector:<tag> image")
        if not db.get("healthcheck"):
            errors.append("Service 'db' must define a healthcheck")
        if not db.get("volumes"):
            errors.append("Service 'db' must define persistent volumes")

    redis = services.get("redis")
    if isinstance(redis, dict):
        r_img = str(redis.get("image", ""))
        if ":" not in r_img or r_img.endswith(":latest"):
            errors.append("Service 'redis' must use a pinned image tag")
        if not redis.get("healthcheck"):
            errors.append("Service 'redis' must define a healthcheck")

    api = services.get("api")
    if isinstance(api, dict):
        deps = api.get("depends_on")
        if not isinstance(deps, dict):
            errors.append("Service 'api' must use dict depends_on with service_healthy")
        else:
            for target in ("db", "redis"):
                cond = deps.get(target, {}).get("condition") if isinstance(deps.get(target), dict) else None
                if cond != "service_healthy":
                    errors.append(f"Service 'api' must wait for '{target}' condition: service_healthy")

    for name, cfg in services.items():
        if isinstance(cfg, dict):
            for dep in _extract_deps(cfg):
                if dep not in services:
                    errors.append(f"Service '{name}' depends on unknown service '{dep}'")

    order, has_cycle = _topo_sort(services)
    if has_cycle:
        errors.append("Dependency cycle detected in services graph")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "startup_order": order,
    }
""",
            "test_code": """from solution import validate_compose_topology


def _valid_compose() -> dict:
    return {
        "services": {
            "db": {
                "image": "pgvector/pgvector:pg17",
                "healthcheck": {"test": ["CMD-SHELL", "pg_isready"]},
                "volumes": ["pgdata:/var/lib/postgresql/data"],
            },
            "redis": {
                "image": "redis:7-alpine",
                "healthcheck": {"test": ["CMD", "redis-cli", "ping"]},
            },
            "api": {
                "build": ".",
                "depends_on": {
                    "db": {"condition": "service_healthy"},
                    "redis": {"condition": "service_healthy"},
                },
            },
        },
        "volumes": {"pgdata": {}},
    }


def test_valid_compose_passes_and_sorts_topologically():
    res = validate_compose_topology(_valid_compose())
    assert res["valid"] is True
    assert res["errors"] == []
    order = res["startup_order"]
    assert order.index("db") < order.index("api")
    assert order.index("redis") < order.index("api")


def test_missing_healthcheck_and_service_healthy_caught():
    bad = _valid_compose()
    del bad["services"]["db"]["healthcheck"]
    bad["services"]["api"]["depends_on"] = ["db", "redis"]
    res = validate_compose_topology(bad)
    assert res["valid"] is False
    assert len(res["errors"]) >= 2


def test_wrong_db_image_and_missing_volumes():
    bad = _valid_compose()
    bad["services"]["db"]["image"] = "postgres:latest"
    bad["services"]["db"]["volumes"] = []
    res = validate_compose_topology(bad)
    assert res["valid"] is False
    assert any("pgvector" in e for e in res["errors"])
    assert any("volumes" in e for e in res["errors"])


def test_cycle_detection_returns_empty_order():
    bad = _valid_compose()
    bad["services"]["db"]["depends_on"] = {"api": {"condition": "service_healthy"}}
    res = validate_compose_topology(bad)
    assert res["valid"] is False
    assert res["startup_order"] == []
    assert any("cycle" in e.lower() for e in res["errors"])
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Два формата depends_on",
                    "content": "В Compose `depends_on` бывает и списком `['db']`, и словарём `{'db': {'condition': 'service_healthy'}}`. Напиши хелпер `_extract_deps`, понимающий оба формата.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Алгоритм Кана для топологической сортировки",
                    "content": "Посчитай входящие степени `indegree[service]`. Начинай с сервисов с `indegree == 0` (через `heapq` для стабильного порядка). Если в конце `len(order) != len(services)` — в графе цикл!",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Проверка image и healthcheck",
                    "content": "Проверь `img.startswith('pgvector/pgvector:') and not img.endswith(':latest')`, наличие `healthcheck`, непустой `volumes` у `db`, и `condition == 'service_healthy'` у `api`.",
                },
            ],
        },
        {
            "id": "m9-l3-typed-config",
            "order": 3,
            "title": "Typed Config Management & Secret Masking в Pydantic",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 15,
            "difficulty": "intermediate",
            "theory_markdown": """### Fail-Fast Configs & Никаких секретов в логах

В 12-Factor App вся конфигурация приходит из переменных окружения (`env`). Главные две ошибки продакшна:
1. **Ленивое падение:** сервис стартует без `API_SECRET`, работает 3 часа, и падает только при первом запросе пользователя. Вместо этого используют **Fail-Fast валидацию на старте** через Pydantic (`BaseModel` / `pydantic-settings`).
2. **Утечка секретов в Sentry/логи:** при ошибке запуска или логировании `logger.info(f"Loaded {settings}")` стандартный `__repr__` выведет `API_SECRET` и пароль из `DATABASE_URL` открытым текстом!

Правильный конфиг маскирует чувствительные поля в `__repr__`, `__str__` и методе `safe_dump()`.
""",
            "worked_example_markdown": """### Мини-пример: Fail-Fast загрузка и маскирование секретов

На вход `load_settings(env)` приходит словарь окружения:
```python
env = {
    "DATABASE_URL": "postgresql://ai:SuperPass99@db:5432/nexus",
    "REDIS_URL": "redis://cache:6379/0",
    "API_SECRET": "0123456789abcdef",
    "MAX_CONCURRENCY": "32",
}
```
**Пошаговая трассировка:**
1. `load_settings` собирает только присутствующие ключи (`DATABASE_URL` → `database_url`, ...), передаёт в `AppSettings(**payload)`.
   - Если `API_SECRET` забыли или он короче 16 символов → Pydantic сразу падает с `ValidationError` на старте приложения (**fail-fast**).
   - Строка `"32"` автоматически приводится Pydantic к `int(32)`.
2. В памяти приложения `cfg.api_secret` по-прежнему хранит `"0123456789abcdef"` (чтобы подписывать токены!).
3. Но при вызове `cfg.safe_dump()`, `repr(cfg)` или `str(cfg)`:
   - `api_secret` заменяется на `"***REDACTED***"`;
   - пароль между `://user:` и `@` в URL заменяется на `"***REDACTED***"` → `"postgresql://ai:***REDACTED***@db:5432/nexus"`.
   - Имя пользователя и хост остаются видны для отладки подключения, а секреты никогда не попадут в логи!
""",
            "official_docs": {
                "title": "Pydantic Docs: Secret Types & Settings Management",
                "url": "https://docs.pydantic.dev/latest/concepts/types/#secret-types",
                "signature": "class AppSettings(BaseModel): api_secret: str = Field(..., min_length=16, repr=False)",
                "ru_explanation": "Pydantic валидирует типы и диапазоны при инициализации. Переопределение __repr__ / __str__ или использование SecretStr защищает секреты от случайного попадания в traceback и stdout.",
            },
            "notebook_prompt": {
                "note_number": "M9-03",
                "title": "Fail-Fast Env Loader + Redacted Repr",
                "what_to_draw": "Нарисуй схему старта: OS ENV dict -> AppSettings.validate() -> [Ошибка? Crash на 0-й секунде!] / [OK -> __repr__ скрывает пароль в URL и api_secret].",
                "why_it_matters": "Пароль в DATABASE_URL (postgresql://user:PASS@host/db) регулярно утекает в логи CI/CD, если его не маскировать при выводе настроек.",
            },
            "interview_trap": {
                "question": "Почему для конфигов продакшн-сервиса `os.getenv('API_SECRET', 'default')` считается антипаттерном?",
                "ideal_answer": "Тихий дефолт для секрета маскирует ошибку деплоя: сервис запустится в продакшне со слабым известным ключом `'default'`, позволяя любому подделать JWT/HMAC-подпись.",
            },
            "task_markdown": """Реализуй типобезопасный загрузчик конфигурации с маскированием секретов в `solution.py`:

1. Класс `AppSettings(BaseModel)`:
   - `database_url: str` — обязан начинаться с `"postgresql://"` или `"sqlite://"` (`@field_validator`).
   - `redis_url: str` — обязан начинаться с `"redis://"`.
   - `api_secret: str = Field(..., min_length=16)` — строка длиной не менее 16 символов.
   - `environment: Literal["dev", "staging", "prod"] = "dev"`.
   - `max_concurrency: int = Field(default=16, ge=1, le=256)`.
   - Метод `safe_dump(self) -> dict`: возвращает словарь всех полей, где:
     - `api_secret` заменён на `"***REDACTED***"`,
     - если в `database_url` или `redis_url` есть пароль (`scheme://user:password@host...`), пароль заменён на `***REDACTED***`.
   - Переопредели `__repr__(self)` и `__str__(self)` так, чтобы они использовали `safe_dump()` и никогда не содержали реальный `api_secret` или пароль из URL!

2. Функция `load_settings(env: Mapping[str, str]) -> AppSettings`:
   - Маппит ключи `DATABASE_URL`, `REDIS_URL`, `API_SECRET`, `ENVIRONMENT` (optional), `MAX_CONCURRENCY` (optional) в `AppSettings`.
   - При отсутствии обязательных ключей или невалидных значениях выбрасывает `ValidationError` / `ValueError`.
""",
            "starter_code": """from __future__ import annotations

import re
from typing import Literal, Mapping
from pydantic import BaseModel, Field, field_validator


class AppSettings(BaseModel):
    database_url: str
    redis_url: str
    api_secret: str = Field(..., min_length=16)
    environment: Literal["dev", "staging", "prod"] = "dev"
    max_concurrency: int = Field(default=16, ge=1, le=256)

    # Шаг 1: Добавь @field_validator для database_url (postgresql:// или sqlite://) и redis_url (redis://)

    def safe_dump(self) -> dict:
        # Шаг 2: Замаскируй пароль в URL и замени api_secret на "***REDACTED***"
        raise NotImplementedError

    # Шаг 3: Переопредели __repr__ и __str__, используя только self.safe_dump()


def load_settings(env: Mapping[str, str]) -> AppSettings:
    # Шаг 4: Собери payload только из присутствующих ключей ENV и верни AppSettings(**payload)
    raise NotImplementedError
""",
            "reference_solution": r"""from __future__ import annotations

import re
from typing import Literal, Mapping
from pydantic import BaseModel, Field, field_validator


def _mask_url_password(url: str) -> str:
    return re.sub(r"(://[^:/@]+:)([^@]+)(@)", r"\1***REDACTED***\3", url)


class AppSettings(BaseModel):
    database_url: str
    redis_url: str
    api_secret: str = Field(..., min_length=16)
    environment: Literal["dev", "staging", "prod"] = "dev"
    max_concurrency: int = Field(default=16, ge=1, le=256)

    @field_validator("database_url")
    @classmethod
    def check_db_url(cls, value: str) -> str:
        if not value.startswith(("postgresql://", "sqlite://")):
            raise ValueError("database_url must start with postgresql:// or sqlite://")
        return value

    @field_validator("redis_url")
    @classmethod
    def check_redis_url(cls, value: str) -> str:
        if not value.startswith("redis://"):
            raise ValueError("redis_url must start with redis://")
        return value

    def safe_dump(self) -> dict:
        return {
            "database_url": _mask_url_password(self.database_url),
            "redis_url": _mask_url_password(self.redis_url),
            "api_secret": "***REDACTED***",
            "environment": self.environment,
            "max_concurrency": self.max_concurrency,
        }

    def __repr__(self) -> str:
        fields = ", ".join(f"{k}={v!r}" for k, v in self.safe_dump().items())
        return f"AppSettings({fields})"

    def __str__(self) -> str:
        return self.__repr__()


def load_settings(env: Mapping[str, str]) -> AppSettings:
    payload: dict = {}
    if "DATABASE_URL" in env:
        payload["database_url"] = env["DATABASE_URL"]
    if "REDIS_URL" in env:
        payload["redis_url"] = env["REDIS_URL"]
    if "API_SECRET" in env:
        payload["api_secret"] = env["API_SECRET"]
    if "ENVIRONMENT" in env:
        payload["environment"] = env["ENVIRONMENT"]
    if "MAX_CONCURRENCY" in env:
        payload["max_concurrency"] = env["MAX_CONCURRENCY"]
    return AppSettings(**payload)
""",
            "test_code": """import pytest
from pydantic import ValidationError
from solution import AppSettings, load_settings


def test_load_settings_valid_and_masks_secrets():
    cfg = load_settings(
        {
            "DATABASE_URL": "postgresql://ai_user:TopSecretPass99@pg:5432/nexus",
            "REDIS_URL": "redis://:redisSecret@redis:6379/0",
            "API_SECRET": "0123456789abcdef_secret",
            "ENVIRONMENT": "prod",
            "MAX_CONCURRENCY": "32",
        }
    )
    assert cfg.environment == "prod"
    assert cfg.max_concurrency == 32
    assert cfg.api_secret == "0123456789abcdef_secret"

    safe = cfg.safe_dump()
    assert safe["api_secret"] == "***REDACTED***"
    assert "TopSecretPass99" not in safe["database_url"]
    assert "0123456789abcdef_secret" not in repr(cfg)
    assert "0123456789abcdef_secret" not in str(cfg)
    assert "TopSecretPass99" not in repr(cfg)


def test_missing_required_env_raises_validation_error():
    with pytest.raises(ValidationError):
        load_settings({"DATABASE_URL": "sqlite:///local.db"})


def test_invalid_urls_and_short_secret_rejected():
    with pytest.raises(ValidationError):
        load_settings(
            {
                "DATABASE_URL": "mysql://localhost/db",
                "REDIS_URL": "redis://localhost:6379",
                "API_SECRET": "0123456789abcdef",
            }
        )
    with pytest.raises(ValidationError):
        load_settings(
            {
                "DATABASE_URL": "sqlite:///a.db",
                "REDIS_URL": "redis://localhost:6379",
                "API_SECRET": "too-short",
            }
        )


def test_invalid_concurrency_range_and_defaults():
    cfg = load_settings(
        {
            "DATABASE_URL": "sqlite:///a.db",
            "REDIS_URL": "redis://localhost:6379",
            "API_SECRET": "0123456789abcdef",
        }
    )
    assert cfg.environment == "dev"
    assert cfg.max_concurrency == 16

    with pytest.raises(ValidationError):
        AppSettings(
            database_url="sqlite:///a.db",
            redis_url="redis://localhost:6379",
            api_secret="0123456789abcdef",
            max_concurrency=0,
        )
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Маскирование пароля в URL",
                    "content": "Регулярка `re.sub(r'(://[^:/@]+:)([^@]+)(@)', r'\\1***REDACTED***\\3', url)` аккуратно прячет пароль, оставляя схему, пользователя и хост видимыми для отладки.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Переопределение __repr__ и __str__",
                    "content": "В `AppSettings` определи `__repr__` и `__str__`, формируя строку только из `self.safe_dump()`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Не подставляй пустые дефолты в load_settings",
                    "content": "Передавай в `AppSettings(**payload)` только ключи, которые реально есть в `env`, тогда Pydantic сам выбросит `ValidationError` при отсутствии обязательных полей.",
                },
            ],
        },
        {
            "id": "m9-l4-sliding-window-limiter",
            "order": 4,
            "title": "Sliding-Window Rate Limiter (алгоритм Redis ZSET)",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 18,
            "difficulty": "advanced",
            "theory_markdown": """### Защита LLM-бэкенда от спама: Fixed Window vs Sliding Window

Каждый запрос к LLM стоит денег. Наивный **Fixed Window** (счётчик по минутам `12:00`, `12:01`) имеет дыру на границе минут: клиент может сделать `N` запросов в `12:00:59` и ещё `N` в `12:01:01`, пробив лимит вдвое!

**Sliding Window Log** (в Redis реализуется через `ZSET`: `ZREMRANGEBYSCORE` + `ZCARD` + `ZADD` + `EXPIRE`) решает это идеально:
1. При обращении по `key` в момент `now` удаляем все метки времени `ts <= now - window_seconds`.
2. Если `len(timestamps) >= max_requests`:
   - Запрос **отклонён** (`allowed=False`), его метку **НЕ добавляем** в лог (иначе спамящий клиент продлевал бы себе блокировку вечно!).
   - `retry_after_seconds = max(0.0, timestamps[0] + window_seconds - now)`.
3. Иначе добавляем `now` в лог и возвращаем `allowed=True`, `remaining = max_requests - len(timestamps)`.
""",
            "worked_example_markdown": """### Мини-пример: трассировка скользящего окна (лимит 2 запроса за 10 сек)

Создаём `lim = SlidingWindowLimiter(max_requests=2, window_seconds=10.0, clock_fn=...)` и отслеживаем ключ `"u1"`:

| Время `now` | Порог `cutoff = now - 10` | Очистка слева (`ts <= cutoff`) | Состояние `deque` до проверки | Решение и ответ |
| :--- | :--- | :--- | :--- | :--- |
| `100.0` | `90.0` | — | `[]` (len=0 < 2) | **Запись `100.0`** → `allowed=True, remaining=1, retry_after=0.0` |
| `104.0` | `94.0` | `100.0 > 94.0` (остаётся) | `[100.0]` (len=1 < 2) | **Запись `104.0`** → `allowed=True, remaining=0, retry_after=0.0` |
| `106.0` | `96.0` | ничего не ушло | `[100.0, 104.0]` (len=2 >= 2) | **НЕ записываем `106.0`!** `retry_after = 100.0 + 10.0 - 106.0 = 4.0` → `allowed=False` |
| `110.0` | `100.0` | `100.0 <= 100.0` → **`popleft()`!** | `[104.0]` (len=1 < 2) | **Запись `110.0`** → `allowed=True, remaining=0, retry_after=0.0` |

> **Почему `deque` и почему отказ не пишется в лог:** метки времени идут по возрастанию, поэтому протухшие всегда лежат слева (`popleft()` за `O(1)`). Если бы отклонённый запрос на `t=106.0` записали в лог, окно оставалось бы забитым дольше положенного.
""",
            "official_docs": {
                "title": "Redis Docs: Sorted Sets (ZSET) & Rate Limiting Pattern",
                "url": "https://redis.io/glossary/rate-limiting/",
                "signature": "ZREMRANGEBYSCORE key -inf (now - window) -> ZCARD key -> ZADD key now member",
                "ru_explanation": "В продакшне эти 3 команды оборачиваются в Lua-скрипт в Redis для атомарности, а сама математика Sliding Window идентична очереди/отсортированному логу меток времени.",
            },
            "notebook_prompt": {
                "note_number": "M9-04",
                "title": "Sliding Window Log (ZREMRANGEBYSCORE + ZCARD + ZADD)",
                "what_to_draw": "Нарисуй временную ось со скользящим окном `[now - W, now]`, точки-запросы внутри и выбывшие слева точки (`ts <= now - W`).",
                "why_it_matters": "Ограничение RPS и RPM (requests per minute) на API-шлюзе защищает от 429 у провайдера LLM и от истощения бюджета за минуту.",
            },
            "interview_trap": {
                "question": "Зачем в Redis Sliding Window используют Lua-скрипт вместо трёх отдельных вызовов `ZREMRANGEBYSCORE`, `ZCARD`, `ZADD` из Python?",
                "ideal_answer": "Из-за гонки (race condition) при конкурентных запросах: два воркера могут одновременно увидеть `ZCARD = 9` (при лимите 10) и оба выполнить `ZADD`, пропустив 11 запросов. Lua-скрипт в Redis выполняется атомарно как одна операция.",
            },
            "task_markdown": """Реализуй детерминированный `SlidingWindowLimiter` в `solution.py`:

1. `__init__(self, max_requests: int, window_seconds: float, clock_fn: Callable[[], float] = time.monotonic)`:
   - Проверь `max_requests >= 1` и `window_seconds > 0` (иначе `ValueError`).
2. `allow(self, key: str) -> dict`:
   - Получи текущее время `now = float(self.clock_fn())`.
   - Удали из окна для `key` все события, у которых `ts <= now - self.window_seconds`.
   - Если текущее число событий `>= self.max_requests`:
     - НЕ записывай `now` в окно!
     - Вычисли `retry_after = max(0.0, oldest_ts + self.window_seconds - now)`.
     - Верни `{"allowed": False, "remaining": 0, "retry_after_seconds": round(retry_after, 6), "limit": self.max_requests}`.
   - Иначе:
     - Запиши `now` в окно для `key`.
     - Верни `{"allowed": True, "remaining": self.max_requests - len(window), "retry_after_seconds": 0.0, "limit": self.max_requests}`.
""",
            "starter_code": """from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable


class SlidingWindowLimiter:
    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        # Шаг 1: Проверь max_requests >= 1 и window_seconds > 0 (иначе ValueError)
        # Шаг 2: Сохрани параметры и создай словарь окон defaultdict(deque)
        raise NotImplementedError

    def allow(self, key: str) -> dict:
        # Шаг 1: Получи now = float(self.clock_fn()) и cutoff = now - self.window_seconds
        # Шаг 2: Удали из deque все старые метки window[0] <= cutoff через popleft()
        # Шаг 3: Если len(window) >= max_requests -> верни allowed=False и retry_after_seconds без добавления now;
        #        иначе добавь now в window и верни allowed=True и remaining
        raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable


class SlidingWindowLimiter:
    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_requests < 1 or window_seconds <= 0:
            raise ValueError("max_requests must be >= 1 and window_seconds > 0")
        self.max_requests = max_requests
        self.window_seconds = float(window_seconds)
        self.clock_fn = clock_fn
        self._windows: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> dict:
        now = float(self.clock_fn())
        window = self._windows[key]
        cutoff = now - self.window_seconds

        while window and window[0] <= cutoff:
            window.popleft()

        if len(window) >= self.max_requests:
            retry_after = max(0.0, window[0] + self.window_seconds - now)
            return {
                "allowed": False,
                "remaining": 0,
                "retry_after_seconds": round(retry_after, 6),
                "limit": self.max_requests,
            }

        window.append(now)
        return {
            "allowed": True,
            "remaining": self.max_requests - len(window),
            "retry_after_seconds": 0.0,
            "limit": self.max_requests,
        }
""",
            "test_code": """import pytest
from solution import SlidingWindowLimiter


def test_allows_up_to_limit_and_calculates_remaining():
    now = [100.0]
    lim = SlidingWindowLimiter(3, 10.0, clock_fn=lambda: now[0])

    r1 = lim.allow("user-1")
    assert r1 == {"allowed": True, "remaining": 2, "retry_after_seconds": 0.0, "limit": 3}
    now[0] = 102.0
    r2 = lim.allow("user-1")
    assert r2["allowed"] is True and r2["remaining"] == 1
    now[0] = 104.0
    r3 = lim.allow("user-1")
    assert r3["allowed"] is True and r3["remaining"] == 0

    now[0] = 105.0
    r4 = lim.allow("user-1")
    assert r4["allowed"] is False
    assert r4["remaining"] == 0
    assert r4["retry_after_seconds"] == pytest.approx(5.0)


def test_sliding_window_expires_oldest_request():
    now = [10.0]
    lim = SlidingWindowLimiter(2, 5.0, clock_fn=lambda: now[0])
    assert lim.allow("k")["allowed"] is True
    now[0] = 13.0
    assert lim.allow("k")["allowed"] is True
    assert lim.allow("k")["allowed"] is False

    # Exactly at 10.0 + 5.0 = 15.0, the first request (10.0) has expired (<= cutoff)
    now[0] = 15.0
    assert lim.allow("k")["allowed"] is True


def test_keys_are_isolated():
    now = [0.0]
    lim = SlidingWindowLimiter(1, 10.0, clock_fn=lambda: now[0])
    assert lim.allow("alice")["allowed"] is True
    assert lim.allow("alice")["allowed"] is False
    assert lim.allow("bob")["allowed"] is True


def test_invalid_constructor_args():
    with pytest.raises(ValueError):
        SlidingWindowLimiter(0, 10.0)
    with pytest.raises(ValueError):
        SlidingWindowLimiter(5, 0.0)
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "collections.deque для скользящего окна",
                    "content": "Храни метки времени в `deque[float]` по ключу. Так как `now` растёт монотонно, самые старые события всегда слева (`window[0]`) и удаляются за O(1) через `window.popleft()`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Условие выбывания <= cutoff",
                    "content": "Вычисляй `cutoff = now - self.window_seconds` и удаляй, пока `window[0] <= cutoff`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Не добавляй отклонённый запрос",
                    "content": "Если `len(window) >= self.max_requests`, возвращай `allowed: False` и `window[0] + self.window_seconds - now` без `window.append(now)`.",
                },
            ],
        },
        {
            "id": "m9-l5-ttl-lru-cache",
            "order": 5,
            "title": "TTL + LRU Semantic Cache с метриками Hit Rate",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": """### Экономия до 40% бюджета LLM: TTL + LRU Cache

Частые повторяющиеся запросы пользователей не нужно каждый раз гонять через LLM или платный Embedding API — их кешируют в памяти или Redis с двумя механизмами вытеснения:
1. **TTL (Time-To-Live):** запись протухает через `default_ttl` секунд, чтобы ответы не устаревали навсегда.
2. **LRU (Least Recently Used):** при достижении лимита `max_size` вытесняется запись, к которой **дольше всего не обращались**. В Python для этого идеально подходит `collections.OrderedDict`:
   - `move_to_end(key)` за **O(1)** помечает ключ как «только что использованный» (MRU).
   - `popitem(last=False)` за **O(1)** удаляет самый старый ключ (LRU).
3. Перед вытеснением живого LRU-ключа полезно сначала очистить уже протухшие записи (`purge_expired()`).
""",
            "worked_example_markdown": """### Мини-пример: порядок ключей в OrderedDict при TTL + LRU

Пусть `cache = TTLCache(max_size=2, default_ttl=5.0)`:

1. **`t = 0.0`: `cache.set("A", 1)`** → `OrderedDict: [("A", (1, exp=5.0))]`
2. **`t = 1.0`: `cache.set("B", 2)`** → `[("A", (1, 5.0)), ("B", (2, 6.0))]` (`"A"` — самый давний LRU слева, `"B"` — свежий MRU справа).
3. **`t = 2.0`: `cache.get("A")`**:
   - `2.0 < 5.0` → запись жива!
   - `move_to_end("A")` меняет порядок на `[("B", (2, 6.0)), ("A", (1, 5.0))]`.
   - `hits` становится `1`, возвращается `1`.
4. **`t = 3.0`: `cache.set("C", 3)`** (кеш полон: `len == 2`):
   - `purge_expired()` при `t = 3.0` ничего не удаляет (оба ключа ещё живы).
   - `popitem(last=False)` вытесняет самый левый (LRU) ключ — **`"B"`** (а не `"A"`, потому что к `"A"` обращались в `t=2.0`!).
   - Кеш: `[("A", (1, 5.0)), ("C", (3, 8.0))]`.
5. **`t = 5.0`: `cache.get("A")`**:
   - `now >= expires_at` (`5.0 >= 5.0`) → `"A"` протух! Удаляем `"A"`, `misses += 1`, возвращаем `None`.
""",
            "official_docs": {
                "title": "Python Docs: collections.OrderedDict (move_to_end / popitem)",
                "url": "https://docs.python.org/3/library/collections.html#collections.OrderedDict",
                "signature": "od.move_to_end(key, last=True); od.popitem(last=False)",
                "ru_explanation": "OrderedDict внутри хранит двусвязный список поверх хеш-таблицы, поэтому перестановка элемента в конец и удаление с начала выполняются за O(1).",
            },
            "notebook_prompt": {
                "note_number": "M9-05",
                "title": "OrderedDict: O(1) LRU + TTL Expiration",
                "what_to_draw": "Нарисуй двусвязный список: слева LRU (вытесняется через popitem(last=False)), справа MRU (туда move_to_end(key) при get/set), а внутри каждого узла `(value, expires_at)`.",
                "why_it_matters": "Классическая задача с системного собеседования (LeetCode 146 LRU Cache + TTL для продакшна).",
            },
            "interview_trap": {
                "question": "В чём разница между обычным `dict` в Python 3.7+ и `OrderedDict` при реализации LRU Cache?",
                "ideal_answer": "Обычный `dict` сохраняет порядок вставки, но у него нет метода `move_to_end(key)` и `popitem(last=False)` за O(1) — без `OrderedDict` придётся удалять и перевставлять ключ, либо искать минимум вручную за O(N).",
            },
            "task_markdown": """Реализуй `TTLCache` на базе `OrderedDict` в `solution.py`:

1. `__init__(self, max_size: int, default_ttl: float, clock_fn: Callable[[], float] = time.monotonic)`:
   - Проверь `max_size >= 1` и `default_ttl > 0` (иначе `ValueError`).
2. `set(self, key: str, value: Any, ttl: float | None = None) -> None`:
   - Вычисляет `expires_at = now + (self.default_ttl if ttl is None else ttl)`.
   - Если `key` уже есть в кеше — обновляет значение и `expires_at`, и переносит в конец (MRU) без удаления других ключей.
   - Если `key` новый и кеш полон (`len >= max_size`):
     - Сначала удаляет протухшие записи (`purge_expired()`).
     - Если всё ещё полон — удаляет самый давно неиспользованный (LRU) элемент через `popitem(last=False)`.
   - Сохраняет `(value, expires_at)` в конец (MRU).
3. `get(self, key: str) -> Any | None`:
   - Если ключа нет -> `misses += 1`, возвращает `None`.
   - Если запись протухла (`now >= expires_at`) -> удаляет её, `misses += 1`, возвращает `None`.
   - Иначе -> переносит ключ в конец (MRU), `hits += 1`, возвращает `value`.
4. `purge_expired(self) -> int`:
   - Удаляет все записи с `now >= expires_at` и возвращает количество удалённых.
5. `stats(self) -> dict`:
   - Возвращает `{"hits": int, "misses": int, "size": len(cache), "hit_rate": round(hits / total, 4)}` (`hit_rate = 0.0` при 0 обращений). Note: в `size` лучше учитывать актуальное число элементов (можно предварительно вызвать `purge_expired()`).
""",
            "starter_code": """from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any, Callable


class TTLCache:
    def __init__(
        self,
        max_size: int,
        default_ttl: float,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        # Шаг 1: Проверь max_size >= 1 и default_ttl > 0 (иначе ValueError)
        # Шаг 2: Инициализируй OrderedDict для (value, expires_at), счётчики hits и misses
        raise NotImplementedError

    def set(self, key: str, value: Any, ttl: float | None = None) -> None:
        # Шаг 1: Если key уже есть — обнови (value, expires_at) и перенеси его в конец (move_to_end)
        # Шаг 2: Если кеш полон — сначала purge_expired(), затем при необходимости popitem(last=False)
        raise NotImplementedError

    def get(self, key: str) -> Any | None:
        # Шаг 1: Если ключа нет или now >= expires_at (удали его) -> misses += 1, верни None
        # Шаг 2: Иначе -> move_to_end(key), hits += 1, верни value
        raise NotImplementedError

    def purge_expired(self) -> int:
        # Шаг 1: Удали все ключи, где now >= expires_at, и верни число удалённых
        raise NotImplementedError

    def stats(self) -> dict:
        # Шаг 1: Очисти протухшие записи и верни {"hits", "misses", "size", "hit_rate"} (при total == 0 -> 0.0)
        raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any, Callable


class TTLCache:
    def __init__(
        self,
        max_size: int,
        default_ttl: float,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_size < 1 or default_ttl <= 0:
            raise ValueError("max_size must be >= 1 and default_ttl > 0")
        self.max_size = max_size
        self.default_ttl = float(default_ttl)
        self.clock_fn = clock_fn
        self._items: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._hits = 0
        self._misses = 0

    def purge_expired(self) -> int:
        now = float(self.clock_fn())
        expired_keys = [k for k, (_, exp) in self._items.items() if now >= exp]
        for k in expired_keys:
            del self._items[k]
        return len(expired_keys)

    def set(self, key: str, value: Any, ttl: float | None = None) -> None:
        now = float(self.clock_fn())
        effective_ttl = self.default_ttl if ttl is None else float(ttl)
        expires_at = now + effective_ttl

        if key in self._items:
            self._items[key] = (value, expires_at)
            self._items.move_to_end(key)
            return

        if len(self._items) >= self.max_size:
            self.purge_expired()
        if len(self._items) >= self.max_size:
            self._items.popitem(last=False)

        self._items[key] = (value, expires_at)

    def get(self, key: str) -> Any | None:
        if key not in self._items:
            self._misses += 1
            return None

        now = float(self.clock_fn())
        value, expires_at = self._items[key]
        if now >= expires_at:
            del self._items[key]
            self._misses += 1
            return None

        self._items.move_to_end(key)
        self._hits += 1
        return value

    def stats(self) -> dict:
        self.purge_expired()
        total = self._hits + self._misses
        hit_rate = round(self._hits / total, 4) if total > 0 else 0.0
        return {
            "hits": self._hits,
            "misses": self._misses,
            "size": len(self._items),
            "hit_rate": hit_rate,
        }
""",
            "test_code": """import pytest
from solution import TTLCache


def test_lru_eviction_updates_recency_on_get():
    now = [0.0]
    cache = TTLCache(max_size=2, default_ttl=60.0, clock_fn=lambda: now[0])
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1  # 'a' is now MRU, 'b' is LRU
    cache.set("c", 3)           # must evict 'b', keep 'a'
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3


def test_ttl_expiration_and_custom_ttl():
    now = [100.0]
    cache = TTLCache(max_size=3, default_ttl=10.0, clock_fn=lambda: now[0])
    cache.set("short", "s", ttl=3.0)
    cache.set("normal", "n")

    now[0] = 102.5
    assert cache.get("short") == "s"
    now[0] = 103.0
    assert cache.get("short") is None
    assert cache.get("normal") == "n"
    now[0] = 110.0
    assert cache.get("normal") is None


def test_expired_entries_purged_before_live_lru_eviction():
    now = [0.0]
    cache = TTLCache(max_size=2, default_ttl=5.0, clock_fn=lambda: now[0])
    cache.set("old", 1, ttl=2.0)
    now[0] = 1.0
    cache.set("fresh", 2, ttl=10.0)
    now[0] = 3.0  # 'old' is now expired, 'fresh' is alive
    cache.set("new", 3)
    assert cache.get("fresh") == 2
    assert cache.get("new") == 3


def test_stats_and_hit_rate():
    now = [0.0]
    cache = TTLCache(max_size=2, default_ttl=10.0, clock_fn=lambda: now[0])
    assert cache.stats() == {"hits": 0, "misses": 0, "size": 0, "hit_rate": 0.0}
    cache.set("k", "v")
    assert cache.get("k") == "v"
    assert cache.get("missing") is None
    assert cache.stats() == {"hits": 1, "misses": 1, "size": 1, "hit_rate": 0.5}
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Обновление порядка при get()",
                    "content": "При успешном чтении живого ключа вызывай `self._items.move_to_end(key)`, чтобы переместить его в MRU-конец.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Приоритет очистки протухших записей",
                    "content": "В `set()` для нового ключа, если `len(self._items) >= self.max_size`, сначала вызови `self.purge_expired()`, и только если место не освободилось — `self._items.popitem(last=False)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Защита от деления на 0 в stats()",
                    "content": "Считай `total = self._hits + self._misses` и возвращай `0.0`, если `total == 0`.",
                },
            ],
        },
        {
            "id": "m9-l6-message-broker-consumer-dlq",
            "order": 6,
            "title": "Очереди событий (Kafka / Redis Streams): Партиции, Consumer Groups и DLQ",
            "lesson_type": "python",
            "xp": 145,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": """### Асинхронная шина событий в Kaspi / Ozon / inDrive

Когда AI-сервис обрабатывает вебхуки платежей, генерацию отчётов или индексацию документов, синхронный HTTP не выдерживает пиков. Между API и воркерами ставят **партиционированный лог событий** (**Apache Kafka** или **Redis Streams `XREADGROUP`**):

1. **Детерминированное партиционирование (`partition_key -> CRC32 % N`):** все события одного заказа или пользователя (`order-42`) попадают в **одну и ту же партицию** с монотонным `offset = 0, 1, 2...`, что гарантирует строгий порядок обработки по ключу при горизонтальном масштабировании.
2. **Consumer Groups и идемпотентность (`event_id`):** брокеры работают в режиме *at-least-once* — при сетевом сбое одно событие может прийти дважды. Воркер обязан дедуплицировать уже обработанные `event_id` в рамках своей `group_id`, а разные группы (`billing-cg`, `analytics-cg`) читают поток независимо со своими `committed_offset`.
3. **Poison Pill и Dead-Letter Queue (DLQ):** битое сообщение («ядовитая пилюля»), на котором воркер стабильно падает, не должно вечно блокировать партицию. После `max_deliveries` неудачных попыток оно перекладывается в **DLQ** с текстом ошибки и счётчиком попыток, а `committed_offset` сдвигается дальше.
""",
            "worked_example_markdown": """### Мини-пример: партиция, ретраи и карантин Poison Pill в DLQ

Создаём `broker = EventBroker(num_partitions=4, max_deliveries=2)` и публикуем 2 события с одним `partition_key="user-7"`:
- `CRC32("user-7") % 4` даёт одну и ту же партицию `p` для обоих событий:
  - `offset=0`: `event_id="e1"`, `payload={"bad": True}` (хендлер бросает `ValueError("corrupt")`)
  - `offset=1`: `event_id="e2"`, `payload={"bad": False}` (хендлер отрабатывает успешно)

**Трассировка `consume_partition("rag-indexer", p, handler)`:**
1. **Запуск 1:**
   - Читаем `offset=0` (`e1`). Попытка `attempts[("rag-indexer", "e1")] = 1 < 2`.
   - Хендлер падает → `1 < max_deliveries`, поэтому **останавливаемся (`break`)**, сохраняя порядок в партиции!
   - Ответ: `{"processed": 0, "deduplicated": 0, "dlq_routed": 0, "pending_retry": True, "committed_offset": 0}`.
2. **Запуск 2 (ретрай):**
   - Снова читаем `offset=0` (`e1`). Попытка `attempts = 2 >= max_deliveries (2)`!
   - Хендлер снова падает → `e1` отправляется в **DLQ**, `committed_offset` сдвигается на `1`, и цикл тут же обрабатывает `offset=1` (`e2`)!
   - Ответ: `{"processed": 1, "deduplicated": 0, "dlq_routed": 1, "pending_retry": False, "committed_offset": 2}`.
3. Если позже продюсер повторно пришлёт дубликат `event_id="e2"`, группа `"rag-indexer"` увидит его в `processed_ids`, пропустит вызов `handler` (`deduplicated=1`) и сдвинет `committed_offset` на `3`.
""",
            "official_docs": {
                "title": "Apache Kafka Consumer Groups & Redis Streams XREADGROUP",
                "url": "https://redis.io/docs/latest/develop/data-types/streams/",
                "signature": "partition = zlib.crc32(key.encode('utf-8')) % num_partitions",
                "ru_explanation": "И в Kafka, и в Redis Streams (XPENDING delivery count) счётчик доставок позволяет отследить poison-сообщения и изолировать их в DLQ без остановки всего конвейера.",
            },
            "notebook_prompt": {
                "note_number": "M9-06",
                "title": "Partitioned Log, Consumer Groups & DLQ",
                "what_to_draw": "Нарисуй ключ `order_id` -> `CRC32 % N` -> Партиции `[P0, P1, ...]` с `offset` -> Consumer Group (dedup `event_id` + attempts counter) -> `[OK: commit offset | attempts >= max: DLQ]`.",
                "why_it_matters": "На Middle-интервью в Kaspi, Ozon и inDrive обязательно спрашивают, как сохранить порядок событий одного заказа и что делать с битым сообщением в партиции.",
            },
            "interview_trap": {
                "question": "Что произойдёт с порядком событий пользователя, если при первой же ошибке на `offset=0` сразу пропустить сообщение или отправить его в конец топика, продолжив читать `offset=1`?",
                "ideal_answer": "Нарушится причинно-следственный порядок (например, событие `OrderPaid` обработается раньше упавшего `OrderCreated`). Поэтому ретраи выполняются на голове партиции до `max_deliveries`, и только подтверждённый poison pill изолируется в DLQ для ручного/отдельного разбора.",
            },
            "task_markdown": """Реализуй in-memory модель партиционированного брокера событий `EventBroker` в `solution.py`:

1. `__init__(self, num_partitions: int = 4, max_deliveries: int = 3) -> None`:
   - Проверь `num_partitions >= 1` и `max_deliveries >= 1` (иначе `ValueError`).
2. `partition_for(self, partition_key: str) -> int`:
   - Детерминированная партиция: `zlib.crc32(partition_key.encode("utf-8")) % self.num_partitions`.
3. `publish(self, event_id: str, partition_key: str, payload: dict) -> dict`:
   - Определяет `partition = self.partition_for(partition_key)` и `offset = len(partition_log)`.
   - Добавляет в лог партиции запись `{"event_id": event_id, "partition_key": partition_key, "partition": partition, "offset": offset, "payload": dict(payload)}` и возвращает её копию.
4. `consume_partition(self, group_id: str, partition: int, handler_fn: Callable[[dict], Any]) -> dict`:
   - Если `partition < 0` или `partition >= self.num_partitions` -> `ValueError`.
   - Читает события партиции начиная с текущего `committed_offset` этой `group_id` (изначально `0`):
     - Если `event_id` уже успешно обрабатывался этой `group_id`: не вызывай `handler_fn`, увеличь `deduplicated += 1` и сдвинь `committed_offset += 1`.
     - Иначе увеличь счётчик доставок `attempts` для `(group_id, event_id)` на `1` и вызови `handler_fn(dict(event["payload"]))`:
       - При успехе: добавь `event_id` в обработанные для `group_id`, `processed += 1`, `committed_offset += 1`.
       - При исключении `Exception as exc`:
         - Если `attempts >= self.max_deliveries`: добавь в DLQ словарь `{"group_id": group_id, "event_id": event_id, "partition": partition, "offset": offset, "payload": dict(event["payload"]), "attempts": attempts, "error": str(exc)}`, увеличь `dlq_routed += 1`, сдвинь `committed_offset += 1` и продолжай чтение партиции.
         - Если `attempts < self.max_deliveries`: установи `pending_retry = True` и **останови цикл** (`break`), не сдвигая `committed_offset`.
   - Верни `{"processed": int, "deduplicated": int, "dlq_routed": int, "pending_retry": bool, "committed_offset": int}`.
5. `get_dlq(self, group_id: str | None = None) -> list[dict]`:
   - Возвращает список копий записей из DLQ (всех, если `group_id is None`, иначе отфильтрованных по `group_id`).
""",
            "starter_code": """from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable
import zlib

# shortcut: in-memory partitioned log models Kafka/Redis-Streams consumer groups & DLQ offline, wire aiokafka/redis.xreadgroup in prod


class EventBroker:
    def __init__(self, num_partitions: int = 4, max_deliveries: int = 3) -> None:
        # Шаг 1: Проверь num_partitions >= 1 и max_deliveries >= 1 (иначе ValueError)
        # Шаг 2: Инициализируй списки партиций, offsets по group_id, множества processed_ids, счётчик attempts и список DLQ
        raise NotImplementedError

    def partition_for(self, partition_key: str) -> int:
        # Шаг 1: Вычисли zlib.crc32(partition_key.encode("utf-8")) % self.num_partitions
        raise NotImplementedError

    def publish(self, event_id: str, partition_key: str, payload: dict) -> dict:
        # Шаг 1: Определи партицию и offset, сохрани запись с копией payload и верни копию записи
        raise NotImplementedError

    def consume_partition(
        self,
        group_id: str,
        partition: int,
        handler_fn: Callable[[dict], Any],
    ) -> dict:
        # Шаг 1: Проверь диапазон 0 <= partition < self.num_partitions (иначе ValueError)
        # Шаг 2: Иди от committed_offset: дедуплицируй знакомые event_id без вызова handler_fn
        # Шаг 3: При ошибке handler_fn либо маршрутизируй в DLQ (attempts >= max_deliveries), либо остановись на pending_retry=True
        raise NotImplementedError

    def get_dlq(self, group_id: str | None = None) -> list[dict]:
        # Шаг 1: Верни записи DLQ (все или только для указанного group_id)
        raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable
import zlib

# shortcut: in-memory partitioned log models Kafka/Redis-Streams consumer groups & DLQ offline, wire aiokafka/redis.xreadgroup in prod


class EventBroker:
    def __init__(self, num_partitions: int = 4, max_deliveries: int = 3) -> None:
        if num_partitions < 1 or max_deliveries < 1:
            raise ValueError("num_partitions and max_deliveries must be >= 1")
        self.num_partitions = num_partitions
        self.max_deliveries = max_deliveries
        self._partitions: list[list[dict]] = [[] for _ in range(num_partitions)]
        self._offsets: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self._processed_ids: dict[str, set[str]] = defaultdict(set)
        self._attempts: dict[tuple[str, str], int] = defaultdict(int)
        self._dlq: list[dict] = []

    def partition_for(self, partition_key: str) -> int:
        return zlib.crc32(partition_key.encode("utf-8")) % self.num_partitions

    def publish(self, event_id: str, partition_key: str, payload: dict) -> dict:
        part = self.partition_for(partition_key)
        offset = len(self._partitions[part])
        record = {
            "event_id": event_id,
            "partition_key": partition_key,
            "partition": part,
            "offset": offset,
            "payload": dict(payload),
        }
        self._partitions[part].append(record)
        return dict(record)

    def consume_partition(
        self,
        group_id: str,
        partition: int,
        handler_fn: Callable[[dict], Any],
    ) -> dict:
        if partition < 0 or partition >= self.num_partitions:
            raise ValueError(f"Invalid partition: {partition}")

        part_log = self._partitions[partition]
        offset = self._offsets[group_id][partition]
        processed = 0
        deduplicated = 0
        dlq_routed = 0
        pending_retry = False

        while offset < len(part_log):
            event = part_log[offset]
            eid = event["event_id"]

            if eid in self._processed_ids[group_id]:
                deduplicated += 1
                offset += 1
                self._offsets[group_id][partition] = offset
                continue

            self._attempts[(group_id, eid)] += 1
            attempt_no = self._attempts[(group_id, eid)]

            try:
                handler_fn(dict(event["payload"]))
            except Exception as exc:
                if attempt_no >= self.max_deliveries:
                    self._dlq.append(
                        {
                            "group_id": group_id,
                            "event_id": eid,
                            "partition": partition,
                            "offset": offset,
                            "payload": dict(event["payload"]),
                            "attempts": attempt_no,
                            "error": str(exc),
                        }
                    )
                    dlq_routed += 1
                    offset += 1
                    self._offsets[group_id][partition] = offset
                    continue
                pending_retry = True
                break

            self._processed_ids[group_id].add(eid)
            processed += 1
            offset += 1
            self._offsets[group_id][partition] = offset

        return {
            "processed": processed,
            "deduplicated": deduplicated,
            "dlq_routed": dlq_routed,
            "pending_retry": pending_retry,
            "committed_offset": offset,
        }

    def get_dlq(self, group_id: str | None = None) -> list[dict]:
        return [
            dict(item)
            for item in self._dlq
            if group_id is None or item["group_id"] == group_id
        ]
""",
            "test_code": """import pytest
from solution import EventBroker


def test_deterministic_partitioning_and_offsets():
    broker = EventBroker(num_partitions=4, max_deliveries=3)
    r1 = broker.publish("evt-1", "order-777", {"step": "created"})
    r2 = broker.publish("evt-2", "order-777", {"step": "paid"})
    assert r1["partition"] == r2["partition"]
    assert 0 <= r1["partition"] < 4
    assert r1["offset"] == 0 and r2["offset"] == 1


def test_idempotent_dedup_and_independent_consumer_groups():
    broker = EventBroker(num_partitions=2, max_deliveries=2)
    rec = broker.publish("evt-10", "u1", {"amount": 500})
    broker.publish("evt-10", "u1", {"amount": 500})  # producer retry duplicate
    broker.publish("evt-11", "u1", {"amount": 900})
    part = rec["partition"]

    seen_billing = []
    res_a = broker.consume_partition("billing-cg", part, lambda p: seen_billing.append(p["amount"]))
    assert res_a == {
        "processed": 2,
        "deduplicated": 1,
        "dlq_routed": 0,
        "pending_retry": False,
        "committed_offset": 3,
    }
    assert seen_billing == [500, 900]

    # Second consumer group reads from offset 0 independently
    seen_audit = []
    res_b = broker.consume_partition("audit-cg", part, lambda p: seen_audit.append(p["amount"]))
    assert res_b["processed"] == 2 and res_b["deduplicated"] == 1
    assert seen_audit == [500, 900]


def test_retry_and_dlq_quarantine_unblocks_partition():
    broker = EventBroker(num_partitions=1, max_deliveries=3)
    broker.publish("poison-1", "k1", {"poison": True})
    broker.publish("healthy-2", "k1", {"poison": False})

    handled = []

    def handler(payload: dict) -> None:
        if payload.get("poison"):
            raise RuntimeError("schema mismatch")
        handled.append(payload)

    # Attempts 1 and 2 hold offset at 0
    c1 = broker.consume_partition("workers", 0, handler)
    assert c1["pending_retry"] is True and c1["committed_offset"] == 0 and c1["dlq_routed"] == 0
    c2 = broker.consume_partition("workers", 0, handler)
    assert c2["pending_retry"] is True and c2["committed_offset"] == 0 and c2["dlq_routed"] == 0

    # Attempt 3 hits max_deliveries -> poison-1 moves to DLQ and healthy-2 is processed!
    c3 = broker.consume_partition("workers", 0, handler)
    assert c3 == {
        "processed": 1,
        "deduplicated": 0,
        "dlq_routed": 1,
        "pending_retry": False,
        "committed_offset": 2,
    }
    assert len(handled) == 1
    dlq = broker.get_dlq("workers")
    assert len(dlq) == 1
    assert dlq[0]["event_id"] == "poison-1"
    assert dlq[0]["attempts"] == 3
    assert "schema mismatch" in dlq[0]["error"]


def test_validation_errors():
    with pytest.raises(ValueError):
        EventBroker(num_partitions=0)
    with pytest.raises(ValueError):
        EventBroker(num_partitions=2, max_deliveries=0)
    b = EventBroker(num_partitions=2)
    with pytest.raises(ValueError):
        b.consume_partition("cg", 5, lambda p: None)
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Детерминированный хеш CRC32",
                    "content": "Встроенный `hash()` в Python рандомизирован между процессами (`PYTHONHASHSEED`). Используй `zlib.crc32(partition_key.encode('utf-8')) % self.num_partitions`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Изоляция состояния по Consumer Group",
                    "content": "Храни `offsets[group_id][partition]`, `processed_ids[group_id]` и `attempts[(group_id, event_id)]`, чтобы разные группы не мешали друг другу.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Поведение при ошибке handler_fn",
                    "content": "Если `attempt_no >= self.max_deliveries`, запиши событие в `self._dlq` и сдвинь `offset += 1` (продолжая `while`). Иначе поставь `pending_retry = True` и сделай `break` без сдвига `offset`.",
                },
            ],
        },
        {
            "id": "m9-l7-kubernetes-deployment-probes",
            "order": 7,
            "title": "Kubernetes Deployment: Probes, Non-Root Security и бюджет CPU/Memory",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 18,
            "difficulty": "intermediate",
            "theory_markdown": """### Продакшн-деплой AI-сервиса в Kubernetes без даунтайма и OOMKilled

Переезд из локального Docker Compose в **Kubernetes (`Deployment`)** без жёстких инвариантов заканчивается падением пода под нагрузкой. Пять правил production-манифеста:

1. **Высокая доступность (`replicas >= 2` + `RollingUpdate`):** одна реплика означает даунтайм при любом рестарте узла. А если в `strategy` указан `Recreate` или `maxUnavailable` оставляет `0` живых подов (`replicas - maxUnavailable < 1`), выкатка релиза уронит трафик в ноль.
2. **`readinessProbe` vs `livenessProbe`:**
   - **`readinessProbe`** говорит Service/Ingress, готов ли под принимать трафик (например, пока LLM-воркер грузит эмбеддер 20 секунд, трафик на него слать нельзя!).
   - **`livenessProbe`** перезапускает зависший контейнер (deadlock).
3. **`securityContext.runAsNonRoot: true`:** запрет старта от UID 0 на уровне пода или каждого контейнера.
4. **Ресурсный контракт (`requests <= limits`):** CPU измеряется в **millicores** (`"250m"`, `"0.5"` = `500m`, `"2"` = `2000m`), память — в бинарных единицах (`"512Mi"`, `"2Gi"` = `2048Mi`, `"1024Ki"` = `1Mi`). Если `requests > limits`, Kubernetes API отклонит манифест!
""",
            "worked_example_markdown": """### Мини-пример: аудит манифеста и расчёт кластерного бюджета

Пусть в `audit_k8s_deployment(manifest)` передан `Deployment` с `replicas: 3`, `strategy: {"type": "RollingUpdate", "rollingUpdate": {"maxUnavailable": "25%"}}` и одним контейнером:
- `requests: {"cpu": "500m", "memory": "512Mi"}`
- `limits: {"cpu": "1.5", "memory": "2Gi"}`
- Заданы `readinessProbe`, `livenessProbe` и `securityContext: {"runAsNonRoot": True}`.

**Пошаговая проверка:**
1. `kind == "Deployment"` и `replicas = 3 >= 2` — ОК.
2. Доступность при `RollingUpdate`: `maxUnavailable = "25%"` → `math.floor(3 * 25 / 100) = 0` недоступных подов (`3 - 0 = 3 >= 1`) — ОК! (А при `"100%"` было бы `floor(3) = 3` → `3 - 3 = 0 < 1` → `"ZERO_AVAILABILITY_ROLLOUT"`).
3. Перевод единиц контейнера:
   - CPU: `"500m"` → `500`, `"1.5"` → `1500` (`500 <= 1500`).
   - Память: `"512Mi"` → `512.0`, `"2Gi"` → `2048.0` (`512.0 <= 2048.0`).
4. Бюджет на весь `Deployment` (`replicas = 3`):
   - `total_cpu_requests_m = 3 * 500 = 1500`, `total_cpu_limits_m = 3 * 1500 = 4500`
   - `total_memory_requests_mib = 3 * 512.0 = 1536.0`, `total_memory_limits_mib = 3 * 2048.0 = 6144.0`
   - `valid = True`, `violations = []`.
""",
            "official_docs": {
                "title": "Kubernetes Docs: Liveness/Readiness Probes & Resource Management",
                "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/",
                "signature": "audit_k8s_deployment(manifest: dict | str) -> {'valid': bool, 'violations': list[str], 'budget': dict}",
                "ru_explanation": "Kube-scheduler размещает поды на нодах по сумме requests, а cgroups/OOM-killer ограничивает контейнер по limits.",
            },
            "notebook_prompt": {
                "note_number": "M9-07",
                "title": "K8s Deployment Probes & CPU/Memory Budget",
                "what_to_draw": "Нарисуй Pod в K8s: слева два переключателя — `readinessProbe` (включает/выключает трафик из Service) и `livenessProbe` (перезапускает контейнер в kubelet); справа шкалу `requests <= usage <= limits (CPU throttle / OOMKilled)`.",
                "why_it_matters": "Путаница между readiness и liveness probe — причина №1 каскадных рестартов AI-сервисов под пиковой нагрузкой.",
            },
            "interview_trap": {
                "question": "Что случится с AI-сервисом под высокой нагрузкой, если в `livenessProbe` проверять тяжёлый запрос к БД или LLM с коротким таймаутом?",
                "ideal_answer": "При скачке латентности БД/LLM `livenessProbe` начнёт таймаутить, и kubelet убьёт и перезапустит все поды одновременно (каскадный отказ!). Внешние зависимости и готовность принимать трафик проверяют в `readinessProbe`, а `livenessProbe` должна быть максимально лёгкой локальной проверкой живости процесса.",
            },
            "task_markdown": """Реализуй парсеры ресурсов Kubernetes и аудитор `Deployment`-манифестов (на чистом Python stdlib — словари и `json`, без `pyyaml`!) в `solution.py`:

1. `parse_cpu_millicores(value: str | int | float) -> int`:
   - Строка с суффиксом `"m"` (например, `"250m"`) -> целое число милликор (`250`).
   - Число или строка без `"m"` (`"0.5"`, `0.5`, `"2"`, `2`) -> `int(round(float(val) * 1000))`.
   - Если передан `bool`, пустая строка, нечисловое значение или результат `<= 0` -> выброси `ValueError`.

2. `parse_memory_mib(value: str | int | float) -> float`:
   - Поддержи суффиксы `"Ki"` (`/ 1024.0`), `"Mi"` (`* 1.0`), `"Gi"` (`* 1024.0`).
   - Если суффикс неизвестен, передан `bool` или результат `<= 0` -> выброси `ValueError`.

3. `audit_k8s_deployment(manifest: dict | str) -> dict`:
   - Если `manifest` — JSON-строка (`str`), распарси через `json.loads` (невалидный JSON -> `ValueError`).
   - Проверь правила и собери список кодов нарушений `violations` (без дубликатов, в порядке проверки):
     - `"NOT_DEPLOYMENT"`: `manifest.get("kind") != "Deployment"`.
     - `"SINGLE_REPLICA"`: `replicas = int(spec.get("replicas", 1))` строго меньше `2`.
     - `"ZERO_AVAILABILITY_ROLLOUT"`: `spec.strategy.type` (по умолчанию `"RollingUpdate"`) не равен `"RollingUpdate"`, ЛИБО `maxUnavailable` (по умолчанию `"25%"`; для процентов используй `math.floor(replicas * pct / 100.0)`, для `int` — само число) даёт `max(0, replicas) - unavail_pods < 1` или `unavail_pods < 0`.
     - `"MISSING_NON_ROOT"`: список `containers` в `spec.template.spec` пуст, ЛИБО хотя бы один контейнер явно ставит `securityContext.runAsNonRoot == False`, ЛИБО `runAsNonRoot == True` не задан ни на уровне пода (`spec.template.spec.securityContext`), ни у **каждого** контейнера.
     - `"MISSING_PROBES"`: `containers` пуст, ЛИБО хотя бы у одного контейнера отсутствует непустой `readinessProbe` или `livenessProbe`.
     - `"INVALID_RESOURCES"`: `containers` пуст, ЛИБО у любого контейнера не заданы/не парсятся `resources.requests.{cpu,memory}` и `resources.limits.{cpu,memory}`, ЛИБО `request_cpu > limit_cpu`, ЛИБО `request_mem > limit_mem`.
   - Посчитай суммарный бюджет по валидно распарсенным контейнерам, умноженный на `max(0, replicas)`:
     `budget = {"replicas": replicas, "total_cpu_requests_m": int, "total_cpu_limits_m": int, "total_memory_requests_mib": round(float, 2), "total_memory_limits_mib": round(float, 2)}`.
   - Верни `{"valid": len(violations) == 0, "violations": violations, "budget": budget}`.
""",
            "starter_code": """from __future__ import annotations

import json
import math


def parse_cpu_millicores(value: str | int | float) -> int:
    # Шаг 1: Отклони bool; разбери суффикс "m" или умножь ядра на 1000; проверь результат > 0
    raise NotImplementedError


def parse_memory_mib(value: str | int | float) -> float:
    # Шаг 1: Поддержи суффиксы Ki (/1024), Mi (*1), Gi (*1024) и проверь результат > 0
    raise NotImplementedError


def audit_k8s_deployment(manifest: dict | str) -> dict:
    # Шаг 1: Если manifest — строка, распарси через json.loads
    # Шаг 2: Проверь NOT_DEPLOYMENT, SINGLE_REPLICA, ZERO_AVAILABILITY_ROLLOUT, MISSING_NON_ROOT, MISSING_PROBES, INVALID_RESOURCES
    # Шаг 3: Посчитай кластерный бюджет CPU (m) и Memory (MiB) на все реплики и верни {"valid", "violations", "budget"}
    raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import json
import math


def parse_cpu_millicores(value: str | int | float) -> int:
    if isinstance(value, bool):
        raise ValueError("CPU value cannot be bool")
    raw = str(value).strip()
    if not raw:
        raise ValueError("Empty CPU value")
    if raw.endswith("m"):
        num = float(raw[:-1])
        if not num.is_integer():
            millicores = int(round(num))
        else:
            millicores = int(num)
    else:
        millicores = int(round(float(raw) * 1000))
    if millicores <= 0:
        raise ValueError("CPU millicores must be > 0")
    return millicores


def parse_memory_mib(value: str | int | float) -> float:
    if isinstance(value, bool):
        raise ValueError("Memory value cannot be bool")
    raw = str(value).strip()
    factors = {"Ki": 1.0 / 1024.0, "Mi": 1.0, "Gi": 1024.0}
    for suffix, factor in factors.items():
        if raw.endswith(suffix):
            amount = float(raw[: -len(suffix)]) * factor
            if amount <= 0:
                raise ValueError("Memory MiB must be > 0")
            return amount
    raise ValueError(f"Unsupported memory unit: {value}")


def audit_k8s_deployment(manifest: dict | str) -> dict:
    if isinstance(manifest, str):
        data = json.loads(manifest)
        if not isinstance(data, dict):
            raise ValueError("Manifest JSON must be an object")
    elif isinstance(manifest, dict):
        data = manifest
    else:
        raise ValueError("Manifest must be dict or JSON str")

    violations: list[str] = []
    if data.get("kind") != "Deployment":
        violations.append("NOT_DEPLOYMENT")

    spec = data.get("spec") if isinstance(data.get("spec"), dict) else {}
    replicas = int(spec.get("replicas", 1))
    if replicas < 2:
        violations.append("SINGLE_REPLICA")

    strategy = spec.get("strategy") if isinstance(spec.get("strategy"), dict) else {}
    stype = strategy.get("type", "RollingUpdate")
    rolling = strategy.get("rollingUpdate") if isinstance(strategy.get("rollingUpdate"), dict) else {}
    raw_unavail = rolling.get("maxUnavailable", "25%")

    zero_avail = False
    if stype != "RollingUpdate":
        zero_avail = True
    else:
        try:
            if isinstance(raw_unavail, str) and raw_unavail.strip().endswith("%"):
                pct = float(raw_unavail.strip()[:-1])
                unavail_pods = math.floor(max(0, replicas) * pct / 100.0)
            else:
                if isinstance(raw_unavail, bool):
                    raise ValueError("bool maxUnavailable")
                unavail_pods = int(raw_unavail)
            if unavail_pods < 0 or (max(0, replicas) - unavail_pods) < 1:
                zero_avail = True
        except (TypeError, ValueError):
            zero_avail = True

    if zero_avail:
        violations.append("ZERO_AVAILABILITY_ROLLOUT")

    tmpl = spec.get("template") if isinstance(spec.get("template"), dict) else {}
    pod_spec = tmpl.get("spec") if isinstance(tmpl.get("spec"), dict) else {}
    containers = pod_spec.get("containers") if isinstance(pod_spec.get("containers"), list) else []

    pod_sec = pod_spec.get("securityContext") if isinstance(pod_spec.get("securityContext"), dict) else {}
    pod_non_root = pod_sec.get("runAsNonRoot") is True

    if not containers:
        violations.extend(["MISSING_NON_ROOT", "MISSING_PROBES", "INVALID_RESOURCES"])
    else:
        any_explicit_root = any(
            isinstance(c.get("securityContext"), dict) and c["securityContext"].get("runAsNonRoot") is False
            for c in containers
        )
        all_containers_non_root = all(
            isinstance(c.get("securityContext"), dict) and c["securityContext"].get("runAsNonRoot") is True
            for c in containers
        )
        if any_explicit_root or not (pod_non_root or all_containers_non_root):
            violations.append("MISSING_NON_ROOT")

        if any(not c.get("readinessProbe") or not c.get("livenessProbe") for c in containers):
            violations.append("MISSING_PROBES")

    pod_req_cpu = 0
    pod_lim_cpu = 0
    pod_req_mem = 0.0
    pod_lim_mem = 0.0
    invalid_res = False

    for c in containers:
        res = c.get("resources") if isinstance(c.get("resources"), dict) else {}
        reqs = res.get("requests") if isinstance(res.get("requests"), dict) else {}
        lims = res.get("limits") if isinstance(res.get("limits"), dict) else {}
        try:
            rc = parse_cpu_millicores(reqs["cpu"])
            lc = parse_cpu_millicores(lims["cpu"])
            rm = parse_memory_mib(reqs["memory"])
            lm = parse_memory_mib(lims["memory"])
            if rc > lc or rm > lm:
                invalid_res = True
            pod_req_cpu += rc
            pod_lim_cpu += lc
            pod_req_mem += rm
            pod_lim_mem += lm
        except (KeyError, TypeError, ValueError):
            invalid_res = True

    if containers and invalid_res:
        violations.append("INVALID_RESOURCES")

    eff_replicas = max(0, replicas)
    budget = {
        "replicas": replicas,
        "total_cpu_requests_m": eff_replicas * pod_req_cpu,
        "total_cpu_limits_m": eff_replicas * pod_lim_cpu,
        "total_memory_requests_mib": round(eff_replicas * pod_req_mem, 2),
        "total_memory_limits_mib": round(eff_replicas * pod_lim_mem, 2),
    }
    return {
        "valid": len(violations) == 0,
        "violations": violations,
        "budget": budget,
    }
""",
            "test_code": """import json
import pytest
from solution import audit_k8s_deployment, parse_cpu_millicores, parse_memory_mib


def _valid_deployment() -> dict:
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {"name": "nexus-rag-api"},
        "spec": {
            "replicas": 3,
            "strategy": {
                "type": "RollingUpdate",
                "rollingUpdate": {"maxUnavailable": "25%", "maxSurge": 1},
            },
            "template": {
                "spec": {
                    "securityContext": {"runAsNonRoot": True},
                    "containers": [
                        {
                            "name": "api",
                            "image": "nexus/api:1.4.0",
                            "readinessProbe": {"httpGet": {"path": "/ready", "port": 8000}},
                            "livenessProbe": {"httpGet": {"path": "/healthz", "port": 8000}},
                            "resources": {
                                "requests": {"cpu": "500m", "memory": "512Mi"},
                                "limits": {"cpu": "1.5", "memory": "2Gi"},
                            },
                        }
                    ],
                }
            },
        },
    }


def test_unit_parsers():
    assert parse_cpu_millicores("250m") == 250
    assert parse_cpu_millicores("0.5") == 500
    assert parse_cpu_millicores(2) == 2000
    assert parse_memory_mib("512Mi") == pytest.approx(512.0)
    assert parse_memory_mib("2Gi") == pytest.approx(2048.0)
    assert parse_memory_mib("2048Ki") == pytest.approx(2.0)

    with pytest.raises(ValueError):
        parse_cpu_millicores("0m")
    with pytest.raises(ValueError):
        parse_memory_mib("500MB")


def test_valid_deployment_dict_and_json_budget():
    res = audit_k8s_deployment(json.dumps(_valid_deployment()))
    assert res["valid"] is True
    assert res["violations"] == []
    assert res["budget"] == {
        "replicas": 3,
        "total_cpu_requests_m": 1500,
        "total_cpu_limits_m": 4500,
        "total_memory_requests_mib": 1536.0,
        "total_memory_limits_mib": 6144.0,
    }


def test_catches_probes_nonroot_replicas_and_rollout_errors():
    bad = _valid_deployment()
    bad["spec"]["replicas"] = 1
    bad["spec"]["strategy"] = {"type": "Recreate"}
    del bad["spec"]["template"]["spec"]["securityContext"]
    del bad["spec"]["template"]["spec"]["containers"][0]["readinessProbe"]
    bad["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"]["cpu"] = "2000m"  # > 1.5 cores limit

    res = audit_k8s_deployment(bad)
    assert res["valid"] is False
    assert set(res["violations"]) == {
        "SINGLE_REPLICA",
        "ZERO_AVAILABILITY_ROLLOUT",
        "MISSING_NON_ROOT",
        "MISSING_PROBES",
        "INVALID_RESOURCES",
    }


def test_max_unavailable_100_percent_flagged():
    bad = _valid_deployment()
    bad["spec"]["replicas"] = 2
    bad["spec"]["strategy"]["rollingUpdate"]["maxUnavailable"] = "100%"
    res = audit_k8s_deployment(bad)
    assert res["valid"] is False
    assert "ZERO_AVAILABILITY_ROLLOUT" in res["violations"]
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Перевод CPU и памяти в единые единицы",
                    "content": "Приводи все CPU к millicores (`'0.5' -> 500`, `'250m' -> 250`), а память — к `MiB` (`'2Gi' -> 2048.0`, `'1024Ki' -> 1.0`), чтобы корректно сравнивать `requests <= limits`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Доступность при RollingUpdate",
                    "content": "Для процентного `maxUnavailable` считай `unavail = math.floor(replicas * pct / 100.0)`. Если `strategy.type != 'RollingUpdate'` или `replicas - unavail < 1`, добавь `'ZERO_AVAILABILITY_ROLLOUT'`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Наследование runAsNonRoot",
                    "content": "`runAsNonRoot: True` на уровне `pod_spec.securityContext` защищает все контейнеры пода, если ни один контейнер явно не переопределил `runAsNonRoot: False`.",
                },
            ],
        },
    ],
}
