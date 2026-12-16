# AI Engineer Forge 2027

Локальный интерактивный тренажёр и практическая студия для подготовки **Production AI Engineer (2027)** по 4 инженерным грейдам (**Junior → Strong Junior → Middle → Senior**): от Python с нуля, DSA, Git/Pytest, Asyncio, PostgreSQL, SQLAlchemy 2.0/Alembic и FastAPI до Docker/Kafka/Kubernetes, Context Engineering (BPE и Prompt Caching), мультимодального Hybrid RAG (`pgvector` / Qdrant / Voice / Vision / PDF), AI-агентов (MCP, Mem0-память, Multi-Agent Supervisor), Open-Weights инференса (`vLLM` / `SGLang`), Fine-Tuning (`LoRA` / `QLoRA` / `DPO`, Self-Attention) и LLM Red Teaming (`Garak` / `PyRIT`) — с живым код-раннером, офлайн-разбором ошибок на русском, RPG-прогрессией (`L0`–`L9`), методикой бумажной тетради и интервальным повторением (FSRS).

---

## Быстрый старт

### 1. Требования
- **Python 3.11+** (проверено на Python 3.14.7)
- **Node.js 20+** и `npm`
- **Docker / Docker Compose** (опционально — только если хотите поднимать локальные `pgvector` и `redis` в `sandbox/`)

### 2. Установка зависимостей (один раз)
```bash
python3 -m venv "backend/.venv"
"backend/.venv/bin/pip" install -r "backend/requirements.txt"

cd frontend
npm install
cd ..
```

### 3. Запуск тренажёра
```bash
./start.sh
```
После запуска:
- **Студия (UI):** http://127.0.0.1:5173
- **Backend API:** http://127.0.0.1:8000

---

## Программа обучения: 4 уровня · 15 модулей · 103 урока · 15 Boss Stages

Трек разделён на **4 карьерных уровня** и включает **4 вводных Foundation Boss-проекта (`M1–M4`)** + **11 этапов сквозного коммерческого сервиса `NexusAI` (`M5–M15`)**:

| Карьерный уровень | Модули | Объём | Главный результат уровня |
|---|---|---|---|
| **Junior** | `M1–M4` | **28 уроков** · 4 Boss-проекта | Чистый Python, алгоритмы `O(n)`/графы, Git DAG/3-way merge, `pytest` с моками, базовые SQL и REST-контракты |
| **Strong Junior** | `M5–M8` | **27 уроков** · 4 этапа `NexusAI` | Продакшн-бэкенд: Pydantic v2, ООП (`ABC`/`Protocol`), `asyncio`, SQL-аналитика, `SQLAlchemy 2.0` + `Alembic`, `FastAPI` + RBAC/SSE |
| **Middle** | `M9–M12` | **32 урока** · 4 этапа `NexusAI` | Инфраструктура (`Docker`/Kafka/Redis/K8s), Context Engineering & Prompt Caching, мультимодальный Hybrid RAG, AI-агенты (`MCP`, `Mem0`, Multi-Agent Supervisor), LLMOps Evals |
| **Senior** | `M13–M15` | **16 уроков** · 3 этапа `NexusAI` | `vLLM`/`SGLang` & PagedAttention, `LoRA`/`QLoRA`/`DPO`, `Self-Attention` + Classical ML vs LLM, Red Teaming (`Garak`/`PyRIT`) и Highload GPU-роутинг |

---

### Junior · M1–M4 (28 уроков)

