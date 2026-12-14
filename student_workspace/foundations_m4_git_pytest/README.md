# Boss M4: Резолвер конфликтов Git 3-Way Merge и HTTP-клиент квот

Финальный проект модуля **Инженерная база: Git, Pytest (моки) и основы SQL + HTTP (M4)**.  
Здесь соединяются два ежедневных инструмента бэкенд-разработчика: работа с историей и слияниями Git и надёжная интеграция с внешним HTTP API без хрупких сетевых тестов.

## Где писать код

Открой файл [merge_and_client.py](merge_and_client.py) и реализуй два класса:

1. **`ConflictResolver`**:
   - `find_merge_base(commits, head_a, head_b)` — поиск ближайшего общего предка в графе коммитов (DAG) через BFS.
   - `merge_configs(base_lines, ours_lines, theirs_lines, strategy="manual")` — построчный 3-way merge с поддержкой маркеров конфликта (`manual`), а также авторазрешения `ours` и `theirs` (аналог `git merge -X ours / theirs`).
2. **`QuotaApiClient`**:
   - `get_quota(user_id)` — `GET /quotas/{user_id}` с `Authorization: Bearer <token>`, повторами только на `429 Too Many Requests` и мгновенными ошибками на `401`/`404`.
   - `reserve_tokens(user_id, amount, idempotency_key)` — идемпотентный `POST /quotas/{user_id}/reserve` с заголовком `Idempotency-Key`, предвалидацией аргументов и безопасным повтором при `429`.

## Как проверить решение

Нажми **Проверить Boss Stage** на карточке модуля **M4** в веб-интерфейсе платформы или запусти `pytest`.
