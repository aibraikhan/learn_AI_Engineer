# NexusAI Stage 6: Multi-Provider LLM Gateway

Этап **Module 10 (`Middle`)** строит отказоустойчивый LLM-шлюз **NexusAI**, работающий как с облачными API (Gemini AI Studio), так и с локальными open-weights моделями (`llama-server` / GGUF / `Ollama`), без тяжёлых фреймворков.

## Артефакты этапа (`deliverables`)

1. **`gateway.py`**
   - `GatewayError(status_code, provider, message)` и `ModelTarget` — описание провайдеров и стоимости токенов.
   - `trim_context(messages, max_tokens, per_message_overhead=4)` — сохранение `system`-промпта и свежих реплик в рамках бюджета окна контекста.
   - `extract_json(raw_text)` и `generate_structured(llm_fn, prompt, model_cls, max_retries=2)` — извлечение JSON из markdown-обёрток и авто-ремонт в **Pydantic v2**.
   - `NexusGateway(endpoints)` (`complete(prompt)`, `metrics()`) — маршрутизация `Primary -> Fallback` при ретраибельных сбоях (`429`/`503`) и учёт стоимости.
2. **`tools.py`**
   - `run_tool_loop(...)` — нативный цикл вызовов инструментов (Tool Calling Loop) с лимитом итераций и безопасной передачей результатов обратно модели.

## Схема для бумажной тетради

```text
Client -> trim_context -> NexusGateway (Primary -> 429/503 Fallback)
       -> [Gemini AI Studio | Local GGUF]
       -> generate_structured (Pydantic repair) / run_tool_loop -> Cost Metrics
```

## Проверка этапа

Все тесты босса работают полностью офлайн через dependency injection (`llm_fn`). Откройте карточку **Boss M10** в UI и нажмите **«Проверить проект»**.
