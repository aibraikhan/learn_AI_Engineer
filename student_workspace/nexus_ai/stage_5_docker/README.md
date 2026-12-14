# NexusAI Stage 5: Production Infra, Config, Limiter & Cache

Этап **Module 9 (`Middle`)** закрывает инфраструктурный контур **NexusAI**: строгую конфигурацию с маскированием секретов, алгоритмы rate limiting и кэширования, а также hardened multi-stage контейнеризацию с healthchecks.

## Артефакты этапа (`deliverables`)

1. **`config.py`**
   - `NexusConfig(BaseModel)` и `load_config(env)` — валидация `database_url`, `redis_url`, `api_secret` (длина `>= 16`), `environment` (`dev | staging | prod`) и обязательное маскирование секретов в `repr()`, `str()` и `safe_dict()`.
2. **`rate_limiter.py`**
   - `SlidingWindowLimiter` (`allow(key) -> dict`) — точное скользящее окно лимитирования запросов (алгоритмический аналог Redis `ZSET`).
   - `TTLCache` (`set`, `get`, `stats`) — кэш с истечением TTL, LRU-вытеснением и метриками hit/miss rate.
3. **`Dockerfile`**
   - Multi-stage сборка (`builder -> slim runtime`) с кэшированием зависимостей, `HEALTHCHECK` и запуском под non-root `USER`.
4. **`docker-compose.yml`**
   - Топология сервисов `pgvector` + `redis` + `api` с healthchecks и `depends_on: condition: service_healthy`.

## Схема для бумажной тетради

```text
[Dockerfile: builder -> slim non-root runtime]
[Compose: pgvector(healthy) + redis(healthy) -> api(NexusConfig + SlidingWindowLimiter + TTLCache)]
```

## Проверка этапа

Откройте карточку **Boss M9** в веб-интерфейсе AI Engineer Forge и нажмите **«Проверить проект»**.
