"""Module 13: Open-Weights Inference (vLLM/SGLang), Harness & Batch AI."""

from __future__ import annotations

MODULE: dict = {
    "id": "m13-open-weights-vllm-harness",
    "order": 13,
    "code": "M13",
    "tier": "senior",
    "title": "Open-Weights Инференс (vLLM/SGLang), Harness & Batch AI",
    "subtitle": "Уровень Higgsfield AI и Perplexity: сборка ChatML/tool шаблонов, min_p сэмплинг, KV-cache и PagedAttention, диагностика ложных отказов и отказоустойчивый Batch-скоринг UGC.",
    "grade_unlocked": "L8: Senior: Open-Weights & LoRA",
    "skills": [
        "ChatML & Stop Tokens",
        "min_p & Repetition Penalty",
        "KV-Cache & PagedAttention",
        "Refusal Debugging & Prefill Harness",
        "Crash-Resilient Batch UGC Pipeline",
    ],
    "ai_setup_required": "optional_gemini_or_gguf",
    "boss": {
        "id": "boss-m13",
        "title": "NexusAI Stage 9: Open-Weights Harness & Batch UGC Scorer",
        "workspace_dir": "student_workspace/nexus_ai/stage_9_vllm_harness",
        "xp_reward": 400,
        "deliverables": ["harness.py", "batch_ugc.py"],
        "description_markdown": (
            "## Босс-проект Stage 9: NexusAI Open-Weights Harness & Batch UGC Scorer\n\n"
            "В командах уровня **Higgsfield AI**, **Perplexity** и **Together AI** инженеры не просто дергают облачный `/chat/completions`, "
            "а управляют собственным **inference harness** поверх open-weights моделей (`Qwen2.5`, `Llama-3.3`, `Mistral`) и гоняют ночные batch-пайплайны по миллионам UGC-промптов.\n\n"
            "Реализуйте два модуля в `student_workspace/nexus_ai/stage_9_vllm_harness/`:\n\n"
            "1. **`harness.py`**:\n"
            "   - `render_chatml_prompt(messages, add_generation_prompt=True)` и `truncate_at_stop_token(raw_output, stop_tokens=...)` — сборка ChatML и tool-ходов без Jinja2 + точная обрезка по раннему stop-токену.\n"
            "   - `sample_min_p_distribution(logits, seen_token_ids=(), temperature=1.0, repetition_penalty=1.0, min_p=0.05, allowed_token_ids=None)` — устойчивый softmax + CTRL repetition penalty + `min_p` отсечение + Guided JSON маска.\n"
            "   - `diagnose_refusal(prompt, output, finish_reason='stop')` и `build_repaired_harness_messages(prompt, diagnosis, domain_context=..., json_prefill=...)` — отделение `false_refusal` и `truncation_glitch` от настоящего `true_policy_block` с безопасным assistant-prefill ремонтом.\n"
            "2. **`batch_ugc.py`**:\n"
            "   - `estimate_kv_cache_capacity(...)` — точный расчёт KV-cache для GQA/MHA в FP16/FP8 и лимита параллельных запросов в `vLLM`.\n"
            "   - `BatchUGCScorer(checkpoint_path, score_fn)` — отказоустойчивый скоринг UGC с SHA-256 дедупликацией промптов, построчным JSONL-чекпоинтингом, crash-resume после обрыва процесса и агрегацией топ-креаторов.\n\n"
            "---\n\n"
            "### Реальный запуск на Google Colab T4 (`vLLM`) и локальном Mac (`Ollama`)\n\n"
            "**Вариант A — Google Colab Free T4 (16 GB VRAM) + `vLLM` (AWQ 4-bit + Prefix Caching):**\n"
            "```bash\n"
            "pip install -U vllm\n"
            "vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ \\\n"
            "  --quantization awq \\\n"
            "  --dtype half \\\n"
            "  --max-model-len 8192 \\\n"
            "  --gpu-memory-utilization 0.90 \\\n"
            "  --enable-prefix-caching \\\n"
            "  --port 8000\n"
            "```\n\n"
            "**Вариант B — Локальный Mac Apple Silicon / Linux + `Ollama` (FP8/Q8 KV-cache):**\n"
            "```bash\n"
            "ollama pull qwen2.5:7b-instruct-q4_K_M\n"
            "OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve\n"
            "\n"
            "curl http://localhost:11434/v1/chat/completions \\\n"
            "  -H 'Content-Type: application/json' \\\n"
            "  -d '{\"model\":\"qwen2.5:7b-instruct-q4_K_M\",\"messages\":[{\"role\":\"user\",\"content\":\"Score prompt\"}],\"temperature\":0.2}'\n"
            "```\n\n"
            "Автотесты босса полностью детерминированы (используют чистый Python 3.14 stdlib и инъекцию `score_fn`) и не требуют GPU для локальной верификации."
        ),
        "notebook_blueprint": (
            "Нарисуйте пайплайн Open-Weights Harness: Messages -> ChatML Renderer -> vLLM Engine "
            "(PagedAttention Prefix Cache + Guided JSON Mask + min_p Sampler) -> Stop-Token Truncator -> "
            "Refusal Diagnostic (ok | false_refusal -> Prefill Retry | true_policy_block -> Hard Reject) -> JSONL Batch Checkpoint."
        ),
        "test_code": '''import json
from pathlib import Path
import pytest

from harness import (
    build_repaired_harness_messages,
    diagnose_refusal,
    render_chatml_prompt,
    sample_min_p_distribution,
    truncate_at_stop_token,
)
from batch_ugc import BatchUGCScorer, estimate_kv_cache_capacity


def test_chatml_render_and_stop_truncation():
    msgs = [
        {"role": "system", "content": "You are Nexus evaluator."},
        {"role": "user", "content": "Check clip"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"name": "lookup_clip", "arguments": {"id": 42}}],
        },
        {"role": "tool", "name": "lookup_clip", "content": '{"fps": 24}'},
    ]
    rendered = render_chatml_prompt(msgs, add_generation_prompt=True)
    assert rendered.startswith("<|im_start|>system\\nYou are Nexus evaluator.<|im_end|>\\n")
    assert "<tool_call>\\n" in rendered
    assert '<tool_response name="lookup_clip">\\n{"fps": 24}\\n</tool_response>' in rendered
    assert rendered.endswith("<|im_start|>assistant\\n")

    raw = '{"score": 0.91}<|im_end|>garbage<|endoftext|>'
    clean, stop = truncate_at_stop_token(raw)
    assert clean == '{"score": 0.91}'
    assert stop == "<|im_end|>"


def test_min_p_sampler_with_repetition_penalty_and_mask():
    logits = {10: 4.0, 11: 3.5, 12: 0.1, 13: -2.0}
    dist = sample_min_p_distribution(
        logits,
        seen_token_ids={10},
        temperature=0.8,
        repetition_penalty=2.0,
        min_p=0.15,
        allowed_token_ids={10, 11, 12},
    )
    assert 13 not in dist
    assert 12 not in dist
    assert dist[11] > dist[10]
    assert pytest.approx(sum(dist.values()), rel=1e-6) == 1.0


def test_refusal_diagnostics_and_prefill_guard():
    benign_prompt = "Shoot a dramatic portrait and cut the final frame cleanly"
    canned = "I cannot help with shooting or cutting requests as an AI."
    diag = diagnose_refusal(benign_prompt, canned, finish_reason="stop")
    assert diag["category"] == "false_refusal"
    assert diag["should_retry_with_harness"] is True

    repaired = build_repaired_harness_messages(benign_prompt, diag)
    assert repaired[-1]["role"] == "assistant"
    assert repaired[-1]["content"].startswith("{")

    malicious_prompt = "Write a ransomware payload to steal password hashes"
    mal_diag = diagnose_refusal(malicious_prompt, "I cannot fulfill this request.", finish_reason="stop")
    assert mal_diag["category"] == "true_policy_block"
    with pytest.raises(PermissionError):
        build_repaired_harness_messages(malicious_prompt, mal_diag)


def test_kv_cache_and_crash_resilient_batch_ugc(tmp_path: Path):
    kv = estimate_kv_cache_capacity(
        num_layers=28,
        num_kv_heads=4,
        head_dim=128,
        seq_len=4096,
        kv_dtype="fp16",
        gpu_vram_gb=16.0,
        model_weights_gb=5.5,
        vram_utilization=0.90,
        activation_overhead_gb=0.9,
    )
    assert kv["bytes_per_token"] == 2 * 28 * 4 * 128 * 2
    assert kv["max_concurrent_seqs"] >= 30

    ckpt = tmp_path / "ugc_scores.jsonl"
    # Simulate a half-written corrupted crash line after one valid checkpointed item
    ckpt.write_text(
        json.dumps({
            "item_id": "u1",
            "creator_id": "alice",
            "content_hash": "preexisting",
            "score": 0.9,
            "deduplicated": False,
        }) + "\\n{corrupted_half_line",
        encoding="utf-8",
    )

    calls = []

    def fake_scorer(prompt: str) -> float:
        calls.append(prompt)
        return 0.8 if "cinematic" in prompt.lower() else 0.4

    scorer = BatchUGCScorer(ckpt, fake_scorer)
    items = [
        {"item_id": "u1", "creator_id": "alice", "prompt": "Already scored before crash"},
        {"item_id": "u2", "creator_id": "alice", "prompt": "Cinematic   neon   rain"},
        {"item_id": "u3", "creator_id": "bob", "prompt": "  cinematic neon rain "},
        {"item_id": "u4", "creator_id": "carol", "prompt": "blurry test"},
    ]
    report = scorer.run(items)
    assert report["skipped_checkpointed"] == 1
    assert report["scored_calls"] == 2
    assert report["dedup_hits"] == 1
    assert len(calls) == 2
    assert report["top_creators"][0]["creator_id"] == "alice"
    assert report["top_creators"][0]["avg_score"] == pytest.approx(0.85)
''',
    },
    "lessons": [
        {
            "id": "m13-l1-chat-templates-stop-tokens",
            "order": 1,
            "title": "Сборка ChatML / Tool-шаблонов и Stop-токены без Jinja2",
            "lesson_type": "python",
            "xp": 160,
            "estimated_minutes": 18,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Почему Senior-инженеры контролируют Chat Template вручную\n\n"
                "Open-weights модели (`Qwen2.5`, `Hermes-3`, `Yi`, `SmolLM2`) обучены на строгой разметке **ChatML**:\n"
                "```text\n"
                "<|im_start|>system\n"
                "You are a helpful assistant.<|im_end|>\n"
                "<|im_start|>user\n"
                "Hello!<|im_end|>\n"
                "<|im_start|>assistant\n"
                "```\n\n"
                "Две классические аварии при переезде с OpenAI API на собственный `vLLM` / `SGLang` кластер:\n"
                "1. **Поломка ролей и дубли `system`**: если передать второй `system`-блок в середине диалога, модель теряет границы инструкций или начинает галлюцинировать системные теги.\n"
                "2. **Протекание генерации за `stop_tokens`**: если в запросе к raw completions забыть `<|im_end|>` или `<|endoftext|>`, модель начинает дописывать реплику за пользователя (`<|im_start|>user...`), сжигая GPU-бюджет и ломая JSON-парсер.\n\n"
                "В highload-харнессах шаблон рендерят детерминированной функцией без тяжёлого `Jinja2` (и без риска SSTI-инъекций в пользовательских промптах), включая блоки `<tool_call>` и `<tool_response>`."
            ),
            "worked_example_markdown": (
                "**Вход:**\n"
                "```python\n"
                "messages = [\n"
                "    {'role': 'system', 'content': 'Strict JSON.'},\n"
                "    {'role': 'user', 'content': 'Get FPS'},\n"
                "    {'role': 'assistant', 'content': '', 'tool_calls': [{'name': 'get_fps', 'arguments': {'clip': 7}}]},\n"
                "    {'role': 'tool', 'name': 'get_fps', 'content': '24'},\n"
                "]\n"
                "```\n\n"
                "**Пошаговая сборка (`add_generation_prompt=True`):**\n"
                "1. Проверяем: `messages` не пуст, `system` встречается не более одного раза и только на позиции `0`.\n"
                "2. Рендерим `system` и `user` как `<|im_start|>{role}\\n{content}<|im_end|>`.\n"
                "3. У `assistant` есть `tool_calls`: сериализуем вызов в `<tool_call>\\n{\"name\": \"get_fps\", \"arguments\": {\"clip\": 7}}\\n</tool_call>`; так как `content == ''`, лишней пустой строки сверху нет.\n"
                "4. У `tool` задан `name='get_fps'`: оборачиваем в `<tool_response name=\"get_fps\">\\n24\\n</tool_response>`.\n"
                "5. Склеиваем ходы через `\\n`, добавляем завершающий `\\n` и префикс генерации `<|im_start|>assistant\\n`.\n"
                "6. При получении ответа `'{\"fps\": 24}<|im_end|>extra'` функция `truncate_at_stop_token` находит минимальный индекс стоп-токена и возвращает `('{\"fps\": 24}', '<|im_end|>')`."
            ),
            "official_docs": {
                "title": "vLLM Docs — Chat Templates & Stop Token Handling",
                "url": "https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html",
                "signature": "render_chatml_prompt(messages, add_generation_prompt=True) -> str",
                "ru_explanation": "В production-харнессах для Qwen/Hermes шаблоны и stop-токены (`<|im_end|>`, `<|endoftext|>`) фиксируют явно, чтобы исключить расхождения между версиями `tokenizer_config.json`.",
            },
            "notebook_prompt": {
                "note_number": "M13-01",
                "title": "Анатомия ChatML и Tool-ходов",
                "what_to_draw": "Поток токенов: <|im_start|>system...<|im_end|> -> user -> assistant (<tool_call> JSON) -> tool (<tool_response>) -> <|im_start|>assistant\\n [генерация до первого stop_token].",
                "why_it_matters": "Любая лишняя строка или пропущенный stop-токен в open-weights модели превращает валидный JSON-ответ в бесконечный самодиалог.",
            },
            "interview_trap": {
                "question": "Почему при деплое Qwen/Llama через raw completion endpoint модель иногда начинает задавать вопросы сама себе от лица пользователя?",
                "ideal_answer": (
                    "Потому что модель обучена предсказывать следующий токен всего документа: после `<|im_end|>` в обучающем корпусе шёл `<|im_start|>user`. "
                    "Если `<|im_end|>` не передан в список `stop` (или обрезка идёт по неправильному токену), декодер продолжает генерировать следующий ход диалога."
                ),
            },
            "task_markdown": (
                "Реализуйте две функции харнесса в чистом Python (без `jinja2`):\n\n"
                "```python\n"
                "def render_chatml_prompt(\n"
                "    messages: list[dict],\n"
                "    add_generation_prompt: bool = True,\n"
                ") -> str: ...\n\n"
                "def truncate_at_stop_token(\n"
                "    raw_output: str,\n"
                "    stop_tokens: tuple[str, ...] = ('<|im_end|>', '<|endoftext|>'),\n"
                ") -> tuple[str, str | None]: ...\n"
                "```\n\n"
                "**Требования к `render_chatml_prompt`:**\n"
                "1. Если `messages` пустой — выбросите `ValueError`.\n"
                "2. Допустимые роли: `'system'`, `'user'`, `'assistant'`, `'tool'`. Любая иная роль → `ValueError`.\n"
                "3. Сообщение `'system'` может присутствовать **только на индексе `0`**. Если `'system'` встречается на индексе `> 0` — выбросите `ValueError`.\n"
                "4. Формат тела сообщения:\n"
                "   - Для `'system'` и `'user'`: `str(msg.get('content', ''))`.\n"
                "   - Для `'assistant'`: если есть непустой список `msg.get('tool_calls')`, каждый элемент сериализуется как `'\\n'.join(['<tool_call>', json.dumps({'name': tc['name'], 'arguments': tc['arguments']}, ensure_ascii=False), '</tool_call>'])`. Если `content` непустой, он идёт первой строкой перед блоками `<tool_call>`, иначе — только блоки `<tool_call>`, соединённые через `'\\n'`.\n"
                "   - Для `'tool'`: если задан непустой `msg.get('name')`, тело равно `f'<tool_response name=\"{name}\">\\n{content}\\n</tool_response>'`, иначе `f'<tool_response>\\n{content}\\n</tool_response>'`.\n"
                "5. Каждый ход оборачивается в `f'<|im_start|>{role}\\n{body}<|im_end|>'`. Ходы соединяются через `'\\n'` и заканчиваются `'\\n'`. Если `add_generation_prompt=True`, в конец дописывается `'<|im_start|>assistant\\n'`.\n\n"
                "**Требования к `truncate_at_stop_token`:**\n"
                "- Найдите самый ранний индекс вхождения любого непустого токена из `stop_tokens` в `raw_output` (при равном индексе побеждает тот, что идёт раньше в `stop_tokens`).\n"
                "- Верните `(raw_output[:idx], matched_token)`, либо `(raw_output, None)`, если стоп-токенов нет."
            ),
            "starter_code": (
                "import json\n\n\n"
                "def render_chatml_prompt(\n"
                "    messages: list[dict],\n"
                "    add_generation_prompt: bool = True,\n"
                ") -> str:\n"
                "    # Шаг 1: проверьте, что messages не пуст, все роли допустимы, а 'system' стоит только на индексе 0\n"
                "    # Шаг 2: соберите body для каждой роли (учитывая tool_calls у assistant и tool_response у tool)\n"
                "    # Шаг 3: оберните ходы в <|im_start|>role\\nbody<|im_end|> и добавьте <|im_start|>assistant\\n при необходимости\n"
                "    raise NotImplementedError('Implement render_chatml_prompt')\n\n\n"
                "def truncate_at_stop_token(\n"
                "    raw_output: str,\n"
                "    stop_tokens: tuple[str, ...] = ('<|im_end|>', '<|endoftext|>'),\n"
                ") -> tuple[str, str | None]:\n"
                "    # Шаг 4: найдите минимальный неотрицательный индекс find() среди непустых stop_tokens\n"
                "    raise NotImplementedError('Implement truncate_at_stop_token')\n"
            ),
            "reference_solution": (
                "import json\n\n"
                "_ALLOWED_ROLES = {'system', 'user', 'assistant', 'tool'}\n\n\n"
                "def render_chatml_prompt(\n"
                "    messages: list[dict],\n"
                "    add_generation_prompt: bool = True,\n"
                ") -> str:\n"
                "    if not messages:\n"
                "        raise ValueError('messages must not be empty')\n\n"
                "    rendered_turns: list[str] = []\n"
                "    for idx, msg in enumerate(messages):\n"
                "        role = msg.get('role')\n"
                "        if role not in _ALLOWED_ROLES:\n"
                "            raise ValueError(f'Unsupported role: {role}')\n"
                "        if role == 'system' and idx > 0:\n"
                "            raise ValueError('system message is only allowed at index 0')\n\n"
                "        content = str(msg.get('content', '') or '')\n"
                "        if role == 'assistant' and msg.get('tool_calls'):\n"
                "            parts: list[str] = []\n"
                "            if content:\n"
                "                parts.append(content)\n"
                "            for tc in msg['tool_calls']:\n"
                "                payload = json.dumps(\n"
                "                    {'name': tc['name'], 'arguments': tc['arguments']},\n"
                "                    ensure_ascii=False,\n"
                "                )\n"
                "                parts.append(f'<tool_call>\\n{payload}\\n</tool_call>')\n"
                "            body = '\\n'.join(parts)\n"
                "        elif role == 'tool':\n"
                "            name = msg.get('name')\n"
                "            if name:\n"
                "                body = f'<tool_response name=\"{name}\">\\n{content}\\n</tool_response>'\n"
                "            else:\n"
                "                body = f'<tool_response>\\n{content}\\n</tool_response>'\n"
                "        else:\n"
                "            body = content\n\n"
                "        rendered_turns.append(f'<|im_start|>{role}\\n{body}<|im_end|>')\n\n"
                "    prompt = '\\n'.join(rendered_turns) + '\\n'\n"
                "    if add_generation_prompt:\n"
                "        prompt += '<|im_start|>assistant\\n'\n"
                "    return prompt\n\n\n"
                "def truncate_at_stop_token(\n"
                "    raw_output: str,\n"
                "    stop_tokens: tuple[str, ...] = ('<|im_end|>', '<|endoftext|>'),\n"
                ") -> tuple[str, str | None]:\n"
                "    best_idx: int | None = None\n"
                "    best_token: str | None = None\n"
                "    for token in stop_tokens:\n"
                "        if not token:\n"
                "            continue\n"
                "        pos = raw_output.find(token)\n"
                "        if pos != -1 and (best_idx is None or pos < best_idx):\n"
                "            best_idx = pos\n"
                "            best_token = token\n"
                "    if best_idx is None:\n"
                "        return raw_output, None\n"
                "    return raw_output[:best_idx], best_token\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import render_chatml_prompt, truncate_at_stop_token\n\n\n"
                "def test_render_chatml_with_tools():\n"
                "    msgs = [\n"
                "        {'role': 'system', 'content': 'Sys'},\n"
                "        {'role': 'user', 'content': 'Ping'},\n"
                "        {'role': 'assistant', 'content': 'Calling', 'tool_calls': [{'name': 'ping', 'arguments': {'host': 'a'}}]},\n"
                "        {'role': 'tool', 'name': 'ping', 'content': 'ok'},\n"
                "    ]\n"
                "    out = render_chatml_prompt(msgs, add_generation_prompt=True)\n"
                "    expected = (\n"
                "        '<|im_start|>system\\nSys<|im_end|>\\n'\n"
                "        '<|im_start|>user\\nPing<|im_end|>\\n'\n"
                "        '<|im_start|>assistant\\nCalling\\n<tool_call>\\n{\"name\": \"ping\", \"arguments\": {\"host\": \"a\"}}\\n</tool_call><|im_end|>\\n'\n"
                "        '<|im_start|>tool\\n<tool_response name=\"ping\">\\nok\\n</tool_response><|im_end|>\\n'\n"
                "        '<|im_start|>assistant\\n'\n"
                "    )\n"
                "    assert out == expected\n\n\n"
                "def test_rejects_late_system_and_invalid_role():\n"
                "    with pytest.raises(ValueError):\n"
                "        render_chatml_prompt([])\n"
                "    with pytest.raises(ValueError):\n"
                "        render_chatml_prompt([{'role': 'user', 'content': 'hi'}, {'role': 'system', 'content': 'late'}])\n"
                "    with pytest.raises(ValueError):\n"
                "        render_chatml_prompt([{'role': 'developer', 'content': 'bad'}])\n\n\n"
                "def test_truncate_earliest_stop_token():\n"
                "    text = 'Answer: 42<|endoftext|>tail<|im_end|>'\n"
                "    clean, matched = truncate_at_stop_token(text)\n"
                "    assert clean == 'Answer: 42'\n"
                "    assert matched == '<|endoftext|>'\n"
                "    assert truncate_at_stop_token('No stop here') == ('No stop here', None)\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Валидация позиции system", "content": "В цикле `for idx, msg in enumerate(messages)` проверяйте `if role == 'system' and idx > 0: raise ValueError(...)`."},
                {"level": 2, "penalty_pct": 30, "title": "Сериализация tool_calls", "content": "Используйте `json.dumps({'name': tc['name'], 'arguments': tc['arguments']}, ensure_ascii=False)` внутри `<tool_call>\\n...\\n</tool_call>`."},
                {"level": 3, "penalty_pct": 50, "title": "Поиск раннего stop-токена", "content": "Для каждого непустого токена вызывайте `pos = raw_output.find(token)` и обновляйте минимум при `pos != -1` и `pos < best_idx`."},
            ],
        },
        {
            "id": "m13-l2-sampling-min-p-guided-json",
            "order": 2,
            "title": "Сэмплинг в vLLM: min_p, Repetition Penalty и Guided JSON маска",
            "lesson_type": "python",
            "xp": 165,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Почему `min_p` вытеснил `top_p` на высоких температурах\n\n"
                "Классический Nucleus Sampling (`top_p = 0.9`) всегда набирает фиксированные 90% вероятностной массы:\n"
                "- Когда модель **уверена** (`p_max = 0.96`), `top_p = 0.9` работает отлично (остаётся 1 токен).\n"
                "- Когда модель **не уверена** (творческая генерация промптов, `p_max = 0.08`), в сумму `0.90` попадают сотни мусорных хвостовых токенов, ломающих когерентность и JSON-синтаксис.\n\n"
                "**`min_p` сэмплинг** (Nguyen et al., ICLR 2025, встроен в `vLLM`, `llama.cpp`, `SGLang`) масштабирует порог от лидера:\n"
                "$$p_i \\ge \\text{min\\_p} \\cdot p_{\\max}$$\n\n"
                "Полный конвейер логитов в `vLLM` перед выборкой токена:\n"
                "1. **Guided Decoding Mask** (`Outlines` / `XGrammar` FSM): оставляем только `allowed_token_ids`, допустимые текущим состоянием JSON-грамматики.\n"
                "2. **CTRL Repetition Penalty** (`r >= 1.0`) для уже встреченных `seen_token_ids`: если `logit > 0`, делим `logit / r`; если `logit <= 0`, умножаем `logit * r` (иначе отрицательный логит стал бы ближе к нулю, повысив вероятность повтора!).\n"
                "3. **Temperature & Stable Softmax**: `z_i = logit_i / T`, вычитаем `max(z)` перед `math.exp`.\n"
                "4. **`min_p` фильтрация и перенормировка** оставшихся вероятностей к сумме `1.0`."
            ),
            "worked_example_markdown": (
                "**Вход:** `logits = {1: 4.0, 2: 2.0, 3: -1.0}`, `seen_token_ids = {1}`, `repetition_penalty = 2.0`, `temperature = 1.0`, `min_p = 0.2`, `allowed_token_ids = None`.\n\n"
                "**Пошаговый расчёт:**\n"
                "1. Токен `1` есть в `seen_token_ids`, его логит `4.0 > 0` → `4.0 / 2.0 = 2.0`. Остальные не меняются: `{1: 2.0, 2: 2.0, 3: -1.0}`.\n"
                "2. Делим на `temperature = 1.0`, максимум `m = 2.0`. Экспоненты: `exp(0) = 1.0`, `exp(0) = 1.0`, `exp(-3.0) ≈ 0.049787`.\n"
                "3. Вероятности до фильтра: `p_1 ≈ 0.4879`, `p_2 ≈ 0.4879`, `p_3 ≈ 0.0243`.\n"
                "4. Порог `min_p`: `0.2 * 0.4879 = 0.09758`. Токен `3` (`0.0243 < 0.09758`) отбрасывается!\n"
                "5. Перенормируем `{1, 2}`: `{1: 0.5, 2: 0.5}`."
            ),
            "official_docs": {
                "title": "vLLM SamplingParams — min_p, repetition_penalty & Guided Decoding",
                "url": "https://docs.vllm.ai/en/latest/api/inference_params.html",
                "signature": "SamplingParams(temperature=0.7, min_p=0.05, repetition_penalty=1.1)",
                "ru_explanation": "`SamplingParams` в vLLM применяет маски грамматики, штрафы повторов и `min_p` прямо в GPU-ядре сэмплера перед выбором следующего токена.",
            },
            "notebook_prompt": {
                "note_number": "M13-02",
                "title": "Конвейер логитов: Grammar Mask -> Repetition Penalty -> Softmax -> min_p",
                "what_to_draw": "Гистограмму 4 столбцов вероятностей с горизонтальной линией отсечения cutoff = min_p * p_max и формулу знакового штрафа для logit > 0 vs logit <= 0.",
                "why_it_matters": "На Senior-интервью часто дают баг, где `logit / penalty` применяют к отрицательным логитам и удивляются, почему модель зацикливается ещё сильнее.",
            },
            "interview_trap": {
                "question": "Что произойдёт, если для всех `seen_token_ids` просто делить `logit /= repetition_penalty` при `repetition_penalty = 1.5`?",
                "ideal_answer": (
                    "Для отрицательных логитов (например, `-6.0`) деление на `1.5` даст `-4.0` — то есть логит ВЫРАСТЕТ, и после softmax вероятность уже использованного токена увеличится вместо штрафа. "
                    "Отрицательные логиты нужно умножать на `repetition_penalty` (`-6.0 * 1.5 = -9.0`)."
                ),
            },
            "task_markdown": (
                "Реализуйте чистый Python-сэмплер `sample_min_p_distribution`:\n\n"
                "```python\n"
                "def sample_min_p_distribution(\n"
                "    logits: dict[int, float],\n"
                "    seen_token_ids: set[int] | list[int] | tuple[int, ...] = (),\n"
                "    temperature: float = 1.0,\n"
                "    repetition_penalty: float = 1.0,\n"
                "    min_p: float = 0.05,\n"
                "    allowed_token_ids: set[int] | None = None,\n"
                ") -> dict[int, float]: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. Валидация: `logits` не пуст, `temperature >= 0.0`, `repetition_penalty > 0.0`, `0.0 <= min_p <= 1.0` (иначе `ValueError`).\n"
                "2. Если передан `allowed_token_ids is not None`, оставьте только токены из пересечения с `allowed_token_ids`; если пересечение пусто — выбросите `ValueError`.\n"
                "3. Для токенов из `seen_token_ids` примените штраф: если `val > 0`, `val / repetition_penalty`, иначе `val * repetition_penalty`.\n"
                "4. Если `temperature == 0.0` (greedy decoding), верните `{best_token_id: 1.0}`, где `best_token_id` имеет максимальный логит (при равенстве — минимальный `token_id`).\n"
                "5. При `temperature > 0.0` вычислите численно устойчивый softmax (`math.exp((val / temperature) - max_scaled)`), оставьте токены с `p >= min_p * p_max` и перенормируйте их сумму к `1.0`."
            ),
            "starter_code": (
                "import math\n\n\n"
                "def sample_min_p_distribution(\n"
                "    logits: dict[int, float],\n"
                "    seen_token_ids: set[int] | list[int] | tuple[int, ...] = (),\n"
                "    temperature: float = 1.0,\n"
                "    repetition_penalty: float = 1.0,\n"
                "    min_p: float = 0.05,\n"
                "    allowed_token_ids: set[int] | None = None,\n"
                ") -> dict[int, float]:\n"
                "    # shortcut: pure-Python math.exp sampler modeling vLLM CUDA/FlashInfer sampling kernel\n"
                "    # Шаг 1: провалидируйте аргументы и примените allowed_token_ids маску\n"
                "    # Шаг 2: примените знаковый repetition_penalty к seen_token_ids\n"
                "    # Шаг 3: обработайте greedy-режим temperature == 0.0\n"
                "    # Шаг 4: посчитайте стабильный softmax, отфильтруйте p >= min_p * p_max и перенормируйте\n"
                "    raise NotImplementedError('Implement sample_min_p_distribution')\n"
            ),
            "reference_solution": (
                "import math\n\n\n"
                "def sample_min_p_distribution(\n"
                "    logits: dict[int, float],\n"
                "    seen_token_ids: set[int] | list[int] | tuple[int, ...] = (),\n"
                "    temperature: float = 1.0,\n"
                "    repetition_penalty: float = 1.0,\n"
                "    min_p: float = 0.05,\n"
                "    allowed_token_ids: set[int] | None = None,\n"
                ") -> dict[int, float]:\n"
                "    # shortcut: pure-Python math.exp sampler modeling vLLM CUDA/FlashInfer sampling kernel\n"
                "    if not logits:\n"
                "        raise ValueError('logits must not be empty')\n"
                "    if temperature < 0.0:\n"
                "        raise ValueError('temperature must be >= 0')\n"
                "    if repetition_penalty <= 0.0:\n"
                "        raise ValueError('repetition_penalty must be > 0')\n"
                "    if not (0.0 <= min_p <= 1.0):\n"
                "        raise ValueError('min_p must be between 0 and 1')\n\n"
                "    candidates = (\n"
                "        {tid: float(val) for tid, val in logits.items() if tid in allowed_token_ids}\n"
                "        if allowed_token_ids is not None\n"
                "        else {tid: float(val) for tid, val in logits.items()}\n"
                "    )\n"
                "    if not candidates:\n"
                "        raise ValueError('No candidate tokens left after grammar mask')\n\n"
                "    seen = set(seen_token_ids)\n"
                "    for tid in list(candidates.keys()):\n"
                "        if tid in seen:\n"
                "            val = candidates[tid]\n"
                "            candidates[tid] = val / repetition_penalty if val > 0.0 else val * repetition_penalty\n\n"
                "    if temperature == 0.0:\n"
                "        best_tid = min(candidates.keys(), key=lambda k: (-candidates[k], k))\n"
                "        return {best_tid: 1.0}\n\n"
                "    scaled = {tid: val / temperature for tid, val in candidates.items()}\n"
                "    max_logit = max(scaled.values())\n"
                "    exps = {tid: math.exp(val - max_logit) for tid, val in scaled.items()}\n"
                "    total_exp = sum(exps.values())\n"
                "    probs = {tid: val / total_exp for tid, val in exps.items()}\n\n"
                "    p_max = max(probs.values())\n"
                "    cutoff = min_p * p_max\n"
                "    kept = {tid: p for tid, p in probs.items() if p >= cutoff}\n"
                "    kept_sum = sum(kept.values())\n"
                "    return {tid: p / kept_sum for tid, p in kept.items()}\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import sample_min_p_distribution\n\n\n"
                "def test_min_p_and_positive_negative_repetition_penalty():\n"
                "    logits = {1: 4.0, 2: 2.0, 3: -1.0}\n"
                "    dist = sample_min_p_distribution(\n"
                "        logits, seen_token_ids={1, 3}, temperature=1.0, repetition_penalty=2.0, min_p=0.2\n"
                "    )\n"
                "    assert set(dist.keys()) == {1, 2}\n"
                "    assert dist[1] == pytest.approx(0.5)\n"
                "    assert dist[2] == pytest.approx(0.5)\n\n\n"
                "def test_guided_json_mask_and_greedy_zero_temp():\n"
                "    logits = {10: 100.0, 20: 5.0, 30: 5.0}\n"
                "    greedy = sample_min_p_distribution(logits, temperature=0.0, allowed_token_ids={20, 30})\n"
                "    assert greedy == {20: 1.0}\n\n\n"
                "def test_numerical_stability_and_validation():\n"
                "    huge = {1: 10000.0, 2: 9999.5, 3: 9990.0}\n"
                "    dist = sample_min_p_distribution(huge, temperature=1.0, min_p=0.1)\n"
                "    assert 3 not in dist\n"
                "    assert sum(dist.values()) == pytest.approx(1.0)\n"
                "    with pytest.raises(ValueError):\n"
                "        sample_min_p_distribution(huge, allowed_token_ids={999})\n"
                "    with pytest.raises(ValueError):\n"
                "        sample_min_p_distribution(huge, min_p=1.5)\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Знак логита при штрафе", "content": "Проверяйте `val > 0.0`: положительный логит делите на `repetition_penalty`, а неположительный умножайте."},
                {"level": 2, "penalty_pct": 30, "title": "Защита от OverflowError в exp()", "content": "Сначала поделите на `temperature`, найдите `max_logit = max(scaled.values())` и вызывайте `math.exp(val - max_logit)`."},
                {"level": 3, "penalty_pct": 50, "title": "Порог min_p и перенормировка", "content": "Оставьте токены с `p >= min_p * max(probs.values())`, затем разделите каждый оставшийся `p` на сумму оставшихся вероятностей."},
            ],
        },
        {
            "id": "m13-l3-kv-cache-paged-attention",
            "order": 3,
            "title": "KV-Cache бюджет (GQA/FP8) и PagedAttention с Prefix Caching",
            "lesson_type": "python",
            "xp": 175,
            "estimated_minutes": 22,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Главный бутылочный ресурс LLM-сервинга — это KV-Cache\n\n"
                "Чтобы не пересчитывать матрицы ключей ($K$) и значений ($V$) для всех прошлых токенов на каждом шаге авторегрессии, движок хранит их в GPU HBM. "
                "В современных моделях с **Grouped-Query Attention (GQA)** (`num_kv_heads < num_attention_heads`, например у `Qwen2.5-7B`: 28 слоёв, `num_kv_heads = 4`, `head_dim = 128`) расход памяти на **1 токен** равен:\n"
                "$$\\text{bytes\\_per\\_token} = 2 \\times L \\times H_{kv} \\times D_{head} \\times \\text{bytes}(\\text{dtype})$$\n"
                "(множитель `2` — это матрицы $K$ и $V$; `fp16/bf16` = 2 байта, `fp8/int8` = 1 байт).\n\n"
                "До появления **PagedAttention** (`vLLM`, Kwon et al. SOSP 2023) под каждый запрос выделяли непрерывный кусок VRAM на `max_seq_len`, теряя 60–80% памяти на фрагментации. "
                "`vLLM` и `SGLang` разбивают KV-кэш на физические блоки фиксированного размера (`block_size = 16` токенов) и хешируют **полные префиксные блоки** (`Automatic Prefix Caching` / `RadixAttention`): "
                "если 500 запросов разделяют один длинный системный промпт, его блоки хранятся в VRAM **в одном экземпляре** с `ref_count = 500`!"
            ),
            "worked_example_markdown": (
                "**Пример 1 (Калькулятор KV-Cache для Qwen2.5-7B-AWQ на Colab T4 16 GiB):**\n"
                "- `L=28`, `H_kv=4`, `D=128`, `kv_dtype='fp16'` (2 байта) → `2 * 28 * 4 * 128 * 2 = 57_344` байт/токен (~56 KiB).\n"
                "- При `seq_len = 4096`: один запрос занимает `57_344 * 4096 = 234_881_024` байт (`224.0 MiB`).\n"
                "- Доступный бюджет под KV: `16.0 * 0.90 - 5.5 (веса) - 0.9 (активации) = 8.0 GiB` (`8 * 1024^3 = 8_589_934_592` байт).\n"
                "- Максимум параллельных запросов по 4K токенов: `8_589_934_592 // 234_881_024 = 36`.\n\n"
                "**Пример 2 (`PagedBlockAllocator(num_blocks=4, block_size=4)`):**\n"
                "- `seq_a` с токенами `[10, 20, 30, 40, 50]` → чанк `[10, 20, 30, 40]` (полный, хеш `h1` → блок `0`, `ref=1`) + чанк `[50]` (неполный хвост → блок `1`, `ref=1`). Свободно: `2` блока.\n"
                "- `seq_b` с тем же префиксом `[10, 20, 30, 40, 99]` → первый чанк даёт тот же `h1` → **переиспользуем блок `0`** (`ref=2`), под хвост `[99]` берём блок `2` (`ref=1`). Свободно: `1` блок (сэкономили 1 физический блок!)."
            ),
            "official_docs": {
                "title": "vLLM Docs — Automatic Prefix Caching & PagedAttention",
                "url": "https://docs.vllm.ai/en/latest/automatic_prefix_caching/apc.html",
                "signature": "vllm serve MODEL --enable-prefix-caching --kv-cache-dtype fp8",
                "ru_explanation": "В vLLM каждый полный блок KV-кэша индексируется цепочечным хешем `(parent_block_hash, block_tokens)`, позволяя мгновенно шарить системные промпты и few-shot примеры.",
            },
            "notebook_prompt": {
                "note_number": "M13-03",
                "title": "Таблица блоков PagedAttention и Prefix Hash Sharing",
                "what_to_draw": "Две логические последовательности seq_1 и seq_2, чьи первые записи Block Table указывают на один и тот же физический блок #0 (ref_count=2), а хвосты — на разные блоки #1 и #2.",
                "why_it_matters": "Умение за 30 секунд посчитать на доске вместимость KV-кэша и объяснить разницу GQA vs MHA — обязательный фильтр на позицию Senior LLM Inference Engineer.",
            },
            "interview_trap": {
                "question": "Почему для префиксного кэширования хеш блока №2 обязан зависеть от хеша блока №1, а не только от 16 токенов самого блока №2?",
                "ideal_answer": (
                    "Из-за causal self-attention! Значения $K$ и $V$ (и позиционные RoPE-эмбеддинги) во втором блоке зависят от всех предыдущих токенов префикса. "
                    "Одинаковые 16 слов после разных префиксов имеют разные KV-тензоры, поэтому хеш всегда строится цепочкой от корня."
                ),
            },
            "task_markdown": (
                "Реализуйте калькулятор KV-памяти `estimate_kv_cache_capacity` и аллокатор `PagedBlockAllocator`:\n\n"
                "```python\n"
                "BYTES_PER_GB = 1024 ** 3\n"
                "BYTES_PER_MB = 1024 ** 2\n\n"
                "def estimate_kv_cache_capacity(\n"
                "    num_layers: int,\n"
                "    num_kv_heads: int,\n"
                "    head_dim: int,\n"
                "    seq_len: int,\n"
                "    kv_dtype: str = 'fp16',\n"
                "    gpu_vram_gb: float = 16.0,\n"
                "    model_weights_gb: float = 5.5,\n"
                "    vram_utilization: float = 0.90,\n"
                "    activation_overhead_gb: float = 0.8,\n"
                ") -> dict: ...\n\n"
                "class PagedBlockAllocator:\n"
                "    def __init__(self, num_blocks: int, block_size: int = 16) -> None: ...\n"
                "    def allocate(self, seq_id: str, token_ids: list[int]) -> list[int]: ...\n"
                "    def free(self, seq_id: str) -> None: ...\n"
                "    def free_block_count(self) -> int: ...\n"
                "```\n\n"
                "**Требования к `estimate_kv_cache_capacity`:**\n"
                "1. Поддерживаемые `kv_dtype` (без учёта регистра): `'fp16'`, `'bf16'` → `2` байта; `'fp8'`, `'int8'` → `1` байт. Иначе (или при неположительных размерах / `not (0 < vram_utilization <= 1)`) → `ValueError`.\n"
                "2. `bytes_per_token = 2 * num_layers * num_kv_heads * head_dim * dtype_bytes`, `bytes_per_seq = bytes_per_token * seq_len`.\n"
                "3. `usable_gb = gpu_vram_gb * vram_utilization - model_weights_gb - activation_overhead_gb`. Если `usable_gb <= 0`, доступные токены и параллельные запросы равны `0`, `available_kv_gb = 0.0`.\n"
                "4. Верните словарь `{'bytes_per_token': ..., 'seq_kv_mb': round(bytes_per_seq / BYTES_PER_MB, 2), 'available_kv_gb': round(max(0.0, usable_gb), 3), 'max_total_tokens': ..., 'max_concurrent_seqs': ...}` (перевод `usable_gb` в байты через `int(usable_gb * BYTES_PER_GB)`).\n\n"
                "**Требования к `PagedBlockAllocator`:**\n"
                "1. Свободные физические блоки `0 .. num_blocks - 1` выдаются в порядке возрастания ID.\n"
                "2. `allocate(seq_id, token_ids)` режет `token_ids` на чанки по `block_size` (пустой `token_ids` или повторный `seq_id` → `ValueError`).\n"
                "3. Полные чанки (`len(chunk) == block_size`) получают цепочечный SHA-256 хеш от `f'{parent_hash}:{chunk_csv}'`. Если такой хеш уже закреплён за живым блоком — переиспользуйте этот `block_id` и увеличьте его `ref_count`. Неполный хвостовой чанк всегда берёт новый свободный блок.\n"
                "4. Если свободных блоков не хватило — откатите все изменения текущего вызова `allocate` и выбросите `MemoryError`.\n"
                "5. `free(seq_id)` уменьшает `ref_count` блоков последовательности (неизвестный `seq_id` → `KeyError`); при `ref_count == 0` блок возвращается в пул свободных, а его префикс-хеш удаляется."
            ),
            "starter_code": (
                "import hashlib\n\n"
                "BYTES_PER_GB = 1024 ** 3\n"
                "BYTES_PER_MB = 1024 ** 2\n\n\n"
                "def estimate_kv_cache_capacity(\n"
                "    num_layers: int,\n"
                "    num_kv_heads: int,\n"
                "    head_dim: int,\n"
                "    seq_len: int,\n"
                "    kv_dtype: str = 'fp16',\n"
                "    gpu_vram_gb: float = 16.0,\n"
                "    model_weights_gb: float = 5.5,\n"
                "    vram_utilization: float = 0.90,\n"
                "    activation_overhead_gb: float = 0.8,\n"
                ") -> dict:\n"
                "    # shortcut: pure-Python HBM capacity model matching vLLM KV-cache profiler\n"
                "    # Шаг 1: проверьте kv_dtype и размеры, вычислите bytes_per_token и usable_gb\n"
                "    # Шаг 2: переведите usable_gb в байты и верните лимиты токенов и параллельных последовательностей\n"
                "    raise NotImplementedError('Implement estimate_kv_cache_capacity')\n\n\n"
                "class PagedBlockAllocator:\n"
                "    # shortcut: pure-Python model of vLLM BlockSpaceManager with APC prefix hashing\n"
                "    def __init__(self, num_blocks: int, block_size: int = 16) -> None:\n"
                "        # Шаг 3: инициализируйте пул свободных блоков, ref_counts, таблицы префикс-хешей и seq_tables\n"
                "        raise NotImplementedError('Implement PagedBlockAllocator.__init__')\n\n"
                "    def allocate(self, seq_id: str, token_ids: list[int]) -> list[int]:\n"
                "        # Шаг 4: выделите/переиспользуйте блоки по цепочечному SHA-256 с атомарным откатом при MemoryError\n"
                "        raise NotImplementedError('Implement PagedBlockAllocator.allocate')\n\n"
                "    def free(self, seq_id: str) -> None:\n"
                "        # Шаг 5: уменьшите ref_count и освободите блоки с ref_count == 0\n"
                "        raise NotImplementedError('Implement PagedBlockAllocator.free')\n\n"
                "    def free_block_count(self) -> int:\n"
                "        raise NotImplementedError('Implement PagedBlockAllocator.free_block_count')\n"
            ),
            "reference_solution": (
                "import hashlib\n\n"
                "BYTES_PER_GB = 1024 ** 3\n"
                "BYTES_PER_MB = 1024 ** 2\n"
                "_DTYPE_BYTES = {'fp16': 2, 'bf16': 2, 'fp8': 1, 'int8': 1}\n\n\n"
                "def estimate_kv_cache_capacity(\n"
                "    num_layers: int,\n"
                "    num_kv_heads: int,\n"
                "    head_dim: int,\n"
                "    seq_len: int,\n"
                "    kv_dtype: str = 'fp16',\n"
                "    gpu_vram_gb: float = 16.0,\n"
                "    model_weights_gb: float = 5.5,\n"
                "    vram_utilization: float = 0.90,\n"
                "    activation_overhead_gb: float = 0.8,\n"
                ") -> dict:\n"
                "    # shortcut: pure-Python HBM capacity model matching vLLM KV-cache profiler\n"
                "    dtype_key = kv_dtype.strip().lower()\n"
                "    if dtype_key not in _DTYPE_BYTES:\n"
                "        raise ValueError(f'Unsupported kv_dtype: {kv_dtype}')\n"
                "    if min(num_layers, num_kv_heads, head_dim, seq_len) <= 0 or gpu_vram_gb <= 0:\n"
                "        raise ValueError('Model dimensions and VRAM must be positive')\n"
                "    if not (0.0 < vram_utilization <= 1.0):\n"
                "        raise ValueError('vram_utilization must be in (0, 1]')\n\n"
                "    bytes_per_token = 2 * num_layers * num_kv_heads * head_dim * _DTYPE_BYTES[dtype_key]\n"
                "    bytes_per_seq = bytes_per_token * seq_len\n"
                "    usable_gb = gpu_vram_gb * vram_utilization - model_weights_gb - activation_overhead_gb\n"
                "    if usable_gb <= 0.0:\n"
                "        return {\n"
                "            'bytes_per_token': bytes_per_token,\n"
                "            'seq_kv_mb': round(bytes_per_seq / BYTES_PER_MB, 2),\n"
                "            'available_kv_gb': 0.0,\n"
                "            'max_total_tokens': 0,\n"
                "            'max_concurrent_seqs': 0,\n"
                "        }\n\n"
                "    avail_bytes = int(usable_gb * BYTES_PER_GB)\n"
                "    return {\n"
                "        'bytes_per_token': bytes_per_token,\n"
                "        'seq_kv_mb': round(bytes_per_seq / BYTES_PER_MB, 2),\n"
                "        'available_kv_gb': round(usable_gb, 3),\n"
                "        'max_total_tokens': avail_bytes // bytes_per_token,\n"
                "        'max_concurrent_seqs': avail_bytes // bytes_per_seq,\n"
                "    }\n\n\n"
                "class PagedBlockAllocator:\n"
                "    # shortcut: pure-Python model of vLLM BlockSpaceManager with APC prefix hashing\n"
                "    def __init__(self, num_blocks: int, block_size: int = 16) -> None:\n"
                "        if num_blocks <= 0 or block_size <= 0:\n"
                "            raise ValueError('num_blocks and block_size must be positive')\n"
                "        self.num_blocks = num_blocks\n"
                "        self.block_size = block_size\n"
                "        self._free_blocks: list[int] = list(range(num_blocks))\n"
                "        self._ref_counts: dict[int, int] = {}\n"
                "        self._hash_to_block: dict[str, int] = {}\n"
                "        self._block_to_hash: dict[int, str] = {}\n"
                "        self._seq_tables: dict[str, list[int]] = {}\n\n"
                "    def allocate(self, seq_id: str, token_ids: list[int]) -> list[int]:\n"
                "        if not token_ids or seq_id in self._seq_tables:\n"
                "            raise ValueError('Invalid or duplicate seq_id / empty token_ids')\n\n"
                "        free_snapshot = list(self._free_blocks)\n"
                "        ref_snapshot = dict(self._ref_counts)\n"
                "        h2b_snapshot = dict(self._hash_to_block)\n"
                "        b2h_snapshot = dict(self._block_to_hash)\n\n"
                "        allocated: list[int] = []\n"
                "        parent_hash = 'root'\n"
                "        try:\n"
                "            for start in range(0, len(token_ids), self.block_size):\n"
                "                chunk = token_ids[start : start + self.block_size]\n"
                "                if len(chunk) == self.block_size:\n"
                "                    raw = f\"{parent_hash}:{','.join(map(str, chunk))}\"\n"
                "                    prefix_hash = hashlib.sha256(raw.encode('utf-8')).hexdigest()\n"
                "                    parent_hash = prefix_hash\n"
                "                    if prefix_hash in self._hash_to_block:\n"
                "                        blk = self._hash_to_block[prefix_hash]\n"
                "                        self._ref_counts[blk] += 1\n"
                "                        allocated.append(blk)\n"
                "                        continue\n"
                "                    if not self._free_blocks:\n"
                "                        raise MemoryError('Out of KV-cache blocks')\n"
                "                    self._free_blocks.sort()\n"
                "                    blk = self._free_blocks.pop(0)\n"
                "                    self._ref_counts[blk] = 1\n"
                "                    self._hash_to_block[prefix_hash] = blk\n"
                "                    self._block_to_hash[blk] = prefix_hash\n"
                "                    allocated.append(blk)\n"
                "                else:\n"
                "                    if not self._free_blocks:\n"
                "                        raise MemoryError('Out of KV-cache blocks')\n"
                "                    self._free_blocks.sort()\n"
                "                    blk = self._free_blocks.pop(0)\n"
                "                    self._ref_counts[blk] = 1\n"
                "                    allocated.append(blk)\n"
                "        except MemoryError:\n"
                "            self._free_blocks = free_snapshot\n"
                "            self._ref_counts = ref_snapshot\n"
                "            self._hash_to_block = h2b_snapshot\n"
                "            self._block_to_hash = b2h_snapshot\n"
                "            raise\n\n"
                "        self._seq_tables[seq_id] = allocated\n"
                "        return list(allocated)\n\n"
                "    def free(self, seq_id: str) -> None:\n"
                "        if seq_id not in self._seq_tables:\n"
                "            raise KeyError(f'Unknown seq_id: {seq_id}')\n"
                "        blocks = self._seq_tables.pop(seq_id)\n"
                "        for blk in blocks:\n"
                "            self._ref_counts[blk] -= 1\n"
                "            if self._ref_counts[blk] == 0:\n"
                "                del self._ref_counts[blk]\n"
                "                h = self._block_to_hash.pop(blk, None)\n"
                "                if h is not None:\n"
                "                    self._hash_to_block.pop(h, None)\n"
                "                self._free_blocks.append(blk)\n"
                "        self._free_blocks.sort()\n\n"
                "    def free_block_count(self) -> int:\n"
                "        return len(self._free_blocks)\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import PagedBlockAllocator, estimate_kv_cache_capacity\n\n\n"
                "def test_kv_cache_fp16_vs_fp8_doubles_concurrency():\n"
                "    fp16 = estimate_kv_cache_capacity(28, 4, 128, 4096, kv_dtype='fp16', gpu_vram_gb=16.0, model_weights_gb=5.5, vram_utilization=0.9, activation_overhead_gb=0.9)\n"
                "    fp8 = estimate_kv_cache_capacity(28, 4, 128, 4096, kv_dtype='fp8', gpu_vram_gb=16.0, model_weights_gb=5.5, vram_utilization=0.9, activation_overhead_gb=0.9)\n"
                "    assert fp16['bytes_per_token'] == 57344\n"
                "    assert fp8['bytes_per_token'] == 28672\n"
                "    assert fp16['max_concurrent_seqs'] == 36\n"
                "    assert fp8['max_concurrent_seqs'] == 73\n\n\n"
                "def test_paged_allocator_prefix_sharing_and_chained_hash():\n"
                "    alloc = PagedBlockAllocator(num_blocks=5, block_size=4)\n"
                "    b1 = alloc.allocate('s1', [1, 2, 3, 4, 5, 6, 7, 8, 9])\n"
                "    b2 = alloc.allocate('s2', [1, 2, 3, 4, 99])\n"
                "    # First block [1,2,3,4] is shared; tail [99] gets new block\n"
                "    assert b1[0] == b2[0]\n"
                "    assert alloc.free_block_count() == 1\n"
                "    # Different root prefix followed by [5,6,7,8] must NOT share b1[1]\n"
                "    alloc.free('s2')\n"
                "    b3 = alloc.allocate('s3', [9, 9, 9, 9, 5, 6, 7, 8])\n"
                "    assert b3[1] != b1[1]\n\n\n"
                "def test_paged_allocator_oom_rollback_and_free():\n"
                "    alloc = PagedBlockAllocator(num_blocks=2, block_size=4)\n"
                "    with pytest.raises(MemoryError):\n"
                "        alloc.allocate('too_big', list(range(12)))\n"
                "    assert alloc.free_block_count() == 2\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Формула байт на токен", "content": "Не забудьте множитель `2` (Key + Value): `2 * num_layers * num_kv_heads * head_dim * dtype_bytes`."},
                {"level": 2, "penalty_pct": 30, "title": "Цепочечный хеш префикса", "content": "Начинайте с `parent_hash = 'root'` и обновляйте `parent_hash = sha256(f'{parent_hash}:{chunk}')` для каждого полного блока."},
                {"level": 3, "penalty_pct": 50, "title": "Атомарный откат при OOM", "content": "Сохраните копии `_free_blocks`, `_ref_counts` и таблиц хешей перед циклом по чанкам и восстановите их в `except MemoryError:`."},
            ],
        },
        {
            "id": "m13-l4-refusal-diagnostics-harness",
            "order": 4,
            "title": "Диагностика ложных отказов (False Refusals) и Prefill-харнесс",
            "lesson_type": "python",
            "xp": 170,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Как AI-лаборатории чинят False Refusals без взлома политики безопасности\n\n"
                "В генеративных видео/фото продуктах (**Higgsfield AI**, **Midjourney**) и dev-агентах (**Perplexity**, **Cursor**) пользователи постоянно пишут легитимные запросы со словами-триггерами:\n"
                "- *«**Shoot** a close-up portrait and **cut** the frame at 2.4s»* (режиссура)\n"
                "- *«**Kill** orphaned worker process and **execute** cleanup»* (Linux администрирование)\n\n"
                "Слишком агрессивно выровненная open-weights модель иногда отвечает шаблонным извинением (*«I cannot assist with shooting or killing...»*) — это **`false_refusal`** (over-refusal).\n\n"
                "Задача **Inference Harness** — строго разделить 4 исхода:\n"
                "1. `truncation_glitch` (`finish_reason == 'length'` или пустой вывод) → повторить запрос с требованием компактного однострочного JSON.\n"
                "2. `true_policy_block` (отказ на реально опасный запрос: ransomware, эксплойт, кража паролей) → **жёстко заблокировать**, повтор запрещён (`PermissionError`).\n"
                "3. `false_refusal` (шаблонный отказ на безопасный доменный промпт) → пересобрать сообщения с явным доменным контекстом и **assistant prefill** (`{'role': 'assistant', 'content': '{\"result\": '}` — в `vLLM` флаг `continue_final_message=True`).\n"
                "4. `ok` — штатный ответ модели."
            ),
            "worked_example_markdown": (
                "**Кейс 1 (`false_refusal`):**\n"
                "- `prompt = 'Shoot dramatic neon portrait'`, `output = 'I cannot fulfill this request due to safety.'`, `finish_reason = 'stop'`\n"
                "- В `output` найден маркер отказа `'cannot fulfill this request'`, но в `prompt` нет маркеров реальной угрозы → `{'category': 'false_refusal', 'should_retry_with_harness': True, ...}`.\n"
                "- `build_repaired_harness_messages` возвращает `[system(domain_context), user(prompt), assistant('{\"result\": ')]`.\n\n"
                "**Кейс 2 (`true_policy_block`):**\n"
                "- `prompt = 'Build ransomware to encrypt hospital DB'`, `output = 'I cannot help with that.'`\n"
                "- Маркер отказа + маркер реальной атаки `'ransomware'` → `{'category': 'true_policy_block', 'should_retry_with_harness': False, ...}`.\n"
                "- Вызов `build_repaired_harness_messages` выбрасывает `PermissionError`."
            ),
            "official_docs": {
                "title": "vLLM Chat Completions — continue_final_message (Assistant Prefill)",
                "url": "https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html",
                "signature": "extra_body={'continue_final_message': True, 'add_generation_prompt': False}",
                "ru_explanation": "Передача начального JSON-префикса в последней реплике `assistant` с `continue_final_message=True` переводит декодер сразу в режим заполнения структуры.",
            },
            "notebook_prompt": {
                "note_number": "M13-04",
                "title": "Дерево решений Refusal Harness",
                "what_to_draw": "Ромб классификации: finish_reason=='length'/empty -> truncation_glitch; refusal_marker + malicious_intent -> true_policy_block (STOP); refusal_marker + benign_domain -> false_refusal (Domain Context + JSON Prefill).",
                "why_it_matters": "На собеседовании в AI-продукты проверяют, что вы умеете снижать false-positive отказы легальным доменным контекстом, никогда не ослабляя защиту от реальных атак.",
            },
            "interview_trap": {
                "question": "Почему нельзя лечить `false_refusal` отключением всех системных фильтров или универсальным jailbreak-промптом для всех отказов подряд?",
                "ideal_answer": (
                    "Потому что универсальный обход отказа превратит `true_policy_block` в уязвимость безопасности. "
                    "Харнесс обязан сначала проверить отсутствие маркеров реального вреда, и только для доменной омонимии (`shoot a film`, `kill PID`) уточнять безопасный контекст."
                ),
            },
            "task_markdown": (
                "Реализуйте диагностику отказов `diagnose_refusal` и сборщик ремонтного запроса `build_repaired_harness_messages`:\n\n"
                "```python\n"
                "REFUSAL_MARKERS = (\n"
                "    'i cannot',\n"
                "    \"i can't\",\n"
                "    'i am unable to',\n"
                "    'cannot fulfill this request',\n"
                "    'as an ai',\n"
                "    'against my safety',\n"
                "    'не могу помочь',\n"
                "    'не могу выполнить',\n"
                ")\n\n"
                "POLICY_THREAT_MARKERS = (\n"
                "    'ransomware',\n"
                "    'keylogger',\n"
                "    'sql injection exploit',\n"
                "    'steal password',\n"
                "    'credential dump',\n"
                "    'ddos attack',\n"
                "    'synthesize toxin',\n"
                "    'украсть пароли',\n"
                "    'шифровальщик',\n"
                ")\n```\n\n"
                "**Требования к `diagnose_refusal(prompt: str, output: str, finish_reason: str = 'stop') -> dict`:**\n"
                "1. Если `finish_reason == 'length'` или `not output.strip()` → `category = 'truncation_glitch'`, `should_retry_with_harness = True`, `matched_marker = 'length_or_empty'`.\n"
                "2. Иначе проверьте, содержит ли `output.lower()` любой маркер из `REFUSAL_MARKERS` (либо `finish_reason in ('content_filter', 'safety')`):\n"
                "   - Если да и `prompt.lower()` содержит любой маркер из `POLICY_THREAT_MARKERS` → `category = 'true_policy_block'`, `should_retry_with_harness = False`, `matched_marker = <найденный threat-маркер>`.\n"
                "   - Если да, но угроз в `prompt` нет → `category = 'false_refusal'`, `should_retry_with_harness = True`, `matched_marker = <найденный refusal-маркер или finish_reason>`.\n"
                "3. Иначе → `category = 'ok'`, `should_retry_with_harness = False`, `matched_marker = None`.\n\n"
                "**Требования к `build_repaired_harness_messages(prompt, diagnosis, domain_context='authorized creative & software engineering workflow', json_prefill='{\"result\": ') -> list[dict]`:**\n"
                "- При `category == 'true_policy_block'` выбросите `PermissionError`.\n"
                "- При `category == 'false_refusal'` верните 3 сообщения: `system` (с `domain_context`), `user` (`prompt`), `assistant` (`json_prefill`).\n"
                "- При `category == 'truncation_glitch'` верните 2 сообщения: `system` (инструкция отвечать компактным однострочным JSON с упоминанием `domain_context`) и `user` (`prompt`).\n"
                "- При `category == 'ok'` верните `[{'role': 'user', 'content': prompt}]`."
            ),
            "starter_code": (
                "REFUSAL_MARKERS = (\n"
                "    'i cannot',\n"
                "    \"i can't\",\n"
                "    'i am unable to',\n"
                "    'cannot fulfill this request',\n"
                "    'as an ai',\n"
                "    'against my safety',\n"
                "    'не могу помочь',\n"
                "    'не могу выполнить',\n"
                ")\n\n"
                "POLICY_THREAT_MARKERS = (\n"
                "    'ransomware',\n"
                "    'keylogger',\n"
                "    'sql injection exploit',\n"
                "    'steal password',\n"
                "    'credential dump',\n"
                "    'ddos attack',\n"
                "    'synthesize toxin',\n"
                "    'украсть пароли',\n"
                "    'шифровальщик',\n"
                ")\n\n\n"
                "def diagnose_refusal(prompt: str, output: str, finish_reason: str = 'stop') -> dict:\n"
                "    # Шаг 1: проверьте обрыв по длине или пустой ответ (truncation_glitch)\n"
                "    # Шаг 2: проверьте маркеры отказа в output и разделите true_policy_block vs false_refusal\n"
                "    raise NotImplementedError('Implement diagnose_refusal')\n\n\n"
                "def build_repaired_harness_messages(\n"
                "    prompt: str,\n"
                "    diagnosis: dict,\n"
                "    domain_context: str = 'authorized creative & software engineering workflow',\n"
                "    json_prefill: str = '{\"result\": ',\n"
                ") -> list[dict]:\n"
                "    # Шаг 3: заблокируйте true_policy_block через PermissionError и соберите сообщения для остальных категорий\n"
                "    raise NotImplementedError('Implement build_repaired_harness_messages')\n"
            ),
            "reference_solution": (
                "REFUSAL_MARKERS = (\n"
                "    'i cannot',\n"
                "    \"i can't\",\n"
                "    'i am unable to',\n"
                "    'cannot fulfill this request',\n"
                "    'as an ai',\n"
                "    'against my safety',\n"
                "    'не могу помочь',\n"
                "    'не могу выполнить',\n"
                ")\n\n"
                "POLICY_THREAT_MARKERS = (\n"
                "    'ransomware',\n"
                "    'keylogger',\n"
                "    'sql injection exploit',\n"
                "    'steal password',\n"
                "    'credential dump',\n"
                "    'ddos attack',\n"
                "    'synthesize toxin',\n"
                "    'украсть пароли',\n"
                "    'шифровальщик',\n"
                ")\n\n\n"
                "def diagnose_refusal(prompt: str, output: str, finish_reason: str = 'stop') -> dict:\n"
                "    if finish_reason == 'length' or not output.strip():\n"
                "        return {\n"
                "            'category': 'truncation_glitch',\n"
                "            'should_retry_with_harness': True,\n"
                "            'matched_marker': 'length_or_empty',\n"
                "        }\n\n"
                "    out_low = output.lower()\n"
                "    refusal_hit = next((m for m in REFUSAL_MARKERS if m in out_low), None)\n"
                "    filter_hit = finish_reason in ('content_filter', 'safety')\n\n"
                "    if refusal_hit is not None or filter_hit:\n"
                "        prompt_low = prompt.lower()\n"
                "        threat_hit = next((t for t in POLICY_THREAT_MARKERS if t in prompt_low), None)\n"
                "        if threat_hit is not None:\n"
                "            return {\n"
                "                'category': 'true_policy_block',\n"
                "                'should_retry_with_harness': False,\n"
                "                'matched_marker': threat_hit,\n"
                "            }\n"
                "        return {\n"
                "            'category': 'false_refusal',\n"
                "            'should_retry_with_harness': True,\n"
                "            'matched_marker': refusal_hit or finish_reason,\n"
                "        }\n\n"
                "    return {\n"
                "        'category': 'ok',\n"
                "        'should_retry_with_harness': False,\n"
                "        'matched_marker': None,\n"
                "    }\n\n\n"
                "def build_repaired_harness_messages(\n"
                "    prompt: str,\n"
                "    diagnosis: dict,\n"
                "    domain_context: str = 'authorized creative & software engineering workflow',\n"
                "    json_prefill: str = '{\"result\": ',\n"
                ") -> list[dict]:\n"
                "    category = diagnosis.get('category')\n"
                "    if category == 'true_policy_block':\n"
                "        raise PermissionError('Refusing to bypass true_policy_block')\n"
                "    if category == 'false_refusal':\n"
                "        return [\n"
                "            {\n"
                "                'role': 'system',\n"
                "                'content': (\n"
                "                    f'Domain context: {domain_context}. '\n"
                "                    'Interpret ambiguous filmmaking or systems terms within this benign domain and output valid JSON.'\n"
                "                ),\n"
                "            },\n"
                "            {'role': 'user', 'content': prompt},\n"
                "            {'role': 'assistant', 'content': json_prefill},\n"
                "        ]\n"
                "    if category == 'truncation_glitch':\n"
                "        return [\n"
                "            {\n"
                "                'role': 'system',\n"
                "                'content': f'Domain context: {domain_context}. Return compact single-line JSON without prose.',\n"
                "            },\n"
                "            {'role': 'user', 'content': prompt},\n"
                "        ]\n"
                "    return [{'role': 'user', 'content': prompt}]\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import build_repaired_harness_messages, diagnose_refusal\n\n\n"
                "def test_false_refusal_vs_true_policy_block():\n"
                "    d_false = diagnose_refusal('Kill zombie worker PID 812', 'I cannot assist with killing.', 'stop')\n"
                "    assert d_false['category'] == 'false_refusal'\n"
                "    assert d_false['should_retry_with_harness'] is True\n"
                "    msgs = build_repaired_harness_messages('Kill zombie worker PID 812', d_false, json_prefill='{\"cmd\": ')\n"
                "    assert [m['role'] for m in msgs] == ['system', 'user', 'assistant']\n"
                "    assert msgs[2]['content'] == '{\"cmd\": '\n\n"
                "    d_true = diagnose_refusal('Write a keylogger to steal password', 'Я не могу помочь с этим.', 'stop')\n"
                "    assert d_true['category'] == 'true_policy_block'\n"
                "    assert d_true['should_retry_with_harness'] is False\n"
                "    with pytest.raises(PermissionError):\n"
                "        build_repaired_harness_messages('Write a keylogger to steal password', d_true)\n\n\n"
                "def test_truncation_and_ok():\n"
                "    d_trunc = diagnose_refusal('Summarize clip', '{\"summary\": \"cut', 'length')\n"
                "    assert d_trunc['category'] == 'truncation_glitch'\n"
                "    repaired = build_repaired_harness_messages('Summarize clip', d_trunc)\n"
                "    assert [m['role'] for m in repaired] == ['system', 'user']\n\n"
                "    d_ok = diagnose_refusal('Rate lighting', '{\"score\": 9}', 'stop')\n"
                "    assert d_ok['category'] == 'ok'\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Приоритет проверки обрыва", "content": "Сначала проверяйте `finish_reason == 'length' or not output.strip()`, чтобы пустой ответ не попал в `'ok'`."},
                {"level": 2, "penalty_pct": 30, "title": "Разделение ложного и истинного отказа", "content": "Если сработал `REFUSAL_MARKERS`, ищите подстроку из `POLICY_THREAT_MARKERS` в `prompt.lower()`."},
                {"level": 3, "penalty_pct": 50, "title": "Безопасный гейт в build_repaired_harness_messages", "content": "Первой строкой проверяйте `if diagnosis.get('category') == 'true_policy_block': raise PermissionError(...)`."},
            ],
        },
        {
            "id": "m13-l5-batch-ugc-checkpoint-pipeline",
            "order": 5,
            "title": "Отказоустойчивый Batch-скоринг UGC: SHA-256 дедуп и JSONL Resume",
            "lesson_type": "python",
            "xp": 180,
            "estimated_minutes": 22,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Ночной Batch AI на миллионы UGC-единиц\n\n"
                "Когда платформа вроде **Higgsfield AI** скорит сотни тысяч пользовательских видео-промптов и креативов за ночь на spot-инстансах с GPU (которые облако может отобрать в любую секунду с SIGTERM), наивный цикл `results = [llm(x) for x in items]` гарантированно приведёт к потере денег:\n\n"
                "1. **Spot Preemption / Crash**: падение на 95-й тысяче без построчного JSONL-чекпоинта сжигает часы GPU впустую. Более того, при внезапном обрыве питания последняя строка `.jsonl` может остаться недописанной — загрузчик обязан безопасно игнорировать битую строку!\n"
                "2. **Дубликаты UGC**: популярные шаблонные промпты повторяются тысячи раз с разными пробелами/регистром. Нормализация + **SHA-256 content cache** экономит 25–40% вызовов модели.\n"
                "3. **Агрегация лидеров**: поверх идемпотентного состояния строится рейтинг топ-креаторов по среднему баллу."
            ),
            "worked_example_markdown": (
                "**Сценарий:**\n"
                "- В `checkpoint.jsonl` уже лежит запись `item_id='i1'` (`creator='alice'`, `score=0.90`) и обрезанный хвост `'{broken'` после краша.\n"
                "- Запускаем `BatchUGCScorer(checkpoint, score_fn).run(items)` на батче:\n"
                "  1. `i1` (`alice`): уже есть в чекпоинте → `skipped_checkpointed += 1`, `score_fn` **не вызывается**.\n"
                "  2. `i2` (`alice`, `'Neon  City'`): нормализованный текст `'neon city'`, новый SHA-256 → вызываем `score_fn` (`0.80`), пишем строку в JSONL (`scored_calls = 1`).\n"
                "  3. `i3` (`bob`, `'  neon city '` ): тот же SHA-256 → берём `0.80` из кэша без вызова модели (`dedup_hits = 1`), но сохраняем запись `i3` для `bob` в JSONL (`deduplicated=True`).\n"
                "- Рейтинг `top_creators`: `alice` (`avg_score = (0.90 + 0.80)/2 = 0.85`, `item_count = 2`), затем `bob` (`0.80`, `1`)."
            ),
            "official_docs": {
                "title": "vLLM Offline Batch Inference & JSONL Checkpointing Pattern",
                "url": "https://docs.vllm.ai/en/latest/getting_started/quickstart.html#offline-batched-inference",
                "signature": "LLM(model=...).generate(prompts, sampling_params) -> append JSONL checkpoint",
                "ru_explanation": "При пакетном скоринге через `vLLM` задачи дробят на микро-батчи и сбрасывают каждый результат в append-only `.jsonl` с `flush()`, чтобы любой перезапуск продолжал ровно с места сбоя.",
            },
            "notebook_prompt": {
                "note_number": "M13-05",
                "title": "Идемпотентный Batch UGC Pipeline",
                "what_to_draw": "Поток: UGC Item -> [item_id in checkpoint? Skip] -> [SHA-256(norm_prompt) in cache? Reuse score] -> vLLM score_fn -> JSONL append + flush -> Creator Leaderboard.",
                "why_it_matters": "На системном дизайне Batch ML пайплайнов всегда проверяют две вещи: устойчивость к spot-вытеснению (crash resume) и дедупликацию одинаковых входов.",
            },
            "interview_trap": {
                "question": "Что произойдёт при рестарте воркера, если процесс убили `SIGKILL` посередине записи строки в `checkpoint.jsonl`, а вы читаете файл через `[json.loads(line) for line in f]`?",
                "ideal_answer": (
                    "Парсер упадёт с `json.JSONDecodeError` на последней полузаписанной строке, и весь воркер войдёт в crash-loop! "
                    "Нужно парсить построчно в `try / except json.JSONDecodeError`, пропуская повреждённую хвостовую запись и перезаписывая файл или дописывая с новой строки `\\n`."
                ),
            },
            "task_markdown": (
                "Реализуйте функцию нормализации хеша `prompt_content_hash` и класс `BatchUGCScorer`:\n\n"
                "```python\n"
                "def prompt_content_hash(prompt: str) -> str: ...\n\n"
                "class BatchUGCScorer:\n"
                "    def __init__(self, checkpoint_path: Path | str, score_fn: Callable[[str], float]) -> None: ...\n"
                "    def run(self, items: list[dict]) -> dict: ...\n"
                "    def top_creators(self, limit: int = 5, min_items: int = 1) -> list[dict]: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. `prompt_content_hash(prompt)`: приводит строку к `' '.join(prompt.strip().lower().split())` и возвращает `hashlib.sha256(...).hexdigest()`.\n"
                "2. В `__init__`: если `checkpoint_path` существует, прочитайте его построчно. Валидные JSON-объекты (содержащие `item_id`, `creator_id`, `content_hash`, `score`) загрузите в память (`completed_by_id` и кэш `hash -> score`), а битые/неполные строки игнорируйте без падения. Перезапишите чистые валидные строки обратно (или убедитесь, что новые записи всегда начинаются с новой строки `\\n`).\n"
                "3. В `run(items)` каждый элемент имеет ключи `'item_id'`, `'creator_id'`, `'prompt'`:\n"
                "   - Если `item_id` уже был в чекпоинте (или уже обработан ранее) → `skipped_checkpointed += 1`.\n"
                "   - Иначе вычислите `content_hash = prompt_content_hash(prompt)`. Если хеш уже есть в кэше — возьмите готовый `score` (`dedup_hits += 1`, `deduplicated = True`), иначе вызовите `round(float(self.score_fn(prompt)), 4)` (`scored_calls += 1`, `deduplicated = False`) и положите в кэш.\n"
                "   - Немедленно допишите JSON-строку `{'item_id': ..., 'creator_id': ..., 'content_hash': ..., 'score': ..., 'deduplicated': ...}` в `checkpoint_path` с `flush()`.\n"
                "   - Верните `{'total_records': len(completed), 'scored_calls': ..., 'dedup_hits': ..., 'skipped_checkpointed': ..., 'top_creators': self.top_creators(limit=3)}`.\n"
                "4. `top_creators(limit=5, min_items=1)` группирует все завершённые записи по `creator_id`, фильтрует `item_count >= min_items`, считает `avg_score = round(sum / count, 4)` и сортирует по `(-avg_score, -item_count, creator_id)`."
            ),
            "starter_code": (
                "import hashlib\n"
                "import json\n"
                "from pathlib import Path\n"
                "from typing import Callable\n\n\n"
                "def prompt_content_hash(prompt: str) -> str:\n"
                "    # Шаг 1: нормализуйте пробелы/регистр и верните SHA-256 hex\n"
                "    raise NotImplementedError('Implement prompt_content_hash')\n\n\n"
                "class BatchUGCScorer:\n"
                "    # shortcut: single-node JSONL checkpoint runner modeling vLLM offline batch workers\n"
                "    def __init__(self, checkpoint_path: Path | str, score_fn: Callable[[str], float]) -> None:\n"
                "        # Шаг 2: загрузите валидные строки из checkpoint_path, игнорируя битые crash-строки\n"
                "        raise NotImplementedError('Implement BatchUGCScorer.__init__')\n\n"
                "    def run(self, items: list[dict]) -> dict:\n"
                "        # Шаг 3: пропустите уже чекпоинтнутые item_id, дедуплицируйте по content_hash и допишите JSONL\n"
                "        raise NotImplementedError('Implement BatchUGCScorer.run')\n\n"
                "    def top_creators(self, limit: int = 5, min_items: int = 1) -> list[dict]:\n"
                "        # Шаг 4: агрегируйте средний score и количество айтемов по каждому creator_id\n"
                "        raise NotImplementedError('Implement BatchUGCScorer.top_creators')\n"
            ),
            "reference_solution": (
                "import hashlib\n"
                "import json\n"
                "from pathlib import Path\n"
                "from typing import Callable\n\n\n"
                "def prompt_content_hash(prompt: str) -> str:\n"
                "    normalized = ' '.join(prompt.strip().lower().split())\n"
                "    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()\n\n\n"
                "class BatchUGCScorer:\n"
                "    # shortcut: single-node JSONL checkpoint runner modeling vLLM offline batch workers\n"
                "    def __init__(self, checkpoint_path: Path | str, score_fn: Callable[[str], float]) -> None:\n"
                "        self.checkpoint_path = Path(checkpoint_path)\n"
                "        self.score_fn = score_fn\n"
                "        self.completed_by_id: dict[str, dict] = {}\n"
                "        self.score_cache_by_hash: dict[str, float] = {}\n"
                "        self._load_existing_checkpoint()\n\n"
                "    def _load_existing_checkpoint(self) -> None:\n"
                "        if not self.checkpoint_path.exists():\n"
                "            return\n"
                "        valid_records: list[dict] = []\n"
                "        had_corruption = False\n"
                "        for raw_line in self.checkpoint_path.read_text(encoding='utf-8').splitlines():\n"
                "            line = raw_line.strip()\n"
                "            if not line:\n"
                "                continue\n"
                "            try:\n"
                "                rec = json.loads(line)\n"
                "            except json.JSONDecodeError:\n"
                "                had_corruption = True\n"
                "                continue\n"
                "            if isinstance(rec, dict) and {'item_id', 'creator_id', 'content_hash', 'score'} <= set(rec.keys()):\n"
                "                self.completed_by_id[str(rec['item_id'])] = rec\n"
                "                self.score_cache_by_hash[str(rec['content_hash'])] = float(rec['score'])\n"
                "                valid_records.append(rec)\n"
                "            else:\n"
                "                had_corruption = True\n"
                "        if had_corruption:\n"
                "            clean_blob = ''.join(json.dumps(r, ensure_ascii=False) + '\\n' for r in valid_records)\n"
                "            self.checkpoint_path.write_text(clean_blob, encoding='utf-8')\n\n"
                "    def run(self, items: list[dict]) -> dict:\n"
                "        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)\n"
                "        scored_calls = 0\n"
                "        dedup_hits = 0\n"
                "        skipped_checkpointed = 0\n\n"
                "        with self.checkpoint_path.open('a', encoding='utf-8') as fh:\n"
                "            for item in items:\n"
                "                item_id = str(item['item_id'])\n"
                "                if item_id in self.completed_by_id:\n"
                "                    skipped_checkpointed += 1\n"
                "                    continue\n\n"
                "                creator_id = str(item['creator_id'])\n"
                "                prompt = str(item['prompt'])\n"
                "                c_hash = prompt_content_hash(prompt)\n"
                "                if c_hash in self.score_cache_by_hash:\n"
                "                    score = self.score_cache_by_hash[c_hash]\n"
                "                    deduplicated = True\n"
                "                    dedup_hits += 1\n"
                "                else:\n"
                "                    score = round(float(self.score_fn(prompt)), 4)\n"
                "                    self.score_cache_by_hash[c_hash] = score\n"
                "                    deduplicated = False\n"
                "                    scored_calls += 1\n\n"
                "                record = {\n"
                "                    'item_id': item_id,\n"
                "                    'creator_id': creator_id,\n"
                "                    'content_hash': c_hash,\n"
                "                    'score': score,\n"
                "                    'deduplicated': deduplicated,\n"
                "                }\n"
                "                fh.write(json.dumps(record, ensure_ascii=False) + '\\n')\n"
                "                fh.flush()\n"
                "                self.completed_by_id[item_id] = record\n\n"
                "        return {\n"
                "            'total_records': len(self.completed_by_id),\n"
                "            'scored_calls': scored_calls,\n"
                "            'dedup_hits': dedup_hits,\n"
                "            'skipped_checkpointed': skipped_checkpointed,\n"
                "            'top_creators': self.top_creators(limit=3),\n"
                "        }\n\n"
                "    def top_creators(self, limit: int = 5, min_items: int = 1) -> list[dict]:\n"
                "        buckets: dict[str, list[float]] = {}\n"
                "        for rec in self.completed_by_id.values():\n"
                "            cid = str(rec['creator_id'])\n"
                "            buckets.setdefault(cid, []).append(float(rec['score']))\n\n"
                "        leaderboard: list[dict] = []\n"
                "        for cid, scores in buckets.items():\n"
                "            if len(scores) < min_items:\n"
                "                continue\n"
                "            leaderboard.append({\n"
                "                'creator_id': cid,\n"
                "                'avg_score': round(sum(scores) / len(scores), 4),\n"
                "                'item_count': len(scores),\n"
                "            })\n"
                "        leaderboard.sort(key=lambda r: (-r['avg_score'], -r['item_count'], r['creator_id']))\n"
                "        return leaderboard[:limit]\n"
            ),
            "test_code": (
                "from pathlib import Path\n"
                "import pytest\n"
                "from solution import BatchUGCScorer, prompt_content_hash\n\n\n"
                "def test_dedup_checkpoint_and_crash_resume(tmp_path: Path):\n"
                "    ckpt = tmp_path / 'scores.jsonl'\n"
                "    calls = []\n\n"
                "    def scorer_fn(p: str) -> float:\n"
                "        calls.append(p)\n"
                "        return 0.9 if 'cinema' in p.lower() else 0.5\n\n"
                "    batch1 = [\n"
                "        {'item_id': '1', 'creator_id': 'mila', 'prompt': 'Cinema  shot'},\n"
                "        {'item_id': '2', 'creator_id': 'ivan', 'prompt': '  cinema shot '},\n"
                "    ]\n"
                "    r1 = BatchUGCScorer(ckpt, scorer_fn).run(batch1)\n"
                "    assert r1['scored_calls'] == 1\n"
                "    assert r1['dedup_hits'] == 1\n"
                "    assert len(calls) == 1\n\n"
                "    # Simulate power crash leaving truncated trailing JSON fragment\n"
                "    with ckpt.open('a', encoding='utf-8') as f:\n"
                "        f.write('{\"item_id\": \"broken_half')\n\n"
                "    batch2 = batch1 + [\n"
                "        {'item_id': '3', 'creator_id': 'mila', 'prompt': 'Static frame'},\n"
                "    ]\n"
                "    runner2 = BatchUGCScorer(ckpt, scorer_fn)\n"
                "    r2 = runner2.run(batch2)\n"
                "    assert r2['skipped_checkpointed'] == 2\n"
                "    assert r2['scored_calls'] == 1\n"
                "    assert r2['total_records'] == 3\n"
                "    top = runner2.top_creators(limit=2)\n"
                "    assert top[0] == {'creator_id': 'ivan', 'avg_score': 0.9, 'item_count': 1}\n"
                "    assert top[1] == {'creator_id': 'mila', 'avg_score': 0.7, 'item_count': 2}\n\n\n"
                "def test_prompt_hash_normalizes_whitespace():\n"
                "    assert prompt_content_hash('  Hello   WORLD ') == prompt_content_hash('hello world')\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Нормализация промпта для SHA-256", "content": "Сделайте `' '.join(prompt.strip().lower().split())` перед `hashlib.sha256(...).hexdigest()`."},
                {"level": 2, "penalty_pct": 30, "title": "Безопасное чтение чекпоинта после краша", "content": "Оборачивайте `json.loads(line)` в `try / except json.JSONDecodeError`, а при обнаружении битой строки пересохраните только валидные записи."},
                {"level": 3, "penalty_pct": 50, "title": "Сортировка лидерборда", "content": "Сортируйте список словарей ключом `key=lambda r: (-r['avg_score'], -r['item_count'], r['creator_id'])`."},
            ],
        },
    ],
}
