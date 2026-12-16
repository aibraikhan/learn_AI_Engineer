# Деплой и безопасная работа с рабочего ПК (`AI Engineer Forge 2027`)

Чтобы заниматься без MacBook (с рабочего компьютера или любого браузера), доступны **два надёжных сценария** — оба с максимальной защитой.

---

## Что встроено для защиты (OWASP Top 10:2025 + Chain-of-Custody)

1. **Zero-Trust Fail-Closed вход:** если `FORGE_ENV=production` и не задан `FORGE_OWNER_PASSWORD` (минимум 12 символов), сервер блокирует все API с ошибкой `503`.
2. **Жёсткая сессия и анти-брутфорс:**
   - пароль проверяется через `PBKDF2-HMAC-SHA256` (310 000 итераций) + constant-time сравнение;
   - блокировка после **5 неверных попыток** на 15 минут (`429`);
   - сессия хранится в `HttpOnly; SameSite=Strict` cookie (и `Secure` на HTTPS) с таблицей `active_sessions` в SQLite и мгновенным отзывом при выходе;
   - на все мутирующие запросы действует тройная CSRF-проверка (`Sec-Fetch-Site`, `Origin` и заголовок `X-Forge-Requested-With`).
3. **Изоляция песочницы запуска кода (`runner.py`):**
   - полностью очищенное окружение subprocess (`FORGE_OWNER_PASSWORD`, `FORGE_SECRET_KEY`, API-ключи никогда не передаются в процесс студента);
   - в production AST-валидатор блокирует опасные импорты (`subprocess`, `socket`, `ctypes`, `pty`, `importlib` и т.д.) и вызовы `eval`/`exec`/`__import__`;
   - ограничения CPU/размера файлов/процессов/памяти (`setrlimit`) и жёсткое завершение группы процессов по таймауту;
   - rate-limit: не более 25 запусков кода в минуту с одного IP.
