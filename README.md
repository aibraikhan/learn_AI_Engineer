# AI Engineer Forge 2027

Локальный интерактивный тренажёр и практическая студия для подготовки **Production AI Engineer (2027)**: от базового Python (функции, списки, словари, файлы, ООП), Core Python, Asyncio, SQL и FastAPI до Docker, Hybrid RAG (`pgvector`), AI Agents, MCP-протокола и Evals — с живым код-раннером, офлайн-разбором ошибок на русском, RPG-прогрессией (`L0`–`L9`), методикой бумажной тетради и интервальным повторением (FSRS).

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
- **Backend API & Swagger:** http://127.0.0.1:8000/docs

---

## Программа обучения: 10 модулей · 59 уроков · 10 Boss Stages

Трек состоит из **2 вводных модулей Python-фундамента (M1–M2)** с двумя мини-боссами и **8 этапов сквозного проекта NexusAI (M3–M10)**.

| Модуль | Тема | Boss-проект | Ранг | AI-ключи |
|---|---|---|---|---|
| **M1** | Python с нуля I: Функции, списки и циклы | Mini-Boss M1 (`foundations_m1_cli_parser`) | L1: Python Foundations I | Не нужны (`none`) |
| **M2** | Python с нуля II: Словари, файлы, ошибки и классы | Mini-Boss M2 (`foundations_m2_notes_cli`) | L2: Python Foundations II | Не нужны (`none`) |
| **M3** | Core Python & Pydantic v2 | NexusAI Stage 1 (`stage_1_core`) | L3: Core Python Developer | Не нужны (`none`) |
| **M4** | Async Python & Concurrency | NexusAI Stage 2 (`stage_2_async`) | L4: Async Systems Engineer | Не нужны (`none`) |
| **M5** | SQL & PostgreSQL Mastery | NexusAI Stage 3 (`stage_3_db`) | L5: SQL & Data Engineer | Не нужны (`none`) |
| **M6** | FastAPI Production Backend | NexusAI Stage 4 (`stage_4_api`) | L6: FastAPI Backend Engineer | Не нужны (`none`) |
| **M7** | Docker, Compose & Redis Infra | NexusAI Stage 5 (`stage_5_docker`) | L7: Docker & Production Backend | Не нужны (`none`) |
| **M8** | LLM APIs & Local HuggingFace GGUF | NexusAI Stage 6 (`stage_6_llm`) | L8: LLM & RAG Systems Engineer | Mock или Gemini / Local GGUF |
| **M9** | Production Hybrid RAG & `pgvector` | NexusAI Stage 7 (`stage_7_rag`) | L8: LLM & RAG Systems Engineer | Mock или Gemini / Local GGUF |
| **M10** | AI Agents, MCP, Guardrails & Evals | NexusAI Stage 8 (`stage_8_agents_mcp`) | **L9: AI Engineer 2027** | Mock или Gemini / Local GGUF |

Каждый модуль завершается **Boss Stage** в папке `student_workspace/` (вводные мини-боссы `foundations_m1_cli_parser` / `foundations_m2_notes_cli` и 8 этапов `nexus_ai/stage_*`), а кнопка **«Проверить Босс-проект»** прогоняет автоматические pytest-тесты прямо по вашим файлам.

---

## Методика обучения и поддержка новичков в Forge

1. **Разобранный пример в каждом уроке:** перед практическим заданием приведён пошаговый разбор («вход → шаги → вывод») и стартовые подсказки `# Шаг 1 / Шаг 2` в редакторе.
2. **Офлайн-разбор ошибок на русском (`error_explainer`):** при падении тестов или SQL-запроса движок автоматически переводит traceback (`SyntaxError`, `IndentationError`, `NameError`, `TypeError`, `AssertionError` при забытом `return`, SQL-ошибки) на понятный русский язык с указанием, что проверить — без спойлера готового кода.
3. **Zero-AI Coding (Pure Brain `x1.5`):** в Monaco Editor отключены AI-автодополнения. Решение урока без подсказок и подглядывания даёт множитель **x1.5 XP**.
4. **Режим собеседования (Hardcore):** отключает даже автодополнение и сигнатуры IDE.
5. **Прогрессивные подсказки и Clean Slate:** подсказки 1–3 уровня снижают множитель XP (`-15%` / `-30%` / `-50%`). Эталон открывается после 3 попыток и включает режим **«Чистый лист»** (нужно сбросить код и написать решение по памяти) + принудительный повтор через `+1 день`.
6. **Бумажная тетрадь (+15 XP):** каждый урок предлагает схему, которую стоит нарисовать от руки на бумаге, указать номер страницы и ключевой вывод в разделе **«Оглавление бумажной тетради»**.
7. **FSRS-разминка памяти (+25 XP):** интервальные карточки вопросов с реальных собеседований (`1 → 3 → 7 → 21` дней).

---

## Подключение Gemini AI Studio или локальных GGUF-моделей (для M8–M10 и Playground)

Модули **M1–M7** полностью работают офлайн без API-ключей. Все тесты **M8–M10** также проходят детерминированно в режиме **Mock AI**. Для живых экспериментов в **AI Playground**:

1. **Google AI Studio (Gemini — бесплатный tier):**
   - Получите API-ключ на `https://aistudio.google.com/apikey`
   - В интерфейсе нажмите на статус AI-движка → выберите `Gemini AI Studio`, вставьте ключ и нажмите **Тест подключения**.
2. **Локальный HuggingFace GGUF (например, `Qwen4-35B-A3B-GGUF` через `llama.cpp` или `Ollama`):**
   - `llama-server -hf AtomicChat/Qwen4-35B-A3B-GGUF --port 8080` → Base URL: `http://localhost:8080/v1`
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

## Запуск тестов платформы
```bash
"backend/.venv/bin/pytest" backend/tests -v
```
