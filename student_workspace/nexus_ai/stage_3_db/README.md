# NexusAI Stage 3: Chat & Token Billing Repository

Этап **Module 7 (`Strong Junior`)** реализует реляционный слой хранения данных **NexusAI**: нормализованную SQL-схему с ограничениями целостности и безопасный транзакционный репозиторий чатов и биллинга токенов.

## Артефакты этапа (`deliverables`)

1. **`schema.sql`**
   - Таблицы `users`, `chats`, `messages`, `token_ledger` с `FOREIGN KEY`, `UNIQUE` и `CHECK` ограничениями (`prompt_tokens >= 0`, `completion_tokens >= 0`) и индексами под аналитические запросы (совместимо с локальным `sqlite3` и PostgreSQL DDL).
2. **`repository.py`**
   - `NexusStorage(conn)` — слой доступа к данным без SQL-инъекций (только параметризованные запросы):
     - `apply_schema(schema_path)` — применение DDL-схемы;
     - `create_user(email, plan="free")`, `create_chat(user_id, title)`;
     - `record_turn(...)` — атомарная запись сообщений и строки биллинга в единой транзакции;
     - `get_user_usage_summary(user_id)` — агрегация потребления токенов по пользователю;
     - `get_latest_message_per_chat(user_id)` — выборка последнего сообщения в каждом чате (оконные функции / подзапросы).

## Схема для бумажной тетради

```text
users (1) ---> (N) chats (1) ---> (N) messages
                     |
                     +---------> (N) token_ledger
   [=== Transaction Boundary вокруг record_turn() ===]
```

## Проверка этапа

Откройте карточку **Boss M7** в веб-интерфейсе AI Engineer Forge и нажмите **«Проверить проект»**.
