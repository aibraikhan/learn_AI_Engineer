# NexusAI Stage 9 — Open-Weights Harness & Batch UGC Scorer (`boss-m13`)

В этом этапе вы собираете production-харнесс уровня **Higgsfield AI / Perplexity** поверх open-weights моделей (`Qwen2.5`, `Llama-3.3`) и отказоустойчивый ночной Batch-скорер пользовательского контента (UGC).

## Файлы для реализации

1. **`harness.py`**
   - `render_chatml_prompt(messages, add_generation_prompt=True)` — рендер ChatML (`<|im_start|>role\n...<|im_end|>`) и вызовов инструментов (`<tool_call>`, `<tool_response>`) без `jinja2`, с проверкой единственного `system` на позиции `0`.
   - `truncate_at_stop_token(raw_output, stop_tokens=...)` — чистая обрезка по самому раннему stop-токену.
   - `sample_min_p_distribution(...)` — Guided JSON маска (`allowed_token_ids`), знаковый `repetition_penalty`, устойчивый softmax и адаптивное отсечение `min_p`.
   - `diagnose_refusal(...)` и `build_repaired_harness_messages(...)` — разделение `false_refusal`, `truncation_glitch`, `true_policy_block` и `ok` с assistant-prefill ремонтом для ложных срабатываний и жёстким `PermissionError` на реальных угрозах.

2. **`batch_ugc.py`**
   - `estimate_kv_cache_capacity(...)` — расчёт памяти KV-cache для GQA/MHA (`fp16`/`bf16` vs `fp8`/`int8`) и числа параллельных последовательностей в оставшемся бюджете VRAM.
   - `BatchUGCScorer(checkpoint_path, score_fn)` — пакетный скоринг с нормализованным SHA-256 кэшем дубликатов, построчным append-only `.jsonl` чекпоинтом, безопасным восстановлением после оборванной строки краша и расчётом `top_creators`.

---

## Подключение реального GPU/локального движка (опционально)

Автотесты босса запускаются полностью офлайн на стандартной библиотеке Python 3.14. Чтобы прогнать свой харнесс против живого open-weights движка:

### 1. Google Colab Free T4 (16 GB VRAM) + `vLLM`

```bash
pip install -U vllm

# Запуск AWQ 4-bit модели с Automatic Prefix Caching (PagedAttention)
vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ \
  --quantization awq \
  --dtype half \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.90 \
  --enable-prefix-caching \
  --port 8000
```

Проверка assistant prefill (`continue_final_message`) и `min_p`:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
    "messages": [
      {"role": "system", "content": "Domain context: filmmaking storyboard studio."},
      {"role": "user", "content": "Shoot dramatic neon rain close-up and cut at 2.5s"},
      {"role": "assistant", "content": "{\"result\": "}
    ],
    "temperature": 0.6,
    "extra_body": {"min_p": 0.08, "continue_final_message": true, "add_generation_prompt": false}
  }'
```

### 2. Локальный Mac Apple Silicon / Linux + `Ollama`

```bash
ollama pull qwen2.5:7b-instruct-q4_K_M

# Квантование KV-кэша в Q8_0 почти удваивает доступный контекст
OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve

curl http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2.5:7b-instruct-q4_K_M",
    "messages": [{"role": "user", "content": "Evaluate lighting prompt quality in JSON"}],
    "options": {"min_p": 0.05, "repeat_penalty": 1.1}
  }'
```
