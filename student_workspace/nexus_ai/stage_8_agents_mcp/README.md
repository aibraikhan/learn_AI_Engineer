# NexusAI Stage 8: Autonomous Agent, MCP Server & Eval Suite

Этап **Module 12 (`Middle`)** завершает Middle-трек **NexusAI**: циклический граф агента с паузой Human-in-the-Loop, OWASP-защита ввода/вывода, JSON-RPC 2.0 сервер по стандарту **MCP** и офлайн-набор метрик оценки качества (Evals).

## Артефакты этапа (`deliverables`)

1. **`agent.py`**
   - `detect_prompt_injection(text)` и `redact_pii(text)` — OWASP LLM Guardrails на входе и выходе.
   - `AgentGraph(interrupt_before=...)` (`add_node`, `add_edge`, `add_conditional_edges`, `set_entry_point`, `run(..., max_steps=10, resume=False)`) — конечный автомат состояний с защитой от бесконечных циклов и HITL-паузой.
2. **`mcp_server.py`**
   - `MCPServer(name, version)` (`register_tool`, `register_resource`, `handle_request`) — реализация протокола **Model Context Protocol** по JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`, `resources/read` и коды ошибок `-32600`, `-32601`, `-32602`).
3. **`evals.py`**
   - `context_precision(retrieved_ids, relevant_ids)` и `context_recall(retrieved_ids, relevant_ids)`.
   - `evaluate_faithfulness(...)` — оценка опоры ответа на контекст (LLM-as-a-Judge / детерминированный judge).
4. **`messenger_crm.py`**
   - `verify_telegram_secret(header_token, expected_secret)` и `verify_whatsapp_signature(raw_body, signature_header, app_secret)` — constant-time верификация webhook-подписей Telegram и Meta WhatsApp.
   - `MessengerInbox(debounce_window_s=3.0)` (`ingest`, `flush_ready`) — идемпотентная дедупликация событий по `event_id` и debounce-склейка быстрых сообщений одного чата в единый ход агента.
   - `CRMBridge(mcp_server, write_tools=...)` (`execute(..., approved=False)`) — клиент-мост к CRM-инструментам поверх `MCPServer` с HITL-защитой write-операций (`approval_required`).
   - `summarize_agent_eval(cases)` — агрегация метрик прогона агента (`total`, `tool_accuracy`, `handoff_recall`, `avg_cost_usd`).

## Схема для бумажной тетради

```text
Telegram/WhatsApp Webhook -> MessengerInbox (Dedup + Debounce)
  -> OWASP Guardrail & PII Redactor -> AgentGraph (HITL)
  <-> CRMBridge / MCPServer (amoCRM) -> Eval Suite
```

## Подключение живого Telegram / WhatsApp / amoCRM

В тренажёре тесты работают полностью офлайн; при выводе этого кода в реальный прод соблюдайте 4 базовых правила интеграции:

1. **Никогда не блокируйте webhook-запрос вызовом LLM:** Telegram и Meta WhatsApp ожидают быстрый `200 OK` (обычно за сотни миллисекунд; при задержке/таймауте провайдер начинает слать повторные дубли). FastAPI-роут должен **только** проверить подпись, положить событие в `MessengerInbox` / Redis-очередь и мгновенно вернуть `200 OK`, а запуск `AgentGraph` и LLM выполняется в фоновом воркере.
2. **Telegram Bot API (Webhook + Secret Token):** зарегистрируйте HTTPS URL через `setWebhook` с параметром `secret_token` (случайная строка ≥ 32 символов) и сверяйте входящий заголовок `X-Telegram-Bot-Api-Secret-Token` через `verify_telegram_secret(...)` (`hmac.compare_digest`).
3. **Meta WhatsApp Cloud API (Handshake + HMAC-SHA256):** на одноразовый `GET`-запрос верификации сверьте `hub.verify_token` и верните `hub.challenge`; каждый `POST` проверяйте по сырым байтам `await request.body()` и заголовку `X-Hub-Signature-256: sha256=<hex>` через `verify_whatsapp_signature(...)`.
4. **amoCRM OAuth2 Refresh Flow & Rate Limit:** храните пару `access_token` / `refresh_token` в защищённом хранилище (в идеале внутри изолированного MCP-сервера), при `401 Unauthorized` обновляйте одноразовый `refresh_token` под распределённым lock (чтобы два воркера не инвалидировали токен одновременно) и ограничивайте исходящий поток к API (~7 req/s на аккаунт).

Подробная продакшн-архитектура, сравнение `MCP vs REST API / n8n` и Playbook тюнинга агентов разобраны в [`docs/AGENT_WORKFLOW_AND_TUNING.md`](../../../docs/AGENT_WORKFLOW_AND_TUNING.md).

## Проверка этапа

Тесты работают полностью офлайн. Откройте карточку **Boss M12** в UI и нажмите **«Проверить проект»**.
