# NexusAI Stage 1: Chunk Parser, Pydantic Schemas & Retry Wrapper

Этап **Module 5 (`Strong Junior`)** закладывает фундамент конвейера инжестии документов **NexusAI**: потоковое разбиение текста в `O(1)` памяти, строгую валидацию контрактов на **Pydantic v2** и отказоустойчивое выполнение с экспоненциальным backoff.

## Артефакты этапа (`deliverables`)

1. **`schemas.py`**
   - `DocumentChunk(BaseModel)` — поля `doc_id`, `chunk_index >= 0`, `text`, `source`, `tags` (нормализация тегов: strip, lowercase, удаление пустых и дубликатов).
   - `IngestionBatchResult(BaseModel)` — агрегация валидных чанков (`valid_chunks`) и ошибок валидации (`errors`).
2. **`parser.py`**
   - `stream_chunks(...)` — ленивый генератор чанков документа без загрузки всего файла в память.
   - `parse_raw_records(records) -> IngestionBatchResult` — потоковая валидация записей через `DocumentChunk` с изоляцией битых записей.
3. **`retry.py`**
   - `retry_with_backoff(...)` — параметризованный декоратор повторов при транзиентных сбоях.
   - `timed_ingestion(...)` — контекстный менеджер измерения длительности и безопасного завершения шага инжестии.

## Схема для бумажной тетради

```text
[Raw Text] --(stream_chunks: O(1) RAM)--> [DocumentChunk (Pydantic v2)]
           --(retry_with_backoff + timed_ingestion)--> [IngestionBatchResult(valid_chunks, errors)]
```

## Проверка этапа

Откройте карточку **Boss M5** в веб-интерфейсе AI Engineer Forge и нажмите **«Проверить проект»** (изолированный прогон `pytest` против `student_workspace/nexus_ai/stage_1_core/`).
