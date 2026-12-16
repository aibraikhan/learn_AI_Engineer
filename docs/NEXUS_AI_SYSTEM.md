# Сквозная архитектура портфолио-проекта NexusAI (M1–M15)

Чтобы по итогам обучения у вас был не набор учебных скриптов, а **единый коммерческий Python Backend + AI сервис**, который можно показать на GitHub и защитить на собеседовании, ниже зафиксирована сквозная стыковка всех 15 Boss-этапов и план их объединения в Фазе 3.

---

## 1. От фундамента к единому сервису

* **Junior (`M1–M4` — `student_workspace/foundations_m1..m4`):** 4 автономных мини-проекта, которые доводят до автоматизма чистые функции, структуры данных, работу с файлами/JSON, DSA (`O(1)` индекс, `bisect`, DAG), 3-way merge и тестирование HTTP-клиентов с моками.
* **Strong Junior → Middle → Senior (`M5–M15` — `student_workspace/nexus_ai/stage_1..11`):** 11 слоёв одного AI-сервиса **NexusAI** — корпоративной платформы базы знаний и автономных AI-агентов с защитой, оценкой качества и поддержкой open-weights моделей.

```mermaid
flowchart TD
    S1["Stage 1 (M5)\nschemas · parser · retry"] --> S2["Stage 2 (M6)\nAsyncDocumentIngestor · Token Streamer"]
    S2 --> S3["Stage 3 (M7)\nschema.sql · NexusStorage (SQL + Billing)"]
    S3 --> S4["Stage 4 (M8)\nFastAPI Gateway · HMAC Auth · SSE"]
    S5["Stage 5 (M9)\nNexusConfig · SlidingWindowLimiter · TTLCache · Docker"] --> S4
    S4 --> S6["Stage 6 (M10)\nNexusGateway (Gemini/GGUF Fallback) · Tool Loop"]
    S4 --> S7["Stage 7 (M11)\nHybrid RAG (Dense + Sparse + RRF + Citations)"]
    S6 --> S8["Stage 8 (M12)\nAgentGraph (HITL) · MCPServer · Messenger/CRM · Evals"]
    S7 --> S8
    S6 --> S9["Stage 9 (M13)\nOpen-Weights Harness (vLLM/ChatML) · Batch UGC"]
    S9 --> S10["Stage 10 (M14)\nSFT/DPO Dataset Pipeline · LoRA Math · Eval Gate"]
    S8 --> S11["Stage 11 (M15)\nRed-Team Scanner (Garak/PyRIT) · HybridGPURouter"]
    S9 --> S11
```

---

## 2. Таблица контрактов между этапами (`Stage 1 → Stage 11`)

