# Практический Workspace (`student_workspace`)

Эта директория содержит стартовые заготовки для **10 Boss-этапов** программы **M1–M10**:
- **2 вводных мини-босса (M1–M2)** в `foundations_m1_cli_parser/` и `foundations_m2_notes_cli/` для закрепления базового Python;
- **8 этапов сквозного портфолио-проекта NexusAI (M3–M10)** внутри `student_workspace/nexus_ai/`.

В стартовом состоянии файлы содержат заготовки (`TODO` / `NotImplementedError` / `# Шаг 1...`), чтобы при запуске проверки из UI (**«Проверить Босс-проект»**) тесты честно падали до вашей реализации.

## Структура 10 этапов (2 Foundation мини-босса + 8 этапов NexusAI)

| Этап | Модуль | Директория | Файлы к реализации | Что вы строите |
| :--- | :--- | :--- | :--- | :--- |
| **Mini-Boss M1** | M1: Python с нуля I | [`foundations_m1_cli_parser/`](./foundations_m1_cli_parser/) | `analyzer.py` | CLI-анализатор логов и расходов на чистых функциях, списках, срезах и циклах |
| **Mini-Boss M2** | M2: Python с нуля II | [`foundations_m2_notes_cli/`](./foundations_m2_notes_cli/) | `notes_manager.py` | CLI-менеджер заметок и задач с dataclass, `pathlib`, JSON-хранилищем и `try/except` |
| **Stage 1** | M3: Core Python & Pydantic v2 | [`nexus_ai/stage_1_core/`](./nexus_ai/stage_1_core/) | `parser.py`, `schemas.py`, `retry.py` | Потоковый парсер чанков документов, строгие Pydantic-схемы и `@retry` декоратор с exponential backoff |
| **Stage 2** | M4: Async Python & Concurrency | [`nexus_ai/stage_2_async/`](./nexus_ai/stage_2_async/) | `ingestor.py`, `streamer.py` | Асинхронный batch-ингестор с `asyncio.Semaphore`, таймаутами и потоковым токенайзером |
| **Stage 3** | M5: SQL, PostgreSQL & pgvector | [`nexus_ai/stage_3_db/`](./nexus_ai/stage_3_db/) | `schema.sql`, `repository.py` | Схема БД документов/чанков с индексами и безопасный репозиторий аналитических запросов |
| **Stage 4** | M6: FastAPI Production API | [`nexus_ai/stage_4_api/`](./nexus_ai/stage_4_api/) | `app.py`, `auth.py` | Production REST API с Dependency Injection, проверкой API-ключей и typed-ответами |
| **Stage 5** | M7: Docker, Redis & Config | [`nexus_ai/stage_5_docker/`](./nexus_ai/stage_5_docker/) | `config.py`, `rate_limiter.py`, `Dockerfile`, `docker-compose.yml` | Типизированный конфиг, Token Bucket / Sliding Window rate limiter и контейнеризация сервиса |
| **Stage 6** | M8: LLM API & Local GGUF | [`nexus_ai/stage_6_llm/`](./nexus_ai/stage_6_llm/) | `gateway.py`, `tools.py` | Multi-Provider шлюз (Gemini / GGUF fallback, context trimming, JSON auto-repair, cost tracking) и Tool Calling Loop |
| **Stage 7** | M9: Production Hybrid RAG | [`nexus_ai/stage_7_rag/`](./nexus_ai/stage_7_rag/) | `chunker.py`, `hybrid_search.py` | Markdown-чанкинг, Dense + Sparse поиск, Reciprocal Rank Fusion (RRF) и Citation Verifier |
| **Stage 8** | M10: AI Agents, MCP & Evals | [`nexus_ai/stage_8_agents_mcp/`](./nexus_ai/stage_8_agents_mcp/) | `agent.py`, `mcp_server.py`, `evals.py` | Cyclic StateGraph с HITL-паузой, OWASP Guardrails/PII Redactor, MCP JSON-RPC 2.0 сервер и RAG Evals |

## Как работать с Boss-проектами

1. **M1–M7**: внешние API-ключи не требуются — всё работает локально на чистом Python, SQLite/PostgreSQL и FastAPI.
2. **M8–M10**: все тесты боссов используют dependency injection (`llm_fn`, `embed_fn`, `judge_fn`) и проверяются **полностью офлайн** за миллисекунды. Для живых экспериментов в AI Playground можно подключить бесплатный ключ **Google AI Studio (Gemini)** или локальный сервер **HuggingFace GGUF** (`llama-server` / `Ollama`).
3. Редактируйте файлы в нужной папке (`foundations_m*` или `nexus_ai/stage_*`), затем нажимайте **«Проверить Босс-проект»** в карточке босса в веб-интерфейсе **AI Engineer Forge 2027**.