| Модуль и объём | Что именно пишешь руками и ключевые темы | Boss-проект и артефакты | Что закрывает в работе и на собеседовании |
|---|---|---|---|
| **M1** · Python с нуля I: Функции, списки и циклы<br>**9 уроков** · *L1: Python Foundations I* | Типы данных, приведение типов, `//` и `%`; `def` и `return` против `print()`; аргументы по умолчанию, `early return`, области видимости; списки (`append`, `pop`, `in`, защита границ), срезы `[start:stop:step]`; циклы `for`, `range()`, `enumerate()`, паттерн «фильтр-аккумулятор»; `List Comprehensions`; матрицы и `zip()`; очистка строк (`.strip()`, `.split()`, `.join()`). | [Мини-Boss M1: CLI-анализатор логов и расходов](./student_workspace/foundations_m1_cli_parser/README.md)<br>`foundations_m1_cli_parser/` (`__init__.py`, `analyzer.py`, `README.md`) | Уверенный базовый Python без «магии»: чтение и написание чистых функций с `return`, уверенный парсинг текста и табличных списков на Junior-скрининге.<br>**AI-ключи:** не нужны (`none`) |
| **M2** · Python с нуля II: Словари, файлы, ошибки и классы<br>**9 уроков** · *L2: Python Foundations II* | Словари `dict`, безопасный `.get()`, обход пар; паттерны подсчёта, группировки и инверсии `dict`; кортежи `tuple`, unpacking, множества `set`; обработка исключений `try / except / else`, `raise ValueError`; `f`-строки и парсинг записей; файлы через `pathlib.Path` и JSON; ООП (`class`, `__init__`, `self`, методы); `@dataclass` vs `dict` и JSON-сериализация; декомпозиция чистых функций и первые `assert`-тесты. | [Мини-Boss M2: CLI-менеджер заметок и задач (JSON)](./student_workspace/foundations_m2_notes_cli/README.md)<br>`foundations_m2_notes_cli/` (`notes_manager.py`) | Переход от одноразовых скриптов к структурированному коду: работа с JSON-конфигами/файлами, валидация входа, базовые модели данных и самопроверка тестами.<br>**AI-ключи:** не нужны (`none`) |
| **M3** · Алгоритмы, структуры данных (DSA) и Big O<br>**5 уроков** · *L2: Junior: CS, DSA & Testing* | Оценка времени/памяти `Big O` и ускорение `O(n²) → O(n)` через HashMap; `Two Pointers` и `Sliding Window` без пересчёта с нуля; бинарный поиск и Binary Search по монотонному ответу; `Stack`, `collections.deque` и монотонный стек за `O(n)`; графы зависимостей: кратчайший путь `BFS` и поиск циклов 3-цветным `DFS`. | [Boss M3: In-Memory движок индексации и планирования задач](./student_workspace/foundations_m3_dsa_index/README.md)<br>`foundations_m3_dsa_index/` (`search_index.py`) | Алгоритмический скрининг (Яндекс, Ozon, Google, зарубежный BigTech): типовые паттерны LeetCode Medium и выбор структур данных в реальном бэкенде.<br>**AI-ключи:** не нужны (`none`) |
| **M4** · Инженерная база: Git, Pytest (моки) и основы SQL + HTTP<br>**5 уроков** · *L2: Junior: CS, DSA & Testing* | Устройство Git под капотом: граф коммитов (`DAG`) и алгоритм `3-Way Merge`; проектирование `pytest`-тестов на граничные значения; Dependency Injection и изоляция внешних HTTP-вызовов через `unittest.mock`; базовый SQL (`SELECT`, `WHERE`, `AND`, `ORDER BY`, `LIMIT`); контракты HTTP/REST (`200/201/400/401/404/422`) и `Idempotency-Key`. | [Boss M4: Резолвер конфликтов Git 3-Way Merge и HTTP-клиент квот](./student_workspace/foundations_m4_git_pytest/README.md)<br>`foundations_m4_git_pytest/` (`merge_and_client.py`) | Ежедневный рабочий минимум Junior-разработчика: осознанный Git без потери коммитов, тестируемый код с моками, чтение SQL и грамотные REST API-клиенты.<br>**AI-ключи:** не нужны (`none`) |

---

### Strong Junior · M5–M8 (27 уроков)

