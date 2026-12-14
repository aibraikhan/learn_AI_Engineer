# AI Engineer Forge 2027

Локальный интерактивный тренажёр и практическая студия для подготовки **Production AI Engineer (2027)** по 4 инженерным грейдам (**Junior → Strong Junior → Middle → Senior**): от Python с нуля, DSA, Git/Pytest, Asyncio, PostgreSQL и FastAPI до Docker/Kafka/Kubernetes, Hybrid RAG (`pgvector` / Qdrant), AI-агентов (MCP), Open-Weights инференса (`vLLM` / `SGLang`), Fine-Tuning (`LoRA` / `QLoRA` / `DPO`) и LLM Red Teaming (`Garak` / `PyRIT`) — с живым код-раннером, офлайн-разбором ошибок на русском, RPG-прогрессией (`L0`–`L9`), методикой бумажной тетради и интервальным повторением (FSRS).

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

## Программа обучения: 4 уровня · 15 модулей · 93 урока · 15 Boss Stages

Трек разделён на **4 карьерных уровня** и включает **4 вводных Foundation мини-босса (M1–M4)** + **11 этапов сквозного проекта NexusAI (M5–M15)**:

| Уровень | Модуль | Тема | Boss-проект | Ранг | AI-ключи |
|---|---|---|---|---|---|
| **Junior** | **M1** | Python с нуля I: Функции, списки и циклы | Mini-Boss M1 (`foundations_m1_cli_parser`) | L1: Junior: Python Foundations | Не нужны (`none`) |
| **Junior** | **M2** | Python с нуля II: Словари, файлы, ошибки и классы | Mini-Boss M2 (`foundations_m2_notes_cli`) | L1: Junior: Python Foundations | Не нужны (`none`) |
| **Junior** | **M3** | Алгоритмы, структуры данных (DSA) и Big O | Mini-Boss M3 (`foundations_m3_dsa_index`) | L2: Junior: CS, DSA & Testing | Не нужны (`none`) |
| **Junior** | **M4** | Инженерная база: Git, Pytest (моки) и основы SQL + HTTP | Mini-Boss M4 (`foundations_m4_git_pytest`) | L2: Junior: CS, DSA & Testing | Не нужны (`none`) |
| **Strong Junior** | **M5** | Core Python, ООП (ABC/Protocol) и Pydantic v2 | NexusAI Stage 1 (`stage_1_core`) | L3: Strong Junior: Core & Async | Не нужны (`none`) |
| **Strong Junior** | **M6** | Async Python & Concurrency | NexusAI Stage 2 (`stage_2_async`) | L3: Strong Junior: Core & Async | Не нужны (`none`) |
| **Strong Junior** | **M7** | SQL, PostgreSQL, Транзакции и Паттерны ORM/Миграций | NexusAI Stage 3 (`stage_3_db`) | L4: Strong Junior: SQL & FastAPI | Не нужны (`none`) |
| **Strong Junior** | **M8** | FastAPI Production Backend | NexusAI Stage 4 (`stage_4_api`) | L4: Strong Junior: SQL & FastAPI | Не нужны (`none`) |
| **Middle** | **M9** | Docker, Очереди (Kafka/Streams), Redis & Kubernetes | NexusAI Stage 5 (`stage_5_docker`) | L5: Middle: Infra, Queues & K8s | Не нужны (`none`) |
| **Middle** | **M10** | LLM APIs & Local HuggingFace GGUF | NexusAI Stage 6 (`stage_6_llm`) | L6: Middle: LLM & Hybrid RAG | Mock или Gemini / Local GGUF |
| **Middle** | **M11** | Production Hybrid RAG, `pgvector` и Qdrant-фильтры | NexusAI Stage 7 (`stage_7_rag`) | L6: Middle: LLM & Hybrid RAG | Mock или Gemini / Local GGUF |
| **Middle** | **M12** | AI Агенты, MCP, Guardrails и LLMOps Tracing / Evals | NexusAI Stage 8 (`stage_8_agents_mcp`) | L7: Middle: Agents, MCP & LLMOps | Mock или Gemini / Local GGUF |
| **Senior** | **M13** | Open-Weights Инференс (vLLM/SGLang), Harness & Batch AI | NexusAI Stage 9 (`stage_9_vllm_harness`) | L8: Senior: Open-Weights & LoRA | Mock или Gemini / Local GGUF |
| **Senior** | **M14** | Fine-Tuning (LoRA / QLoRA / DPO) и Датасет-инженерия | NexusAI Stage 10 (`stage_10_lora_dpo`) | L8: Senior: Open-Weights & LoRA | Mock или Gemini / Local GGUF |
| **Senior** | **M15** | LLM Red Teaming (Garak/PyRIT), Bug Bounty & AI System Design | NexusAI Stage 11 (`stage_11_red_team`) | **L9: Senior AI Engineer 2027** | Mock или Gemini / Local GGUF |

Каждый модуль завершается **Boss Stage** в папке `student_workspace/` (4 Foundation мини-босса `foundations_m1..m4` и 11 этапов `nexus_ai/stage_1..stage_11`, собранных в единый пакет `student_workspace/nexus_ai/`). Файлы проекта можно редактировать как локально в IDE, так и прямо в браузере во вкладке **«Редактор файлов»** внутри Boss-арены, а кнопка **«Проверить Босс-проект»** прогоняет автоматические pytest-тесты прямо по вашим файлам.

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

Для локальных экспериментов с Postgres + pgvector и Redis:
```bash
docker compose -f sandbox/docker-compose.yml up -d
```
- **PostgreSQL 17 + pgvector:** `localhost:54329` (`user: forge`, `password: forge_dev_password`, `db: nexus_ai`)
- **Redis 7:** `localhost:63799`

---

## Инженерная документация (`docs/`)

Репозиторий документирован как реальный коммерческий проект — используйте эти документы и как дорожную карту развития платформы, и как образцы System Design / ADR для собеседований:

- [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) — разбор `AS-IS → TO-BE` слоистой архитектуры FastAPI, целевая ERD-схема БД, стратегия миграций `SQLite → PostgreSQL 17`, `SandboxExecutor` и SLO.
- [`docs/RBAC_AND_SECURITY.md`](./docs/RBAC_AND_SECURITY.md) — матрица permission-based RBAC + объектного ABAC (`5 ролей × 18 разрешений`), защита от OWASP API1/API5, Threat Model (STRIDE + OWASP 2025 + OWASP LLM) и Chain-of-Custody.
- [`docs/NEXUS_AI_SYSTEM.md`](./docs/NEXUS_AI_SYSTEM.md) — сквозная архитектура портфолио-проекта `NexusAI` (`Stage 1 → Stage 11`), контракты между этапами и план Фазы 3.
- [`docs/ADR/`](./docs/ADR/) — Architecture Decision Records (`0001`–`0004`): обоснование ключевых архитектурных решений и компромиссов.

---

## Запуск тестов платформы
```bash
"backend/.venv/bin/pytest" backend/tests -v
```
