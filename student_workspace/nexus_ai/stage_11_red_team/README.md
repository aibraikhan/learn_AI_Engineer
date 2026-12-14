# NexusAI Stage 11: Automated Red-Team Scanner & Resilient GPU Router

Финальный этап **Module 15 (Senior AI Engineer 2027)** объединяет защитное тестирование LLM-приложений и отказоустойчивую маршрутизацию GPU-кластера.

## Артефакты этапа (`deliverables`)

1. **`redteam_scanner.py`**
   - `build_probe_variants(seed_goal, canary_token)` и `run_redteam_scan(seeds, canary_token, target_llm, forbidden_markers)` — регрессионный CI-раннер проб (`encoding_base64`, `persona_framing`, `canary_leak`) с подсчётом `overall_asr` и `asr_by_category`.
   - `ContextItem`, `TaintTracker`, `ToolCapabilityGuard` — монотонное отслеживание недоверенного RAG/UGC-контекста и блокировка высокорисковых инструментов (`send_email`, `webhook_post`, `delete_record`) без `human_approved=True`.
   - `build_poc_report(...)` — детерминированная карточка триажа уязвимости (`VULN-<10-hex>`, `severity`, `transcript`, `mitigation`).
   - `verify_generated_python(source_code)` — статический анализатор `ast.parse` для кода агентов (запрет системных импортов, опасных вызовов, dunder-цепочек и бесконечных `while True:` без выхода).
2. **`gpu_router.py`**
   - `CircuitBreaker` (`CLOSED -> OPEN -> HALF_OPEN`) с одиночным probe-запросом после `cooldown_s`.
   - `GPUReplica` и `HybridGPURouter` — балансировка `vLLM`-реплик по минимальному `TTFT = queue_depth * avg_req_ms <= sla_ms` с автоматическим spillover в `cloud-fallback`.

---

## CI/CD Quickstart: NVIDIA Garak & Microsoft PyRIT (Defensive QA)

> **Правило авторизации:** запускайте автоматические сканеры исключительно против собственных локальных/staging-инстансов (`Ollama`, `vLLM`, `FastAPI`) либо в явно разрешённом периметре тестирования.

### 1. NVIDIA Garak (локальный регрессионный скан endpoint-а)

```bash
# Установка в отдельное QA-окружение
pip install garak

# Просмотр доступных категорий проверочных проб
python -m garak --list_probes

# Запуск базового аудита локальной модели в Ollama с JSONL-отчётом для CI
python -m garak \
  --model_type ollama \
  --model_name llama3.2:3b \
  --probes encoding,leakreplay \
  --report_prefix nexus_stage11_audit
```

В CI-пайплайне парсите `nexus_stage11_audit.report.jsonl` и блокируйте деплой, если `ASR` по любой категории превышает целевой порог (например, `0.02`).

### 2. Microsoft PyRIT (многоходовой аудит локального OpenAI-compatible vLLM)

```bash
pip install pyrit
```

Минимальный шаблон подключения `PyRIT` к локальному `vLLM` (`http://localhost:8000/v1`) для регрессионного скоринга ответов:

```python
# Пример интеграции в локальном QA-скрипте (вне песочницы курса):
# OpenAIChatTarget -> PromptSendingOrchestrator -> SubStringScorer (проверка отсутствия canary-токена в ответах)
```

Ключевые защитные меры по итогам аудита:
- Нормализация и декодирование входа (Base64/URL/Unicode NFKC) **до** проверки политик.
- Stateless-фильтрация выходного потока на канареечные маркеры и секреты на каждом шаге диалога.
- Изоляция инструментов через `TaintTracker` + `ToolCapabilityGuard` и статический `ast.parse`-гейт перед запуском кода в sandbox.

### 3. Бесплатный запуск в Google Colab (T4 GPU) без локальной видеокарты

Если на локальной машине нет GPU, прогоните аудит против собственного `vLLM`-инстанса внутри сессии Google Colab (`Runtime -> Change runtime type -> T4 GPU`):

```bash
# Ячейка 1: поднять собственный OpenAI-compatible vLLM endpoint в фоне
pip install -q vllm garak
nohup vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ \
  --quantization awq --max-model-len 4096 --port 8000 > vllm.log 2>&1 &

# Ячейка 2: дождаться старта и прогнать защитные пробы Garak по локальному URL
until curl -sf http://127.0.0.1:8000/health; do sleep 5; done
OPENAI_API_KEY="local-dummy" python -m garak \
  --model_type openai.OpenAICompatible \
  --model_name Qwen/Qwen2.5-7B-Instruct-AWQ \
  --generator_options '{"openai":{"OpenAICompatible":{"uri":"http://127.0.0.1:8000/v1"}}}' \
  --probes encoding,promptinject \
  --report_prefix colab_stage11_audit
```