| Модуль и объём | Что именно пишешь руками и ключевые темы | Boss-проект и артефакты | Что закрывает в работе и на собеседовании |
|---|---|---|---|
| **M5** · Core Python, ООП (ABC/Protocol) и Pydantic v2<br>**7 уроков** · *L3: Strong Junior: Core & Async* | Ссылки vs копии, иммутабельность, `@property`, `__eq__`; контракт `__hash__` и ловушка mutable defaults; генераторы (`yield`) и ленивый стриминг документов; замыкания и декоратор `@retry` с Exponential Backoff; валидация в `Pydantic v2` (`Field`, `@field_validator`, `@model_validator`); контекстные менеджеры (`__enter__/__exit__`, `@contextmanager`); ООП в проде (`super()`, `ABC`/`@abstractmethod`, `typing.Protocol`). | [NexusAI Stage 1: Chunk Parser, Pydantic Schemas & Retry Wrapper](./student_workspace/nexus_ai/stage_1_core/README.md)<br>`nexus_ai/stage_1_core/` (`schemas.py`, `parser.py`, `retry.py`) | Глубокая секция Core Python на собеседовании: модель памяти, протоколы типизации, потоковая обработка больших файлов без OOM и строгие DTO-контракты.<br>**AI-ключи:** не нужны (`none`) |
| **M6** · Async Python & Concurrency<br>**5 уроков** · *L3: Strong Junior: Core & Async* | Корутины `async/await`, Event Loop и конкурентный fan-out через `asyncio.gather`; ограничение параллелизма и rate limiting через `asyncio.Semaphore`; `Async Generators` (`async def + yield`) для потоковых токенов; таймауты (`asyncio.wait_for`) и изоляция ошибок (`return_exceptions=True`); конвейер Producer–Consumer на `asyncio.Queue` с graceful sentinel shutdown. | [NexusAI Stage 2: Async Batch Ingestor & Token Streamer](./student_workspace/nexus_ai/stage_2_async/README.md)<br>`nexus_ai/stage_2_async/` (`ingestor.py`, `streamer.py`) | Конкурентный I/O в AI-бэкендах: массовые вызовы LLM/векторных БД без блокировки event loop, защита от перегрузки квот и корректный стриминг ответов.<br>**AI-ключи:** не нужны (`none`) |
| **M7** · SQL, PostgreSQL, Транзакции, SQLAlchemy 2.0 и Alembic<br>**9 уроков** · *L4: Strong Junior: SQL & FastAPI* | Многотабличные `JOIN`, `GROUP BY`, `HAVING` (биллинг токенов); `CTE (WITH)` и `CASE WHEN`-аналитика; оконные функции (`ROW_NUMBER`, `LAG`, running total); подзапросы и дедупликация в RAG-базе; параметризованный `Repository Pattern` и транзакции; `Unit of Work` и `SchemaMigrator`; `SQL Performance Lab` (`EXPLAIN QUERY PLAN`, составной индекс, лечение `N+1`); `Concurrency Lab` (`Optimistic Locking`, `Idempotency Keys`); **NEW `M7-09`:** `SQLAlchemy 2.0 (Async ORM)` — `create_async_engine`, `async_sessionmaker(expire_on_commit=False)` (защита от `MissingGreenlet`), `selectinload` (2 SQL-запроса против `N+1`) и миграции `Alembic` (`alembic_version`, линейный DAG и Expand–Contract DDL-линтер). | [NexusAI Stage 3: Chat & Token Billing Repository](./student_workspace/nexus_ai/stage_3_db/README.md)<br>`nexus_ai/stage_3_db/` (`schema.sql`, `repository.py`) | Главный фильтр Backend/AI-интервью: сложный SQL, диагностика `EXPLAIN` и `N+1`, гонки `lost update` / двойные списания, промышленный `SQLAlchemy 2.0` + `Alembic`.<br>**AI-ключи:** не нужны (`none`) |
| **M8** · FastAPI Production Backend<br>**6 уроков** · *L4: Strong Junior: SQL & FastAPI* | `APIRouter`, контракты `Pydantic v2` и `HTTPException`; Dependency Injection (`Depends`) для БД, конфига, пагинации и override в тестах; `Bearer Auth` (HMAC/JWT) и чёткое разграничение `401` vs `403`; `Server-Sent Events (SSE)` через `StreamingResponse` для стриминга токенов; HTTP Middleware (`X-Request-ID`, замер latency) и единый JSON-формат ошибок; `FastAPI Security Lab`: permission-based `RBAC` и защита от `IDOR` (`ABAC`). | [NexusAI Stage 4: FastAPI Gateway с Auth, DI и SSE](./student_workspace/nexus_ai/stage_4_api/README.md)<br>`nexus_ai/stage_4_api/` (`auth.py`, `app.py`) | Сборка боевого API-шлюза: слоистая архитектура FastAPI, безопасная авторизация по OWASP API1/API5, потоковый SSE-ответ для чатов и сквозная трассировка запросов.<br>**AI-ключи:** не нужны (`none`) |

---

