# NexusAI Stage 7: Hybrid RAG Retriever & Citation Engine

Этап **Module 11 (`Middle`)** реализует продакшн-движок **Hybrid RAG** для **NexusAI**: семантический чанкинг Markdown с сохранением иерархии заголовков, слияние векторного и лексического поиска через RRF и строгую верификацию цитат.

## Артефакты этапа (`deliverables`)

1. **`chunker.py`**
   - `chunk_markdown(text, doc_id, chunk_size=300, overlap=50)` — разбиение документов с сохранением секций (`section`) и стабильных `chunk_id`.
2. **`hybrid_search.py`**
   - `cosine_similarity(vec_a, vec_b)` и `dense_search(query_vec, chunks, top_k=5)` — математика косинусного поиска (семантика `pgvector <=>`).
   - `keyword_search(query, chunks, top_k=5)` — лексический поиск (IDF-взвешенное ранжирование).
   - `hybrid_rrf_search(...)` — объединение Dense + Sparse выдачи по формуле Reciprocal Rank Fusion (`1 / (k + rank)`).
   - `build_grounded_context(...)` и `verify_citations(answer, allowed_ids)` — сборка контекста с `[chunk_id]` и проверка отсутствия галлюцинированных ссылок.

## Схема для бумажной тетради

```text
Markdown -> chunk_markdown -> [dense_search (pgvector <=>) || keyword_search]
         -> hybrid_rrf_search (1/(60+rank)) -> build_grounded_context -> LLM -> verify_citations
```

## Проверка этапа

Тесты работают офлайн через инъекцию `embed_fn`. Откройте карточку **Boss M11** в UI и нажмите **«Проверить проект»**.
