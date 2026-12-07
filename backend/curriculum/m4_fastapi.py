from __future__ import annotations

MODULE: dict = {
    "id": "m4-fastapi",
    "order": 4,
    "code": "M4",
    "title": "FastAPI Production Backend",
    "subtitle": "APIRouter, Pydantic v2, Dependency Injection, Bearer Auth, SSE-стриминг и Middleware",
    "grade_unlocked": "L4: FastAPI Backend Engineer",
    "skills": [
        "APIRouter & Pydantic v2 Contracts",
        "Dependency Injection (Depends) & Overrides",
        "HMAC/JWT-style Bearer Auth & RBAC",
        "Server-Sent Events (StreamingResponse)",
        "HTTP Middleware & Unified Error Envelope",
    ],
    "ai_setup_required": "none",
    "boss": {
        "id": "boss-m4",
        "title": "NexusAI Stage 4: FastAPI Gateway с Auth, DI и SSE",
        "workspace_dir": "student_workspace/nexus_ai/stage_4_api",
        "xp_reward": 300,
        "description_markdown": """## Босс-проект M4: NexusAI Production FastAPI Gateway

Собери единый HTTP-шлюз для **NexusAI** в `student_workspace/nexus_ai/stage_4_api/`:

1. **`auth.py`** — беззависимостная HMAC-SHA256 подпись и проверка токенов:
   - `create_access_token(user_id: str, role: str, secret: str, ttl_seconds: int = 3600, now_fn: Callable[[], float] = time.time) -> str`
   - `verify_access_token(token: str, secret: str, now_fn: Callable[[], float] = time.time) -> dict` (возвращает `{"sub": user_id, "role": role, "exp": ...}`; при подделке, битом формате или истечении срока выбрасывает `ValueError`). Используй `hmac.compare_digest`!

2. **`app.py`** — фабрика `create_nexus_app(secret: str = "nexus-secret", token_generator: Callable[[str], AsyncIterator[str]] | None = None, now_fn: Callable[[], float] = time.time) -> FastAPI`:
   - Middleware: добавляет в каждый ответ заголовки `X-Request-ID` (сохраняет входящий или генерирует новый UUID hex) и `X-Process-Time-Ms`.
   - `GET /health` -> `200`, `{"status": "ok"}` (публичный эндпоинт без авторизации).
   - `POST /api/v1/chats` -> требует Bearer-токен, принимает `{"title": str (min_length=1), "model": str = "gemini-2.5-flash"}`, возвращает `201 Created` с `{"id": ..., "owner_id": ..., "title": ..., "model": ...}`.
   - `GET /api/v1/chats/{chat_id}` -> требует Bearer-токен; если чат не найден — `404`; если принадлежит другому `user_id` и роль не `"admin"` — `403`.
   - `POST /api/v1/chats/{chat_id}/stream` -> требует Bearer-токен и доступ к чату; принимает `{"prompt": str (min_length=1)}` и возвращает `StreamingResponse(..., media_type="text/event-stream")` с событиями `data: {"token": "..."}\n\n` и финальным `data: [DONE]\n\n`.
   - `GET /api/v1/admin/stats` -> требует роль `"admin"` (для `"user"` возвращает `403`), возвращает `{"total_chats": int}`.
""",
        "deliverables": ["auth.py", "app.py"],
        "notebook_blueprint": (
            "Нарисуй Request Lifecycle в FastAPI: Client -> Middleware (X-Request-ID start) -> "
            "Security Dependency (HTTPBearer -> verify_access_token) -> Route Handler / SSE Generator -> "
            "Middleware (X-Process-Time-Ms)."
        ),
        "test_code": """import json
from fastapi.testclient import TestClient
import auth
import app as app_module


def test_token_sign_verify_and_expiry():
    now = [1000.0]
    token = auth.create_access_token("u-1", "user", "sec", ttl_seconds=60, now_fn=lambda: now[0])
    claims = auth.verify_access_token(token, "sec", now_fn=lambda: now[0])
    assert claims["sub"] == "u-1"
    assert claims["role"] == "user"

    # Tampered signature fails
    bad_token = token[:-1] + ("A" if token[-1] != "A" else "B")
    try:
        auth.verify_access_token(bad_token, "sec", now_fn=lambda: now[0])
        assert False, "Expected ValueError on tampered token"
    except ValueError:
        pass

    # Expired token fails
    now[0] = 1061.0
    try:
        auth.verify_access_token(token, "sec", now_fn=lambda: now[0])
        assert False, "Expected ValueError on expired token"
    except ValueError:
        pass


def test_chats_auth_ownership_and_admin_rbac():
    now = [2000.0]
    fastapi_app = app_module.create_nexus_app(secret="top-secret", now_fn=lambda: now[0])
    client = TestClient(fastapi_app)

    # Health is public and has middleware headers
    h = client.get("/health", headers={"X-Request-ID": "req-123"})
    assert h.status_code == 200
    assert h.headers.get("x-request-id") == "req-123"
    assert "x-process-time-ms" in {k.lower() for k in h.headers.keys()}

    # Missing auth -> 401
    assert client.post("/api/v1/chats", json={"title": "Test"}).status_code == 401

    user_tok = auth.create_access_token("u-alice", "user", "top-secret", now_fn=lambda: now[0])
    other_tok = auth.create_access_token("u-bob", "user", "top-secret", now_fn=lambda: now[0])
    admin_tok = auth.create_access_token("u-root", "admin", "top-secret", now_fn=lambda: now[0])

    # Create chat -> 201
    created = client.post(
        "/api/v1/chats",
        json={"title": "RAG Architecture"},
        headers={"Authorization": f"Bearer {user_tok}"},
    )
    assert created.status_code == 201
    chat_id = created.json()["id"]
    assert created.json()["owner_id"] == "u-alice"

    # Another user gets 403, admin gets 200, missing id gets 404
    assert client.get(f"/api/v1/chats/{chat_id}", headers={"Authorization": f"Bearer {other_tok}"}).status_code == 403
    assert client.get(f"/api/v1/chats/{chat_id}", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
    assert client.get("/api/v1/chats/non-existent", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 404

    # Admin stats RBAC
    assert client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 403
    stats = client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {admin_tok}"})
    assert stats.status_code == 200
    assert stats.json()["total_chats"] == 1


def test_sse_streaming_endpoint():
    async def fake_gen(prompt: str):
        for word in ["Hello", " ", "Nexus"]:
            yield word

    fastapi_app = app_module.create_nexus_app(secret="s3cr3t", token_generator=fake_gen)
    client = TestClient(fastapi_app)
    tok = auth.create_access_token("u1", "user", "s3cr3t")

    c = client.post(
        "/api/v1/chats",
        json={"title": "Stream Chat"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    cid = c.json()["id"]

    with client.stream(
        "POST",
        f"/api/v1/chats/{cid}/stream",
        json={"prompt": "Hi"},
        headers={"Authorization": f"Bearer {tok}"},
    ) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        lines = [line for line in resp.iter_lines() if line.startswith("data: ")]

    assert len(lines) == 4
    assert json.loads(lines[0].removeprefix("data: ")) == {"token": "Hello"}
    assert json.loads(lines[2].removeprefix("data: ")) == {"token": "Nexus"}
    assert lines[3] == "data: [DONE]"
""",
    },
    "lessons": [
        {
            "id": "m4-l1-router-pydantic",
            "order": 1,
            "title": "APIRouter, Pydantic v2 контракты и HTTPException",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 15,
            "theory_markdown": """### Чистые контракты API в FastAPI

В продакшн-бэкенде маршруты не сваливают в один файл — их делят на модули через **`APIRouter(prefix=..., tags=...)`** и подключают в `FastAPI()` через `app.include_router(router)`.

Ключевые правила FastAPI + Pydantic v2:
- Разделяй входную и выходную схемы (`CreateChatRequest` и `ChatResponse`): клиент не должен передавать `id` или `created_at`.
- Для создания ресурса возвращай **`status_code=status.HTTP_201_CREATED`**.
- При отсутствии ресурса выбрасывай **`HTTPException(status_code=404, detail="Chat not found")`** — никогда не возвращай `200 OK` с `{"error": ...}`!
- Валидация через `Field(..., min_length=1, max_length=120)` и `@field_validator` автоматически возвращает клиенту **`422 Unprocessable Entity`**.
""",
            "official_docs": {
                "title": "FastAPI Docs: Bigger Applications - Multiple Files (APIRouter)",
                "url": "https://fastapi.tiangolo.com/tutorial/bigger-applications/",
                "signature": "router = APIRouter(prefix='/chats', tags=['chats'])",
                "ru_explanation": "APIRouter работает как мини-приложение FastAPI: задаёт общий prefix, теги для OpenAPI/Swagger и общие dependencies.",
            },
            "notebook_prompt": {
                "note_number": "M4-01",
                "title": "Граница валидации: Request Model vs Domain vs Response Model",
                "what_to_draw": "Нарисуй 3 слоя: HTTP JSON -> CreateChatRequest (422 при ошибке) -> In-Memory/DB Store -> ChatResponse (201/200, фильтрует лишние поля).",
                "why_it_matters": "Чёткая граница Pydantic-схем не даёт случайно утечь внутренним полям БД в API-ответ и избавляет от ручных if-проверок в хендлерах.",
            },
            "interview_trap": {
                "question": "Что произойдёт, если FastAPI-маршрут с `response_model=ChatResponse` вернёт словарь, в котором есть секретное поле `internal_hash`?",
                "ideal_answer": "FastAPI прогонит возвращённый объект через валидатор `ChatResponse` и **отфильтрует** все поля, не объявленные в `response_model`, поэтому `internal_hash` не попадёт в JSON-ответ клиенту.",
            },
            "task_markdown": """Реализуй фабрику приложения `create_app() -> FastAPI` в `solution.py`:

1. Создай Pydantic v2 модели:
   - `CreateChatRequest`: `title: str` (`min_length=1, max_length=100`, `@field_validator("title")` должен обрезать пробелы `.strip()` и бросать `ValueError`, если строка стала пустой!), `temperature: float = Field(default=0.7, ge=0.0, le=2.0)`.
   - `ChatResponse`: `id: int`, `title: str`, `temperature: float`.
2. Создай `router = APIRouter(prefix="/chats", tags=["chats"])` с эндпоинтами:
   - `POST /chats` -> `status_code=201`, `response_model=ChatResponse`. Сохраняет чат с автоинкрементным `id` (1, 2, 3...) в локальном хранилище внутри `create_app()` (чтобы тесты были изолированы!).
   - `GET /chats/{chat_id}` -> `response_model=ChatResponse`. Если `chat_id` не найден — `raise HTTPException(status_code=404, detail="Chat not found")`.
   - `GET /chats` -> `response_model=list[ChatResponse]`, возвращает список всех чатов по возрастанию `id`.
3. Подключи роутер к `app = FastAPI()` и верни `app`.
""",
            "starter_code": """from __future__ import annotations

from fastapi import APIRouter, FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator


class CreateChatRequest(BaseModel):
    title: str


class ChatResponse(BaseModel):
    id: int
    title: str
    temperature: float


def create_app() -> FastAPI:
    app = FastAPI()
    # TODO: create APIRouter(prefix="/chats"), register POST/GET routes, include_router
    return app
""",
            "reference_solution": r"""from __future__ import annotations

from fastapi import APIRouter, FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator


class CreateChatRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)

    @field_validator("title")
    @classmethod
    def strip_and_check_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title cannot be blank")
        return cleaned


class ChatResponse(BaseModel):
    id: int
    title: str
    temperature: float


def create_app() -> FastAPI:
    app = FastAPI()
    router = APIRouter(prefix="/chats", tags=["chats"])
    store: dict[int, dict] = {}
    next_id = 1

    @router.post("", status_code=status.HTTP_201_CREATED, response_model=ChatResponse)
    def create_chat(payload: CreateChatRequest) -> dict:
        nonlocal next_id
        chat = {
            "id": next_id,
            "title": payload.title,
            "temperature": payload.temperature,
        }
        store[next_id] = chat
        next_id += 1
        return chat

    @router.get("", response_model=list[ChatResponse])
    def list_chats() -> list[dict]:
        return [store[cid] for cid in sorted(store.keys())]

    @router.get("/{chat_id}", response_model=ChatResponse)
    def get_chat(chat_id: int) -> dict:
        if chat_id not in store:
            raise HTTPException(status_code=404, detail="Chat not found")
        return store[chat_id]

    app.include_router(router)
    return app
""",
            "test_code": """from fastapi.testclient import TestClient
from solution import create_app


def test_create_and_get_chat_201_and_200():
    client = TestClient(create_app())
    resp = client.post("/chats", json={"title": "  RAG Helper  ", "temperature": 0.3})
    assert resp.status_code == 201
    data = resp.json()
    assert data == {"id": 1, "title": "RAG Helper", "temperature": 0.3}

    got = client.get("/chats/1")
    assert got.status_code == 200
    assert got.json()["title"] == "RAG Helper"


def test_missing_chat_returns_404():
    client = TestClient(create_app())
    resp = client.get("/chats/404")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Chat not found"


def test_validation_rejects_blank_title_and_bad_temperature():
    client = TestClient(create_app())
    assert client.post("/chats", json={"title": "   "}).status_code == 422
    assert client.post("/chats", json={"title": "Valid", "temperature": 2.5}).status_code == 422
    assert client.post("/chats", json={"title": "Valid", "temperature": -0.1}).status_code == 422


def test_list_chats_isolated_per_app_instance():
    c1 = TestClient(create_app())
    c2 = TestClient(create_app())
    c1.post("/chats", json={"title": "First"})
    c1.post("/chats", json={"title": "Second"})
    assert len(c1.get("/chats").json()) == 2
    assert c2.get("/chats").json() == []
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Путь внутри APIRouter",
                    "content": "При `APIRouter(prefix='/chats')` корневой маршрут пишется как `@router.post('')` (без слэша или с корректным путём), чтобы `POST /chats` не делал редирект.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Валидация пробелов в title",
                    "content": "Добавь `@field_validator('title')` с `@classmethod`, вызывай `value.strip()` и при пустой строке делай `raise ValueError(...)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Изоляция состояния внутри create_app",
                    "content": "Объявляй `store: dict[int, dict] = {}` и `next_id = 1` внутри `create_app()`, а не как глобальные переменные модуля.",
                },
            ],
        },
        {
            "id": "m4-l2-depends-pagination",
            "order": 2,
            "title": "Dependency Injection (Depends): БД, конфиг и пагинация",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 18,
            "theory_markdown": """### Dependency Injection — суперсила FastAPI

`Depends(...)` превращает зависимости (конфиг, сессия БД, пагинация, авторизация) в декларативные параметры функции:
1. **Переиспользование:** класс или функция `PaginationParams` с `Query(10, ge=1, le=50)` подключается одной строкой в 20 разных эндпоинтах.
2. **Тестируемость:** через `app.dependency_overrides[get_db] = mock_get_db` ты подменяешь продакшн PostgreSQL на in-memory заглушку в тестах без monkeypatching глобальных переменных!
3. **Yield-зависимости:** `def get_db(): db = connect(); try: yield db; finally: db.close()` гарантирует закрытие соединения даже при ошибке в эндпоинте.
""",
            "official_docs": {
                "title": "FastAPI Docs: Dependencies & Testing Overrides",
                "url": "https://fastapi.tiangolo.com/tutorial/dependencies/",
                "signature": "Annotated[Settings, Depends(get_settings)]",
                "ru_explanation": "FastAPI строит граф зависимостей (DAG) на каждый запрос, кеширует результат одной зависимости в рамках одного HTTP-запроса (use_cache=True) и поддерживает app.dependency_overrides для тестов.",
            },
            "notebook_prompt": {
                "note_number": "M4-02",
                "title": "Граф Depends и dependency_overrides",
                "what_to_draw": "Нарисуй дерево: Request -> endpoint(db=Depends(get_db), pg=Depends(PaginationParams), cfg=Depends(get_settings)) и стрелку подмены dependency_overrides в тестах.",
                "why_it_matters": "Без Depends тестирование эндпоинтов превращается в ад с глобальными переменными и утёкшими коннектами к базе.",
            },
            "interview_trap": {
                "question": "Что произойдёт, если две разные зависимости в одном запросе обе зависят от `get_db`, которая делает `yield session`?",
                "ideal_answer": "По умолчанию (`use_cache=True`) FastAPI вызовет `get_db` **один раз** за HTTP-запрос и передаст один и тот же `session` обеим зависимостям, а `finally:` выполнится после отправки ответа.",
            },
            "task_markdown": """Реализуй систему зависимостей и пагинации в `solution.py`:

1. Определи `AppSettings(BaseModel)` с полем `env: str = "prod"`.
2. Определи верхнеуровневые (модульные!) функции-зависимости, чтобы тесты могли переопределять их через `app.dependency_overrides`:
   - `get_settings() -> AppSettings` (по умолчанию возвращает `AppSettings(env="prod")`).
   - `get_items_store() -> list[dict]` (по умолчанию возвращает `[{"id": i, "name": f"doc-{i}"} for i in range(1, 26)]`).
3. Определи класс-зависимость `PaginationParams`:
   - `__init__(self, limit: int = Query(10, ge=1, le=50), offset: int = Query(0, ge=0))`
4. В `create_app() -> FastAPI` зарегистрируй `GET /items`, принимающий через `Depends`:
   - `items: list[dict] = Depends(get_items_store)`
   - `pagination: PaginationParams = Depends()`
   - `settings: AppSettings = Depends(get_settings)`
   И возвращающий:
   `{"env": settings.env, "total": len(items), "limit": pagination.limit, "offset": pagination.offset, "items": items[pagination.offset : pagination.offset + pagination.limit]}`
""",
            "starter_code": """from __future__ import annotations

from fastapi import Depends, FastAPI, Query
from pydantic import BaseModel


class AppSettings(BaseModel):
    env: str = "prod"


def get_settings() -> AppSettings:
    return AppSettings(env="prod")


def get_items_store() -> list[dict]:
    return [{"id": i, "name": f"doc-{i}"} for i in range(1, 26)]


class PaginationParams:
    def __init__(self, limit: int = 10, offset: int = 0) -> None:
        self.limit = limit
        self.offset = offset


def create_app() -> FastAPI:
    app = FastAPI()
    # TODO: add GET /items using Depends(get_items_store), Depends(), Depends(get_settings)
    return app
""",
            "reference_solution": r"""from __future__ import annotations

from fastapi import Depends, FastAPI, Query
from pydantic import BaseModel


class AppSettings(BaseModel):
    env: str = "prod"


def get_settings() -> AppSettings:
    return AppSettings(env="prod")


def get_items_store() -> list[dict]:
    return [{"id": i, "name": f"doc-{i}"} for i in range(1, 26)]


class PaginationParams:
    def __init__(
        self,
        limit: int = Query(10, ge=1, le=50),
        offset: int = Query(0, ge=0),
    ) -> None:
        self.limit = limit
        self.offset = offset


def create_app() -> FastAPI:
    app = FastAPI()

    @app.get("/items")
    def list_items(
        items: list[dict] = Depends(get_items_store),
        pagination: PaginationParams = Depends(),
        settings: AppSettings = Depends(get_settings),
    ) -> dict:
        sliced = items[pagination.offset : pagination.offset + pagination.limit]
        return {
            "env": settings.env,
            "total": len(items),
            "limit": pagination.limit,
            "offset": pagination.offset,
            "items": sliced,
        }

    return app
""",
            "test_code": """from fastapi.testclient import TestClient
from solution import AppSettings, create_app, get_items_store, get_settings


def test_default_pagination():
    client = TestClient(create_app())
    resp = client.get("/items")
    assert resp.status_code == 200
    body = resp.json()
    assert body["env"] == "prod"
    assert body["total"] == 25
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert len(body["items"]) == 10
    assert body["items"][0]["id"] == 1


def test_custom_limit_and_offset():
    client = TestClient(create_app())
    resp = client.get("/items?limit=5&offset=20")
    assert resp.status_code == 200
    body = resp.json()
    assert [x["id"] for x in body["items"]] == [21, 22, 23, 24, 25]


def test_pagination_bounds_validation():
    client = TestClient(create_app())
    assert client.get("/items?limit=0").status_code == 422
    assert client.get("/items?limit=51").status_code == 422
    assert client.get("/items?offset=-1").status_code == 422


def test_dependency_overrides():
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: AppSettings(env="test")
    app.dependency_overrides[get_items_store] = lambda: [{"id": 99, "name": "mock"}]
    client = TestClient(app)

    resp = client.get("/items")
    assert resp.status_code == 200
    assert resp.json() == {
        "env": "test",
        "total": 1,
        "limit": 10,
        "offset": 0,
        "items": [{"id": 99, "name": "mock"}],
    }
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Query-ограничения в PaginationParams",
                    "content": "Укажи `limit: int = Query(10, ge=1, le=50)` и `offset: int = Query(0, ge=0)` в `__init__` класса `PaginationParams`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Класс как зависимость",
                    "content": "В сигнатуре эндпоинта пиши `pagination: PaginationParams = Depends()` (без аргументов внутри `Depends`, FastAPI сам использует аннотацию типа).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Срез списка для пагинации",
                    "content": "Используй срез `items[pagination.offset : pagination.offset + pagination.limit]` и верни ровно ключи `env`, `total`, `limit`, `offset`, `items`.",
                },
            ],
        },
        {
            "id": "m4-l3-bearer-auth",
            "order": 3,
            "title": "Bearer Auth (HMAC/JWT) и разделение 401 vs 403",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 18,
            "theory_markdown": """### Аутентификация (401) vs Авторизация (403)

В FastAPI защиту маршрутов строят на цепочке зависимостей с **`HTTPBearer(auto_error=False)`**:
- **`401 Unauthorized`** (+ заголовок `WWW-Authenticate: Bearer`): клиент **не представился** или его токен подделан/просрочен.
- **`403 Forbidden`**: токен валиден (мы точно знаем, кто это), но у пользователя **недостаточно прав** (например, `role="user"` стучится в `/admin/metrics`).

**Как устроена подпись HS256/HMAC-токена внутри:**
1. JSON-payload кодируется в `urlsafe_b64encode` (без `=`).
2. Считается `hmac.new(secret.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()`.
3. Токен имеет вид `f"{payload_b64}.{sig}"`.
4. Проверка подписи ОБЯЗАТЕЛЬНО выполняется через **`hmac.compare_digest`**, чтобы исключить **timing-атаку**!
""",
            "official_docs": {
                "title": "FastAPI Docs: Security — HTTPBearer",
                "url": "https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPBearer",
                "signature": "security = HTTPBearer(auto_error=False)",
                "ru_explanation": "auto_error=False позволяет самому контролировать ответ 401 с заголовком WWW-Authenticate: Bearer вместо дефолтного 403, который в некоторых версиях FastAPI возвращал HTTPBearer.",
            },
            "notebook_prompt": {
                "note_number": "M4-03",
                "title": "401 Unauthorized vs 403 Forbidden + Timing-Safe Compare",
                "what_to_draw": "Нарисуй два ветвления после HTTPBearer: нет/битый/просроченный токен -> 401; валидный токен, но role != admin -> 403; role == admin -> 200.",
                "why_it_matters": "Путать 401 и 403 — частая ошибка в REST API, из-за которой фронтенд не понимает, нужно ли ему обновить токен (refresh) или показать экран «Нет доступа».",
            },
            "interview_trap": {
                "question": "Почему при проверке подписи токена нельзя сравнивать строки через `expected_sig == actual_sig`?",
                "ideal_answer": "Обычное `==` останавливается на первом несовпадающем байте, позволяя злоумышленнику по микросекундным замерам времени ответа подобрать подпись побайтово (timing attack). `hmac.compare_digest()` всегда работает за константное время.",
            },
            "task_markdown": """Реализуй Bearer-аутентификацию и проверку ролей в `solution.py`:

1. `create_token(sub: str, role: str, secret: str, ttl_seconds: int = 3600, now_fn: Callable[[], float] = time.time) -> str`:
   - Формирует payload `{"sub": sub, "role": role, "exp": int(now_fn()) + ttl_seconds}`.
   - Кодирует JSON в `base64.urlsafe_b64encode` (можешь оставлять или убирать `=`, главное декодировать симметрично).
   - Подписывает `payload_b64` через HMAC-SHA256 с ключом `secret` и возвращает `f"{payload_b64}.{sig_hex}"`.
2. `verify_token(token: str, secret: str, now_fn: Callable[[], float] = time.time) -> dict`:
   - Проверяет формат `payload_b64.sig_hex`, сверяет подпись через `hmac.compare_digest`.
   - Декодирует JSON и проверяет `claims["exp"] >= now_fn()` (если истёк — `raise ValueError("expired")`).
   - При любой ошибке формата/подписи/срока выбрасывает `ValueError`.
3. `create_app(secret: str = "dev-secret", now_fn: Callable[[], float] = time.time) -> FastAPI`:
   - Используй `HTTPBearer(auto_error=False)`.
   - Зависимость `get_current_user`: если заголовка нет или `verify_token` бросил `ValueError` -> `HTTPException(status_code=401, detail="Invalid or missing token", headers={"WWW-Authenticate": "Bearer"})`.
   - Зависимость `require_admin`: проверяет `user["role"] == "admin"`, иначе `HTTPException(status_code=403, detail="Admin role required")`.
   - `GET /me` -> защищён `get_current_user`, возвращает `{"sub": user["sub"], "role": user["role"]}`.
   - `GET /admin/metrics` -> защищён `require_admin`, возвращает `{"status": "ok", "admin": user["sub"]}`.
""",
            "starter_code": """from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


def create_token(
    sub: str,
    role: str,
    secret: str,
    ttl_seconds: int = 3600,
    now_fn: Callable[[], float] = time.time,
) -> str:
    raise NotImplementedError


def verify_token(
    token: str,
    secret: str,
    now_fn: Callable[[], float] = time.time,
) -> dict:
    raise NotImplementedError


def create_app(
    secret: str = "dev-secret",
    now_fn: Callable[[], float] = time.time,
) -> FastAPI:
    app = FastAPI()
    # TODO: wire HTTPBearer(auto_error=False), /me and /admin/metrics
    return app
""",
            "reference_solution": r"""from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_token(
    sub: str,
    role: str,
    secret: str,
    ttl_seconds: int = 3600,
    now_fn: Callable[[], float] = time.time,
) -> str:
    payload = {
        "sub": sub,
        "role": role,
        "exp": int(now_fn()) + ttl_seconds,
    }
    payload_b64 = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{sig}"


def verify_token(
    token: str,
    secret: str,
    now_fn: Callable[[], float] = time.time,
) -> dict:
    if "." not in token:
        raise ValueError("Malformed token")
    payload_b64, sig = token.split(".", 1)
    expected_sig = hmac.new(
        secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        raise ValueError("Invalid signature")
    try:
        claims = json.loads(_b64_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise ValueError("Invalid payload") from exc
    if float(claims.get("exp", -1)) < now_fn():
        raise ValueError("Token expired")
    return claims


def create_app(
    secret: str = "dev-secret",
    now_fn: Callable[[], float] = time.time,
) -> FastAPI:
    app = FastAPI()
    bearer = HTTPBearer(auto_error=False)

    def get_current_user(
        creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> dict:
        if creds is None or creds.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        try:
            return verify_token(creds.credentials, secret, now_fn=now_fn)
        except ValueError:
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing token",
                headers={"WWW-Authenticate": "Bearer"},
            )

    def require_admin(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin role required")
        return user

    @app.get("/me")
    def me(user: dict = Depends(get_current_user)) -> dict:
        return {"sub": user["sub"], "role": user["role"]}

    @app.get("/admin/metrics")
    def admin_metrics(user: dict = Depends(require_admin)) -> dict:
        return {"status": "ok", "admin": user["sub"]}

    return app
""",
            "test_code": """from fastapi.testclient import TestClient
from solution import create_app, create_token, verify_token


def test_missing_and_invalid_token_return_401():
    client = TestClient(create_app(secret="s1"))
    r1 = client.get("/me")
    assert r1.status_code == 401
    assert "Bearer" in r1.headers.get("www-authenticate", "")

    r2 = client.get("/me", headers={"Authorization": "Bearer garbage.sig"})
    assert r2.status_code == 401


def test_expired_token_rejected():
    clock = [1000.0]
    tok = create_token("u1", "user", "s1", ttl_seconds=30, now_fn=lambda: clock[0])
    client = TestClient(create_app(secret="s1", now_fn=lambda: clock[0]))

    assert client.get("/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
    clock[0] = 1031.0
    assert client.get("/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 401


def test_role_based_access_403_vs_200():
    clock = [500.0]
    user_tok = create_token("alice", "user", "s1", now_fn=lambda: clock[0])
    admin_tok = create_token("root", "admin", "s1", now_fn=lambda: clock[0])
    client = TestClient(create_app(secret="s1", now_fn=lambda: clock[0]))

    me_resp = client.get("/me", headers={"Authorization": f"Bearer {user_tok}"})
    assert me_resp.status_code == 200
    assert me_resp.json() == {"sub": "alice", "role": "user"}

    assert client.get("/admin/metrics", headers={"Authorization": f"Bearer {user_tok}"}).status_code == 403
    adm = client.get("/admin/metrics", headers={"Authorization": f"Bearer {admin_tok}"})
    assert adm.status_code == 200
    assert adm.json() == {"status": "ok", "admin": "root"}


def test_tampered_payload_fails_verify():
    tok = create_token("u1", "user", "secret")
    parts = tok.split(".")
    tampered = parts[0][:-1] + ("x" if parts[0][-1] != "x" else "y") + "." + parts[1]
    try:
        verify_token(tampered, "secret")
        assert False, "Expected ValueError"
    except ValueError:
        pass
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "HTTPBearer(auto_error=False)",
                    "content": "Передай `auto_error=False` в `HTTPBearer`, чтобы при отсутствии заголовка вручную бросать `HTTPException(status_code=401, headers={'WWW-Authenticate': 'Bearer'})`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Цепочка зависимостей",
                    "content": "`require_admin(user: dict = Depends(get_current_user))` сначала проверит токен (401), а затем роль (`!= 'admin'` -> 403).",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Проверка срока жизни exp",
                    "content": "Используй `now_fn()` внутри `create_token` и `verify_token`: `exp = int(now_fn()) + ttl_seconds`, и отклоняй при `float(claims['exp']) < now_fn()`.",
                },
            ],
        },
        {
            "id": "m4-l4-sse-streaming",
            "order": 4,
            "title": "Server-Sent Events (SSE) для стриминга токенов LLM",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 18,
            "theory_markdown": """### Почему LLM-стриминг использует SSE, а не WebSockets

Для одностороннего потока токенов от сервера к клиенту (как в ChatGPT/Gemini) стандарт индустрии — **Server-Sent Events (SSE)** поверх обычного HTTP:
- Ответ возвращается через **`StreamingResponse(async_gen(), media_type="text/event-stream")`**.
- Каждое событие строго заканчивается двойным переносом строки:
  `data: {"index": 0, "token": "Привет"}\n\n`
- Финал потока сигнализируется маркером `data: [DONE]\n\n`.
- Для продакшна за Nginx/Cloudflare обязательно ставят заголовки `Cache-Control: no-cache` и `X-Accel-Buffering: no`, чтобы прокси не буферизовал чанки до конца генерации.
""",
            "official_docs": {
                "title": "FastAPI Docs: Custom Response - StreamingResponse",
                "url": "https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse",
                "signature": "StreamingResponse(content=async_generator(), media_type='text/event-stream')",
                "ru_explanation": "StreamingResponse принимает async generator (или sync generator) и отправляет чанки по сети сразу после каждого yield, не дожидаясь полного ответа LLM.",
            },
            "notebook_prompt": {
                "note_number": "M4-04",
                "title": "Формат фрейма SSE (data: ...\\n\\n)",
                "what_to_draw": "Нарисуй HTTP response body с тремя чанками: `data: {\"index\":0,\"token\":\"Hi\"}\\n\\n` ... `data: [DONE]\\n\\n` и заголовки `Content-Type: text/event-stream` + `X-Accel-Buffering: no`.",
                "why_it_matters": "Если забыть двойной \\n\\n или X-Accel-Buffering: no, фронтенд получит весь ответ одним куском через 10 секунд вместо плавной печати токенов.",
            },
            "interview_trap": {
                "question": "Что произойдёт, если клиент закроет соединение во время SSE-стриминга LLM, и как сэкономить токены?",
                "ideal_answer": "Starlette/Uvicorn отменяет async-генератор через `asyncio.CancelledError` (или можно проверять `await request.is_disconnected()`). В блоке `try ... finally` генератора нужно закрыть upstream-стрим к LLM-провайдеру, чтобы не платить за генерацию токенов, которые никто не читает.",
            },
            "task_markdown": """Реализуй SSE-стриминг в `solution.py`:

1. Определи модель `StreamRequest(BaseModel)` с полем `prompt: str = Field(..., min_length=1)`.
2. Напиши вспомогательный async-генератор `format_sse_events(tokens: AsyncIterator[str]) -> AsyncIterator[str]`:
   - Для каждого токена с индексом `i` (начиная с `0`) выдаёт строку:
     `f"data: {json.dumps({'index': i, 'token': tok}, ensure_ascii=False)}\\n\\n"`
   - После окончания токенов выдаёт финальный маркер:
     `"data: [DONE]\\n\\n"`
3. В `create_app(token_streamer: Callable[[str], AsyncIterator[str]] | None = None) -> FastAPI`:
   - Если `token_streamer is None`, используй дефолтный async-генератор, который дробит `prompt.split()` и выдаёт слова.
   - Зарегистрируй `POST /stream`:
     - Принимает `payload: StreamRequest`.
     - Возвращает `StreamingResponse(format_sse_events(token_streamer(payload.prompt)), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`.
""",
            "starter_code": """from __future__ import annotations

import json
from typing import AsyncIterator, Callable

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field


class StreamRequest(BaseModel):
    prompt: str = Field(..., min_length=1)


async def format_sse_events(tokens: AsyncIterator[str]) -> AsyncIterator[str]:
    raise NotImplementedError
    yield ""


def create_app(
    token_streamer: Callable[[str], AsyncIterator[str]] | None = None,
) -> FastAPI:
    app = FastAPI()
    # TODO: add POST /stream returning StreamingResponse
    return app
""",
            "reference_solution": r"""from __future__ import annotations

import json
from typing import AsyncIterator, Callable

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field


class StreamRequest(BaseModel):
    prompt: str = Field(..., min_length=1)


async def _default_streamer(prompt: str) -> AsyncIterator[str]:
    for word in prompt.split():
        yield word


async def format_sse_events(tokens: AsyncIterator[str]) -> AsyncIterator[str]:
    index = 0
    async for tok in tokens:
        payload = json.dumps({"index": index, "token": tok}, ensure_ascii=False)
        yield f"data: {payload}\n\n"
        index += 1
    yield "data: [DONE]\n\n"


def create_app(
    token_streamer: Callable[[str], AsyncIterator[str]] | None = None,
) -> FastAPI:
    app = FastAPI()
    streamer = token_streamer or _default_streamer

    @app.post("/stream")
    async def stream_tokens(payload: StreamRequest) -> StreamingResponse:
        return StreamingResponse(
            format_sse_events(streamer(payload.prompt)),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    return app
""",
            "test_code": r"""import json
from fastapi.testclient import TestClient
from solution import create_app


def test_sse_streams_indexed_json_and_done():
    async def fake_llm(prompt: str):
        for chunk in ["AI", " ", "2027"]:
            yield chunk

    client = TestClient(create_app(token_streamer=fake_llm))
    with client.stream("POST", "/stream", json={"prompt": "go"}) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        assert resp.headers.get("cache-control") == "no-cache"
        assert resp.headers.get("x-accel-buffering") == "no"
        body = resp.read().decode("utf-8")

    frames = [f for f in body.strip().split("\n\n") if f]
    assert len(frames) == 4
    assert json.loads(frames[0].removeprefix("data: ")) == {"index": 0, "token": "AI"}
    assert json.loads(frames[1].removeprefix("data: ")) == {"index": 1, "token": " "}
    assert json.loads(frames[2].removeprefix("data: ")) == {"index": 2, "token": "2027"}
    assert frames[3] == "data: [DONE]"


def test_default_streamer_splits_prompt():
    client = TestClient(create_app())
    with client.stream("POST", "/stream", json={"prompt": "hello world"}) as resp:
        assert resp.status_code == 200
        lines = [ln for ln in resp.iter_lines() if ln.startswith("data: ")]
    assert len(lines) == 3
    assert json.loads(lines[0].removeprefix("data: ")) == {"index": 0, "token": "hello"}
    assert json.loads(lines[1].removeprefix("data: ")) == {"index": 1, "token": "world"}
    assert lines[2] == "data: [DONE]"


def test_empty_prompt_rejected_422():
    client = TestClient(create_app())
    assert client.post("/stream", json={"prompt": ""}).status_code == 422


def test_unicode_tokens_preserved():
    async def ru_llm(_: str):
        yield "Привет"

    client = TestClient(create_app(token_streamer=ru_llm))
    with client.stream("POST", "/stream", json={"prompt": "hi"}) as resp:
        lines = [ln for ln in resp.iter_lines() if ln.startswith("data: ")]
    assert json.loads(lines[0].removeprefix("data: ")) == {"index": 0, "token": "Привет"}
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Двойной перенос строки в SSE",
                    "content": "Каждый фрейм SSE должен заканчиваться `\\n\\n`: `f'data: {json_str}\\n\\n'`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Финал потока [DONE]",
                    "content": "После цикла `async for tok in tokens:` обязательно сделай `yield 'data: [DONE]\\n\\n'`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Заголовки против буферизации",
                    "content": "Передай в `StreamingResponse` `media_type='text/event-stream'` и `headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'}`.",
                },
            ],
        },
        {
            "id": "m4-l5-middleware-errors",
            "order": 5,
            "title": "HTTP Middleware (Request-ID, Timing) и единый формат ошибок",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 20,
            "theory_markdown": """### Observability & Unified Error Contracts

В продакшне каждый HTTP-запрос должен быть прослеживаемым (**tracing**) и возвращать предсказуемый формат ошибок:
1. **Middleware (`@app.middleware("http")`)**:
   - Берёт входящий `X-Request-ID` или генерирует `uuid.uuid4().hex`.
   - Сохраняет `request.state.request_id`, чтобы им могли пользоваться хендлеры и обработчики ошибок!
   - Замеряет время через `time.perf_counter()`, добавляя `X-Request-ID` и `X-Process-Time-Ms` в `response.headers`.
2. **Единый Error Envelope**:
   Вместо разных форматов от 422, 404 и бизнес-ошибок регистрируют `@app.exception_handler(DomainError)` и `@app.exception_handler(RequestValidationError)`, возвращая единый JSON `{"error": {"code": ..., "message": ..., "request_id": ...}}` — и даже на ошибке Middleware проставит заголовки!
""",
            "official_docs": {
                "title": "FastAPI Docs: Middleware & Handling Errors",
                "url": "https://fastapi.tiangolo.com/tutorial/middleware/",
                "signature": "@app.middleware('http') async def add_timing(request: Request, call_next)",
                "ru_explanation": "HTTP middleware оборачивает каждый запрос: код до await call_next(request) выполняется на входе, код после — на выходе при формировании response.",
            },
            "notebook_prompt": {
                "note_number": "M4-05",
                "title": "Middleware + request.state + Exception Handler",
                "what_to_draw": "Нарисуй луковицу (onion model): Middleware (ставит request.state.request_id) -> Router -> DomainError -> ExceptionHandler (читает request.state.request_id) -> Middleware (добавляет X-Process-Time-Ms).",
                "why_it_matters": "Позволяет клиенту прислать один Request-ID из UI ошибки и за 2 секунды найти полный стек логов в системе мониторинга.",
            },
            "interview_trap": {
                "question": "Почему для замера длительности HTTP-запроса нужно использовать `time.perf_counter()`, а не `time.time()`?",
                "ideal_answer": "`time.time()` привязано к системным часам и может прыгнуть назад/вперёд из-за NTP-синхронизации. `time.perf_counter()` — монотонный таймер высокого разрешения, защищённый от скачков времени.",
            },
            "task_markdown": """Реализуй наблюдаемость и единую обработку ошибок в `solution.py`:

1. Определи класс исключения `DomainError(Exception)`:
   - `__init__(self, code: str, message: str, status_code: int = 400)`
2. В `create_app() -> FastAPI`:
   - Зарегистрируй `@app.middleware("http")`:
     - Читает `request.headers.get("X-Request-ID")`; если пусто — генерирует `uuid.uuid4().hex`.
     - Сохраняет `request.state.request_id = req_id`.
     - Замеряет `start = time.perf_counter()`, вызывает `response = await call_next(request)`.
     - Проставляет `response.headers["X-Request-ID"] = req_id` и `response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - start) * 1000:.2f}"`.
   - Зарегистрируй `@app.exception_handler(DomainError)`:
     - Возвращает `JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.code, "message": exc.message, "request_id": getattr(request.state, "request_id", None)}})`.
   - Зарегистрируй `@app.exception_handler(RequestValidationError)`:
     - Возвращает `JSONResponse(status_code=422, content={"error": {"code": "VALIDATION_ERROR", "message": "Invalid request payload", "request_id": getattr(request.state, "request_id", None)}})`.
   - Эндпоинты:
     - `GET /ping` -> `{"ok": True}`
     - `GET /quota-check/{tokens}` -> если `tokens > 1000`, бросает `DomainError("QUOTA_EXCEEDED", "Token limit exceeded", status_code=429)`, иначе возвращает `{"allowed": True, "tokens": tokens}`.
     - `POST /echo` с Pydantic моделью `{"text": str (min_length=1)}` -> возвращает `{"text": payload.text}` (при невалидном теле сработает `RequestValidationError`).
""",
            "starter_code": """from __future__ import annotations

import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class DomainError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class EchoRequest(BaseModel):
    text: str = Field(..., min_length=1)


def create_app() -> FastAPI:
    app = FastAPI()
    # TODO: add middleware, exception handlers, /ping, /quota-check/{tokens}, /echo
    return app
""",
            "reference_solution": r"""from __future__ import annotations

import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class DomainError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class EchoRequest(BaseModel):
    text: str = Field(..., min_length=1)


def create_app() -> FastAPI:
    app = FastAPI()

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = req_id
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "request_id": getattr(request.state, "request_id", None),
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request payload",
                    "request_id": getattr(request.state, "request_id", None),
                }
            },
        )

    @app.get("/ping")
    async def ping() -> dict:
        return {"ok": True}

    @app.get("/quota-check/{tokens}")
    async def quota_check(tokens: int) -> dict:
        if tokens > 1000:
            raise DomainError("QUOTA_EXCEEDED", "Token limit exceeded", status_code=429)
        return {"allowed": True, "tokens": tokens}

    @app.post("/echo")
    async def echo(payload: EchoRequest) -> dict:
        return {"text": payload.text}

    return app
""",
            "test_code": """from fastapi.testclient import TestClient
from solution import create_app


def test_request_id_generated_and_propagated():
    client = TestClient(create_app())

    r1 = client.get("/ping")
    assert r1.status_code == 200
    assert r1.headers.get("X-Request-ID")
    assert float(r1.headers.get("X-Process-Time-Ms")) >= 0.0

    r2 = client.get("/ping", headers={"X-Request-ID": "trace-abc-99"})
    assert r2.headers.get("X-Request-ID") == "trace-abc-99"


def test_domain_error_uses_unified_envelope_with_request_id():
    client = TestClient(create_app())
    r = client.get("/quota-check/5000", headers={"X-Request-ID": "req-err-1"})
    assert r.status_code == 429
    assert r.headers.get("X-Request-ID") == "req-err-1"
    assert r.json() == {
        "error": {
            "code": "QUOTA_EXCEEDED",
            "message": "Token limit exceeded",
            "request_id": "req-err-1",
        }
    }


def test_validation_error_uses_unified_envelope():
    client = TestClient(create_app())
    r = client.post("/echo", json={"text": ""}, headers={"X-Request-ID": "req-val-1"})
    assert r.status_code == 422
    assert r.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Invalid request payload",
            "request_id": "req-val-1",
        }
    }


def test_valid_quota_and_echo():
    client = TestClient(create_app())
    assert client.get("/quota-check/200").json() == {"allowed": True, "tokens": 200}
    assert client.post("/echo", json={"text": "hello"}).json() == {"text": "hello"}
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Сохранение request_id в request.state",
                    "content": "Запиши `request.state.request_id = req_id` до вызова `await call_next(request)`, тогда оба `exception_handler` смогут его прочитать.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Перехват 422 Validation Error",
                    "content": "Импортируй `RequestValidationError` из `fastapi.exceptions` и зарегистрируй `@app.exception_handler(RequestValidationError)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Структура JSONResponse",
                    "content": "Оба обработчика должны возвращать `JSONResponse` со структурой `{'error': {'code': ..., 'message': ..., 'request_id': ...}}`.",
                },
            ],
        },
    ],
}