4. **Периметр OWASP 2025 и SSRF-защита:**
   - строгий `Content-Security-Policy` (скрипты без `'unsafe-inline'` и `'unsafe-eval'`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Cache-Control: no-store` на `/api/*`;
   - `/.git`, `/.env`, `package.json`, `Dockerfile` и Swagger `/docs` в production возвращают `404`;
   - исходные `.js.map` (source maps) отключены в сборке Vite;
   - `gemini_api_key` маскируется и никогда не отдаётся обратно на фронтенд;
   - URL локальных моделей проходит SSRF-валидацию (блокировка `169.254.169.254`, внутренних метаданных и private IP в production).
5. **Криптографический журнал Chain-of-Custody и подписанный бэкап:**
   - каждый вход, неудачный логин, запуск кода, проверка босса и экспорт/импорт прогресса связываются в цепочку `audit_chain` через `HMAC-SHA256` (с хешем `SHA-256` запущенного кода и предыдущим `prev_hash`);
   - в меню **«Защита»** в шапке можно в 1 клик проверить целостность цепочки и скачать/загрузить **подписанный HMAC-бэкап прогресса** (без утечки API-ключей) для переноса между MacBook и облаком.

---

## Вариант 1 (Самый закрытый, без публичного URL): Приватный GitHub + GitHub Codespaces

Идеально, если на работе можно зайти в свой GitHub (достаточно браузера):

1. Создай **приватный** репозиторий на GitHub и залей туда проект:
   ```bash
   cd "/Users/alinur/Documents/путь к ai инженеру"
   git init
   git add .
   git commit -m "Initial commit: AI Engineer Forge 2027"
   git branch -M main
   git remote add origin https://github.com/<ТВОЙ_ЛОГИН>/<ТВОЙ_РЕПО>.git
   git push -u origin main
   ```
2. Нажми в GitHub: **Code → Codespaces → Create codespace on main**.
3. Контейнер поднимется автоматически по `.devcontainer/devcontainer.json` (порты имеют `"visibility": "private"` — открываются **только под твоим GitHub-аккаунтом с 2FA**).
4. Запусти `./start.sh` в терминале Codespace. Плюс этого варианта: в браузере открыты и сайт, и все 15 Boss-проектов (`student_workspace/foundations_m1..m4` + `student_workspace/nexus_ai/stage_1..11`)! В `.devcontainer/devcontainer.json` настроены увеличенные таймауты и ретраи `pip` (`--default-timeout=120 --retries=10`) для стабильной установки зависимостей.

---

## Вариант 2 (Постоянная ссылка 24/7 для браузера): Деплой защищённого Docker-контейнера

Подходит, если хочешь открывать сайт с рабочего ПК или телефона по HTTPS-ссылке (в этом режиме доступны все 103 урока по 4 уровням Junior → Senior, встроенный веб-редактор файлов Boss-проектов, SQL, офлайн-разбор ошибок, AI Playground, тетрадь, FSRS и бэкапы). Подробная модель угроз и реализованный RBAC/ABAC описаны в [`docs/RBAC_AND_SECURITY.md`](./docs/RBAC_AND_SECURITY.md).

### Способ A: Fly.io (бесплатный/дешёвый старт + HTTPS + постоянный диск `/data`)
1. Установи `flyctl` на MacBook и залогинься: `brew install flyctl && fly auth login`.
2. Создай приложение и постоянный том для SQLite (`progress.db` + журнал аудита):
   ```bash
   cd "/Users/alinur/Documents/путь к ai инженеру"
   fly launch --no-deploy
   fly volumes create forge_data --region fra --size 1
   ```
3. Задай длинный мастер-пароль и криптографический ключ `FORGE_SECRET_KEY`:
   ```bash
   fly secrets set \
     FORGE_OWNER_PASSWORD="Придумай_Сложный_Пароль_От_16_Символов" \
     FORGE_SECRET_KEY="$(openssl rand -hex 32)"
   ```
4. Задеплой:
   ```bash
   fly deploy
   ```
   Открой выданный `https://...fly.dev` на работе и введи мастер-пароль!

### Способ B: Render.com (`render.yaml`)
1. Залей проект в **приватный** репозиторий GitHub.
2. В Render нажми **New → Blueprint** и выбери свой приватный репозиторий (файл `render.yaml` сам настроит Docker, healthcheck и диск `/data`).
3. Укажи `FORGE_OWNER_PASSWORD` (минимум 12 символов) — `FORGE_SECRET_KEY` сгенерируется автоматически.

### Способ C: Свой VPS / сервер (`docker-compose.prod.yml`)
1. Создай `.env` с переменными:
   ```bash
   FORGE_OWNER_PASSWORD="Твой_Сложный_Пароль_16+_Символов"
   FORGE_SECRET_KEY="Сгенерированный_64_hex_ключ"
   ```
2. Подними за Nginx/Caddy с HTTPS:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```

---

## Перенос прогресса между MacBook и облаком
1. Нажми **«Защита»** в правом верхнем углу сайта → **«Скачать бэкап»**.
2. Чтобы подписанный бэкап принимался между разными серверами, используй одинаковый `FORGE_SECRET_KEY` на обоих окружениях (на Mac можно запускать так: `FORGE_SECRET_KEY="..." ./start.sh`).

---

## Боевой деплой собственного сервиса NexusAI + Telegram-бота

Этот файл описывает деплой самого тренажёра **AI Engineer Forge**. Когда соберёте портфолио-сервис `NexusAI` и захотите выкатить его в живой прод с `SQLAlchemy 2.0 Async + Alembic`, PostgreSQL 17 + `pgvector`, Redis Streams, автоматическим HTTPS (`Caddy` / `Fly.io`), вебхуком Telegram (`setWebhook` + `secret_token`) и трейсингом `Langfuse`/OpenTelemetry — переходите к плейбуку [`docs/LIVE_PRODUCTION_DEPLOY.md`](./docs/LIVE_PRODUCTION_DEPLOY.md).
