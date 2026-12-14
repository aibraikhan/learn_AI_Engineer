# RBAC / ABAC и модель безопасности AI Engineer Forge

Этот документ задаёт продакшн-модель разграничения прав доступа, аутентификации и противодействия угрозам (OWASP Top 10:2025, OWASP API Security Top 10 и OWASP LLM Top 10). Архитектура спроектирована так, чтобы масштабироваться от личного локального тренажёра до полноценной многопользовательской LMS-платформы без переписывания бизнес-логики.

---

## 1. Почему не «4 захардкоженные роли», а Permission-based RBAC + ABAC

В учебных проектах права обычно проверяют условиями вроде `if user.role in ("admin", "mentor"):`. В реальных коммерческих системах такой код ломается при первом же появлении новой роли (например, «автор курсов» или «офицер безопасности») и приводит к ошибкам **OWASP API5: Broken Function Level Authorization (BFLA)**.

В **AI Engineer Forge** закладывается трёхуровневая модель:
1. **Authentication (Кто пришёл?):** серверная сессия (`HttpOnly; SameSite=Strict` cookie) → `Actor(user_id, roles, permissions, cohort_ids)`.
2. **RBAC — Role-Based Access Control (Что разрешено делать?):** каждый FastAPI-роут требует конкретное разрешение формата `domain:action:scope` (например, `sandbox:execute:self` или `boss:review:cohort`), а не имя роли. Роль — это лишь именованный набор разрешений в таблице `role_permissions`.
3. **ABAC — Attribute-Based Access Control (Над чьим объектом?):** сервисный слой проверяет атрибуты владельца ресурса (`resource.user_id == actor.user_id` или `resource.user_id in actor.mentee_ids`), полностью закрывая **OWASP API1: Broken Object Level Authorization (BOLA / IDOR)**.

---

## 2. Матрица ролей и гранулярных разрешений (5 ролей × 18 разрешений)

Роли спроектированы по принципу **Least Privilege (минимальных привилегий)** и **Separation of Duties (разделения обязанностей)** — автор контента не имеет доступа к логам безопасности, а ментор не видит API-ключи ученика и не меняет системные роли.

| Разрешение (`permission.code`) | `guest` | `student` | `mentor` | `content_author` | `admin` | Примечание / ABAC-политика |
|---|:---:|:---:|:---:|:---:|:---:|---|
| `curriculum:read:public` | ✅ | ✅ | ✅ | ✅ | ✅ | Просмотр карты `M1–M15` и описаний модулей |
| `lesson:read:content` | ❌* | ✅ | ✅ | ✅ | ✅ | `*guest` видит только демо-урок `M1-01` (защита контента) |
| `sandbox:execute:self` | ❌ | ✅ | ✅ | ✅ | ✅ | Запуск `pytest` / SQL с per-user квотой (25/мин) |
| `progress:write:self` | ❌ | ✅ | ✅ | ✅ | ✅ | Сохранение черновиков, подсказок, XP, FSRS только для `actor.id` |
| `notebook:manage:self` | ❌ | ✅ | ✅ | ✅ | ✅ | Личное оглавление бумажной тетради (`user_id = actor.id`) |
| `boss:verify:self` | ❌ | ✅ | ✅ | ✅ | ✅ | Проверка собственных Boss-проектов |
| `ai:playground:use` | ❌ | ✅ | ✅ | ✅ | ✅ | Только с Mock AI или личным BYOK-ключом пользователя |
| `ai:settings:manage_self` | ❌ | ✅ | ✅ | ✅ | ✅ | Личные настройки Gemini/GGUF; секреты зашифрованы at-rest |
| `backup:export:self` | ❌ | ✅ | ✅ | ✅ | ✅ | HMAC-подписанный экспорт только своего прогресса (без ключей) |
| `backup:import:self` | ❌ | ✅ | ❌ | ❌ | ✅ | Импорт подписанного бэкапа в свой профиль |
| `progress:read:cohort` | ❌ | ❌ | ✅ | ❌ | ✅ | **ABAC:** ментор видит прогресс только студентов своей когорты |
| `boss:review:cohort` | ❌ | ❌ | ✅ | ❌ | ✅ | **ABAC:** комментарии и апрув Boss-проектов своей когорты |
| `curriculum:draft:write` | ❌ | ❌ | ❌ | ✅ | ✅ | Создание и редактирование черновиков уроков/тестов |
| `curriculum:publish` | ❌ | ❌ | ❌ | ✅ | ✅ | Публикация после прохождения strict-sandbox тестов |
| `users:manage` | ❌ | ❌ | ❌ | ❌ | ✅ | Создание/деактивация аккаунтов, привязка к когортам |
| `roles:assign` | ❌ | ❌ | ❌ | ❌ | ✅ | Назначение ролей (с обязательной записью в `audit_chain`) |
| `sessions:revoke:any` | ❌ | ❌ | ❌ | ❌ | ✅ | Аварийный отзыв активных сессий любого пользователя |
| `audit:read` | ❌ | ❌ | ❌ | ❌ | ✅ | Просмотр и криптографическая проверка `audit_chain` |

