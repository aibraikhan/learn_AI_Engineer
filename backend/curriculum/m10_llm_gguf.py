"""Module 10: LLM APIs & Local HuggingFace GGUF Serving."""

from __future__ import annotations

MODULE: dict = {
    "id": "m10-llm-gguf",
    "order": 10,
    "code": "M10",
    "tier": "middle",
    "title": "LLM API и локальный HuggingFace GGUF",
    "subtitle": "Управление контекстным окном, Gemini AI Studio, GGUF на Mac Metal, Structured Outputs, Tool Loops и Fallback Router",
    "grade_unlocked": "L6: Middle: LLM & Hybrid RAG",
    "skills": [
        "Context Window Budgeting",
        "Gemini generateContent API",
        "HuggingFace GGUF / llama-server",
        "Pydantic v2 Structured Outputs",
        "Native Function Calling Loop",
        "Model Fallback & Token Cost Tracking",
    ],
    "ai_setup_required": "optional_gemini_or_gguf",
    "boss": {
        "id": "boss-m10",
        "title": "NexusAI Multi-Provider LLM Gateway",
        "workspace_dir": "student_workspace/nexus_ai/stage_6_llm",
        "xp_reward": 300,
        "deliverables": ["gateway.py", "tools.py"],
        "description_markdown": (
            "## Босс-проект M10 (Stage 6): NexusAI LLM Gateway\n\n"
            "Соберите production-шлюз для **NexusAI** в `student_workspace/nexus_ai/stage_6_llm/`:\n\n"
            "1. **`gateway.py`**:\n"
            "   - `trim_context(messages, max_tokens, per_message_overhead=4)`: сохраняет `system`-сообщения и самые свежие реплики в пределах бюджета.\n"
            "   - `extract_json(raw_text)` и `generate_structured(llm_fn, prompt, model_cls, max_retries=2)`: извлекает JSON из markdown-обёрток и валидирует в Pydantic v2 с авто-ремонтом.\n"
            "   - `NexusGateway(endpoints)`: маршрутизация Primary -> Fallback при кодах `429`/`503` (и других `retryable_codes`), немедленный проброс `400`/`401`, учёт токенов и стоимости `USD`.\n"
            "2. **`tools.py`**:\n"
            "   - `run_tool_loop(llm_fn, tools_registry, user_prompt, system_prompt=..., max_steps=5)`: нативный ReAct/Function Calling цикл без фреймворков с изоляцией ошибок инструментов.\n\n"
            "Все тесты в проверке босса используют dependency injection (`llm_fn`) и работают полностью детерминированно без API-ключей."
        ),
        "notebook_blueprint": (
            "Нарисуйте архитектуру LLM Gateway: Client -> Context Trimmer -> Primary/Fallback Router "
            "(429/503 switch) -> [Gemini AI Studio | Local llama-server GGUF] -> Structured Output Repair / Tool Loop -> Cost Tracker."
        ),
        "test_code": '''import json
import pytest
from pydantic import BaseModel, Field

from gateway import GatewayError, ModelTarget, NexusGateway, extract_json, generate_structured, trim_context
from tools import run_tool_loop


class TicketAnalysis(BaseModel):
    category: str
    priority: int = Field(ge=1, le=5)


def test_trim_context_keeps_system_and_latest():
    msgs = [
        {"role": "system", "content": "Sys"},
        {"role": "user", "content": "First very old message " * 10},
        {"role": "assistant", "content": "Old answer " * 10},
        {"role": "user", "content": "Latest Q"},
    ]
    trimmed = trim_context(msgs, max_tokens=20)
    assert trimmed[0]["role"] == "system"
    assert trimmed[-1]["content"] == "Latest Q"
    assert len(trimmed) == 2


def test_generate_structured_repairs_bad_json():
    attempts = []

    def fake_llm(prompt: str) -> str:
        attempts.append(prompt)
        if len(attempts) == 1:
            return '```json\\n{"category": "billing", "priority": 99}\\n```'
        return 'Here is fixed JSON: {"category": "billing", "priority": 2}'

    res = generate_structured(fake_llm, "Classify ticket", TicketAnalysis, max_retries=2)
    assert res.category == "billing"
    assert res.priority == 2
    assert len(attempts) == 2


def test_nexus_gateway_fallback_and_cost():
    def failing_primary(prompt: str) -> dict:
        raise GatewayError(429, "gemini-flash", "Rate limit exceeded")

    def local_gguf(prompt: str) -> dict:
        return {"text": f"local:{prompt}", "prompt_tokens": 1000, "completion_tokens": 500}

    gw = NexusGateway([
        ModelTarget(name="gemini-flash", call_fn=failing_primary, input_cost_per_1m=0.1, output_cost_per_1m=0.4),
        ModelTarget(name="qwen4-gguf", call_fn=local_gguf, input_cost_per_1m=0.0, output_cost_per_1m=0.0),
    ])
    out = gw.complete("hello")
    assert out["model"] == "qwen4-gguf"
    assert out["fallback_used"] is True
    assert out["text"] == "local:hello"
    metrics = gw.metrics()
    assert metrics["total_prompt_tokens"] == 1000
    assert metrics["total_completion_tokens"] == 500


def test_nexus_gateway_non_retryable_raises():
    def bad_auth(prompt: str) -> dict:
        raise GatewayError(401, "gemini-flash", "Invalid API key")

    def backup(prompt: str) -> dict:
        return {"text": "ok", "prompt_tokens": 1, "completion_tokens": 1}

    gw = NexusGateway([
        ModelTarget(name="gemini-flash", call_fn=bad_auth),
        ModelTarget(name="backup", call_fn=backup),
    ])
    with pytest.raises(GatewayError):
        gw.complete("test")


def test_tool_loop_executes_and_recovers_error():
    step = 0

    def fake_llm(messages: list[dict]) -> dict:
        nonlocal step
        step += 1
        if step == 1:
            return {
                "type": "tool_calls",
                "tool_calls": [{"id": "c1", "name": "add", "arguments": json.dumps({"a": 2, "b": 3})}],
            }
        if step == 2:
            return {
                "type": "tool_calls",
                "tool_calls": [{"id": "c2", "name": "missing_tool", "arguments": {}}],
            }
        return {"type": "final", "content": "Result is 5"}

    res = run_tool_loop(fake_llm, {"add": lambda a, b: a + b}, "Add 2 and 3")
    assert res["answer"] == "Result is 5"
    assert res["steps"] == 3
    assert len(res["tool_history"]) == 2
    assert res["tool_history"][0]["result"] == 5
    assert "error" in res["tool_history"][1]
''',
    },
    "lessons": [
        {
            "id": "m10-l1-context-budget",
            "order": 1,
            "title": "Бюджет контекстного окна и Rolling Trimmer",
            "lesson_type": "python",
            "xp": 120,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Зачем нужен Context Window Budgeter\n\n"
                "У каждой LLM есть жёсткий предел **context window** (например, 8K–128K токенов у локальных GGUF или 1M у Gemini). "
                "Если передавать всю историю диалога без контроля, запрос либо упадёт с `400 ContextLengthExceeded`, либо резко вырастет latency (обработка **KV-cache**).\n\n"
                "Стандартный паттерн **Rolling Message Trimmer**:\n"
                "1. Сообщения с ролью `system` **всегда закрепляются** в начале (в них инструкции, формат вывода, правила безопасности).\n"
                "2. Из остальных сообщений (`user`, `assistant`, `tool`) с конца списка набираются самые свежие реплики, пока не исчерпан остаток `max_tokens`.\n"
                "3. Итоговый список возвращается в **хронологическом порядке**, без мутации входных данных."
            ),
            "worked_example_markdown": (
                "**Вход:** `max_tokens = 25`, `per_message_overhead = 4`, счётчик по умолчанию `(len(text) + 3) // 4`:\n\n"
                "- `[0]` `system`: `'Rule'` (4 симв. → `1` токен + `4` overhead = **5**)\n"
                "- `[1]` `user`: `'Old question here'` (17 симв. → `(17+3)//4 = 5` + `4` = **9**)\n"
                "- `[2]` `assistant`: `'Old reply'` (9 симв. → `3` + `4` = **7**)\n"
                "- `[3]` `user`: `'New task'` (8 симв. → `2` + `4` = **6**)\n\n"
                "**Разбор по шагам:**\n"
                "1. Закрепляем `system`: стоимость `5 <= 25`, остаток бюджета `25 - 5 = 20`.\n"
                "2. Идём по диалогу с конца (`reversed`):\n"
                "   - `[3]` (`'New task'`): `6 <= 20` → берём, остаток `14`.\n"
                "   - `[2]` (`'Old reply'`): `7 <= 14` → берём, остаток `7`.\n"
                "   - `[1]` (`'Old question here'`): `9 > 7` → не влезает, делаем `break` (останавливаемся, чтобы не вырвать более старое сообщение с дырой в диалоге).\n"
                "3. Разворачиваем отобранные реплики обратно в хронологический порядок и склеиваем с `system`.\n\n"
                "**Ожидаемый вывод:** `[system('Rule'), assistant('Old reply'), user('New task')]` (итого `5 + 7 + 6 = 18 <= 25`)."
            ),
            "official_docs": {
                "title": "Gemini API — Token Counting & Context Window",
                "url": "https://ai.google.dev/gemini-api/docs/tokens",
                "signature": "POST /v1beta/models/{model}:countTokens",
                "ru_explanation": "В проде бюджет считается через tokenizer модели (или локальный fallback `ceil(len(text)/4)`), резервируя место под `max_output_tokens`.",
            },
            "notebook_prompt": {
                "note_number": "M10-01",
                "title": "Rolling Context Trimmer",
                "what_to_draw": "Схему окна памяти: [Pinned System Prompt] + [Dropped Old Turns ...] + [Kept Latest Turns] <= max_tokens.",
                "why_it_matters": "На собеседовании по LLM-системам часто спрашивают, как не потерять system prompt при обрезке длинного чата и не сломать порядок ролей.",
            },
            "interview_trap": {
                "question": "Почему нельзя просто сделать `messages[-10:]` без учёта токенов и ролей?",
                "ideal_answer": (
                    "Во-первых, `messages[-10:]` отрежет `system` prompt в начале списка, и агент забудет инструкции. "
                    "Во-вторых, 10 сообщений с длинными RAG-чанками или JSON-ответами тулов могут всё равно превысить `max_tokens`."
                ),
            },
            "task_markdown": (
                "Реализуйте функцию `trim_messages_to_budget`:\n\n"
                "```python\n"
                "def trim_messages_to_budget(\n"
                "    messages: list[dict],\n"
                "    max_tokens: int,\n"
                "    token_counter: Callable[[str], int] | None = None,\n"
                "    per_message_overhead: int = 4,\n"
                ") -> list[dict]: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. Если `max_tokens <= 0`, выбросите `ValueError`.\n"
                "2. Если `messages` пустой, верните `[]`.\n"
                "3. По умолчанию (`token_counter is None`) количество токенов текста считается как `(len(text) + 3) // 4 if text else 0`. "
                "Стоимость одного сообщения = `per_message_overhead + token_counter(msg.get('content', ''))`.\n"
                "4. Все сообщения с `role == 'system'` обязательны и сохраняют исходный порядок. Если их суммарная стоимость `> max_tokens`, выбросите `ValueError`.\n"
                "5. Остальные сообщения набираются с **конца** (от самых новых к старым), пока помещаются в оставшийся бюджет, но в ответе идут в **исходном хронологическом порядке**.\n"
                "6. Не мутируйте входной список `messages` и словари внутри него (делайте копии `dict(m)`)."
            ),
            "starter_code": (
                "from typing import Callable\n\n\n"
                "def trim_messages_to_budget(\n"
                "    messages: list[dict],\n"
                "    max_tokens: int,\n"
                "    token_counter: Callable[[str], int] | None = None,\n"
                "    per_message_overhead: int = 4,\n"
                ") -> list[dict]:\n"
                "    # Шаг 1: проверьте max_tokens > 0 (иначе ValueError) и пустой список messages\n"
                "    # Шаг 2: разделите сообщения на system_msgs и other_msgs (делая копии dict(m))\n"
                "    # Шаг 3: посчитайте стоимость system_msgs; если она > max_tokens, выбросите ValueError\n"
                "    # Шаг 4: идите по reversed(other_msgs), набирая сообщения пока помещаются, затем разверните и верните system_msgs + kept\n"
                "    raise NotImplementedError('Implement trim_messages_to_budget')\n"
            ),
            "reference_solution": (
                "from typing import Callable\n\n\n"
                "def _default_counter(text: str) -> int:\n"
                "    return (len(text) + 3) // 4 if text else 0\n\n\n"
                "def trim_messages_to_budget(\n"
                "    messages: list[dict],\n"
                "    max_tokens: int,\n"
                "    token_counter: Callable[[str], int] | None = None,\n"
                "    per_message_overhead: int = 4,\n"
                ") -> list[dict]:\n"
                "    if max_tokens <= 0:\n"
                "        raise ValueError('max_tokens must be positive')\n"
                "    if not messages:\n"
                "        return []\n\n"
                "    counter = token_counter or _default_counter\n\n"
                "    def msg_cost(msg: dict) -> int:\n"
                "        return per_message_overhead + counter(str(msg.get('content', '') or ''))\n\n"
                "    system_msgs = [dict(m) for m in messages if m.get('role') == 'system']\n"
                "    other_msgs = [dict(m) for m in messages if m.get('role') != 'system']\n\n"
                "    system_tokens = sum(msg_cost(m) for m in system_msgs)\n"
                "    if system_tokens > max_tokens:\n"
                "        raise ValueError('System messages exceed max_tokens budget')\n\n"
                "    remaining = max_tokens - system_tokens\n"
                "    kept_reversed: list[dict] = []\n"
                "    for msg in reversed(other_msgs):\n"
                "        cost = msg_cost(msg)\n"
                "        if cost <= remaining:\n"
                "            kept_reversed.append(msg)\n"
                "            remaining -= cost\n"
                "        else:\n"
                "            break\n\n"
                "    kept_reversed.reverse()\n"
                "    return system_msgs + kept_reversed\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import trim_messages_to_budget\n\n\n"
                "def test_keeps_system_and_latest_turns():\n"
                "    msgs = [\n"
                "        {'role': 'system', 'content': 'Be brief.'},\n"
                "        {'role': 'user', 'content': 'A' * 40},\n"
                "        {'role': 'assistant', 'content': 'B' * 40},\n"
                "        {'role': 'user', 'content': 'Hi'},\n"
                "    ]\n"
                "    # system cost = 4 + 3 = 7; latest 'Hi' = 4 + 1 = 5; total = 12 <= 15\n"
                "    res = trim_messages_to_budget(msgs, max_tokens=15)\n"
                "    assert len(res) == 2\n"
                "    assert res[0]['role'] == 'system'\n"
                "    assert res[1]['content'] == 'Hi'\n\n\n"
                "def test_custom_token_counter_and_chronological_order():\n"
                "    msgs = [\n"
                "        {'role': 'system', 'content': 'sys'},\n"
                "        {'role': 'user', 'content': 'one two three four'},\n"
                "        {'role': 'assistant', 'content': 'ok'},\n"
                "        {'role': 'user', 'content': 'next'},\n"
                "    ]\n"
                "    word_counter = lambda s: len(s.split())\n"
                "    # sys=2+1=3, next=2+1=3, ok=2+1=3 -> 9 <= 10; first user=2+4=6 won't fit\n"
                "    res = trim_messages_to_budget(msgs, max_tokens=10, token_counter=word_counter, per_message_overhead=2)\n"
                "    assert [m['content'] for m in res] == ['sys', 'ok', 'next']\n\n\n"
                "def test_raises_when_system_exceeds_or_invalid_budget():\n"
                "    with pytest.raises(ValueError):\n"
                "        trim_messages_to_budget([{'role': 'system', 'content': 'x' * 100}], max_tokens=10)\n"
                "    with pytest.raises(ValueError):\n"
                "        trim_messages_to_budget([], max_tokens=0)\n\n\n"
                "def test_empty_and_no_mutation():\n"
                "    assert trim_messages_to_budget([], max_tokens=100) == []\n"
                "    orig = [{'role': 'user', 'content': 'hello'}]\n"
                "    res = trim_messages_to_budget(orig, max_tokens=50)\n"
                "    res[0]['content'] = 'changed'\n"
                "    assert orig[0]['content'] == 'hello'\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Разделите system и диалог", "content": "Сначала отфильтруйте `system`-сообщения и проверьте, помещаются ли они в `max_tokens`."},
                {"level": 2, "penalty_pct": 30, "title": "Идите с конца списка", "content": "Итерируйтесь по `reversed(other_msgs)`, останавливаясь (`break`), как только очередное сообщение не влезает, чтобы не нарушить хронологию."},
                {"level": 3, "penalty_pct": 50, "title": "Склейка результата", "content": "Разверните `kept_reversed.reverse()` и верните `system_msgs + kept_reversed`."},
            ],
        },
        {
            "id": "m10-l2-multi-provider",
            "order": 2,
            "title": "Multi-Provider Adapter: Gemini AI Studio и локальный GGUF",
            "lesson_type": "python",
            "xp": 130,
            "estimated_minutes": 25,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Облачный Gemini vs Локальный HuggingFace GGUF\n\n"
                "На этапе продакшн-разработки AI-инженер комбинирует два мира:\n"
                "- **Google AI Studio (Gemini API)**: бесплатный tier для прототипирования и длинного контекста. Ключ берётся на `aistudio.google.com/apikey`. "
                "Формат запроса `generateContent` отличается от OpenAI: вместо `messages` с `role='assistant'` используется `contents` с `role='model'` и `parts: [{'text': ...}]`, а `system` выносится в `systemInstruction`.\n"
                "- **Локальный HuggingFace GGUF на Mac Apple Silicon (Metal)**: полная приватность, $0 за токены и работа офлайн. "
                "Через `llama.cpp` (`llama-server -hf AtomicChat/Qwen4-35B-A3B-GGUF --port 8080 -ngl 99`) или `Ollama` поднимается OpenAI-совместимый endpoint `/v1/chat/completions`.\n\n"
                "Чтобы бизнес-логика не зависела от провайдера, пишут тонкий **Provider Adapter** (`build_provider_request` + `parse_provider_response`)."
            ),
            "worked_example_markdown": (
                "**Вход для `build_provider_request`:** `provider='gemini'`, `model='gemini-2.5-flash'`, `temperature=0.2`, сообщения:\n"
                "`[{'role': 'system', 'content': 'Be concise'}, {'role': 'user', 'content': '2+2?'}, {'role': 'assistant', 'content': '4'}]`\n\n"
                "**Разбор по шагам:**\n"
                "1. Собираем `system`-сообщения в единую строку `'Be concise'` и кладём в `payload['systemInstruction'] = {'parts': [{'text': 'Be concise'}]}` (в `contents` они не попадают).\n"
                "2. Оставшиеся сообщения маппим: `'user' -> 'user'`, `'assistant' -> 'model'`, текст оборачиваем в `parts: [{'text': ...}]`.\n"
                "3. Добавляем `generationConfig: {'temperature': 0.2}` и `endpoint_suffix: '/models/gemini-2.5-flash:generateContent'`.\n"
                "4. При разборе ответа `parse_provider_response` вытаскивает текст из `candidates[0].content.parts` (Gemini) или `choices[0].message.content` (GGUF) в единый словарь `{'text', 'prompt_tokens', 'completion_tokens', 'provider'}`.\n\n"
                "**Ожидаемый `payload` для Gemini:**\n"
                "```json\n"
                "{\"systemInstruction\": {\"parts\": [{\"text\": \"Be concise\"}]}, \"contents\": [{\"role\": \"user\", \"parts\": [{\"text\": \"2+2?\"}]}, {\"role\": \"model\", \"parts\": [{\"text\": \"4\"}]}], \"generationConfig\": {\"temperature\": 0.2}}\n"
                "```"
            ),
            "official_docs": {
                "title": "Google Gemini generateContent REST & llama.cpp server",
                "url": "https://ai.google.dev/api/generate-content",
                "signature": "POST /v1beta/models/{model}:generateContent | POST /v1/chat/completions",
                "ru_explanation": "Gemini использует `systemInstruction` + `contents[].parts[].text`, а локальный `llama-server` / Ollama следует стандарту OpenAI `choices[0].message.content`.",
            },
            "notebook_prompt": {
                "note_number": "M10-02",
                "title": "Provider Adapter Pattern",
                "what_to_draw": "Таблицу маппинга полей: Internal Message -> [Gemini contents + systemInstruction] vs [GGUF /v1/chat/completions].",
                "why_it_matters": "Позволяет переключать облачный Gemini и локальный GGUF одной переменной окружения без переписывания агентов.",
            },
            "interview_trap": {
                "question": "Что такое квантование GGUF (например, Q4_K_M) и почему оно работает быстро на Mac?",
                "ideal_answer": (
                    "GGUF — формат весов для `llama.cpp`, где 16-битные веса сжимаются до 4–8 бит (например, Q4_K_M), "
                    "уменьшая расход Unified Memory в 3–4 раза и ускоряя memory-bandwidth-bound инференс на Apple Silicon Metal GPU."
                ),
            },
            "task_markdown": (
                "Реализуйте две функции адаптера:\n\n"
                "1. `build_provider_request(provider: str, messages: list[dict], model: str, temperature: float = 0.2) -> dict`:\n"
                "   - При `provider == 'gemini'`:\n"
                "     - Объедините все `system`-сообщения через `'\\n\\n'`; если текст не пустой, добавьте `payload['systemInstruction'] = {'parts': [{'text': sys_text}]}`.\n"
                "     - Остальные сообщения преобразуйте в `contents`: роль `'assistant'` заменяется на `'model'`, `'user'` остаётся `'user'`, формат элемента `{'role': mapped_role, 'parts': [{'text': msg['content']}]}`.\n"
                "     - Добавьте `'generationConfig': {'temperature': temperature}`.\n"
                "     - Верните `{'endpoint_suffix': f'/models/{model}:generateContent', 'payload': payload}`.\n"
                "   - При `provider in ('local_gguf', 'openai_compat')`:\n"
                "     - Верните `{'endpoint_suffix': '/v1/chat/completions', 'payload': {'model': model, 'messages': [dict(m) for m in messages], 'temperature': temperature}}`.\n"
                "   - Иначе выбросите `ValueError`.\n\n"
                "2. `parse_provider_response(provider: str, raw_response: dict) -> dict`:\n"
                "   - Возвращает `{'text': str, 'prompt_tokens': int, 'completion_tokens': int, 'provider': provider}`.\n"
                "   - Для `'gemini'`: склеивает `part.get('text', '')` из `raw_response['candidates'][0]['content']['parts']`, токены из `usageMetadata` (`promptTokenCount`, `candidatesTokenCount`, по умолчанию 0). Если `candidates` пуст/отсутствует — `ValueError`.\n"
                "   - Для `'local_gguf'` / `'openai_compat'`: берёт `raw_response['choices'][0]['message']['content']`, токены из `usage` (`prompt_tokens`, `completion_tokens`, по умолчанию 0). Если `choices` пуст/отсутствует — `ValueError`."
            ),
            "starter_code": (
                "def build_provider_request(\n"
                "    provider: str,\n"
                "    messages: list[dict],\n"
                "    model: str,\n"
                "    temperature: float = 0.2,\n"
                ") -> dict:\n"
                "    # Шаг 1: для 'gemini' выделите system-сообщения в systemInstruction и сконвертируйте остальные в contents (assistant -> model)\n"
                "    # Шаг 2: для 'local_gguf' / 'openai_compat' верните endpoint '/v1/chat/completions' с model, messages и temperature\n"
                "    # Шаг 3: при неизвестном provider выбросите ValueError\n"
                "    raise NotImplementedError('Implement build_provider_request')\n\n\n"
                "def parse_provider_response(provider: str, raw_response: dict) -> dict:\n"
                "    # Шаг 1: проверьте наличие candidates (gemini) или choices (local_gguf/openai_compat), при пустоте — ValueError\n"
                "    # Шаг 2: извлеките текст и счётчики токенов из usageMetadata или usage с безопасным дефолтом 0\n"
                "    raise NotImplementedError('Implement parse_provider_response')\n"
            ),
            "reference_solution": (
                "def build_provider_request(\n"
                "    provider: str,\n"
                "    messages: list[dict],\n"
                "    model: str,\n"
                "    temperature: float = 0.2,\n"
                ") -> dict:\n"
                "    if provider == 'gemini':\n"
                "        sys_parts = [str(m.get('content', '')) for m in messages if m.get('role') == 'system']\n"
                "        sys_text = '\\n\\n'.join(p for p in sys_parts if p)\n"
                "        contents = []\n"
                "        for m in messages:\n"
                "            role = m.get('role')\n"
                "            if role == 'system':\n"
                "                continue\n"
                "            mapped = 'model' if role == 'assistant' else 'user'\n"
                "            contents.append({'role': mapped, 'parts': [{'text': str(m.get('content', ''))}]})\n"
                "        payload: dict = {\n"
                "            'contents': contents,\n"
                "            'generationConfig': {'temperature': temperature},\n"
                "        }\n"
                "        if sys_text:\n"
                "            payload['systemInstruction'] = {'parts': [{'text': sys_text}]}\n"
                "        return {'endpoint_suffix': f'/models/{model}:generateContent', 'payload': payload}\n\n"
                "    if provider in ('local_gguf', 'openai_compat'):\n"
                "        return {\n"
                "            'endpoint_suffix': '/v1/chat/completions',\n"
                "            'payload': {\n"
                "                'model': model,\n"
                "                'messages': [dict(m) for m in messages],\n"
                "                'temperature': temperature,\n"
                "            },\n"
                "        }\n\n"
                "    raise ValueError(f'Unsupported provider: {provider}')\n\n\n"
                "def parse_provider_response(provider: str, raw_response: dict) -> dict:\n"
                "    if provider == 'gemini':\n"
                "        candidates = raw_response.get('candidates') or []\n"
                "        if not candidates:\n"
                "            raise ValueError('Gemini response missing candidates')\n"
                "        parts = candidates[0].get('content', {}).get('parts') or []\n"
                "        text = ''.join(str(p.get('text', '')) for p in parts)\n"
                "        usage = raw_response.get('usageMetadata') or {}\n"
                "        return {\n"
                "            'text': text,\n"
                "            'prompt_tokens': int(usage.get('promptTokenCount', 0)),\n"
                "            'completion_tokens': int(usage.get('candidatesTokenCount', 0)),\n"
                "            'provider': provider,\n"
                "        }\n\n"
                "    if provider in ('local_gguf', 'openai_compat'):\n"
                "        choices = raw_response.get('choices') or []\n"
                "        if not choices:\n"
                "            raise ValueError('OpenAI-compatible response missing choices')\n"
                "        text = str(choices[0].get('message', {}).get('content', ''))\n"
                "        usage = raw_response.get('usage') or {}\n"
                "        return {\n"
                "            'text': text,\n"
                "            'prompt_tokens': int(usage.get('prompt_tokens', 0)),\n"
                "            'completion_tokens': int(usage.get('completion_tokens', 0)),\n"
                "            'provider': provider,\n"
                "        }\n\n"
                "    raise ValueError(f'Unsupported provider: {provider}')\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import build_provider_request, parse_provider_response\n\n\n"
                "def test_build_gemini_request_maps_system_and_model_role():\n"
                "    msgs = [\n"
                "        {'role': 'system', 'content': 'Rule 1'},\n"
                "        {'role': 'user', 'content': 'Hi'},\n"
                "        {'role': 'assistant', 'content': 'Hello!'},\n"
                "    ]\n"
                "    req = build_provider_request('gemini', msgs, model='gemini-2.5-flash', temperature=0.1)\n"
                "    assert req['endpoint_suffix'] == '/models/gemini-2.5-flash:generateContent'\n"
                "    p = req['payload']\n"
                "    assert p['systemInstruction'] == {'parts': [{'text': 'Rule 1'}]}\n"
                "    assert p['contents'] == [\n"
                "        {'role': 'user', 'parts': [{'text': 'Hi'}]},\n"
                "        {'role': 'model', 'parts': [{'text': 'Hello!'}]},\n"
                "    ]\n"
                "    assert p['generationConfig']['temperature'] == 0.1\n\n\n"
                "def test_build_local_gguf_request():\n"
                "    msgs = [{'role': 'user', 'content': 'Ping'}]\n"
                "    req = build_provider_request('local_gguf', msgs, model='Qwen4-35B-A3B-GGUF')\n"
                "    assert req['endpoint_suffix'] == '/v1/chat/completions'\n"
                "    assert req['payload']['model'] == 'Qwen4-35B-A3B-GGUF'\n"
                "    assert req['payload']['messages'] == msgs\n\n\n"
                "def test_parse_gemini_and_gguf_responses():\n"
                "    gem_raw = {\n"
                "        'candidates': [{'content': {'parts': [{'text': 'Hello '}, {'text': 'world'}]}}],\n"
                "        'usageMetadata': {'promptTokenCount': 12, 'candidatesTokenCount': 4},\n"
                "    }\n"
                "    parsed_g = parse_provider_response('gemini', gem_raw)\n"
                "    assert parsed_g == {'text': 'Hello world', 'prompt_tokens': 12, 'completion_tokens': 4, 'provider': 'gemini'}\n\n"
                "    gguf_raw = {\n"
                "        'choices': [{'message': {'content': 'Local reply'}}],\n"
                "        'usage': {'prompt_tokens': 20, 'completion_tokens': 7},\n"
                "    }\n"
                "    parsed_l = parse_provider_response('local_gguf', gguf_raw)\n"
                "    assert parsed_l == {'text': 'Local reply', 'prompt_tokens': 20, 'completion_tokens': 7, 'provider': 'local_gguf'}\n\n\n"
                "def test_invalid_provider_and_empty_candidates_raise():\n"
                "    with pytest.raises(ValueError):\n"
                "        build_provider_request('unknown', [], model='x')\n"
                "    with pytest.raises(ValueError):\n"
                "        parse_provider_response('gemini', {'candidates': []})\n"
                "    with pytest.raises(ValueError):\n"
                "        parse_provider_response('local_gguf', {'choices': []})\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Роли в Gemini", "content": "В Gemini `system` не идёт в `contents` — соберите его в `systemInstruction`, а `assistant` замените на `model`."},
                {"level": 2, "penalty_pct": 30, "title": "Безопасный разбор usage", "content": "Используйте `.get('usageMetadata') or {}` и `.get('candidates') or []`, чтобы не падать с `KeyError`, а при пустых ответах кидать `ValueError`."},
                {"level": 3, "penalty_pct": 50, "title": "Склейка parts", "content": "Для Gemini пройдитесь по `candidates[0]['content']['parts']` и объедините `part.get('text', '')` через `''.join(...)`."},
            ],
        },
        {
            "id": "m10-l3-structured-outputs",
            "order": 3,
            "title": "Structured Outputs: парсинг JSON и авто-ремонт в Pydantic v2",
            "lesson_type": "python",
            "xp": 140,
            "estimated_minutes": 25,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Надёжный Structured Output без галлюцинаций схемы\n\n"
                "Даже когда вы просите LLM вернуть чистый JSON, локальные модели (иногда и облачные) оборачивают ответ в ` ```json ... ``` `, добавляют преамбулу `Вот ваш JSON:` или нарушают ограничение поля (например, `confidence = 1.5`).\n\n"
                "Production-пайплайн **Structured Outputs** состоит из двух слоёв:\n"
                "1. **Sanitizer (`extract_json_block`)**: снимает markdown code fences и вырезает JSON-объект/массив по границам `{...}` / `[...]`.\n"
                "2. **Validation + Self-Repair (`parse_with_repair`)**: валидирует через `Model.model_validate_json(...)`. При `ValidationError` или битом JSON формируется **repair prompt** с текстом ошибки и `Model.model_json_schema()`, и модель сама чинит вывод."
            ),
            "worked_example_markdown": (
                "**Вход:** модель `Review(rating: int = Field(ge=1, le=5))`, `max_retries = 2`.\n\n"
                "**Разбор по шагам:**\n"
                "1. **Попытка 1**: LLM возвращает грязный ответ: `'Вот JSON:\\n```json\\n{\"rating\": 9}\\n```'`.\n"
                "   - `extract_json_block` снимает ` ```json ... ``` ` и вырезает `'{\"rating\": 9}'`.\n"
                "   - `Review.model_validate_json(...)` падает с `ValidationError: Input should be <= 5`.\n"
                "2. **Попытка 2 (Repair)**: `parse_with_repair` формирует repair-промпт, куда включает исходный `prompt`, прошлый ответ, текст `ValidationError` и `json.dumps(Review.model_json_schema())`.\n"
                "   - LLM исправляется и отдаёт `'{\"rating\": 4}'` → валидация проходит!\n\n"
                "**Ожидаемый вывод:** экземпляр `Review(rating=4)`. *Частая ошибка:* забыть `+ 1` к `max_retries` (всего должно быть до `1 + max_retries` вызовов `llm_fn`)."
            ),
            "official_docs": {
                "title": "Pydantic v2 — model_validate_json & model_json_schema",
                "url": "https://docs.pydantic.dev/latest/concepts/json/",
                "signature": "Model.model_validate_json(json_data) | Model.model_json_schema()",
                "ru_explanation": "`model_validate_json` парсит и валидирует JSON за один проход в Rust-ядре Pydantic v2, а `model_json_schema()` даёт готовую схему для repair-промпта.",
            },
            "notebook_prompt": {
                "note_number": "M10-03",
                "title": "Structured Output Repair Loop",
                "what_to_draw": "Блок-схему: Prompt -> LLM -> extract_json_block -> Pydantic validate -> [OK: Return] / [Fail: Repair Prompt + Schema -> Retry].",
                "why_it_matters": "Обеспечивает 99%+ надёжность интеграции LLM с базой данных и API даже на компактных локальных GGUF моделях.",
            },
            "interview_trap": {
                "question": "В чём разница между `json.loads()` + `Model(**data)` и `Model.model_validate_json(raw)` в Pydantic v2?",
                "ideal_answer": (
                    "`model_validate_json` парсит JSON напрямую в `pydantic-core` (на Rust) без промежуточных Python dict-аллокаций, "
                    "работает быстрее и строже обрабатывает JSON-типы (например, даты и bytes)."
                ),
            },
            "task_markdown": (
                "Реализуйте две функции:\n\n"
                "1. `extract_json_block(raw_text: str) -> str`:\n"
                "   - Извлекает JSON из строки: если есть markdown-блок ` ```json ... ``` ` или ` ``` ... ``` `, достаёт его содержимое.\n"
                "   - Если вокруг JSON есть лишний текст, находит первый символ `{` или `[` и соответствующую последнюю закрывающую скобку `}` или `]`.\n"
                "   - Если JSON-блок не найден, выбрасывает `ValueError`.\n\n"
                "2. `parse_with_repair(llm_fn: Callable[[str], str], prompt: str, model_cls: type[T], max_retries: int = 2) -> T`:\n"
                "   - Вызывает `llm_fn(current_prompt)`.\n"
                "   - Пытается извлечь JSON через `extract_json_block` и провалидировать через `model_cls.model_validate_json(...)`.\n"
                "   - При `ValueError` или `ValidationError` формирует repair-промпт, обязательно включающий: исходный `prompt`, предыдущий ответ, текст ошибки и JSON-схему `json.dumps(model_cls.model_json_schema(), ensure_ascii=False)` — и повторяет до `max_retries` раз (всего до `1 + max_retries` вызовов).\n"
                "   - Если все попытки провалились, выбрасывает `ValueError`."
            ),
            "starter_code": (
                "import json\n"
                "import re\n"
                "from typing import Callable, TypeVar\n"
                "from pydantic import BaseModel, ValidationError\n\n"
                "T = TypeVar('T', bound=BaseModel)\n\n\n"
                "def extract_json_block(raw_text: str) -> str:\n"
                "    # Шаг 1: если есть markdown fence ```json ... ``` или ``` ... ```, достаньте содержимое\n"
                "    # Шаг 2: найдите самый ранний '{' или '[' и соответствующий последний '}' или ']'\n"
                "    # Шаг 3: если границы не найдены или неверны, выбросите ValueError\n"
                "    raise NotImplementedError('Implement extract_json_block')\n\n\n"
                "def parse_with_repair(\n"
                "    llm_fn: Callable[[str], str],\n"
                "    prompt: str,\n"
                "    model_cls: type[T],\n"
                "    max_retries: int = 2,\n"
                ") -> T:\n"
                "    # Шаг 1: подготовьте JSON-схему model_cls.model_json_schema() и запустите цикл range(max_retries + 1)\n"
                "    # Шаг 2: вызовите llm_fn, извлеките JSON и проверьте через model_cls.model_validate_json(...)\n"
                "    # Шаг 3: при (ValueError, ValidationError) соберите repair-промпт с ошибкой и схемой; после цикла — ValueError\n"
                "    raise NotImplementedError('Implement parse_with_repair')\n"
            ),
            "reference_solution": (
                "import json\n"
                "import re\n"
                "from typing import Callable, TypeVar\n"
                "from pydantic import BaseModel, ValidationError\n\n"
                "T = TypeVar('T', bound=BaseModel)\n\n\n"
                "def extract_json_block(raw_text: str) -> str:\n"
                "    text = raw_text.strip()\n"
                "    fence_match = re.search(r'```(?:json)?\\s*([\\s\\S]*?)```', text, re.IGNORECASE)\n"
                "    if fence_match:\n"
                "        text = fence_match.group(1).strip()\n\n"
                "    obj_start = text.find('{')\n"
                "    arr_start = text.find('[')\n"
                "    starts = [i for i in (obj_start, arr_start) if i != -1]\n"
                "    if not starts:\n"
                "        raise ValueError('No JSON object or array found in output')\n\n"
                "    start = min(starts)\n"
                "    end_char = '}' if text[start] == '{' else ']'\n"
                "    end = text.rfind(end_char)\n"
                "    if end == -1 or end < start:\n"
                "        raise ValueError('Unclosed JSON block in output')\n"
                "    return text[start : end + 1].strip()\n\n\n"
                "def parse_with_repair(\n"
                "    llm_fn: Callable[[str], str],\n"
                "    prompt: str,\n"
                "    model_cls: type[T],\n"
                "    max_retries: int = 2,\n"
                ") -> T:\n"
                "    schema_json = json.dumps(model_cls.model_json_schema(), ensure_ascii=False)\n"
                "    current_prompt = prompt\n"
                "    last_error = ''\n\n"
                "    for _ in range(max_retries + 1):\n"
                "        raw = llm_fn(current_prompt)\n"
                "        try:\n"
                "            cleaned = extract_json_block(raw)\n"
                "            return model_cls.model_validate_json(cleaned)\n"
                "        except (ValueError, ValidationError) as exc:\n"
                "            last_error = str(exc)\n"
                "            current_prompt = (\n"
                "                f'{prompt}\\n\\n'\n"
                "                f'Your previous output was invalid:\\n{raw}\\n\\n'\n"
                "                f'Validation error: {last_error}\\n'\n"
                "                f'Return ONLY valid JSON matching schema: {schema_json}'\n"
                "            )\n\n"
                "    raise ValueError(f'Failed to parse valid {model_cls.__name__}: {last_error}')\n"
            ),
            "test_code": (
                "import pytest\n"
                "from pydantic import BaseModel, Field\n"
                "from solution import extract_json_block, parse_with_repair\n\n\n"
                "class Lead(BaseModel):\n"
                "    name: str\n"
                "    score: float = Field(ge=0.0, le=1.0)\n\n\n"
                "def test_extract_json_block_from_fences_and_prose():\n"
                "    messy = 'Sure! Here is JSON:\\n```json\\n{\"name\": \"Alice\", \"score\": 0.9}\\n```\\nHope it helps!'\n"
                "    assert extract_json_block(messy) == '{\"name\": \"Alice\", \"score\": 0.9}'\n"
                "    arr = 'Result: [1, 2, 3] done'\n"
                "    assert extract_json_block(arr) == '[1, 2, 3]'\n\n\n"
                "def test_extract_json_block_raises_when_missing():\n"
                "    with pytest.raises(ValueError):\n"
                "        extract_json_block('No braces here at all')\n\n\n"
                "def test_parse_with_repair_succeeds_after_validation_error():\n"
                "    prompts = []\n\n"
                "    def llm(p: str) -> str:\n"
                "        prompts.append(p)\n"
                "        if len(prompts) == 1:\n"
                "            return '{\"name\": \"Bob\", \"score\": 2.5}'\n"
                "        return '```json\\n{\"name\": \"Bob\", \"score\": 0.85}\\n```'\n\n"
                "    lead = parse_with_repair(llm, 'Extract lead', Lead, max_retries=2)\n"
                "    assert lead.name == 'Bob'\n"
                "    assert lead.score == 0.85\n"
                "    assert len(prompts) == 2\n"
                "    assert 'score' in prompts[1] and 'properties' in prompts[1]\n\n\n"
                "def test_parse_with_repair_exhausts_retries():\n"
                "    calls = 0\n\n"
                "    def bad_llm(p: str) -> str:\n"
                "        nonlocal calls\n"
                "        calls += 1\n"
                "        return 'not json'\n\n"
                "    with pytest.raises(ValueError):\n"
                "        parse_with_repair(bad_llm, 'Extract', Lead, max_retries=1)\n"
                "    assert calls == 2\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Снятие markdown-ограждений", "content": "Используйте регулярку `r'```(?:json)?\\s*([\\s\\S]*?)```'` перед поиском границ `{...}` или `[...]`."},
                {"level": 2, "penalty_pct": 30, "title": "Поиск границ JSON", "content": "Сравните индексы `find('{')` и `find('[')`, выберите меньший (если найден), а закрытие ищите через `rfind('}')` или `rfind(']')`."},
                {"level": 3, "penalty_pct": 50, "title": "Repair Prompt", "content": "В цикле `range(max_retries + 1)` ловите `(ValueError, ValidationError)` и подмешивайте `str(exc)` + `json.dumps(model_cls.model_json_schema())` в следующий вызов."},
            ],
        },
        {
            "id": "m10-l4-tool-calling-loop",
            "order": 4,
            "title": "Native Tool Calling Loop без фреймворков",
            "lesson_type": "python",
            "xp": 150,
            "estimated_minutes": 30,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Как на самом деле работает Function Calling под капотом\n\n"
                "Фреймворки скрывают простой `while`-цикл, который полезно писать руками:\n"
                "1. В модель уходит история `messages` + список доступных `tools`.\n"
                "2. Модель отвечает **не текстом**, а структурой `tool_calls` (имя функции + JSON-аргументы), либо финальным ответом `final`.\n"
                "3. Ваш Python-код **сам исполняет** функцию из `tools_registry`, ловит исключения и кладёт результат в историю как сообщение `role='tool'` с `tool_call_id`.\n"
                "4. Если инструмент упал, ошибку возвращают модели строкой (`Error: ...`) — умная модель исправит аргументы на следующем шаге!\n"
                "5. Обязателен предохранитель `max_steps`, иначе агент уйдёт в бесконечный цикл."
            ),
            "worked_example_markdown": (
                "**Вход:** `user_prompt = 'Курс USD?'`, `tools_registry = {'fx': lambda pair: {'rate': 92.5}}`, `max_steps = 4`.\n\n"
                "**Разбор по шагам:**\n"
                "1. Инициализируем `messages = [system, user]` и `tool_history = []`.\n"
                "2. **Шаг 1**: `llm_fn(list(messages))` возвращает `{'type': 'tool_calls', 'tool_calls': [{'id': 'c1', 'name': 'fx', 'arguments': '{\"pair\": \"USD\"}'}]}`.\n"
                "   - Добавляем в `messages` запись `{'role': 'assistant', 'tool_calls': [...]}`.\n"
                "   - Парсим JSON-строку `arguments` в `{'pair': 'USD'}`, вызываем `fx(pair='USD')` → `{'rate': 92.5}`.\n"
                "   - Сохраняем `{'name': 'fx', 'arguments': {'pair': 'USD'}, 'result': {'rate': 92.5}}` в `tool_history` и добавляем `{'role': 'tool', 'tool_call_id': 'c1', 'name': 'fx', 'content': '{\"rate\": 92.5}'}`.\n"
                "3. **Шаг 2**: `llm_fn(list(messages))` видит результат тула и отдаёт `{'type': 'final', 'content': '92.5'}`.\n\n"
                "**Ожидаемый вывод:** `{'answer': '92.5', 'steps': 2, 'tool_history': [...], 'messages': [...]}`. *Частая ошибка:* уронить весь цикл вместо передачи `'Error: ...'` в `role='tool'` при ошибке инструмента."
            ),
            "official_docs": {
                "title": "Gemini Function Calling & Tool Loop Architecture",
                "url": "https://ai.google.dev/gemini-api/docs/function-calling",
                "signature": "loop(max_steps) -> llm_fn(messages) -> execute tool -> append role='tool'",
                "ru_explanation": "LLM никогда не выполняет код сама — она лишь эмитит намерение (`tool_call`), а оркестратор исполняет функцию и возвращает наблюдение обратно в контекст.",
            },
            "notebook_prompt": {
                "note_number": "M10-04",
                "title": "Native Tool Calling Loop",
                "what_to_draw": "Кольцо: User Prompt -> LLM -> [tool_calls?] -> Registry Exec (try/except) -> Append role=tool -> back to LLM | [final?] -> Return.",
                "why_it_matters": "Понимание этого цикла позволяет отлаживать любого агента и не зависеть от магии тяжёлых фреймворков.",
            },
            "interview_trap": {
                "question": "Что должно происходить, если инструмент внутри Tool Loop выбросил исключение (например, неверные аргументы)?",
                "ideal_answer": (
                    "Нельзя падать всем запросом при обычной ошибке инструмента (например, `KeyError` или `ValueError`). "
                    "Исключение перехватывается, форматируется как `Error: ...` в сообщение `role='tool'`, и модель получает шанс скорректировать вызов на следующей итерации."
                ),
            },
            "task_markdown": (
                "Реализуйте `execute_tool_loop`:\n\n"
                "```python\n"
                "def execute_tool_loop(\n"
                "    llm_fn: Callable[[list[dict]], dict],\n"
                "    tools_registry: dict[str, Callable[..., Any]],\n"
                "    user_prompt: str,\n"
                "    system_prompt: str = 'You are a helpful AI assistant.',\n"
                "    max_steps: int = 5,\n"
                ") -> dict:\n"
                "```\n\n"
                "**Контракт:**\n"
                "1. Инициализируйте `messages` с `system` и `user` сообщениями.\n"
                "2. На каждом шаге (от 1 до `max_steps`) вызывайте `resp = llm_fn(list(messages))`.\n"
                "3. Если `resp.get('type') == 'final'`: добавьте `{'role': 'assistant', 'content': resp['content']}` и верните `{'answer': resp['content'], 'steps': step, 'tool_history': tool_history, 'messages': messages}`.\n"
                "4. Если `resp.get('type') == 'tool_calls'`: добавьте `{'role': 'assistant', 'tool_calls': resp['tool_calls']}`. Для каждого вызова (`id`, `name`, `arguments`):\n"
                "   - Если `arguments` — строка, распарсьте через `json.loads` (при ошибке JSON передайте ошибку в tool result).\n"
                "   - Если `name` отсутствует в `tools_registry`: запишите в `tool_history` словарь `{'name': name, 'arguments': args, 'error': msg}` и добавьте `{'role': 'tool', 'tool_call_id': call_id, 'name': name, 'content': msg}`.\n"
                "   - Иначе вызовите `tools_registry[name](**args)` в `try/except Exception`. При успехе сериализуйте результат (для `dict`/`list` используйте `json.dumps`, иначе `str(...)`), запишите `{'name': name, 'arguments': args, 'result': result}` в `tool_history` и добавьте `role='tool'` в `messages`.\n"
                "5. Если за `max_steps` шагов не получен `'final'`, выбросите `RuntimeError`."
            ),
            "starter_code": (
                "import json\n"
                "from typing import Any, Callable\n\n\n"
                "def execute_tool_loop(\n"
                "    llm_fn: Callable[[list[dict]], dict],\n"
                "    tools_registry: dict[str, Callable[..., Any]],\n"
                "    user_prompt: str,\n"
                "    system_prompt: str = 'You are a helpful AI assistant.',\n"
                "    max_steps: int = 5,\n"
                ") -> dict:\n"
                "    # Шаг 1: инициализируйте messages (system + user) и tool_history = []\n"
                "    # Шаг 2: цикл for step in range(1, max_steps + 1): вызовите llm_fn(list(messages))\n"
                "    # Шаг 3: при type == 'final' добавьте ответ ассистента и верните итоговый словарь\n"
                "    # Шаг 4: при type == 'tool_calls' выполните каждый вызов (парсинг JSON, поиск в registry, try/except) и добавьте role='tool'; после цикла — RuntimeError\n"
                "    raise NotImplementedError('Implement execute_tool_loop')\n"
            ),
            "reference_solution": (
                "import json\n"
                "from typing import Any, Callable\n\n\n"
                "def execute_tool_loop(\n"
                "    llm_fn: Callable[[list[dict]], dict],\n"
                "    tools_registry: dict[str, Callable[..., Any]],\n"
                "    user_prompt: str,\n"
                "    system_prompt: str = 'You are a helpful AI assistant.',\n"
                "    max_steps: int = 5,\n"
                ") -> dict:\n"
                "    messages: list[dict] = [\n"
                "        {'role': 'system', 'content': system_prompt},\n"
                "        {'role': 'user', 'content': user_prompt},\n"
                "    ]\n"
                "    tool_history: list[dict] = []\n\n"
                "    for step in range(1, max_steps + 1):\n"
                "        resp = llm_fn(list(messages))\n"
                "        resp_type = resp.get('type')\n"
                "        if resp_type == 'final':\n"
                "            answer = str(resp.get('content', ''))\n"
                "            messages.append({'role': 'assistant', 'content': answer})\n"
                "            return {\n"
                "                'answer': answer,\n"
                "                'steps': step,\n"
                "                'tool_history': tool_history,\n"
                "                'messages': messages,\n"
                "            }\n\n"
                "        if resp_type != 'tool_calls':\n"
                "            raise ValueError(f'Unexpected response type: {resp_type}')\n\n"
                "        calls = resp.get('tool_calls') or []\n"
                "        messages.append({'role': 'assistant', 'tool_calls': calls})\n\n"
                "        for call in calls:\n"
                "            call_id = call.get('id', '')\n"
                "            name = call.get('name', '')\n"
                "            raw_args = call.get('arguments', {})\n"
                "            try:\n"
                "                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args or {})\n"
                "            except Exception as exc:\n"
                "                err = f'Error: invalid JSON arguments: {exc}'\n"
                "                tool_history.append({'name': name, 'arguments': raw_args, 'error': err})\n"
                "                messages.append({'role': 'tool', 'tool_call_id': call_id, 'name': name, 'content': err})\n"
                "                continue\n\n"
                "            fn = tools_registry.get(name)\n"
                "            if fn is None:\n"
                "                err = f\"Error: unknown tool '{name}'\"\n"
                "                tool_history.append({'name': name, 'arguments': args, 'error': err})\n"
                "                messages.append({'role': 'tool', 'tool_call_id': call_id, 'name': name, 'content': err})\n"
                "                continue\n\n"
                "            try:\n"
                "                result = fn(**args)\n"
                "                tool_history.append({'name': name, 'arguments': args, 'result': result})\n"
                "                content = json.dumps(result, ensure_ascii=False) if isinstance(result, (dict, list)) else str(result)\n"
                "            except Exception as exc:\n"
                "                err = f'Error: {exc}'\n"
                "                tool_history.append({'name': name, 'arguments': args, 'error': err})\n"
                "                content = err\n\n"
                "            messages.append({'role': 'tool', 'tool_call_id': call_id, 'name': name, 'content': content})\n\n"
                "    raise RuntimeError(f'Tool loop exceeded max_steps={max_steps}')\n"
            ),
            "test_code": (
                "import json\n"
                "import pytest\n"
                "from solution import execute_tool_loop\n\n\n"
                "def test_tool_loop_multi_step_with_json_string_args():\n"
                "    calls = 0\n\n"
                "    def llm(msgs: list[dict]) -> dict:\n"
                "        nonlocal calls\n"
                "        calls += 1\n"
                "        if calls == 1:\n"
                "            return {\n"
                "                'type': 'tool_calls',\n"
                "                'tool_calls': [{'id': 't1', 'name': 'multiply', 'arguments': json.dumps({'a': 6, 'b': 7})}],\n"
                "            }\n"
                "        tool_msg = [m for m in msgs if m['role'] == 'tool'][-1]\n"
                "        return {'type': 'final', 'content': f\"Answer={tool_msg['content']}\"}\n\n"
                "    res = execute_tool_loop(llm, {'multiply': lambda a, b: a * b}, '6*7?')\n"
                "    assert res['answer'] == 'Answer=42'\n"
                "    assert res['steps'] == 2\n"
                "    assert res['tool_history'][0]['result'] == 42\n\n\n"
                "def test_tool_loop_handles_unknown_tool_and_exception():\n"
                "    step = 0\n\n"
                "    def llm(msgs: list[dict]) -> dict:\n"
                "        nonlocal step\n"
                "        step += 1\n"
                "        if step == 1:\n"
                "            return {'type': 'tool_calls', 'tool_calls': [{'id': '1', 'name': 'ghost', 'arguments': {}}]}\n"
                "        if step == 2:\n"
                "            return {'type': 'tool_calls', 'tool_calls': [{'id': '2', 'name': 'div', 'arguments': {'a': 10, 'b': 0}}]}\n"
                "        return {'type': 'final', 'content': 'Recovered'}\n\n"
                "    res = execute_tool_loop(llm, {'div': lambda a, b: a / b}, 'test', max_steps=4)\n"
                "    assert res['answer'] == 'Recovered'\n"
                "    assert 'unknown tool' in res['tool_history'][0]['error']\n"
                "    assert 'error' in res['tool_history'][1]\n\n\n"
                "def test_tool_loop_exceeds_max_steps():\n"
                "    def looping_llm(msgs: list[dict]) -> dict:\n"
                "        return {'type': 'tool_calls', 'tool_calls': [{'id': 'x', 'name': 'ping', 'arguments': {}}]}\n\n"
                "    with pytest.raises(RuntimeError):\n"
                "        execute_tool_loop(looping_llm, {'ping': lambda: 'pong'}, 'loop', max_steps=2)\n\n\n"
                "def test_direct_final_without_tools():\n"
                "    res = execute_tool_loop(lambda m: {'type': 'final', 'content': 'Instant'}, {}, 'hi')\n"
                "    assert res['steps'] == 1\n"
                "    assert res['tool_history'] == []\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Проверка max_steps", "content": "Запустите цикл `for step in range(1, max_steps + 1):`, а после цикла выбросите `RuntimeError`."},
                {"level": 2, "penalty_pct": 30, "title": "Изоляция ошибок инструмента", "content": "Оборачивайте вызов `tools_registry[name](**args)` в `try/except`, возвращая модели строку `Error: ...` в `role='tool'`."},
                {"level": 3, "penalty_pct": 50, "title": "Формат сообщений", "content": "Не забудьте перед `role='tool'` добавлять сообщение ассистента `{'role': 'assistant', 'tool_calls': calls}`, чтобы история оставалась валидной."},
            ],
        },
        {
            "id": "m10-l5-router-fallback-cost",
            "order": 5,
            "title": "Resilient Model Router: Fallback 429/503 и Cost Tracker",
            "lesson_type": "python",
            "xp": 160,
            "estimated_minutes": 30,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Отказоустойчивый роутер и контроль бюджета\n\n"
                "В продакшне облачный LLM API регулярно отвечает `429 Too Many Requests` или `503 Service Unavailable`. "
                "Если система падает на одном провайдере — пользователь видит ошибку.\n\n"
                "**Resilient Model Router** решает две задачи:\n"
                "1. **Smart Fallback**: при временных ошибках (`429`, `500`, `502`, `503`, `504`) переключается на резервный endpoint (например, с Gemini Flash на локальный `Qwen4-35B-A3B-GGUF`). "
                "При клиентских ошибках (`400 Bad Request`, `401 Unauthorized`) переключение бесполезно — ошибка пробрасывается сразу.\n"
                "2. **Cost & Token Tracker**: считает стоимость каждого запроса по формуле `(prompt_tokens * input_cost + completion_tokens * output_cost) / 1_000_000` и копит агрегированную телеметрию."
            ),
            "worked_example_markdown": (
                "**Вход:** два endpoint'а: `[0] cloud-mini` (`in=0.20, out=0.80` за 1M токенов) и `[1] local-gguf` (`0.0 / 0.0`).\n\n"
                "**Сценарий 1 (Fallback + Cost):**\n"
                "1. `cloud-mini` кидает `ProviderError(429, 'cloud-mini', 'quota')`. Код `429` входит в `retryable_codes`, поэтому переходим к индексу `1`.\n"
                "2. `local-gguf` отвечает `{'text': 'ok', 'prompt_tokens': 500, 'completion_tokens': 100}`.\n"
                "3. Стоимость `cost_usd = (500 * 0.0 + 100 * 0.0) / 1_000_000 = 0.0`, `fallback_used = True` (`idx = 1 > 0`).\n\n"
                "**Сценарий 2 (Успех Primary и расчёт USD):** если `cloud-mini` обработал `200_000` входных и `100_000` выходных токенов:\n"
                "`cost_usd = (200_000 * 0.20 + 100_000 * 0.80) / 1_000_000 = 0.12`. При `401` ошибка пробрасывается сразу без вызова `local-gguf`."
            ),
            "official_docs": {
                "title": "LLM Gateway Fallback & Cost Accounting Pattern",
                "url": "https://ai.google.dev/gemini-api/docs/rate-limits",
                "signature": "cost_usd = (prompt * in_rate + completion * out_rate) / 1_000_000",
                "ru_explanation": "Различайте retryable ошибки инфраструктуры (429/5xx) и фатальные ошибки запроса (400/401/403), чтобы не скрывать баги аутентификации за fallback-цепочкой.",
            },
            "notebook_prompt": {
                "note_number": "M10-05",
                "title": "Resilient Router & Cost Tracker",
                "what_to_draw": "Decision tree: Primary call -> [200: calc cost & return] | [429/503: try Secondary] | [400/401: fail fast].",
                "why_it_matters": "Production AI-сервисы оценивают по SLA (uptime при лимитах API) и FinOps (контроль стоимости токенов).",
            },
            "interview_trap": {
                "question": "Почему при ошибке `401 Unauthorized` или `400 Bad Request` нельзя делать молчаливый fallback на другую модель?",
                "ideal_answer": (
                    "`401` означает неверный API-ключ (нужен алерт инженеру), а `400` — битый payload, который с высокой вероятностью упадёт и на резервном узле или скроет баг. "
                    "Fallback делают только для транзиентных и квотных ошибок (`429`, `500`, `502`, `503`, `504`)."
                ),
            },
            "task_markdown": (
                "Реализуйте классы `ProviderError`, `ModelEndpoint` и `ResilientRouter`:\n\n"
                "- `ProviderError(Exception)`: хранит атрибуты `status_code: int`, `provider: str`, `message: str`.\n"
                "- `@dataclass class ModelEndpoint`: поля `name: str`, `call_fn: Callable[[str], dict]`, `input_cost_per_1m: float = 0.0`, `output_cost_per_1m: float = 0.0`.\n"
                "- `ResilientRouter(endpoints: list[ModelEndpoint], retryable_codes: tuple[int, ...] = (429, 500, 502, 503, 504))`:\n"
                "  - Метод `generate(self, prompt: str) -> dict`: по очереди вызывает `ep.call_fn(prompt)`.\n"
                "  - При `ProviderError`: если `status_code` в `retryable_codes`, переходит к следующему endpoint; иначе немедленно пробрасывает `ProviderError`.\n"
                "  - Если все endpoints упали с retryable-ошибками (или список пуст), выбрасывает `RuntimeError`.\n"
                "  - При успехе считает `cost_usd = (prompt_tokens * ep.input_cost_per_1m + completion_tokens * ep.output_cost_per_1m) / 1_000_000`, обновляет накопительные счётчики и возвращает:\n"
                "    `{'model': ep.name, 'text': res['text'], 'prompt_tokens': pt, 'completion_tokens': ct, 'cost_usd': cost, 'fallback_used': index > 0}`.\n"
                "  - Метод `get_metrics(self) -> dict`: возвращает `{'total_prompt_tokens': int, 'total_completion_tokens': int, 'total_cost_usd': float, 'calls_by_model': dict[str, int]}`."
            ),
            "starter_code": (
                "from dataclasses import dataclass\n"
                "from typing import Callable\n\n\n"
                "class ProviderError(Exception):\n"
                "    def __init__(self, status_code: int, provider: str, message: str = '') -> None:\n"
                "        super().__init__(message or f'{provider} failed with {status_code}')\n"
                "        self.status_code = status_code\n"
                "        self.provider = provider\n"
                "        self.message = message\n\n\n"
                "@dataclass\n"
                "class ModelEndpoint:\n"
                "    name: str\n"
                "    call_fn: Callable[[str], dict]\n"
                "    input_cost_per_1m: float = 0.0\n"
                "    output_cost_per_1m: float = 0.0\n\n\n"
                "class ResilientRouter:\n"
                "    def __init__(\n"
                "        self,\n"
                "        endpoints: list[ModelEndpoint],\n"
                "        retryable_codes: tuple[int, ...] = (429, 500, 502, 503, 504),\n"
                "    ) -> None:\n"
                "        # Шаг 1: сохраните копию endpoints, множество retryable_codes и обнулите счётчики метрик\n"
                "        raise NotImplementedError('Implement ResilientRouter.__init__')\n\n"
                "    def generate(self, prompt: str) -> dict:\n"
                "        # Шаг 1: проверьте, что endpoints не пуст (иначе RuntimeError)\n"
                "        # Шаг 2: перебирайте enumerate(self.endpoints); при ProviderError пробрасывайте, если код не retryable\n"
                "        # Шаг 3: при успехе обновите счётчики токенов/USD/calls_by_model и верните словарь ответа (fallback_used = idx > 0)\n"
                "        raise NotImplementedError('Implement ResilientRouter.generate')\n\n"
                "    def get_metrics(self) -> dict:\n"
                "        # Шаг 1: верните агрегированные счётчики и копию calls_by_model\n"
                "        raise NotImplementedError('Implement ResilientRouter.get_metrics')\n"
            ),
            "reference_solution": (
                "from dataclasses import dataclass\n"
                "from typing import Callable\n\n\n"
                "class ProviderError(Exception):\n"
                "    def __init__(self, status_code: int, provider: str, message: str = '') -> None:\n"
                "        super().__init__(message or f'{provider} failed with {status_code}')\n"
                "        self.status_code = status_code\n"
                "        self.provider = provider\n"
                "        self.message = message\n\n\n"
                "@dataclass\n"
                "class ModelEndpoint:\n"
                "    name: str\n"
                "    call_fn: Callable[[str], dict]\n"
                "    input_cost_per_1m: float = 0.0\n"
                "    output_cost_per_1m: float = 0.0\n\n\n"
                "class ResilientRouter:\n"
                "    def __init__(\n"
                "        self,\n"
                "        endpoints: list[ModelEndpoint],\n"
                "        retryable_codes: tuple[int, ...] = (429, 500, 502, 503, 504),\n"
                "    ) -> None:\n"
                "        self.endpoints = list(endpoints)\n"
                "        self.retryable_codes = set(retryable_codes)\n"
                "        self.total_prompt_tokens = 0\n"
                "        self.total_completion_tokens = 0\n"
                "        self.total_cost_usd = 0.0\n"
                "        self.calls_by_model: dict[str, int] = {}\n\n"
                "    def generate(self, prompt: str) -> dict:\n"
                "        if not self.endpoints:\n"
                "            raise RuntimeError('No endpoints configured')\n\n"
                "        errors: list[str] = []\n"
                "        for idx, ep in enumerate(self.endpoints):\n"
                "            try:\n"
                "                raw = ep.call_fn(prompt)\n"
                "            except ProviderError as exc:\n"
                "                if exc.status_code not in self.retryable_codes:\n"
                "                    raise\n"
                "                errors.append(f'{ep.name}:{exc.status_code}')\n"
                "                continue\n\n"
                "            pt = int(raw.get('prompt_tokens', 0))\n"
                "            ct = int(raw.get('completion_tokens', 0))\n"
                "            cost = (pt * ep.input_cost_per_1m + ct * ep.output_cost_per_1m) / 1_000_000\n"
                "            self.total_prompt_tokens += pt\n"
                "            self.total_completion_tokens += ct\n"
                "            self.total_cost_usd += cost\n"
                "            self.calls_by_model[ep.name] = self.calls_by_model.get(ep.name, 0) + 1\n"
                "            return {\n"
                "                'model': ep.name,\n"
                "                'text': str(raw.get('text', '')),\n"
                "                'prompt_tokens': pt,\n"
                "                'completion_tokens': ct,\n"
                "                'cost_usd': cost,\n"
                "                'fallback_used': idx > 0,\n"
                "            }\n\n"
                "        raise RuntimeError(f'All model endpoints failed: {errors}')\n\n"
                "    def get_metrics(self) -> dict:\n"
                "        return {\n"
                "            'total_prompt_tokens': self.total_prompt_tokens,\n"
                "            'total_completion_tokens': self.total_completion_tokens,\n"
                "            'total_cost_usd': self.total_cost_usd,\n"
                "            'calls_by_model': dict(self.calls_by_model),\n"
                "        }\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import ModelEndpoint, ProviderError, ResilientRouter\n\n\n"
                "def test_primary_success_and_cost_calculation():\n"
                "    ep = ModelEndpoint(\n"
                "        name='gemini-flash',\n"
                "        call_fn=lambda p: {'text': 'ok', 'prompt_tokens': 500_000, 'completion_tokens': 250_000},\n"
                "        input_cost_per_1m=0.10,\n"
                "        output_cost_per_1m=0.40,\n"
                "    )\n"
                "    router = ResilientRouter([ep])\n"
                "    res = router.generate('hi')\n"
                "    assert res['model'] == 'gemini-flash'\n"
                "    assert res['fallback_used'] is False\n"
                "    assert res['cost_usd'] == pytest.approx(0.15)\n"
                "    m = router.get_metrics()\n"
                "    assert m['calls_by_model'] == {'gemini-flash': 1}\n\n\n"
                "def test_fallback_on_429_and_503():\n"
                "    def p1(p: str) -> dict:\n"
                "        raise ProviderError(429, 'gemini', 'quota')\n\n"
                "    def p2(p: str) -> dict:\n"
                "        raise ProviderError(503, 'backup', 'unavailable')\n\n"
                "    def p3(p: str) -> dict:\n"
                "        return {'text': 'from local', 'prompt_tokens': 100, 'completion_tokens': 50}\n\n"
                "    router = ResilientRouter([\n"
                "        ModelEndpoint('gemini', p1, 1.0, 2.0),\n"
                "        ModelEndpoint('backup', p2, 1.0, 2.0),\n"
                "        ModelEndpoint('local-gguf', p3, 0.0, 0.0),\n"
                "    ])\n"
                "    res = router.generate('test')\n"
                "    assert res['model'] == 'local-gguf'\n"
                "    assert res['fallback_used'] is True\n"
                "    assert res['cost_usd'] == 0.0\n\n\n"
                "def test_non_retryable_401_fails_immediately():\n"
                "    called_second = False\n\n"
                "    def bad_key(p: str) -> dict:\n"
                "        raise ProviderError(401, 'gemini', 'unauthorized')\n\n"
                "    def second(p: str) -> dict:\n"
                "        nonlocal called_second\n"
                "        called_second = True\n"
                "        return {'text': 'should not run', 'prompt_tokens': 1, 'completion_tokens': 1}\n\n"
                "    router = ResilientRouter([ModelEndpoint('gemini', bad_key), ModelEndpoint('second', second)])\n"
                "    with pytest.raises(ProviderError):\n"
                "        router.generate('secret')\n"
                "    assert called_second is False\n\n\n"
                "def test_all_retryable_fail_raises_runtime_error():\n"
                "    def down(p: str) -> dict:\n"
                "        raise ProviderError(503, 'p1', 'down')\n\n"
                "    router = ResilientRouter([ModelEndpoint('p1', down)])\n"
                "    with pytest.raises(RuntimeError):\n"
                "        router.generate('hello')\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Фильтрация кодов", "content": "В блоке `except ProviderError as exc:` проверьте `if exc.status_code not in self.retryable_codes: raise`."},
                {"level": 2, "penalty_pct": 30, "title": "Флаг fallback_used", "content": "Используйте `enumerate(self.endpoints)` — тогда `fallback_used = idx > 0`."},
                {"level": 3, "penalty_pct": 50, "title": "Агрегация метрик", "content": "После успешного ответа прибавьте токены и стоимость к полям `self.total_*` и обновите словарь `self.calls_by_model`."},
            ],
        },
    ],
}