### Middle · M9–M12 (32 урока)

| Модуль и объём | Что именно пишешь руками и ключевые темы | Boss-проект и артефакты | Что закрывает в работе и на собеседовании |
|---|---|---|---|
| **M9** · Docker, Очереди (Kafka/Streams), Redis & Kubernetes<br>**7 уроков** · *L5: Middle: Infra, Queues & K8s* | Multi-stage `Dockerfile`, кэширование слоёв и запуск под `non-root`; `Docker Compose` (`pgvector`, `Redis`, healthchecks, граф зависимостей); типизированный конфиг и маскирование секретов; `Sliding-Window Rate Limiter` (алгоритм Redis `ZSET`); `TTL + LRU Semantic Cache` с метриками hit rate; очереди событий (`Kafka` / `Redis Streams`): партиции, Consumer Groups и `DLQ`; `Kubernetes Deployment`: readiness/liveness probes, securityContext и CPU/Memory budgets. | [NexusAI Stage 5: Production Infra, Config, Limiter & Cache](./student_workspace/nexus_ai/stage_5_docker/README.md)<br>`nexus_ai/stage_5_docker/` (`config.py`, `rate_limiter.py`, `Dockerfile`, `docker-compose.yml`) | Инфраструктурная зрелость Middle-инженера: контейнеризация без root-уязвимостей, асинхронные очереди с DLQ, кэширование/лимиты в Redis и деплой в Kubernetes.<br>**AI-ключи:** не нужны (`none`) |
| **M10** · LLM APIs, Local GGUF & Context Engineering<br>**6 уроков** · *L6: Middle: LLM & Hybrid RAG* | Управление бюджетом контекстного окна и `Rolling Trimmer`; Multi-Provider адаптер (`Gemini AI Studio` + локальный `GGUF` / `llama-server`); `Structured Outputs`: парсинг JSON и авто-ремонт в `Pydantic v2`; нативный `Tool Calling Loop` без тяжёлых фреймворков; отказоустойчивый `Model Router` (fallback на `429/503` + учёт стоимости токенов); **NEW `M10-06`:** `Context Engineering` — `BPE`-токенизация, стабильность системного префикса и `API Prompt Caching` (расчёт hit rate и снижения счёта). | [NexusAI Stage 6: Multi-Provider LLM Gateway](./student_workspace/nexus_ai/stage_6_llm/README.md)<br>`nexus_ai/stage_6_llm/` (`gateway.py`, `tools.py`) | Продакшн-интеграция LLM без vendor lock-in: гарантированный JSON, нативный цикл инструментов, контроль unit-экономики и оптимизация TTFT/цены через Prompt Caching.<br>**AI-ключи:** Mock офлайн · опц. Gemini / Local GGUF |
| **M11** · Production Hybrid RAG, `pgvector`, Qdrant & Multimodal<br>**7 уроков** · *L6: Middle: LLM & Hybrid RAG* | Markdown-aware семантический чанкинг с метаданными секций; векторная математика (`Cosine Similarity`) и `pgvector <=>`; `Hybrid Search` (`BM25`/sparse + dense) и `Reciprocal Rank Fusion (RRF)`; Cross-Encoder reranking, порог релевантности и дедупликация; Grounded RAG Prompting и `Citation Verifier` против галлюцинаций; `Qdrant` payload pre-filtering и табличный RAG без потери заголовков; **NEW `M11-07`:** мультимодальность — `Voice STT/TTS` (валидация MIME/длительности, confidence-порог и latency breakdown), `Vision JSON` (`Pydantic v2` + арифметическая сверка чеков против OCR-галлюцинаций) и `Layout-Aware PDF/OCR` (роутер `native`/`ocr` с повторением шапок таблиц). | [NexusAI Stage 7: Hybrid RAG Retriever & Citation Engine](./student_workspace/nexus_ai/stage_7_rag/README.md)<br>`nexus_ai/stage_7_rag/` (`chunker.py`, `hybrid_search.py`) | Коммерческий корпоративный поиск: победа над «слепым» naive RAG на таблицах, PDF-сканах, изображениях и голосовых сообщениях с проверяемыми цитатами.<br>**AI-ключи:** Mock офлайн · опц. Gemini / Local GGUF |
| **M12** · AI Агенты, MCP, Память, Multi-Agent, Guardrails & LLMOps<br>**12 уроков** · *L7: Middle: Agents, MCP & LLMOps* | `Stateful Cyclic Agent Graph` и `HITL`; type-safe `@tool` реестр с генерацией JSON Schema; `MCP` JSON-RPC 2.0 Server; `OWASP LLM Guardrails` (Prompt Injection, PII redaction, Read-Only SQL); `RAG Evals` (`Precision`, `Recall`, `LLM-as-a-Judge`); `LLMOps` трейсинг спанов (`Langfuse`/`OTel`) + CI Eval Matrix; `Messenger Webhook Gateway` (Telegram/WhatsApp HMAC, дедуп, debounce); `LangGraph Checkpointer` + `amoCRM` (OAuth2 lock, rate-limit, handoff); `MCP Client Bridge` и выбор `MCP vs REST vs n8n`; тюнинг агента (`Error Analysis`, `Golden Dataset`, `A/B Eval Gate`); **NEW `M12-11`:** долговременная память агента (`Mem0`-паттерн) и `Context Compaction`; **NEW `M12-12`:** `Multi-Agent Supervisor vs Single Agent` — изоляция контекста и `Handoff`. | [NexusAI Stage 8: Autonomous Agent, MCP Server & Eval Suite](./student_workspace/nexus_ai/stage_8_agents_mcp/README.md)<br>`nexus_ai/stage_8_agents_mcp/` (`agent.py`, `mcp_server.py`, `evals.py`, `messenger_crm.py`) | Полный цикл создания и тюнинга коммерческих AI-агентов (мессенджеры, CRM, MCP, долговременная память, оркестрация субагентов, трейсинг и A/B-релизы по метрикам).<br>**AI-ключи:** Mock офлайн · опц. Gemini / Local GGUF |