### Инвариант локального удобства (`FORGE_ENV=local`)
* Когда вы учитесь локально на MacBook (`FORGE_ENV=local` и не задан `FORGE_OWNER_PASSWORD`), зависимость `get_current_actor` автоматически возвращает встроенного пользователя `local-owner` с ролями `["student", "admin"]`.
* Вся RBAC/ABAC-цепочка при этом **реально исполняется на каждом запросе** (никакого «отключения проверок в dev» — ошибки прав ловятся сразу!), но экран логина не мешает ежедневной учёбе.
* Как только выставлен `FORGE_ENV=production`, сервер работает строго в режиме **Fail-Closed**: без валидной серверной сессии защищённые эндпоинты возвращают `401`, а без прав — `403`.

---

## 3. Жизненный цикл аутентификации и хранения секретов

1. **Хэширование паролей:**
   * Текущий `PBKDF2-HMAC-SHA256` (`310 000` итераций) на Фазе 2 переводится на **индивидуальную криптографическую соль `16+` байт на каждого пользователя** (с поддержкой миграции на `Argon2id` без сброса паролей — рехэширование при успешном логине).
2. **Сессии и защита от перехвата:**
   * Cookie `forge_session`: `HttpOnly; SameSite=Strict; Path=/` (+ `Secure` при HTTPS / `FORGE_ENV=production`).
   * В БД хранится только `sid` (или SHA-256 от токена), `user_id`, `expires_at`, `ip_hash`, `user_agent` — компрометация read-only дампа БД не позволяет восстановить подписанный cookie без `FORGE_SECRET_KEY`.
   * Защита от брутфорса: скользящее окно **5 неудачных попыток → блокировка на 15 минут (`429`)** по паре `(ip_hash, email)`.
   * Тройная CSRF-защита всех небезопасных методов (`POST/PUT/PATCH/DELETE`): `Sec-Fetch-Site`, `Origin`/`Referer` allowlist и кастомный заголовок `X-Forge-Requested-With`.
3. **Защита BYOK API-ключей (`gemini_api_key`):**
   * **Ограничение `AS-IS`:** в текущей однопользовательской SQLite ключ хранится открытым текстом в `ai_settings.gemini_api_key` (хотя никогда не отдаётся на фронтенд и не попадает в бэкапы).
   * **Требование Фазы 2:** шифрование at-rest (AEAD / Fernet-совместимая схема, ключ выводится через HKDF из `FORGE_SECRET_KEY` с отдельным доменом `b"forge-byok-v1"`), запрет логирования, мгновенное зануление при нажатии «Очистить ключ».

---

## 4. Threat Model (STRIDE + OWASP 2025 + OWASP LLM Top 10)

| Угроза | Вектор атаки | Текущая защита (`AS-IS`) | Усиление (`TO-BE` Фаза 2–3) |
|---|---|---|---|
| **RCE / побег из песочницы** | Студент отправляет вредоносный Python-код в `/run` | Scrubbed env, `setrlimit`, `FORGE_SANDBOX_STRICT=1` AST, 8s `SIGKILL`, rate-limit 25/мин | `DockerSandboxExecutor` (`--network=none --read-only --cap-drop=ALL`), выделенный worker pool |
| **IDOR / BOLA (OWASP API1)** | Пользователь A подставляет `user_id` или `lesson_id` пользователя B | Single-user (`id = 1`) — риск отсутствует до multi-user | Обязательный `WHERE user_id = :actor_id` в репозиториях + ABAC-тесты на кросс-доступ |
| **Privilege Escalation (API5)** | `student` вызывает `/api/security/audit` или `/api/backup/import` | Один пароль владельца | Проверка `Depends(require_permission(...))` на каждом роуте + негативные 403-тесты |
| **SSRF через AI Settings** | Ввод `http://169.254.169.254` в `local_base_url` | Валидация схемы, блокировка metadata/link-local и private IP в prod (`security.py`) | Проверка DNS-резолва непосредственно перед соединением (защита от DNS rebinding) |
| **SQL Injection в тренажёре** | `DROP TABLE` / `ATTACH DATABASE` в SQL-уроках | `sql_runner.py` разрешает только одиночный `SELECT`/`WITH` в in-memory SQLite | Дополнительно `PRAGMA query_only = ON` и строгий `set_authorizer` callback в SQLite |
| **Prompt Injection & Secret Leak (LLM01/LLM06)** | Вредоносный промпт в AI Playground | В Playground нет доступа к системным переменным и БД; ключи маскируются | Изоляция системных промптов и лимит max tokens/стоимости на пользователя |
| **Подделка прогресса и логов** | Ручная правка SQLite или JSON-бэкапа | `audit_chain` на `HMAC-SHA256` (`prev_hash` + `payload_sha256`) + HMAC-подпись бэкапа | Добавление `actor_user_id` и `actor_role` в подписываемый канонический payload цепочки |

---

## 5. Требования к тестированию безопасности (Security Gate)

Ни одна фича Фазы 2 не считается завершённой без автоматических тестов:
1. **Матричный RBAC/ABAC тест:** каждый закрытый эндпоинт проверяется под `guest` (`401/403`), `student` (свой ресурс `200`, чужой `403/404`), `mentor` (своя когорта `200`, чужая `403`), `content_author` (`audit:read -> 403`) и `admin` (`200`).
2. **Strict Sandbox Gate в CI:** `FORGE_SANDBOX_STRICT=1 pytest backend/tests -v` обязан проходить на каждом push/PR.
3. **Zero Source Maps Gate:** production-сборка фронтенда падает в CI при наличии любого `*.map` файла.
