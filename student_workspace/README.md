# Практический Workspace (`student_workspace`)

Эта директория содержит стартовые заготовки для **15 Boss-этапов** четырёхуровневой программы **M1–M15** (**Junior → Strong Junior → Middle → Senior**):
- **4 вводных Foundation мини-босса (Junior, M1–M4)** в `foundations_m1_cli_parser/` … `foundations_m4_git_pytest/` для закрепления базового Python, DSA, Git, Pytest и HTTP/SQL;
- **11 этапов сквозного портфолио-проекта NexusAI (Strong Junior / Middle / Senior, M5–M15)** внутри `student_workspace/nexus_ai/`.

В стартовом состоянии файлы содержат заготовки (`TODO` / `NotImplementedError` / `# Шаг 1...`), чтобы при запуске проверки из UI (**«Проверить Босс-проект»**) тесты честно падали до вашей реализации.

## Структура 15 этапов (4 Foundation мини-босса + 11 этапов NexusAI)

| Уровень | Этап | Модуль | Директория | Файлы к реализации | Что вы строите |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Junior** | **Mini-Boss M1** | M1: Python с нуля I | [`foundations_m1_cli_parser/`](./foundations_m1_cli_parser/) | `analyzer.py` | CLI-анализатор логов и расходов на чистых функциях, списках, срезах и циклах |
| **Junior** | **Mini-Boss M2** | M2: Python с нуля II | [`foundations_m2_notes_cli/`](./foundations_m2_notes_cli/) | `notes_manager.py` | CLI-менеджер заметок и задач с `dataclass`, `pathlib`, JSON-хранилищем и `try/except` |
| **Junior** | **Mini-Boss M3** | M3: Алгоритмы, DSA и Big O | [`foundations_m3_dsa_index/`](./foundations_m3_dsa_index/) | `search_index.py` | In-memory индекс задач: `O(1)` инвертированный индекс тегов, `bisect`-поиск по диапазону и топологическая сортировка DAG |
| **Junior** | **Mini-Boss M4** | M4: Git, Pytest, SQL и HTTP | [`foundations_m4_git_pytest/`](./foundations_m4_git_pytest/) | `merge_and_client.py` | Резолвер конфликтов 3-way merge и устойчивый HTTP-клиент квот с мок-изоляцией и ретраями |
| **Strong Junior** | **Stage 1** | M5: Core Python, ООП & Pydantic v2 | [`nexus_ai/stage_1_core/`](./nexus_ai/stage_1_core/) | `parser.py`, `schemas.py`, `retry.py` | Потоковый парсер чанков документов, строгие Pydantic-схемы и `@retry` декоратор с exponential backoff |
| **Strong Junior** | **Stage 2** | M6: Async Python & Concurrency | [`nexus_ai/stage_2_async/`](./nexus_ai/stage_2_async/) | `ingestor.py`, `streamer.py` | Асинхронный batch-ингестор с `asyncio.Semaphore`, таймаутами и потоковым токенайзером |
| **Strong Junior** | **Stage 3** | M7: SQL, PostgreSQL & Миграции | [`nexus_ai/stage_3_db/`](./nexus_ai/stage_3_db/) | `schema.sql`, `repository.py` | Схема БД документов/чанков с индексами, транзакции и безопасный репозиторий аналитических запросов |
| **Strong Junior** | **Stage 4** | M8: FastAPI Production API | [`nexus_ai/stage_4_api/`](./nexus_ai/stage_4_api/) | `app.py`, `auth.py` | Production REST API с Dependency Injection, проверкой API-ключей и typed-ответами |
| **Middle** | **Stage 5** | M9: Docker, Kafka/Streams, Redis & K8s | [`nexus_ai/stage_5_docker/`](./nexus_ai/stage_5_docker/) | `config.py`, `rate_limiter.py`, `Dockerfile`, `docker-compose.yml` | Типизированный конфиг, Token Bucket / Sliding Window rate limiter и контейнеризация сервиса |
| **Middle** | **Stage 6** | M10: LLM API & Local GGUF | [`nexus_ai/stage_6_llm/`](./nexus_ai/stage_6_llm/) | `gateway.py`, `tools.py` | Multi-Provider шлюз (Gemini / GGUF fallback, context trimming, JSON auto-repair, cost tracking) и Tool Calling Loop |
| **Middle** | **Stage 7** | M11: Hybrid RAG, pgvector & Qdrant | [`nexus_ai/stage_7_rag/`](./nexus_ai/stage_7_rag/) | `chunker.py`, `hybrid_search.py` | Markdown-чанкинг, Dense + Sparse поиск, Reciprocal Rank Fusion (RRF) и Citation Verifier |
| **Middle** | **Stage 8** | M12: AI Agents, MCP & LLMOps Evals | [`nexus_ai/stage_8_agents_mcp/`](./nexus_ai/stage_8_agents_mcp/) | `agent.py`, `mcp_server.py`, `evals.py` | Cyclic StateGraph с HITL-паузой, OWASP Guardrails/PII Redactor, MCP JSON-RPC 2.0 сервер и RAG Evals |
| **Senior** | **Stage 9** | M13: Open-Weights (vLLM) & Batch AI | [`nexus_ai/stage_9_vllm_harness/`](./nexus_ai/stage_9_vllm_harness/) | `harness.py`, `batch_ugc.py` | Open-Weights инференс-харнесс (ChatML, `min_p`, отладка ложных отказов) и crash-resilient Batch UGC пайплайн |
| **Senior** | **Stage 10** | M14: Fine-Tuning (LoRA / QLoRA / DPO) | [`nexus_ai/stage_10_lora_dpo/`](./nexus_ai/stage_10_lora_dpo/) | `lora_math.py`, `dataset_pipeline.py` | Очистка SFT/DPO датасетов от утечек, математика LoRA-адаптеров и eval-гейт против catastrophic forgetting |
| **Senior** | **Stage 11** | M15: LLM Red Teaming & AI System Design | [`nexus_ai/stage_11_red_team/`](./nexus_ai/stage_11_red_team/) | `redteam_scanner.py`, `gpu_router.py` | Авто-сканер уязвимостей (Garak/PyRIT + Bug Bounty PoC) и отказоустойчивый GPU-роутер с Circuit Breaker |

## Как работать с Boss-проектами

1. **M1–M9**: внешние API-ключи не требуются — всё работает локально на чистом Python, SQLite/PostgreSQL и FastAPI.
2. **M10–M15**: все тесты боссов используют dependency injection (`llm_fn`, `embed_fn`, `judge_fn`, `score_fn`) и проверяются **полностью офлайн** за миллисекунды. Для живых экспериментов можно подключить бесплатный ключ **Google AI Studio (Gemini)**, локальный сервер **GGUF** (`llama-server` / `Ollama`) или **vLLM / Unsloth** в Google Colab T4.
3. Редактируйте файлы в нужной папке (`foundations_m*` или `nexus_ai/stage_*`), затем нажимайте **«Проверить Босс-проект»** в карточке босса в веб-интерфейсе **AI Engineer Forge 2027**.