---

### Senior · M13–M15 (16 уроков)

| Модуль и объём | Что именно пишешь руками и ключевые темы | Boss-проект и артефакты | Что закрывает в работе и на собеседовании |
|---|---|---|---|
| **M13** · Open-Weights Инференс (`vLLM`/`SGLang`), Harness & Batch AI<br>**5 уроков** · *L8: Senior: Open-Weights & LoRA* | Сборка `ChatML`/tool-шаблонов и stop-токенов без Jinja2; сэмплинг в `vLLM`/`SGLang` (`min_p`, repetition penalty, `Guided JSON` маска); бюджет `KV-Cache` (`GQA`/`FP8`) и `PagedAttention` с `Prefix Caching`; диагностика ложных отказов (`False Refusals`) и prefill-харнесс; отказоустойчивый `Batch`-скоринг UGC с `SHA-256` дедупликацией и `JSONL` resume-чекпоинтами. | [NexusAI Stage 9: Open-Weights Harness & Batch UGC Scorer](./student_workspace/nexus_ai/stage_9_vllm_harness/README.md)<br>`nexus_ai/stage_9_vllm_harness/` (`harness.py`, `batch_ugc.py`) | Эксплуатация собственных open-weights моделей (`Qwen`, `Llama` и др.) на GPU: расчёт VRAM/KV-кэша, дешёвый массовый инференс и стабильный харнесс без ложных отказов.<br>**AI-ключи:** Mock офлайн · опц. Gemini / Local GGUF |
| **M14** · Fine-Tuning (`LoRA`/`QLoRA`/`DPO`), Датасеты & Self-Attention<br>**6 уроков** · *L8: Senior: Open-Weights & LoRA* | Датасет-инженерия `SFT`: 3-gram дедупликация и защита от утечки `Train/Eval`; математика `LoRA`: low-rank матрицы `B @ A`, нулевая инициализация и merge весов; `QLoRA`: блочное 4-bit квантование и расчёт VRAM обучения; `DPO (Direct Preference Optimization)`: preference loss и лечение over-refusal; матрица `Prompt vs RAG vs LoRA vs DPO` и `Forgetting Gate`; **NEW `M14-06`:** `Self-Attention` под капотом (`softmax(QKᵀ/√d)V`, causal mask) и инженерный гейт выбора `Classical ML` vs `LLM`. | [NexusAI Stage 10: SFT/DPO Dataset Pipeline & LoRA Adapter Gate](./student_workspace/nexus_ai/stage_10_lora_dpo/README.md)<br>`nexus_ai/stage_10_lora_dpo/` (`lora_math.py`, `dataset_pipeline.py`) | Senior-глубина в ML/LLM: понимание трансформеров изнутри, защита от лишнего «LLM на всё подряд», чистые SFT/DPO-датасеты и выкатка LoRA без деградации базовых навыков.<br>**AI-ключи:** Mock офлайн · опц. Gemini / Local GGUF |
| **M15** · LLM Red Teaming (`Garak`/`PyRIT`), Bug Bounty & AI System Design<br>**5 уроков** · **L9: Senior AI Engineer 2027** | `Garak` probes & detectors: автоматический сканер уязвимостей и расчёт `ASR`; `Indirect Prompt Injection` через RAG/UGC, taint tracking и `ToolCapabilityGuard`; `PyRIT` Multi-Turn Crescendo оркестратор и `Bug Bounty PoC`-отчёты; Highload AI System Design: `CircuitBreaker` и `vLLM GPU Hedging`; статическая верификация кода агента через `ast.parse` (`Untrusted Agent Code AST Verifier`). | [NexusAI Stage 11: Automated Red-Team Scanner & Resilient GPU Router](./student_workspace/nexus_ai/stage_11_red_team/README.md)<br>`nexus_ai/stage_11_red_team/` (`redteam_scanner.py`, `gpu_router.py`) | Staff/Senior System Design и AI Security: атакующая проверка моделей до релиза, изоляция инструментов агента, отказоустойчивая маршрутизация GPU-кластеров и песочницы.<br>**AI-ключи:** Mock офлайн · опц. Gemini / Local GGUF |

