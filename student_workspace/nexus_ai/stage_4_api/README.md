# NexusAI Stage 4: FastAPI Gateway с Auth, DI и SSE

Этап **Module 8 (`Strong Junior`)** оборачивает ядро **NexusAI** в продакшн-готовый HTTP-шлюз на **FastAPI** с беззависимостной HMAC-SHA256 аутентификацией, Dependency Injection, middleware-трассировкой и Server-Sent Events (SSE) стримингом.

## Артефакты этапа (`deliverables`)

1. **`auth.py`**
   - `create_access_token(user_id, role, secret, ttl_seconds=3600, now_fn=time.time)` — генерация подписанного HMAC-SHA256 токена.
   - `verify_access_token(token, secret, now_fn=time.time) -> dict` — constant-time проверка подписи, формата и срока действия (`exp`), выбрасывающая `ValueError` при подделке или истечении.
2. **`app.py`**
   - `create_nexus_app(...)` — фабрика FastAPI-приложения с:
     - `GET /health` и защищёнными эндпоинтами с `HTTPBearer` (`401` vs `403`);
     - HTTP middleware для `X-Request-ID` и `X-Process-Time-Ms`;
     - SSE-стримингом ответов (`text/event-stream`) и единым форматом JSON-ошибок.

## Схема для бумажной тетради

```text
Client -> Middleware (X-Request-ID start)
       -> Security Dependency (HTTPBearer -> verify_access_token)
       -> Route Handler / SSE Generator
       -> Middleware (X-Process-Time-Ms)
```

## Проверка этапа

Откройте карточку **Boss M8** в веб-интерфейсе AI Engineer Forge и нажмите **«Проверить проект»**.
