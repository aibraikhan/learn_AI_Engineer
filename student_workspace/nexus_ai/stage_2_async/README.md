# NexusAI Stage 2: Async Batch Ingestor & Token Streamer

Этап **Module 6 (`Strong Junior`)** переводит ядро **NexusAI** в неблокирующий асинхронный режим на `asyncio`: управляемый параллелизм через `Semaphore`, таймауты с изоляцией сбоев и асинхронный потоковый конвейер токенов.

## Артефакты этапа (`deliverables`)

1. **`ingestor.py`**
   - `AsyncDocumentIngestor(max_concurrency=4, timeout_s=2.0)` — валидирует параметры (`max_concurrency >= 1`, `timeout_s > 0`).
   - `async def ingest_batch(...)` — конкурентная обработка батча документов через `asyncio.Semaphore`, `asyncio.wait_for` и `asyncio.gather(..., return_exceptions=True)` с разделением результатов на `succeeded` и `failed`.
2. **`streamer.py`**
   - `async def stream_llm_tokens(...)` — асинхронный генератор потоковой выдачи токенов.
   - `async def stream_through_queue(...)` — конвейер `Producer -> asyncio.Queue(maxsize) -> Consumer` с backpressure и корректным sentinel-завершением.

## Схема для бумажной тетради

```text
[doc_ids] -> asyncio.Semaphore(N) + wait_for(timeout) + gather(return_exceptions=True) -> {succeeded, failed}
[raw_stream] --(Producer Task)--> [asyncio.Queue(maxsize)] --(transform_fn)--> [async for token]
```

## Проверка этапа

Откройте карточку **Boss M6** в веб-интерфейсе AI Engineer Forge и нажмите **«Проверить проект»**.