| Этап | Папка в `student_workspace/nexus_ai/` | Главные экспорты | Что отдаёт следующему этапу |
|---|---|---|---|
| **Stage 1** | [`stage_1_core/`](../student_workspace/nexus_ai/stage_1_core/README.md) | `DocumentChunk`, `IngestionBatchResult`, `stream_chunks`, `retry_with_backoff` | Валидированные чанки и декоратор ретраев для Stage 2 и Stage 7 |
| **Stage 2** | [`stage_2_async/`](../student_workspace/nexus_ai/stage_2_async/README.md) | `AsyncDocumentIngestor`, `stream_llm_tokens`, `stream_through_queue` | Асинхронный батч-импорт и потоковая передача токенов для Stage 4 |
| **Stage 3** | [`stage_3_db/`](../student_workspace/nexus_ai/stage_3_db/README.md) | `schema.sql`, `NexusStorage` | Персистентное хранилище чатов и биллинга токенов для Stage 4 |
| **Stage 4** | [`stage_4_api/`](../student_workspace/nexus_ai/stage_4_api/README.md) | `create_access_token`, `verify_access_token`, `create_nexus_app` | HTTP API-шлюз, аутентификация и SSE-стриминг |
| **Stage 5** | [`stage_5_docker/`](../student_workspace/nexus_ai/stage_5_docker/README.md) | `NexusConfig`, `SlidingWindowLimiter`, `TTLCache`, `Dockerfile`, `docker-compose.yml` | Конфигурация, лимиты, кэш и контейнеризация всего сервиса |
| **Stage 6** | [`stage_6_llm/`](../student_workspace/nexus_ai/stage_6_llm/README.md) | `NexusGateway`, `trim_context`, `generate_structured`, `run_tool_loop` | Единый отказоустойчивый клиент LLM (Gemini / GGUF / Mock) |
| **Stage 7** | [`stage_7_rag/`](../student_workspace/nexus_ai/stage_7_rag/README.md) | `chunk_markdown`, `hybrid_rrf_search`, `build_grounded_context`, `verify_citations` | Гибридный поиск по базе знаний с проверкой цитат |
| **Stage 8** | [`stage_8_agents_mcp/`](../student_workspace/nexus_ai/stage_8_agents_mcp/README.md) | `AgentGraph`, `MCPServer`, `detect_prompt_injection`, `redact_pii`, `evaluate_faithfulness`, `verify_telegram_secret`, `verify_whatsapp_signature`, `MessengerInbox`, `CRMBridge`, `summarize_agent_eval` (`messenger_crm.py`) | Агентный граф с HITL, мессенджер-шлюзом, MCP/CRM-мостом и метриками качества |
| **Stage 9** | [`stage_9_vllm_harness/`](../student_workspace/nexus_ai/stage_9_vllm_harness/README.md) | `OpenWeightsHarness`, `BatchUGCScorer` | Инференс открытых моделей (`vLLM`/`Ollama`), борьба с ложными отказами, batch-оценка |
| **Stage 10** | [`stage_10_lora_dpo/`](../student_workspace/nexus_ai/stage_10_lora_dpo/README.md) | `LoRALinear`, `clean_sft_dataset`, `compute_dpo_loss`, `evaluate_adapter_promotion` | Пайплайн подготовки данных и гейт выкатки LoRA/DPO-адаптера |
| **Stage 11** | [`stage_11_red_team/`](../student_workspace/nexus_ai/stage_11_red_team/README.md) | `run_redteam_scan`, `ToolCapabilityGuard`, `verify_generated_python`, `HybridGPURouter` | Автоматический Red-Team аудит и отказоустойчивый GPU-балансировщик |

---

## 3. Сквозная интеграция и боевые Backend-лабы (Реализовано в Фазе 3)

Каждый этап по-прежнему проверяется автономно, чтобы вы могли сдавать их по очереди без блокировок, а поверх них в **Фазе 3** реализованы три элемента коммерческого уровня:

1. **Единый запускаемый пакет [`student_workspace/nexus_ai/`](../student_workspace/nexus_ai/service.py):**
   * [`pyproject.toml`](../student_workspace/nexus_ai/pyproject.toml), [`service.py`](../student_workspace/nexus_ai/service.py) (`STAGE_REGISTRY`, `check_stage_readiness()`, `NexusAIService` с DI и `from_workspace()`) и [`tests/test_end_to_end_pipeline.py`](../student_workspace/nexus_ai/tests/test_end_to_end_pipeline.py) — сквозной сценарий: *rate-limit (`Stage 5`) → prompt-injection & PII guard (`Stage 8`) → Hybrid RAG с цитатами (`Stage 7`) → LLM Gateway (`Stage 6`) → faithfulness eval (`Stage 8`) → аудит-лог (`Stage 3`)*.
2. **Web-редактор Boss-проектов в UI:**
   * Безопасные эндпоинты `GET/POST /api/boss/{boss_id}/files` (строгий whitelist `boss.deliverables`, защита от symlink и Path Traversal через `Path.resolve().is_relative_to()`, атомарная запись и аудит `BOSS_FILE_SAVED`) и вкладка **«Редактор файлов»** с Monaco Editor и `⌘S` внутри [`BossArenaModal.tsx`](../frontend/src/components/BossArenaModal.tsx).
