# AI Engineer Forge 2027

Локальный интерактивный тренажёр и практическая студия для подготовки **Production AI Engineer (2027)**: от Core Python, Asyncio, SQL и FastAPI до Docker, Hybrid RAG (`pgvector`), AI Agents, MCP-протокола и Evals — с живым код-раннером, RPG-прогрессией, методикой бумажной тетради и интервальным повторением (FSRS).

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

## Программа обучения: 8 модулей · 40 уроков · 8 Boss Stages (`NexusAI`)

| Модуль | Тема | Ранг | AI-ключи |
|---|---|---|---|
| **M1** | Core Python & Pydantic v2 | L1: Core Python Developer | Не нужны (`none`) |
| **M2** | Async Python & Concurrency | L2: Async Systems Engineer | Не нужны (`none`) |
| **M3** | SQL & PostgreSQL Mastery | L3: SQL & Data Engineer | Не нужны (`none`) |
| **M4** | FastAPI Production Backend | L4: FastAPI Backend Engineer | Не нужны (`none`) |
| **M5** | Docker, Compose & Redis Infra | L5: Docker & Production Backend | Не нужны (`none`) |
| **M6** | LLM APIs & Local HuggingFace GGUF | L6: LLM Systems Engineer | Mock или Gemini / Local GGUF |
| **M7** | Production Hybrid RAG & `pgvector` | L7-Candidate: Hybrid RAG Architect | Mock или Gemini / Local GGUF |
| **M8** | AI Agents, MCP, Guardrails & Evals | **L7: AI Engineer 2027** | Mock или Gemini / Local GGUF |

Каждый модуль завершается **Boss Stage** в папке `student_workspace/nexus_ai/stage_*` — вы постепенно собираете реальный портфолио-проект **NexusAI**, а кнопка **«Проверить Босс-проект»** прогоняет автоматические pytest-тесты прямо по вашим файлам.

---

## Научная методика обучения в Forge

1. **Zero-AI Coding (Pure Brain `x1.5`):** в Monaco Editor отключены все AI-подсказки. Решение урока с первого раза без подсказок и подглядывания даёт множитель **x1.5 XP**.
2. **Режим собеседования (Hardcore):** отключает даже автодополнение и сигнатуры IDE.
3. **Прогрессивные подсказки и Clean Slate:** подсказки 1–3 уровня снижают множитель XP (`-15%` / `-30%` / `-50%`). Эталон открывается после 3 попыток и включает режим **«Чистый лист»** (нужно сбросить код и написать решение по памяти) + принудительный повтор через `+1 день`.
4. **Бумажная тетрадь (+15 XP):** каждый урок предлагает схему, которую стоит нарисовать от руки на бумаге, указать номер страницы и ключевой вывод в разделе **«Оглавление бумажной тетради»**.
5. **FSRS-разминка памяти (+25 XP):** интервальные карточки вопросов с реальных собеседований (`1 → 3 → 7 → 21` дней).

---

## Подключение Gemini AI Studio или локальных GGUF-моделей (для M6–M8 и Playground)

Модули **M1–M5** полностью работают офлайн без API-ключей. Все тесты **M6–M8** также проходят детерминированно в режиме **Mock AI**. Для живых экспериментов в **AI Playground**:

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
