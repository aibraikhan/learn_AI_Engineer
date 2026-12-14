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

## Схема для бумажной тетради

```text
User Input -> OWASP Guardrail & PII Redactor -> AgentGraph (HITL Pause)
           <-> MCPServer (tools/call, resources/read) -> Grounded Answer
           -> Eval Suite (Precision, Recall, Faithfulness)
```

## Проверка этапа

Тесты работают полностью офлайн. Откройте карточку **Boss M12** в UI и нажмите **«Проверить проект»**.