3. **Дополнительные «боевые» Backend-, Context-, Multimodal- и Agent-лабы (90 → 103 урока):**
   * **`M7-07` (`m7-l7-sql-explain-n-plus-one`):** чтение `EXPLAIN QUERY PLAN`, устранение `SCAN` составным индексом `idx_messages_chat_created` и лечение проблемы `N+1` одним `LEFT JOIN + GROUP BY` (проверяется реальным счётчиком SQL-запросов через `conn.set_trace_callback`).
   * **`M7-08` (`m7-l8-optimistic-locking-idempotency`):** защита от `lost update` через `optimistic locking` (`version = version + 1`) и защита от двойного списания токенов через таблицу `idempotency_keys`.
   * **`M7-09` (`m7-l9-sqlalchemy2-alembic-patterns`):** `SQLAlchemy 2.0` Async ORM (`create_async_engine`, `async_sessionmaker(expire_on_commit=False)`, `selectinload`) и паттерны миграций `Alembic` (боевой шаблон — в [`docs/LIVE_PRODUCTION_DEPLOY.md`](./LIVE_PRODUCTION_DEPLOY.md)).
   * **`M8-06` (`m8-l6-fastapi-rbac-idor-guard`):** реальная фабрика FastAPI-зависимости `require_permission(permission)` + ABAC anti-IDOR проверка границ когорты (`401` / `403` / `200`, по стандарту [`docs/RBAC_AND_SECURITY.md`](./RBAC_AND_SECURITY.md)).
   * **`M10-06` (`m10-l6-context-engineering-prompt-caching-bpe`):** `Context Engineering` — `BPE`-токенизация, стабильность системного префикса и `API Prompt Caching` с расчётом экономии.
   * **`M11-07` (`m11-l7-multimodal-voice-vision-pdf`):** мультимодальный пайплайн `Voice STT/TTS`, `Vision JSON`-извлечение и `Layout-Aware PDF/OCR`.
   * **`M12-07`–`M12-12` (`stage_8_agents_mcp/messenger_crm.py` и агентный слой):** боевой пайплайн коммерческого мессенджер-агента — верификация вебхуков Telegram/WhatsApp + дедуп и debounce (`m12-l7-messenger-webhook-gateway`), PostgreSQL/SQLite Checkpointer и адаптер amoCRM с OAuth2 refresh / rate-limit / HITL (`m12-l8-langgraph-checkpointer-amocrm`), `MCPAgentBridge` и компромиссы `MCP vs REST API vs n8n` (`m12-l9-mcp-client-architecture-tradeoffs`), Error Analysis + Golden Dataset + A/B Eval Gate (`m12-l10-agent-tuning-error-analysis`), долговременная память агента (`Mem0`) и `Context Compaction` (`m12-l11-long-term-memory-compaction`), а также `Multi-Agent Supervisor vs Single Agent` с изоляцией контекста и `Handoff` (`m12-l12-multi-agent-supervisor-handoff`, подробнее — в [`docs/AGENT_WORKFLOW_AND_TUNING.md`](./AGENT_WORKFLOW_AND_TUNING.md)).
   * **`M14-06` (`m14-l6-transformers-attention-classical-ml-gate`):** математика `Self-Attention` (`softmax(QKᵀ/√d)V`, causal mask) и архитектурный гейт выбора `Classical ML` vs `LLM`.

---

## 4. Выход в живой прод и GitHub-портфолио

После прохождения сквозного e2e-пайплайна перенесите `NexusAI` на боевой стек (`SQLAlchemy 2.0 Async + Alembic`, `PostgreSQL 17 + pgvector`, `Redis Streams`, `Caddy` HTTPS / `Fly.io`, живой Telegram Webhook и `Langfuse`/OpenTelemetry) и оформите портфолио по чеклисту из [`docs/LIVE_PRODUCTION_DEPLOY.md`](./LIVE_PRODUCTION_DEPLOY.md).