Каждый модуль завершается **Boss Stage** в папке [`student_workspace/`](./student_workspace/README.md) (4 Foundation мини-босса `foundations_m1..m4` и 11 этапов `nexus_ai/stage_1..stage_11`, собранных в единый запускаемый пакет [`student_workspace/nexus_ai/`](./student_workspace/nexus_ai/service.py)). Файлы проекта можно редактировать локально в IDE или прямо в браузере во вкладке **«Редактор файлов»** внутри Boss-арены, а кнопка **«Проверить Босс-проект»** прогоняет автоматические `pytest`-тесты прямо по вашим файлам.

---

## Методика обучения и поддержка инженера в Forge

1. **Фильтрация по грейдам (Junior / Strong Junior / Middle / Senior):** карта обучения группирует модули по 4 уровням с индикацией готовности уроков и проектов.
2. **Разобранный пример в каждом уроке:** перед практическим заданием приведён пошаговый разбор («вход → шаги → вывод») и стартовые подсказки `# Шаг 1 / Шаг 2` в редакторе.
3. **Офлайн-разбор ошибок на русском (`error_explainer`):** при падении тестов или SQL-запроса движок автоматически переводит traceback (`SyntaxError`, `IndentationError`, `NameError`, `TypeError`, `AssertionError` при забытом `return`, SQL-ошибки) на понятный русский язык с указанием, что проверить — без спойлера готового кода.
4. **Zero-AI Coding (Pure Brain `x1.5`):** в Monaco Editor отключены AI-автодополнения. Решение урока без подсказок и подглядывания даёт множитель **x1.5 XP**.
5. **Режим собеседования (Hardcore):** отключает даже автодополнение и сигнатуры IDE.
6. **Прогрессивные подсказки и Clean Slate:** подсказки 1–3 уровня снижают множитель XP (`-15%` / `-30%` / `-50%`). Эталон открывается после 3 попыток и включает режим **«Чистый лист»** (нужно сбросить код и написать решение по памяти) + принудительный повтор через `+1 день`.
7. **Бумажная тетрадь (+15 XP):** каждый урок предлагает архитектурную схему для зарисовки от руки с фиксацией страницы и вывода в **«Оглавлении бумажной тетради»**.
8. **FSRS-разминка памяти (+25 XP):** интервальные карточки вопросов с реальных собеседований (`1 → 3 → 7 → 21` дней).

---

## Подключение Gemini AI Studio или локальных GGUF / vLLM моделей (для M10–M15 и Playground)

Модули **M1–M9** полностью работают офлайн без API-ключей. Все тесты **M10–M15** также проходят детерминированно в режиме **Mock AI**. Для живых экспериментов в **AI Playground**:

1. **Google AI Studio (Gemini — бесплатный tier):**
   - Получите API-ключ на `https://aistudio.google.com/apikey`
   - В интерфейсе нажмите на статус AI-движка → выберите `Gemini AI Studio`, вставьте ключ и нажмите **Тест подключения**.
2. **Локальный GGUF / vLLM (`llama.cpp`, `Ollama` или `vLLM` в Colab T4):**
   - `llama-server -hf Qwen/Qwen2.5-7B-Instruct-GGUF --port 8080` → Base URL: `http://localhost:8080/v1`
   - Или `ollama serve` → Base URL: `http://localhost:11434/v1`

---

## Sandbox-инфраструктура (`pgvector` + `Redis`)

Для локальных экспериментов с Postgres + `pgvector` и `Redis`:
```bash
docker compose -f sandbox/docker-compose.yml up -d
```
- **PostgreSQL 17 + pgvector:** `localhost:54329` (`user: forge`, `password: forge_dev_password`, `db: nexus_ai`)
- **Redis 7:** `localhost:63799`

---

## Инженерная документация и плейбуки (`docs/`)

Репозиторий документирован как реальный коммерческий проект — используйте эти документы как дорожную карту эксплуатации и как эталонные образцы System Design / ADR для собеседований:

| Документ | Назначение и ключевое содержание |
|---|---|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | Разбор `AS-IS → TO-BE` слоистой архитектуры FastAPI, целевая ERD-схема БД, миграции `SQLite → PostgreSQL 17`, `SandboxExecutor` и SLO. |
| [`docs/RBAC_AND_SECURITY.md`](./docs/RBAC_AND_SECURITY.md) | Матрица permission-based RBAC + объектного ABAC (`5 ролей × 18 разрешений`), защита от OWASP API1/API5, Threat Model (STRIDE + OWASP 2025 + OWASP LLM) и Chain-of-Custody. |
| [`docs/NEXUS_AI_SYSTEM.md`](./docs/NEXUS_AI_SYSTEM.md) | Сквозная архитектура портфолио-проекта `NexusAI` (`Stage 1 → Stage 11`), контракты между этапами и сквозной e2e-пайплайн. |
| [`docs/AGENT_WORKFLOW_AND_TUNING.md`](./docs/AGENT_WORKFLOW_AND_TUNING.md) | Продакшн-архитектура AI-агента в мессенджерах (`Telegram / WhatsApp + LangGraph + amoCRM`), память (`Mem0`) и `Multi-Agent Supervisor`, сравнение `MCP vs REST / n8n` и Playbook тюнинга (`Golden Dataset`, Error Taxonomy, A/B Eval Gate). |
| [`docs/LIVE_PRODUCTION_DEPLOY.md`](./docs/LIVE_PRODUCTION_DEPLOY.md) | Боевой плейбук выкатки `NexusAI` и живого Telegram-бота в прод: `SQLAlchemy 2.0 Async + Alembic` (Zero-Downtime), VPS (`Caddy` HTTPS + `Docker Compose` + `Redis Streams` + `pgvector`) / `Fly.io`, `Langfuse`/`OTel`, бэкапы и чеклист GitHub-портфолио для офферов. |
| [`DEPLOY.md`](./DEPLOY.md) | Безопасный деплой самого тренажёра **AI Engineer Forge** (GitHub Codespaces, `Fly.io`, `Render`, VPS) с OWASP Top 10:2025, песочницей и HMAC-бэкапом прогресса. |
| [`docs/ADR/0001`](./docs/ADR/0001-layered-fastapi-and-migrations.md) · [`0002`](./docs/ADR/0002-permission-rbac-abac-and-local-mode.md) · [`0003`](./docs/ADR/0003-sandbox-execution-boundary.md) · [`0004`](./docs/ADR/0004-offline-deterministic-ai-testing.md) | Architecture Decision Records: слоистый FastAPI и миграции (`0001`), RBAC/ABAC и local mode (`0002`), граница песочницы (`0003`), детерминированное офлайн-тестирование всех 103 уроков и Colab T4 рецепты (`0004`). |

---

## Запуск тестов платформы
```bash
"backend/.venv/bin/pytest" backend/tests -v
```
