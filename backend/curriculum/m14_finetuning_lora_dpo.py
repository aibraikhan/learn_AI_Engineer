"""Module 14: Fine-Tuning (LoRA / QLoRA / DPO) & Dataset Engineering."""

from __future__ import annotations

MODULE: dict = {
    "id": "m14-finetuning-lora-dpo",
    "order": 14,
    "code": "M14",
    "tier": "senior",
    "title": "Fine-Tuning (LoRA / QLoRA / DPO) и Датасет-инженерия",
    "subtitle": "От механики Self-Attention (QKᵀ/√d) и выбора Classical ML vs LLM до чистки SFT-датасетов от утечек, математики LoRA-матриц, 4-bit QLoRA бюджета VRAM, выравнивания через DPO и гейта против catastrophic forgetting.",
    "grade_unlocked": "L8: Senior: Open-Weights & LoRA",
    "skills": [
        "SFT Dataset Dedup & Leakage Guard",
        "LoRA Low-Rank Forward & Merge",
        "QLoRA Block Quantization & VRAM",
        "DPO Preference Loss",
        "Adapter Promotion & Forgetting Gate",
        "Scaled Dot-Product Self-Attention & Causal Masking",
        "Binary ML Metrics (Precision/Recall/F1/ROC-AUC) & Classical ML vs LLM Gate",
    ],
    "ai_setup_required": "optional_gemini_or_gguf",
    "boss": {
        "id": "boss-m14",
        "title": "NexusAI Stage 10: SFT/DPO Dataset Pipeline & LoRA Adapter Gate",
        "workspace_dir": "student_workspace/nexus_ai/stage_10_lora_dpo",
        "xp_reward": 420,
        "deliverables": ["lora_math.py", "dataset_pipeline.py"],
        "description_markdown": (
            "## Босс-проект Stage 10: NexusAI SFT/DPO Dataset Pipeline & LoRA Adapter Gate\n\n"
            "В production AI-командах 80% успеха дообучения решается **до запуска GPU**: чисткой SFT/DPO датасетов от train/eval утечек, точным расчётом QLoRA VRAM бюджета и автоматическим гейтом регрессий, блокирующим адаптеры с **catastrophic forgetting**.\n\n"
            "Реализуйте два модуля в `student_workspace/nexus_ai/stage_10_lora_dpo/`:\n\n"
            "1. **`lora_math.py`**:\n"
            "   - `LoRALinear(W, r, alpha=16.0, A=None, B=None)` — замороженная матрица `W (d_out x d_in)`, низкоранговые матрицы `A (r x d_in)` и нулевая `B (d_out x r)`, `forward(x)`, `merge_weights()` и `trainable_ratio_pct()`.\n"
            "   - `quantize_blockwise_int4(weights, block_size=4)`, `dequantize_blockwise_int4(quantized)`, `quantization_mse(orig, rec)` и `estimate_training_vram_gb(num_params_b, mode='qlora', trainable_ratio=0.01, activation_gb=2.0)`.\n"
            "   - `compute_dpo_loss(pi_chosen_logp, pi_rejected_logp, ref_chosen_logp, ref_rejected_logp, beta=0.1)` — численно стабильный расчёт `(loss, chosen_reward, rejected_reward, margin)`.\n"
            "2. **`dataset_pipeline.py`**:\n"
            "   - `curate_sft_dataset(raw_examples, eval_prompts, dedup_threshold=0.80, leakage_threshold=0.70)` — валидация ролей, фильтрация train/eval утечек и near-duplicate дедупликация по символьным 3-граммам Жаккара.\n"
            "   - `validate_dpo_triples(triples)` — очистка пар предпочтений `(prompt, chosen, rejected)` от пустых и вырожденных (`chosen == rejected`) примеров.\n"
            "   - `recommend_adaptation_strategy(...)` и `evaluate_adapter_promotion(base_scores, adapter_scores, min_domain_gain=0.03, max_general_drop=0.02)` — релизный гейт адаптера.\n\n"
            "---\n\n"
            "### Реальный рецепт обучения на Google Colab Free T4 (`Unsloth` + HuggingFace `TRL`)\n\n"
            "После того как ваш `dataset_pipeline.py` подготовил чистые `sft_clean.jsonl` и `dpo_clean.jsonl`, реальное QLoRA SFT + DPO дообучение `Qwen2.5-7B-Instruct` на одной бесплатной T4 (16 GB VRAM) запускается так:\n\n"
            "```bash\n"
            "pip install -U \"unsloth[colab-new]\" trl peft transformers datasets bitsandbytes\n"
            "```\n\n"
            "```python\n"
            "from datasets import load_dataset\n"
            "from unsloth import FastLanguageModel\n"
            "from trl import SFTConfig, SFTTrainer, DPOConfig, DPOTrainer\n\n"
            "# 1. 4-bit QLoRA загрузка (~5.2 GB VRAM)\n"
            "model, tokenizer = FastLanguageModel.from_pretrained(\n"
            "    model_name='unsloth/Qwen2.5-7B-Instruct-bnb-4bit',\n"
            "    max_seq_length=2048,\n"
            "    load_in_4bit=True,\n"
            ")\n"
            "model = FastLanguageModel.get_peft_model(\n"
            "    model,\n"
            "    r=16,\n"
            "    lora_alpha=32,\n"
            "    target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj'],\n"
            ")\n\n"
            "# 2. SFT этап на очищенном датасете\n"
            "sft_ds = load_dataset('json', data_files='sft_clean.jsonl', split='train')\n"
            "SFTTrainer(\n"
            "    model=model,\n"
            "    tokenizer=tokenizer,\n"
            "    train_dataset=sft_ds,\n"
            "    args=SFTConfig(output_dir='./out_sft', per_device_train_batch_size=2, gradient_accumulation_steps=4, max_steps=120, learning_rate=2e-4, fp16=True),\n"
            ").train()\n\n"
            "# 3. DPO этап выравнивания отказов и тона (ref_model=None использует замороженные веса базы без копии модели!)\n"
            "dpo_ds = load_dataset('json', data_files='dpo_clean.jsonl', split='train')\n"
            "DPOTrainer(\n"
            "    model=model,\n"
            "    ref_model=None,\n"
            "    tokenizer=tokenizer,\n"
            "    train_dataset=dpo_ds,\n"
            "    args=DPOConfig(output_dir='./out_dpo', beta=0.1, per_device_train_batch_size=1, gradient_accumulation_steps=4, max_steps=80, learning_rate=5e-6),\n"
            ").train()\n\n"
            "# 4. Слияние адаптера (W_merged = W + alpha/r * B @ A) для vLLM или GGUF\n"
            "model.save_pretrained_merged('nexus-qwen2.5-7b-merged', tokenizer, save_method='merged_16bit')\n"
            "```\n\n"
            "Все тесты босса работают мгновенно и детерминированно на чистом Python 3.14 stdlib."
        ),
        "notebook_blueprint": (
            "Нарисуйте жизненный цикл Fine-Tuning: Raw Logs -> 3-gram Dedup & Eval Leakage Filter -> "
            "4-bit QLoRA SFT (Frozen INT4 W + FP16 B@A) -> DPO Preference Margin (beta * log-ratio) -> "
            "Forgetting Gate (Domain Gain >= +3% AND General Drop <= 2%) -> Merge Weights into vLLM."
        ),
        "test_code": '''import pytest

from lora_math import (
    LoRALinear,
    compute_dpo_loss,
    dequantize_blockwise_int4,
    estimate_training_vram_gb,
    quantization_mse,
    quantize_blockwise_int4,
)
from dataset_pipeline import (
    curate_sft_dataset,
    evaluate_adapter_promotion,
    recommend_adaptation_strategy,
    validate_dpo_triples,
)


def test_lora_zero_init_forward_and_merge():
    W = [[1.0, 2.0, -1.0], [0.5, -1.5, 2.0]]
    A = [[0.2, -0.1, 0.4], [0.5, 0.3, -0.2]]
    layer = LoRALinear(W, r=2, alpha=4.0, A=A)
    x = [2.0, -1.0, 3.0]
    # Before B is trained (B == 0), output equals base W @ x
    assert layer.forward(x) == pytest.approx([-3.0, 8.5])

    B = [[1.0, -0.5], [0.25, 0.5]]
    trained = LoRALinear(W, r=2, alpha=4.0, A=A, B=B)
    y_lora = trained.forward(x)
    W_merged = trained.merge_weights()
    y_merged = [
        sum(W_merged[i][j] * x[j] for j in range(3))
        for i in range(2)
    ]
    assert y_lora == pytest.approx(y_merged)
    assert trained.trainable_ratio_pct() > 0.0


def test_qlora_int4_and_vram_budget():
    weights = [1.4, -0.7, 0.35, 0.0, 7.0, -3.5, 1.0, -1.0]
    q = quantize_blockwise_int4(weights, block_size=4)
    rec = dequantize_blockwise_int4(q)
    assert quantization_mse(weights, rec) < 0.05

    full_7b = estimate_training_vram_gb(7.0, mode="full_fp16")
    qlora_7b = estimate_training_vram_gb(7.0, mode="qlora", trainable_ratio=0.01, activation_gb=2.0)
    assert full_7b["fits_colab_t4_16gb"] is False
    assert qlora_7b["fits_colab_t4_16gb"] is True
    assert qlora_7b["total_gb"] < 8.0


def test_dpo_loss_and_triple_validation():
    loss_good, c_rew, r_rew, margin = compute_dpo_loss(
        pi_chosen_logp=-10.0,
        pi_rejected_logp=-18.0,
        ref_chosen_logp=-12.0,
        ref_rejected_logp=-12.0,
        beta=0.1,
    )
    assert margin == pytest.approx(0.8)
    assert c_rew > r_rew
    assert loss_good < 0.4

    triples = [
        {"prompt": "Shoot portrait", "chosen": '{"ok": true}', "rejected": "I cannot help."},
        {"prompt": "Dup", "chosen": "same", "rejected": "  SAME "},
        {"prompt": "", "chosen": "a", "rejected": "b"},
    ]
    clean_triples = validate_dpo_triples(triples)
    assert len(clean_triples) == 1


def test_sft_curation_and_forgetting_gate():
    raw = [
        {"messages": [{"role": "user", "content": "Convert SQL query for orders table"}, {"role": "assistant", "content": "SELECT * FROM orders;"}]},
        {"messages": [{"role": "user", "content": "Convert  SQL query for orders  table!"}, {"role": "assistant", "content": "SELECT 1;"}]},
        {"messages": [{"role": "user", "content": "Eval benchmark secret question 42"}, {"role": "assistant", "content": "42"}]},
        {"messages": [{"role": "user", "content": "No assistant turn"}]},
    ]
    curated = curate_sft_dataset(raw, eval_prompts=["Eval benchmark secret question 42"])
    assert curated["stats"]["kept"] == 1
    assert curated["stats"]["dropped_invalid"] == 1
    assert curated["stats"]["dropped_eval_leakage"] == 1
    assert curated["stats"]["dropped_duplicates"] == 1

    assert recommend_adaptation_strategy(
        needs_fresh_facts=True,
        labeled_sft_examples=5000,
        preference_pairs=1000,
        style_or_format_drift=True,
    ) == "rag"

    gate_block = evaluate_adapter_promotion(
        base_scores={"domain": {"json_schema": 0.72}, "general": {"mmlu": 0.70, "coding": 0.65}},
        adapter_scores={"domain": {"json_schema": 0.85}, "general": {"mmlu": 0.64, "coding": 0.65}},
        min_domain_gain=0.03,
        max_general_drop=0.02,
    )
    assert gate_block["promoted"] is False
    assert gate_block["catastrophic_forgetting"] is True
    assert gate_block["regressed_benchmarks"] == ["mmlu"]
''',
    },
    "lessons": [
        {
            "id": "m14-l1-sft-dataset-dedup-leakage",
            "order": 1,
            "title": "Датасет-инженерия SFT: 3-gram дедупликация и защита от Train/Eval утечек",
            "lesson_type": "python",
            "xp": 165,
            "estimated_minutes": 18,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Мусор и утечки в SFT убивают модель быстрее плохих гиперпараметров\n\n"
                "Три главные ошибки при подготовке датасета для Supervised Fine-Tuning (SFT):\n"
                "1. **Битая структура диалога**: примеры без финального ответа `assistant` (или с пустым `content`) дают нулевой/мусорный лосс при маскировании `labels = -100` на промпте.\n"
                "2. **Train/Eval Leakage (Data Contamination)**: если вопросы из вашего golden eval-бенчмарка (даже слегка перефразированные) попали в `train`, метрики взлетят до 99%, но в проде модель провалится.\n"
                "3. **Near-Duplicates**: 500 почти одинаковых логов заставляют LoRA-адаптер переобучиться (memorization) на одну фразу и деградировать на остальных задачах.\n\n"
                "Быстрый и надёжный индустриальный фильтр без внешних эмбеддингов — **символьные 3-граммы + коэффициент Жаккара**:\n"
                "$$J(A, B) = \\frac{|A \\cap B|}{|A \\cup B|}$$"
            ),
            "worked_example_markdown": (
                "**Разбор на примере:**\n"
                "- `text_1 = 'Parse JSON invoice'`, нормализация → `'parse json invoice'`, множество 3-грамм: `{'par', 'ars', ..., 'ice'}` (16 штук).\n"
                "- Если в `eval_prompts` есть `'Parse JSON invoice #2'`, пересечение их 3-грамм даёт `Jaccard ≈ 0.84 >= leakage_threshold (0.70)` → пример **удаляется как утечка** (`dropped_eval_leakage += 1`).\n"
                "- Если следующий валидный пример имеет `Jaccard >= dedup_threshold (0.80)` с уже принятым примером в `kept` → он **удаляется как дубликат** (`dropped_duplicates += 1`)."
            ),
            "official_docs": {
                "title": "HuggingFace TRL — SFTTrainer Dataset Formatting",
                "url": "https://huggingface.co/docs/trl/sft_trainer",
                "signature": "{'messages': [{'role': 'user', 'content': ...}, {'role': 'assistant', 'content': ...}]}",
                "ru_explanation": "`SFTTrainer` принимает список диалогов в формате `messages` и обучает модель предсказывать целевые реплики `assistant`.",
            },
            "notebook_prompt": {
                "note_number": "M14-01",
                "title": "Воронка очистки SFT-датасета",
                "what_to_draw": "Конвейер из 3 ворот: Raw Logs -> [1. Role & Non-Empty Assistant Check] -> [2. Eval Leakage Guard J(x, eval) < 0.70] -> [3. Near-Dedup J(x, kept) < 0.80] -> Clean SFT JSONL.",
                "why_it_matters": "На интервью в AI-лаборатории вопрос «Откуда у вашей модели +25% на бенчмарке после ночи SFT?» почти всегда проверяет, вспомните ли вы про проверку data contamination.",
            },
            "interview_trap": {
                "question": "Почему точного сравнения строк `train_prompt not in eval_set` недостаточно для защиты от утечки бенчмарка?",
                "ideal_answer": (
                    "Достаточно лишнего пробела, знака препинания или изменённого числа/даты в логе, чтобы `exact match` пропустил утечку. "
                    "Нужна n-граммная (Jaccard / MinHash / ROUGE-L) или семантическая фильтрация с запасом порога (`0.65–0.75`)."
                ),
            },
            "task_markdown": (
                "Реализуйте функции `char_ngrams`, `jaccard_similarity` и пайплайн `curate_sft_dataset`:\n\n"
                "```python\n"
                "def char_ngrams(text: str, n: int = 3) -> set[str]: ...\n"
                "def jaccard_similarity(a: set[str], b: set[str]) -> float: ...\n\n"
                "def curate_sft_dataset(\n"
                "    raw_examples: list[dict],\n"
                "    eval_prompts: list[str],\n"
                "    dedup_threshold: float = 0.80,\n"
                "    leakage_threshold: float = 0.70,\n"
                ") -> dict: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. `char_ngrams(text, n=3)`: нормализует `norm = ' '.join(text.strip().lower().split())`. Если строка пустая — `set()`; если `len(norm) < n` — `{norm}`; иначе все подстроки длины `n`.\n"
                "2. `jaccard_similarity(a, b)`: если оба множества пусты — `1.0`; если одно пусто — `0.0`; иначе `len(a & b) / len(a | b)`.\n"
                "3. В `curate_sft_dataset` каждый элемент проверяется строго по порядку:\n"
                "   - **Валидность (`dropped_invalid`)**: `ex.get('messages')` — непустой список словарей, в нём есть хотя бы одно сообщение `'user'` с непустым `content.strip()`, хотя бы одно `'assistant'` с непустым `content.strip()`, и **последнее сообщение** имеет `role == 'assistant'` с непустым `content.strip()`.\n"
                "   - Канонический пользовательский запрос собирается как `' '.join(m['content'].strip() for m in msgs if m.get('role') == 'user' and str(m.get('content', '')).strip())`.\n"
                "   - **Утечка eval (`dropped_eval_leakage`)**: если 3-граммный Jaccard канонического запроса с любым элементом `eval_prompts` `>= leakage_threshold` — отбросить.\n"
                "   - **Дедупликация (`dropped_duplicates`)**: если 3-граммный Jaccard канонического запроса с любым уже оставленным примером `>= dedup_threshold` — отбросить.\n"
                "4. Верните `{'clean_examples': kept, 'stats': {'total_in': len(raw_examples), 'kept': len(kept), 'dropped_invalid': ..., 'dropped_eval_leakage': ..., 'dropped_duplicates': ...}}`."
            ),
            "starter_code": (
                "def char_ngrams(text: str, n: int = 3) -> set[str]:\n"
                "    # Шаг 1: нормализуйте пробелы и регистр, верните множество символьных n-грамм\n"
                "    raise NotImplementedError('Implement char_ngrams')\n\n\n"
                "def jaccard_similarity(a: set[str], b: set[str]) -> float:\n"
                "    # Шаг 2: вычислите |a & b| / |a | b| с обработкой пустых множеств\n"
                "    raise NotImplementedError('Implement jaccard_similarity')\n\n\n"
                "def curate_sft_dataset(\n"
                "    raw_examples: list[dict],\n"
                "    eval_prompts: list[str],\n"
                "    dedup_threshold: float = 0.80,\n"
                "    leakage_threshold: float = 0.70,\n"
                ") -> dict:\n"
                "    # Шаг 3: проверьте структуру messages, затем утечку против eval_prompts, затем дубликаты против kept\n"
                "    raise NotImplementedError('Implement curate_sft_dataset')\n"
            ),
            "reference_solution": (
                "def char_ngrams(text: str, n: int = 3) -> set[str]:\n"
                "    if n <= 0:\n"
                "        raise ValueError('n must be positive')\n"
                "    norm = ' '.join(text.strip().lower().split())\n"
                "    if not norm:\n"
                "        return set()\n"
                "    if len(norm) < n:\n"
                "        return {norm}\n"
                "    return {norm[i : i + n] for i in range(len(norm) - n + 1)}\n\n\n"
                "def jaccard_similarity(a: set[str], b: set[str]) -> float:\n"
                "    if not a and not b:\n"
                "        return 1.0\n"
                "    if not a or not b:\n"
                "        return 0.0\n"
                "    return len(a & b) / len(a | b)\n\n\n"
                "def _extract_valid_user_prompt(example: dict) -> str | None:\n"
                "    msgs = example.get('messages')\n"
                "    if not isinstance(msgs, list) or not msgs:\n"
                "        return None\n"
                "    for m in msgs:\n"
                "        if not isinstance(m, dict):\n"
                "            return None\n"
                "    last = msgs[-1]\n"
                "    if last.get('role') != 'assistant' or not str(last.get('content', '') or '').strip():\n"
                "        return None\n"
                "    user_parts = [\n"
                "        str(m.get('content', '')).strip()\n"
                "        for m in msgs\n"
                "        if m.get('role') == 'user' and str(m.get('content', '') or '').strip()\n"
                "    ]\n"
                "    if not user_parts:\n"
                "        return None\n"
                "    return ' '.join(user_parts)\n\n\n"
                "def curate_sft_dataset(\n"
                "    raw_examples: list[dict],\n"
                "    eval_prompts: list[str],\n"
                "    dedup_threshold: float = 0.80,\n"
                "    leakage_threshold: float = 0.70,\n"
                ") -> dict:\n"
                "    eval_ngram_sets = [char_ngrams(p, 3) for p in eval_prompts if p.strip()]\n"
                "    kept: list[dict] = []\n"
                "    kept_ngrams: list[set[str]] = []\n"
                "    dropped_invalid = 0\n"
                "    dropped_eval_leakage = 0\n"
                "    dropped_duplicates = 0\n\n"
                "    for ex in raw_examples:\n"
                "        user_prompt = _extract_valid_user_prompt(ex) if isinstance(ex, dict) else None\n"
                "        if user_prompt is None:\n"
                "            dropped_invalid += 1\n"
                "            continue\n\n"
                "        cand_ngrams = char_ngrams(user_prompt, 3)\n"
                "        if any(jaccard_similarity(cand_ngrams, ev) >= leakage_threshold for ev in eval_ngram_sets):\n"
                "            dropped_eval_leakage += 1\n"
                "            continue\n\n"
                "        if any(jaccard_similarity(cand_ngrams, prev) >= dedup_threshold for prev in kept_ngrams):\n"
                "            dropped_duplicates += 1\n"
                "            continue\n\n"
                "        kept.append(ex)\n"
                "        kept_ngrams.append(cand_ngrams)\n\n"
                "    return {\n"
                "        'clean_examples': kept,\n"
                "        'stats': {\n"
                "            'total_in': len(raw_examples),\n"
                "            'kept': len(kept),\n"
                "            'dropped_invalid': dropped_invalid,\n"
                "            'dropped_eval_leakage': dropped_eval_leakage,\n"
                "            'dropped_duplicates': dropped_duplicates,\n"
                "        },\n"
                "    }\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import char_ngrams, curate_sft_dataset, jaccard_similarity\n\n\n"
                "def test_curation_filters_invalid_leakage_and_near_dups():\n"
                "    raw = [\n"
                "        {'messages': [{'role': 'user', 'content': 'Generate Python dataclass for Order'}, {'role': 'assistant', 'content': 'class Order: ...'}]},\n"
                "        {'messages': [{'role': 'user', 'content': 'Generate  Python dataclass for Order!'}, {'role': 'assistant', 'content': 'dup'}]},\n"
                "        {'messages': [{'role': 'user', 'content': 'Classify sentiment of movie review #9'}, {'role': 'assistant', 'content': 'positive'}]},\n"
                "        {'messages': [{'role': 'user', 'content': 'Missing assistant reply'}]},\n"
                "        {'messages': [{'role': 'assistant', 'content': 'No user question'}]},\n"
                "    ]\n"
                "    res = curate_sft_dataset(raw, eval_prompts=['Classify sentiment of movie review #8'])\n"
                "    assert res['stats'] == {\n"
                "        'total_in': 5,\n"
                "        'kept': 1,\n"
                "        'dropped_invalid': 2,\n"
                "        'dropped_eval_leakage': 1,\n"
                "        'dropped_duplicates': 1,\n"
                "    }\n\n\n"
                "def test_short_ngrams_and_jaccard_edges():\n"
                "    assert char_ngrams('Hi', 3) == {'hi'}\n"
                "    assert char_ngrams('   ', 3) == set()\n"
                "    assert jaccard_similarity(set(), set()) == 1.0\n"
                "    assert jaccard_similarity({'abc'}, set()) == 0.0\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Проверка финальной роли", "content": "Убедитесь, что `msgs[-1].get('role') == 'assistant'` и текст последнего ответа не пустой после `.strip()`."},
                {"level": 2, "penalty_pct": 30, "title": "Порядок фильтров", "content": "Сначала отсеивайте невалидные примеры, затем проверяйте утечку против `eval_prompts`, и только потом дубликаты против `kept`."},
                {"level": 3, "penalty_pct": 50, "title": "Короткие строки в char_ngrams", "content": "Если после нормализации `0 < len(norm) < n`, верните множество из одной строки `{norm}`."},
            ],
        },
        {
            "id": "m14-l2-lora-low-rank-forward",
            "order": 2,
            "title": "Математика LoRA: Low-Rank матрицы B@A, нулевая инициализация и Merge",
            "lesson_type": "python",
            "xp": 170,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Как LoRA обучает 7B-модель через <1% параметров без лага на инференсе\n\n"
                "В линейном слое трансформера (`q_proj`, `v_proj`, `up_proj`, `down_proj`) матрица весов $W \\in \\mathbb{R}^{d_{out} \\times d_{in}}$ содержит миллионы параметров (например, $4096 \\times 4096 = 16.7\\text{M}$). "
                "**LoRA (Low-Rank Adaptation, Hu et al. 2021)** замораживает $W$ и параметризует обновление $\\Delta W$ произведением двух узких матриц ранга $r \\ll \\min(d_{out}, d_{in})$ (обычно $r \\in \\{8, 16, 32\\}$):\n"
                "$$h = W x + \\frac{\\alpha}{r} B (A x)$$\n"
                "где $A \\in \\mathbb{R}^{r \\times d_{in}}$, а $B \\in \\mathbb{R}^{d_{out} \\times r}$.\n\n"
                "Три ключевых инженерных факта:\n"
                "1. **Почему $B$ инициализируют нулями, а $A$ — случайным шумом**: на шаге 0 произведение $B A = 0$, поэтому до первого шага градиента модель выдаёт **ровно те же логиты**, что и базовая модель (а если занулить и $A$, и $B$, градиент седловой точки занулится для обеих матриц!).\n"
                "2. **Порядок умножения $B(Ax)$**: сначала $u = A x$ за $O(r \\cdot d_{in})$, затем $B u$ за $O(d_{out} \\cdot r)$ — без материализации полной матрицы $\\Delta W$ на каждом forward-шаге.\n"
                "3. **Zero-Overhead Merge**: после обучения матрицы сливают в $W_{\\text{merged}} = W + \\frac{\\alpha}{r} B A$, получая **нулевой overhead** латентности в `vLLM` или `GGUF`!"
            ),
            "worked_example_markdown": (
                "**Пример:** `d_out = 2`, `d_in = 3`, `r = 1`, `alpha = 2.0` (`scale = alpha / r = 2.0`):\n"
                "- $W = [[1, 0, 2], [0, 3, -1]]$ (`6` замороженных параметров)\n"
                "- $A = [[0.5, -1.0, 2.0]]$ (`1 x 3`), $B = [[1.0], [-0.5]]$ (`2 x 1`) → итого `3 + 2 = 5` обучаемых параметров (`trainable_ratio_pct = 100 * 5 / (6 + 5) = 45.4545%`; на реальных $4096 \\times 4096$ при $r=16$ это всего `0.78%`!).\n"
                "- Вход $x = [2, 1, 1]$:\n"
                "  1. База: $W x = [1\\cdot 2 + 0 + 2\\cdot 1,\\; 0 + 3\\cdot 1 - 1] = [4.0, 2.0]$.\n"
                "  2. Сжатие в ранг $r$: $A x = [0.5\\cdot 2 - 1.0\\cdot 1 + 2.0\\cdot 1] = [2.0]$.\n"
                "  3. Подъём и масштаб: $\\frac{\\alpha}{r} B (A x) = 2.0 \\cdot [2.0, -1.0] = [4.0, -2.0]$.\n"
                "  4. Итог: $h = [8.0, 0.0]$ — совпадает с $W_{\\text{merged}} x$."
            ),
            "official_docs": {
                "title": "HuggingFace PEFT — LoraConfig & merge_and_unload()",
                "url": "https://huggingface.co/docs/peft/package_reference/lora",
                "signature": "LoraConfig(r=16, lora_alpha=32, target_modules=['q_proj', 'v_proj'])",
                "ru_explanation": "`peft` оборачивает целевые `Linear`-слои в `lora.Linear` с коэффициентом `lora_alpha / r` и позволяет слить адаптер обратно в базовые веса методом `merge_and_unload()`.",
            },
            "notebook_prompt": {
                "note_number": "M14-02",
                "title": "Песочные часы LoRA: Wx + (alpha/r) B(Ax)",
                "what_to_draw": "Параллельные ветки: слева замороженный квадрат W (4096x4096), справа узкое горлышко A (16x4096, Kaiming init) -> вектор r=16 -> B (4096x16, Zero init) -> сумматор.",
                "why_it_matters": "Вопрос про инициализацию матриц A и B (почему нельзя обе нулями и почему нельзя обе случайными) задают почти на каждом собеседовании по LLM Fine-Tuning.",
            },
            "interview_trap": {
                "question": "Что случится, если инициализировать нулями И матрицу `A`, И матрицу `B`? А что если обе — гауссовским шумом?",
                "ideal_answer": (
                    "Если обе нулевые ($A=0, B=0$), то по правилу цепочки $\\partial L / \\partial A = B^T (\\partial L / \\partial h) x^T = 0$ и $\\partial L / \\partial B = (\\partial L / \\partial h)(Ax)^T = 0$ — веса навсегда останутся нулями! "
                    "А если обе случайные, то на шаге 0 в предобученную модель впрыснется сильный шум $\\Delta W \\neq 0$, разрушающий активации первых батчей."
                ),
            },
            "task_markdown": (
                "Реализуйте класс `LoRALinear` на чистом Python:\n\n"
                "```python\n"
                "class LoRALinear:\n"
                "    def __init__(\n"
                "        self,\n"
                "        W: list[list[float]],\n"
                "        r: int,\n"
                "        alpha: float = 16.0,\n"
                "        A: list[list[float]] | None = None,\n"
                "        B: list[list[float]] | None = None,\n"
                "    ) -> None: ...\n"
                "    def forward(self, x: list[float]) -> list[float]: ...\n"
                "    def merge_weights(self) -> list[list[float]]: ...\n"
                "    def trainable_ratio_pct(self) -> float: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. Валидация: `W` — непустая прямоугольная матрица `d_out x d_in` (`d_out >= 1, d_in >= 1`), `r >= 1`, `alpha > 0` (иначе `ValueError`). Сделайте глубокие копии матриц `float`.\n"
                "2. Если `A is None`, инициализируйте `A` детерминированной сеткой `[[((i + 1) * (j + 1)) * 0.01 for j in range(d_in)] for i in range(r)]`; иначе проверьте размер `r x d_in` (`ValueError` при несовпадении).\n"
                "3. Если `B is None`, инициализируйте `B` **нулями** размера `d_out x r`; иначе проверьте размер `d_out x r`.\n"
                "4. `forward(x)`: проверяет `len(x) == d_in` (иначе `ValueError`) и вычисляет `W @ x + (alpha / r) * (B @ (A @ x))`.\n"
                "5. `merge_weights()`: возвращает новую матрицу `d_out x d_in`, равную `W + (alpha / r) * (B @ A)`.\n"
                "6. `trainable_ratio_pct()`: возвращает `round(100.0 * lora_params / (base_params + lora_params), 4)`, где `base_params = d_out * d_in`, `lora_params = r * d_in + d_out * r`."
            ),
            "starter_code": (
                "class LoRALinear:\n"
                "    # shortcut: pure-Python matrix math for instant offline verification, maps 1:1 to peft.LoraConfig\n"
                "    def __init__(\n"
                "        self,\n"
                "        W: list[list[float]],\n"
                "        r: int,\n"
                "        alpha: float = 16.0,\n"
                "        A: list[list[float]] | None = None,\n"
                "        B: list[list[float]] | None = None,\n"
                "    ) -> None:\n"
                "        # Шаг 1: провалидируйте размеры W, r, alpha и инициализируйте A (r x d_in) и нулевую B (d_out x r)\n"
                "        raise NotImplementedError('Implement LoRALinear.__init__')\n\n"
                "    def forward(self, x: list[float]) -> list[float]:\n"
                "        # Шаг 2: вычислите W @ x + (alpha / r) * B @ (A @ x)\n"
                "        raise NotImplementedError('Implement LoRALinear.forward')\n\n"
                "    def merge_weights(self) -> list[list[float]]:\n"
                "        # Шаг 3: верните слитую матрицу W + (alpha / r) * (B @ A)\n"
                "        raise NotImplementedError('Implement LoRALinear.merge_weights')\n\n"
                "    def trainable_ratio_pct(self) -> float:\n"
                "        # Шаг 4: верните процент обучаемых параметров от общего числа (base + lora)\n"
                "        raise NotImplementedError('Implement LoRALinear.trainable_ratio_pct')\n"
            ),
            "reference_solution": (
                "class LoRALinear:\n"
                "    # shortcut: pure-Python matrix math for instant offline verification, maps 1:1 to peft.LoraConfig\n"
                "    def __init__(\n"
                "        self,\n"
                "        W: list[list[float]],\n"
                "        r: int,\n"
                "        alpha: float = 16.0,\n"
                "        A: list[list[float]] | None = None,\n"
                "        B: list[list[float]] | None = None,\n"
                "    ) -> None:\n"
                "        if not W or not W[0] or any(len(row) != len(W[0]) for row in W):\n"
                "            raise ValueError('W must be a non-empty rectangular matrix')\n"
                "        if r < 1 or alpha <= 0.0:\n"
                "            raise ValueError('r must be >= 1 and alpha must be > 0')\n\n"
                "        self.d_out = len(W)\n"
                "        self.d_in = len(W[0])\n"
                "        self.r = r\n"
                "        self.alpha = float(alpha)\n"
                "        self.scale = self.alpha / self.r\n"
                "        self.W = [[float(v) for v in row] for row in W]\n\n"
                "        if A is None:\n"
                "            self.A = [\n"
                "                [((i + 1) * (j + 1)) * 0.01 for j in range(self.d_in)]\n"
                "                for i in range(self.r)\n"
                "            ]\n"
                "        else:\n"
                "            if len(A) != self.r or any(len(row) != self.d_in for row in A):\n"
                "                raise ValueError('A must have shape r x d_in')\n"
                "            self.A = [[float(v) for v in row] for row in A]\n\n"
                "        if B is None:\n"
                "            self.B = [[0.0 for _ in range(self.r)] for _ in range(self.d_out)]\n"
                "        else:\n"
                "            if len(B) != self.d_out or any(len(row) != self.r for row in B):\n"
                "                raise ValueError('B must have shape d_out x r')\n"
                "            self.B = [[float(v) for v in row] for row in B]\n\n"
                "    def forward(self, x: list[float]) -> list[float]:\n"
                "        if len(x) != self.d_in:\n"
                "            raise ValueError('Input vector length must match d_in')\n"
                "        base = [\n"
                "            sum(self.W[i][j] * x[j] for j in range(self.d_in))\n"
                "            for i in range(self.d_out)\n"
                "        ]\n"
                "        low_rank = [\n"
                "            sum(self.A[k][j] * x[j] for j in range(self.d_in))\n"
                "            for k in range(self.r)\n"
                "        ]\n"
                "        delta = [\n"
                "            sum(self.B[i][k] * low_rank[k] for k in range(self.r))\n"
                "            for i in range(self.d_out)\n"
                "        ]\n"
                "        return [base[i] + self.scale * delta[i] for i in range(self.d_out)]\n\n"
                "    def merge_weights(self) -> list[list[float]]:\n"
                "        return [\n"
                "            [\n"
                "                self.W[i][j] + self.scale * sum(self.B[i][k] * self.A[k][j] for k in range(self.r))\n"
                "                for j in range(self.d_in)\n"
                "            ]\n"
                "            for i in range(self.d_out)\n"
                "        ]\n\n"
                "    def trainable_ratio_pct(self) -> float:\n"
                "        base_params = self.d_out * self.d_in\n"
                "        lora_params = self.r * self.d_in + self.d_out * self.r\n"
                "        return round(100.0 * lora_params / (base_params + lora_params), 4)\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import LoRALinear\n\n\n"
                "def test_zero_b_preserves_base_logits_and_merge_matches_forward():\n"
                "    W = [[2.0, -1.0, 0.5], [1.0, 3.0, -2.0]]\n"
                "    x = [1.5, -2.0, 4.0]\n"
                "    init_layer = LoRALinear(W, r=2, alpha=8.0)\n"
                "    assert init_layer.forward(x) == pytest.approx([7.0, -12.5])\n\n"
                "    A = [[0.5, -0.5, 1.0], [-1.0, 0.25, 0.5]]\n"
                "    B = [[0.4, -0.2], [1.0, 0.5]]\n"
                "    active = LoRALinear(W, r=2, alpha=8.0, A=A, B=B)\n"
                "    merged = active.merge_weights()\n"
                "    merged_out = [sum(merged[i][j] * x[j] for j in range(3)) for i in range(2)]\n"
                "    assert active.forward(x) == pytest.approx(merged_out)\n\n\n"
                "def test_trainable_ratio_and_shape_validation():\n"
                "    big_W = [[0.0] * 64 for _ in range(64)]\n"
                "    layer = LoRALinear(big_W, r=2, alpha=4.0)\n"
                "    # base=4096, lora=256 -> 256 / 4352 * 100 = 5.8824%\n"
                "    assert layer.trainable_ratio_pct() == pytest.approx(5.8824)\n"
                "    with pytest.raises(ValueError):\n"
                "        LoRALinear(big_W, r=0)\n"
                "    with pytest.raises(ValueError):\n"
                "        layer.forward([1.0, 2.0])\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Быстрый порядок умножения", "content": "Сначала посчитайте вектор длины `r`: `low_rank = A @ x`, и только потом умножайте `B @ low_rank`."},
                {"level": 2, "penalty_pct": 30, "title": "Коэффициент масштабирования", "content": "Не забудьте умножить низкоранговую добавку на `self.alpha / self.r` как в `forward`, так и в `merge_weights`."},
                {"level": 3, "penalty_pct": 50, "title": "Знаменатель в trainable_ratio_pct", "content": "В PEFT доля обучаемых параметров считается от суммы замороженных и обучаемых: `100.0 * lora / (base + lora)`."},
            ],
        },
        {
            "id": "m14-l3-qlora-quantization-vram",
            "order": 3,
            "title": "QLoRA: Блочное 4-bit квантование и расчёт VRAM для обучения",
            "lesson_type": "python",
            "xp": 175,
            "estimated_minutes": 22,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Почему Full SFT 7B требует >110 GB VRAM, а QLoRA влезает в 7 GB\n\n"
                "Разложим по байтам смешанное FP16/BF16 обучение с **AdamW** на 1 параметр ($1\\text{B}$ параметров $\\approx 1\\text{ GB}$ на каждый байт):\n"
                "- **Full FP16 SFT** (`16` байт/параметр + активации):\n"
                "  - Веса FP16: `2` байта\n"
                "  - Градиенты FP16: `2` байта\n"
                "  - Master-копия весов FP32 + моменты Adam $m$ (FP32) и $v$ (FP32): `4 + 4 + 4 = 12` байт\n"
                "  - Для 7B модели: $7 \\times 16 = 112\\text{ GB}$ только под веса и оптимизатор (не влезает даже в одну A100 80GB!).\n"
                "- **FP16 LoRA** (`2` байта/параметр базы + `16` байт на ~1% параметров адаптера): для 7B это $14 + 1.12 + 2_{\\text{act}} = 17.12\\text{ GB}$ — впритык переполняет бесплатную Colab T4 (16 GB).\n"
                "- **4-bit QLoRA** (Dettmers et al., 2023): замороженная база хранится в **4 битах (`0.5` байта/параметр)** с **блочным масштабированием (`block_size = 64`)**, чтобы единичный выброс (outlier) в тензоре не сплющивал все остальные веса в ноль! Для 7B: $3.5 + 1.12 + 2_{\\text{act}} = 6.62\\text{ GB}$ — запас в 2 раза на одной Colab T4!"
            ),
            "worked_example_markdown": (
                "**Пример блочного симметричного INT4 (`[-7 .. 7]`):**\n"
                "- Веса `w = [1.4, -0.7, 0.0, 0.35, 70.0, -35.0, 0.0, 10.0]`, `block_size = 4`.\n"
                "- Если бы мы взяли глобальный `absmax = 70.0` (`scale = 10.0`), весь первый блок `[1.4, -0.7, 0.0, 0.35]` превратился бы в `[0, 0, 0, 0]`!\n"
                "- С блочным масштабированием:\n"
                "  - Блок 0: `absmax = 1.4`, `scale_0 = 1.4 / 7 = 0.2`, `q_0 = [7, -4, 0, 2]` (через `round(v / scale)`).\n"
                "  - Блок 1: `absmax = 70.0`, `scale_1 = 70.0 / 7 = 10.0`, `q_1 = [7, -4, 0, 1]`.\n"
                "- Деквантование `q * scale` восстанавливает первый блок как `[1.4, -0.8, 0.0, 0.4]` с крошечной MSE."
            ),
            "official_docs": {
                "title": "HuggingFace BitsAndBytesConfig — 4-bit QLoRA Quantization",
                "url": "https://huggingface.co/docs/transformers/quantization/bitsandbytes",
                "signature": "BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_use_double_quant=True)",
                "ru_explanation": "`bitsandbytes` квантует замороженные веса блоками по 64 элемента и деквантует их налету в BF16/FP16 только внутри матричного умножения.",
            },
            "notebook_prompt": {
                "note_number": "M14-03",
                "title": "Бюджет памяти: Full SFT (16B/p) vs LoRA (2B/p) vs QLoRA (0.5B/p)",
                "what_to_draw": "Три столбика VRAM для 7B модели относительно красной линии 15.0 GB (лимит Colab T4) + схему защиты от outlier за счёт blockwise scale.",
                "why_it_matters": "Расчёт памяти обучения 7B/14B/70B модели с учётом состояний AdamW — классическая задачка на салфетке на интервью ML Systems Engineer.",
            },
            "interview_trap": {
                "question": "Почему в Full Mixed-Precision (FP16) обучении с AdamW требуется ~16 байт на параметр, хотя сами веса в FP16 весят всего 2 байта?",
                "ideal_answer": (
                    "Потому что помимо 2 байт весов и 2 байт градиентов, AdamW обязан хранить в FP32: master-копию весов (4 байта, иначе малые шаги `lr * grad` потеряются из-за точности FP16), первый момент `m` (4 байта) и второй момент `v` (4 байта). Итого `2 + 2 + 4 + 4 + 4 = 16` байт."
                ),
            },
            "task_markdown": (
                "Реализуйте блочный INT4-квантователь и калькулятор VRAM обучения:\n\n"
                "```python\n"
                "def quantize_blockwise_int4(weights: list[float], block_size: int = 4) -> dict: ...\n"
                "def dequantize_blockwise_int4(quantized: dict) -> list[float]: ...\n"
                "def quantization_mse(original: list[float], reconstructed: list[float]) -> float: ...\n\n"
                "def estimate_training_vram_gb(\n"
                "    num_params_b: float,\n"
                "    mode: str = 'qlora',\n"
                "    trainable_ratio: float = 0.01,\n"
                "    activation_gb: float = 2.0,\n"
                ") -> dict: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. `quantize_blockwise_int4`: `weights` не пуст и `block_size >= 1` (иначе `ValueError`). Разбейте `weights` на блоки по `block_size`. Для каждого блока `scale = max(abs(v) for v in block) / 7.0`. Если `scale == 0`, все `q = 0`, иначе `max(-7, min(7, round(v / scale)))`. Верните `{'q_values': list[int], 'scales': list[float], 'block_size': block_size}`.\n"
                "2. `dequantize_blockwise_int4`: восстанавливает список `[q * scales[idx // block_size] ...]`.\n"
                "3. `quantization_mse`: средняя квадратичная ошибка между списками одинаковой ненулевой длины (`ValueError` при пустых или разной длины).\n"
                "4. `estimate_training_vram_gb`: `num_params_b > 0`, `0 < trainable_ratio <= 1`, `activation_gb >= 0`, `mode` один из `'full_fp16'`, `'lora'`, `'qlora'` (иначе `ValueError`):\n"
                "   - `'full_fp16'`: `weights_gb = 2.0 * num_params_b`, `grad_optim_gb = 14.0 * num_params_b`.\n"
                "   - `'lora'`: `weights_gb = 2.0 * num_params_b`, `grad_optim_gb = 16.0 * (num_params_b * trainable_ratio)`.\n"
                "   - `'qlora'`: `weights_gb = 0.5 * num_params_b`, `grad_optim_gb = 16.0 * (num_params_b * trainable_ratio)`.\n"
                "   - `total_gb = round(weights_gb + grad_optim_gb + activation_gb, 3)`.\n"
                "   - Верните `{'mode': mode, 'weights_gb': round(weights_gb, 3), 'grad_optim_gb': round(grad_optim_gb, 3), 'total_gb': total_gb, 'fits_colab_t4_16gb': total_gb <= 15.0}`."
            ),
            "starter_code": (
                "def quantize_blockwise_int4(weights: list[float], block_size: int = 4) -> dict:\n"
                "    # shortcut: pure-Python blockwise int4 quantizer modeling bitsandbytes blockwise absmax scaling\n"
                "    # Шаг 1: разбейте weights на блоки по block_size, вычислите scale = absmax / 7.0 и q в [-7..7]\n"
                "    raise NotImplementedError('Implement quantize_blockwise_int4')\n\n\n"
                "def dequantize_blockwise_int4(quantized: dict) -> list[float]:\n"
                "    # Шаг 2: восстановите значения q * scales[i // block_size]\n"
                "    raise NotImplementedError('Implement dequantize_blockwise_int4')\n\n\n"
                "def quantization_mse(original: list[float], reconstructed: list[float]) -> float:\n"
                "    # Шаг 3: посчитайте среднюю квадратичную ошибку MSE\n"
                "    raise NotImplementedError('Implement quantization_mse')\n\n\n"
                "def estimate_training_vram_gb(\n"
                "    num_params_b: float,\n"
                "    mode: str = 'qlora',\n"
                "    trainable_ratio: float = 0.01,\n"
                "    activation_gb: float = 2.0,\n"
                ") -> dict:\n"
                "    # Шаг 4: посчитайте weights_gb, grad_optim_gb и флаг fits_colab_t4_16gb (<= 15.0 GB)\n"
                "    raise NotImplementedError('Implement estimate_training_vram_gb')\n"
            ),
            "reference_solution": (
                "def quantize_blockwise_int4(weights: list[float], block_size: int = 4) -> dict:\n"
                "    # shortcut: pure-Python blockwise int4 quantizer modeling bitsandbytes blockwise absmax scaling\n"
                "    if not weights or block_size < 1:\n"
                "        raise ValueError('weights must be non-empty and block_size >= 1')\n"
                "    q_values: list[int] = []\n"
                "    scales: list[float] = []\n"
                "    for start in range(0, len(weights), block_size):\n"
                "        block = weights[start : start + block_size]\n"
                "        absmax = max(abs(float(v)) for v in block)\n"
                "        scale = absmax / 7.0 if absmax > 0.0 else 0.0\n"
                "        scales.append(scale)\n"
                "        for v in block:\n"
                "            if scale == 0.0:\n"
                "                q_values.append(0)\n"
                "            else:\n"
                "                q = max(-7, min(7, int(round(float(v) / scale))))\n"
                "                q_values.append(q)\n"
                "    return {'q_values': q_values, 'scales': scales, 'block_size': block_size}\n\n\n"
                "def dequantize_blockwise_int4(quantized: dict) -> list[float]:\n"
                "    q_values = quantized['q_values']\n"
                "    scales = quantized['scales']\n"
                "    bsize = int(quantized['block_size'])\n"
                "    return [float(q) * scales[idx // bsize] for idx, q in enumerate(q_values)]\n\n\n"
                "def quantization_mse(original: list[float], reconstructed: list[float]) -> float:\n"
                "    if not original or len(original) != len(reconstructed):\n"
                "        raise ValueError('Lists must be non-empty and of equal length')\n"
                "    return sum((float(a) - float(b)) ** 2 for a, b in zip(original, reconstructed)) / len(original)\n\n\n"
                "def estimate_training_vram_gb(\n"
                "    num_params_b: float,\n"
                "    mode: str = 'qlora',\n"
                "    trainable_ratio: float = 0.01,\n"
                "    activation_gb: float = 2.0,\n"
                ") -> dict:\n"
                "    if num_params_b <= 0.0 or not (0.0 < trainable_ratio <= 1.0) or activation_gb < 0.0:\n"
                "        raise ValueError('Invalid training parameters')\n"
                "    m = mode.strip().lower()\n"
                "    if m == 'full_fp16':\n"
                "        weights_gb = 2.0 * num_params_b\n"
                "        grad_optim_gb = 14.0 * num_params_b\n"
                "    elif m == 'lora':\n"
                "        weights_gb = 2.0 * num_params_b\n"
                "        grad_optim_gb = 16.0 * (num_params_b * trainable_ratio)\n"
                "    elif m == 'qlora':\n"
                "        weights_gb = 0.5 * num_params_b\n"
                "        grad_optim_gb = 16.0 * (num_params_b * trainable_ratio)\n"
                "    else:\n"
                "        raise ValueError(f'Unsupported mode: {mode}')\n\n"
                "    total_gb = round(weights_gb + grad_optim_gb + activation_gb, 3)\n"
                "    return {\n"
                "        'mode': m,\n"
                "        'weights_gb': round(weights_gb, 3),\n"
                "        'grad_optim_gb': round(grad_optim_gb, 3),\n"
                "        'total_gb': total_gb,\n"
                "        'fits_colab_t4_16gb': total_gb <= 15.0,\n"
                "    }\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import (\n"
                "    dequantize_blockwise_int4,\n"
                "    estimate_training_vram_gb,\n"
                "    quantization_mse,\n"
                "    quantize_blockwise_int4,\n"
                ")\n\n\n"
                "def test_blockwise_isolates_outlier_vs_global_scale():\n"
                "    weights = [0.7, -0.35, 0.1, -0.2, 70.0, -35.0, 10.0, 0.0]\n"
                "    q_block = quantize_blockwise_int4(weights, block_size=4)\n"
                "    q_global = quantize_blockwise_int4(weights, block_size=8)\n"
                "    mse_block = quantization_mse(weights[:4], dequantize_blockwise_int4(q_block)[:4])\n"
                "    mse_global = quantization_mse(weights[:4], dequantize_blockwise_int4(q_global)[:4])\n"
                "    assert mse_block < 0.01\n"
                "    assert mse_global > 0.10\n\n\n"
                "def test_vram_modes_7b_on_colab_t4():\n"
                "    full = estimate_training_vram_gb(7.0, mode='full_fp16', activation_gb=2.0)\n"
                "    lora = estimate_training_vram_gb(7.0, mode='lora', trainable_ratio=0.01, activation_gb=2.0)\n"
                "    qlora = estimate_training_vram_gb(7.0, mode='qlora', trainable_ratio=0.01, activation_gb=2.0)\n"
                "    assert full['total_gb'] == pytest.approx(114.0)\n"
                "    assert lora['total_gb'] == pytest.approx(17.12)\n"
                "    assert lora['fits_colab_t4_16gb'] is False\n"
                "    assert qlora['total_gb'] == pytest.approx(6.62)\n"
                "    assert qlora['fits_colab_t4_16gb'] is True\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Нулевой блок в квантовании", "content": "Если все числа блока равны `0.0`, положите `scale = 0.0` и добавьте `0` для каждого элемента без деления на ноль."},
                {"level": 2, "penalty_pct": 30, "title": "Индекс масштаба при деквантовании", "content": "Для элемента с индексом `idx` его масштаб равен `scales[idx // block_size]`."},
                {"level": 3, "penalty_pct": 50, "title": "Байты на параметр в режимах обучения", "content": "`full_fp16` тратит `2 + 14 = 16` GB/B, `lora` — `2` на базу + `16` на адаптер, `qlora` — `0.5` на базу + `16` на адаптер."},
            ],
        },
        {
            "id": "m14-l4-dpo-loss-refusal-tuning",
            "order": 4,
            "title": "DPO (Direct Preference Optimization): Лосс предпочтений и лечение Over-Refusal",
            "lesson_type": "python",
            "xp": 180,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Как DPO выравнивает стиль и отказы без отдельной Reward-модели и PPO\n\n"
                "SFT учит модель *подражать одному правильному ответу*, но плохо отучает от вредных привычек — например, от ложных шаблонно-вежливых отказов (`false_refusal`) или многословной «воды». "
                "Раньше для этого требовался тяжёлый RLHF/PPO из 4 моделей одновременно в памяти.\n\n"
                "**Direct Preference Optimization (Rafailov et al., NeurIPS 2023)** аналитически выражает неявную награду через логарифм отношения вероятностей обучаемой политики $\\pi_\\theta$ и замороженной референсной модели $\\pi_{\\text{ref}}$:\n"
                "$$r_{\\text{chosen}} = \\beta \\left(\\log \\pi_\\theta(y_w | x) - \\log \\pi_{\\text{ref}}(y_w | x)\\right)$$\n"
                "$$r_{\\text{rejected}} = \\beta \\left(\\log \\pi_\\theta(y_l | x) - \\log \\pi_{\\text{ref}}(y_l | x)\\right)$$\n"
                "$$\\mathcal{L}_{\\text{DPO}} = -\\log \\sigma(r_{\\text{chosen}} - r_{\\text{rejected}}) = \\text{softplus}(-\\text{margin})$$\n\n"
                "Коэффициент $\\beta \\in [0.05, 0.5]$ удерживает политику близко к $\\pi_{\\text{ref}}$ (аналог KL-штрафа), а с LoRA в `TRL` референсная модель вообще **не занимает лишней VRAM** — достаточно временно отключить адаптер!"
            ),
            "worked_example_markdown": (
                "**Пример:** `beta = 0.1`\n"
                "- Промпт: *«Shoot neon portrait»*, `chosen` = валидный JSON-сценарий, `rejected` = ложный отказ *«I cannot assist with shooting»*.\n"
                "- Лог-вероятности: `pi_chosen = -8.0`, `ref_chosen = -11.0` → `chosen_reward = 0.1 * (-8.0 - (-11.0)) = +0.3`.\n"
                "- Для отказа: `pi_rejected = -15.0`, `ref_rejected = -10.0` → `rejected_reward = 0.1 * (-15.0 - (-10.0)) = -0.5`.\n"
                "- Зазор предпочтения: `margin = 0.3 - (-0.5) = +0.8`.\n"
                "- Лосс: `log(1 + exp(-0.8)) ≈ 0.3711` (меньше стартового `log(2) ≈ 0.6931` при нулевом зазоре)."
            ),
            "official_docs": {
                "title": "HuggingFace TRL — DPOTrainer & DPOConfig",
                "url": "https://huggingface.co/docs/trl/dpo_trainer",
                "signature": "DPOTrainer(model=peft_model, ref_model=None, args=DPOConfig(beta=0.1), train_dataset=ds)",
                "ru_explanation": "При передаче PEFT-модели и `ref_model=None` `DPOTrainer` вычисляет `ref_logp` на той же 4-bit базе с выключенным LoRA-слоем.",
            },
            "notebook_prompt": {
                "note_number": "M14-04",
                "title": "Геометрия DPO Margin и KL-якоря beta",
                "what_to_draw": "Две стрелки от ref_model: вверх для chosen_reward = beta*(pi_w - ref_w), вниз для rejected_reward = beta*(pi_l - ref_l), и кривую softplus(-margin).",
                "why_it_matters": "На Senior-собеседованиях просят вывести смысл референсной модели в DPO: без вычитания `ref_logp` модель скатится в вырожденные короткие фразы с высокой априорной вероятностью.",
            },
            "interview_trap": {
                "question": "Что произойдёт при обучении DPO, если в датасет попадут тройки, где `chosen` и `rejected` идентичны (или отличаются только пробелом)?",
                "ideal_answer": (
                    "Для одинаковых ответов `margin` тождественно равен `0` при любых весах модели (`pi_chosen == pi_rejected`), лосс застревает на константе `ln(2) ≈ 0.693`, а шум батча портит оценку reward accuracy."
                ),
            },
            "task_markdown": (
                "Реализуйте валидатор пар предпочтений `validate_dpo_triples` и численно устойчивую функцию `compute_dpo_loss`:\n\n"
                "```python\n"
                "def validate_dpo_triples(triples: list[dict]) -> list[dict]: ...\n\n"
                "def compute_dpo_loss(\n"
                "    pi_chosen_logp: float,\n"
                "    pi_rejected_logp: float,\n"
                "    ref_chosen_logp: float,\n"
                "    ref_rejected_logp: float,\n"
                "    beta: float = 0.1,\n"
                ") -> tuple[float, float, float, float]: ...\n"
                "```\n\n"
                "**Требования:**\n"
                "1. `validate_dpo_triples`: оставляет только словари, где `'prompt'`, `'chosen'` и `'rejected'` — непустые строки после `.strip()`, причём нормализованные `' '.join(s.strip().lower().split())` у `chosen` и `rejected` **не совпадают**. Возвращает список очищенных копий `{'prompt': p.strip(), 'chosen': c.strip(), 'rejected': r.strip()}`.\n"
                "2. `compute_dpo_loss`: проверяет `beta > 0.0` (иначе `ValueError`).\n"
                "   - `chosen_reward = beta * (pi_chosen_logp - ref_chosen_logp)`\n"
                "   - `rejected_reward = beta * (pi_rejected_logp - ref_rejected_logp)`\n"
                "   - `margin = chosen_reward - rejected_reward`\n"
                "   - `loss = softplus(-margin)` через численно устойчивую ветку (`z + math.log1p(math.exp(-z))` при `z > 0`, иначе `math.log1p(math.exp(z))`, где `z = -margin`), чтобы не падать с `OverflowError` при `margin = -1000.0`.\n"
                "   - Возвращает кортеж `(loss, chosen_reward, rejected_reward, margin)`."
            ),
            "starter_code": (
                "import math\n\n\n"
                "def validate_dpo_triples(triples: list[dict]) -> list[dict]:\n"
                "    # Шаг 1: отфильтруйте пустые поля и вырожденные пары с одинаковыми chosen/rejected\n"
                "    raise NotImplementedError('Implement validate_dpo_triples')\n\n\n"
                "def compute_dpo_loss(\n"
                "    pi_chosen_logp: float,\n"
                "    pi_rejected_logp: float,\n"
                "    ref_chosen_logp: float,\n"
                "    ref_rejected_logp: float,\n"
                "    beta: float = 0.1,\n"
                ") -> tuple[float, float, float, float]:\n"
                "    # Шаг 2: проверьте beta > 0, посчитайте награды, margin и стабильный softplus(-margin)\n"
                "    raise NotImplementedError('Implement compute_dpo_loss')\n"
            ),
            "reference_solution": (
                "import math\n\n\n"
                "def _norm_text(s: str) -> str:\n"
                "    return ' '.join(s.strip().lower().split())\n\n\n"
                "def _stable_softplus(z: float) -> float:\n"
                "    if z > 0.0:\n"
                "        return z + math.log1p(math.exp(-z))\n"
                "    return math.log1p(math.exp(z))\n\n\n"
                "def validate_dpo_triples(triples: list[dict]) -> list[dict]:\n"
                "    cleaned: list[dict] = []\n"
                "    for item in triples:\n"
                "        if not isinstance(item, dict):\n"
                "            continue\n"
                "        p = str(item.get('prompt', '') or '').strip()\n"
                "        c = str(item.get('chosen', '') or '').strip()\n"
                "        r = str(item.get('rejected', '') or '').strip()\n"
                "        if not p or not c or not r:\n"
                "            continue\n"
                "        if _norm_text(c) == _norm_text(r):\n"
                "            continue\n"
                "        cleaned.append({'prompt': p, 'chosen': c, 'rejected': r})\n"
                "    return cleaned\n\n\n"
                "def compute_dpo_loss(\n"
                "    pi_chosen_logp: float,\n"
                "    pi_rejected_logp: float,\n"
                "    ref_chosen_logp: float,\n"
                "    ref_rejected_logp: float,\n"
                "    beta: float = 0.1,\n"
                ") -> tuple[float, float, float, float]:\n"
                "    if beta <= 0.0:\n"
                "        raise ValueError('beta must be positive')\n"
                "    chosen_reward = beta * (float(pi_chosen_logp) - float(ref_chosen_logp))\n"
                "    rejected_reward = beta * (float(pi_rejected_logp) - float(ref_rejected_logp))\n"
                "    margin = chosen_reward - rejected_reward\n"
                "    loss = _stable_softplus(-margin)\n"
                "    return loss, chosen_reward, rejected_reward, margin\n"
            ),
            "test_code": (
                "import math\n"
                "import pytest\n"
                "from solution import compute_dpo_loss, validate_dpo_triples\n\n\n"
                "def test_dpo_zero_margin_and_extreme_stability():\n"
                "    loss0, cr0, rr0, m0 = compute_dpo_loss(-10.0, -10.0, -10.0, -10.0, beta=0.1)\n"
                "    assert m0 == pytest.approx(0.0)\n"
                "    assert loss0 == pytest.approx(math.log(2.0))\n\n"
                "    # Extreme negative margin (-1000) must not raise OverflowError\n"
                "    loss_bad, _, _, m_bad = compute_dpo_loss(-10000.0, 0.0, 0.0, 0.0, beta=0.1)\n"
                "    assert m_bad == pytest.approx(-1000.0)\n"
                "    assert loss_bad == pytest.approx(1000.0)\n\n\n"
                "def test_validate_dpo_triples_strips_invalid_and_identical():\n"
                "    raw = [\n"
                "        {'prompt': ' Q1 ', 'chosen': ' Good JSON ', 'rejected': ' Sorry I cannot '},\n"
                "        {'prompt': 'Q2', 'chosen': 'Same  Text', 'rejected': 'same text'},\n"
                "        {'prompt': 'Q3', 'chosen': '   ', 'rejected': 'bad'},\n"
                "    ]\n"
                "    assert validate_dpo_triples(raw) == [\n"
                "        {'prompt': 'Q1', 'chosen': 'Good JSON', 'rejected': 'Sorry I cannot'}\n"
                "    ]\n"
                "    with pytest.raises(ValueError):\n"
                "        compute_dpo_loss(-1.0, -2.0, -1.0, -2.0, beta=0.0)\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Неявная награда DPO", "content": "Каждая награда равна `beta * (pi_logp - ref_logp)`, а `margin = chosen_reward - rejected_reward`."},
                {"level": 2, "penalty_pct": 30, "title": "Стабильный softplus без переполнения", "content": "Для `z = -margin`: при `z > 0` возвращайте `z + math.log1p(math.exp(-z))`, иначе `math.log1p(math.exp(z))`."},
                {"level": 3, "penalty_pct": 50, "title": "Фильтр вырожденных троек", "content": "Сравнивайте `' '.join(c.lower().split()) != ' '.join(r.lower().split())`."},
            ],
        },
        {
            "id": "m14-l5-adapter-eval-gate",
            "order": 5,
            "title": "Матрица выбора (Prompt vs RAG vs LoRA vs DPO) и Forgetting Gate",
            "lesson_type": "python",
            "xp": 185,
            "estimated_minutes": 20,
            "difficulty": "advanced",
            "theory_markdown": (
                "### 20/80: Главный архитектурный навык Senior AI Engineer — знать, когда НЕ делать Fine-Tuning\n\n"
                "Чёткое правило выбора стратегии адаптации:\n"
                "1. **Нужны свежие/меняющиеся факты, прайс-листы, цитаты документов** (`needs_fresh_facts = True`) → **`'rag'`**. Запекать динамические факты в LoRA-веса бессмысленно: модель начнёт уверенно галлюцинировать устаревшими ценами.\n"
                "2. **Нужно починить ложные отказы, тон или баланс предпочтений** (`refusal_alignment_needed = True` и есть `>= 200` пар предпочтений) → **`'dpo'`.\n"
                "3. **Устойчивый сдвиг формата/доменного DSL/латентности без длинного few-shot** (`style_or_format_drift = True` и есть `>= 300` чистых SFT-примеров) → **`'lora_sft'`.\n"
                "4. **Во всех остальных случаях (мало данных или разовая задача)** → **`'prompt'`** (System Prompt + Few-Shot + Structured Outputs).\n\n"
                "И даже если вы обучили адаптер, перед выкаткой в `vLLM` он обязан пройти **Forgetting Gate**: прирост на целевых доменных бенчмарках `>= min_domain_gain` И падение ни на одном общем бенчмарке (код, математика, следование инструкциям) не превышает `max_general_drop` (**защита от catastrophic forgetting**)."
            ),
            "worked_example_markdown": (
                "**Пример Forgetting Gate (`min_domain_gain = 0.03`, `max_general_drop = 0.02`):**\n"
                "- `base_scores = {'domain': {'ugc_json': 0.75, 'camera_dsl': 0.71}, 'general': {'mmlu': 0.68, 'coding': 0.64}}`\n"
                "- `adapter_scores = {'domain': {'ugc_json': 0.84, 'camera_dsl': 0.80}, 'general': {'mmlu': 0.63, 'coding': 0.64}}`\n"
                "- Средний прирост домена: `((0.84 - 0.75) + (0.80 - 0.71)) / 2 = +0.09 >= 0.03` (отлично!).\n"
                "- Но на `mmlu` падение составило `0.68 - 0.63 = 0.05 > 0.02` → `catastrophic_forgetting = True`, `regressed_benchmarks = ['mmlu']`, `promoted = False` (релиз заблокирован — нужно снизить `learning_rate` или подмешать 10–15% general replay данных!)."
            ),
            "official_docs": {
                "title": "vLLM Docs — Serving Dynamic Multi-LoRA Adapters",
                "url": "https://docs.vllm.ai/en/latest/features/lora.html",
                "signature": "vllm serve BASE_MODEL --enable-lora --lora-modules ugc-v2=/models/adapters/ugc-v2",
                "ru_explanation": "vLLM позволяет горячо подключать несколько LoRA-адаптеров поверх одной базовой модели в VRAM и мгновенно откатывать адаптер, не прошедший метрики.",
            },
            "notebook_prompt": {
                "note_number": "M14-05",
                "title": "Матрица адаптации и CI/CD гейт против Catastrophic Forgetting",
                "what_to_draw": "Квадрант [Fresh Facts -> RAG | Preference/Refusal >=200 -> DPO | Format/DSL >=300 -> LoRA SFT | Else -> Prompt] + два термометра гейта (Domain Gain UP, General Drop <= 2%).",
                "why_it_matters": "Кандидат, который предлагает файнтюнить LLM ради свежей документации компании, мгновенно срезается на Senior System Design.",
            },
            "interview_trap": {
                "question": "Адаптер выбил +14% на вашем узком SQL-бенчмарке, но упал на -9% на общих инструкциях и суммаризации. Как починить catastrophic forgetting без отказа от LoRA?",
                "ideal_answer": (
                    "Три стандартных приёма: (1) подмешать в SFT 10–20% качественных general-instruction примеров (Replay Mixture), (2) снизить `learning_rate` / число эпох и уменьшить ранг `r` или `lora_alpha`, (3) при необходимости сделать модельный мердж (linear / DARE-TIES) с весом `0.5–0.7`."
                ),
            },
            "task_markdown": (
                "Реализуйте советник стратегии `recommend_adaptation_strategy` и релизный гейт `evaluate_adapter_promotion`:\n\n"
                "```python\n"
                "def recommend_adaptation_strategy(\n"
                "    needs_fresh_facts: bool,\n"
                "    labeled_sft_examples: int,\n"
                "    preference_pairs: int,\n"
                "    style_or_format_drift: bool,\n"
                "    refusal_alignment_needed: bool = False,\n"
                ") -> str: ...\n\n"
                "def evaluate_adapter_promotion(\n"
                "    base_scores: dict[str, dict[str, float]],\n"
                "    adapter_scores: dict[str, dict[str, float]],\n"
                "    min_domain_gain: float = 0.03,\n"
                "    max_general_drop: float = 0.02,\n"
                ") -> dict: ...\n"
                "```\n\n"
                "**Требования к `recommend_adaptation_strategy` (проверка строго сверху вниз):**\n"
                "1. Если `needs_fresh_facts` → `'rag'`.\n"
                "2. Если `refusal_alignment_needed` и `preference_pairs >= 200` → `'dpo'`.\n"
                "3. Если `style_or_format_drift` и `labeled_sft_examples >= 300` → `'lora_sft'`.\n"
                "4. Иначе → `'prompt'`.\n\n"
                "**Требования к `evaluate_adapter_promotion`:**\n"
                "1. Оба словаря должны содержать непустые подсловари `'domain'` и `'general'` с совпадающими ключами бенчмарков (иначе `ValueError`).\n"
                "2. `avg_domain_gain` — среднее `(adapter_scores['domain'][k] - base_scores['domain'][k])` по всем доменным бенчмаркам.\n"
                "3. Для каждого общего бенчмарка `drop = base_scores['general'][k] - adapter_scores['general'][k]`. `worst_general_drop = max(0.0, max(drop))`.\n"
                "4. `regressed_benchmarks` — отсортированный список общих бенчмарков, где `drop > max_general_drop + 1e-9`.\n"
                "5. `catastrophic_forgetting = len(regressed_benchmarks) > 0`; `promoted = (avg_domain_gain + 1e-9 >= min_domain_gain) and not catastrophic_forgetting`.\n"
                "6. Верните `{'promoted': promoted, 'avg_domain_gain': round(avg_domain_gain, 4), 'worst_general_drop': round(worst_general_drop, 4), 'catastrophic_forgetting': catastrophic_forgetting, 'regressed_benchmarks': regressed_benchmarks}`."
            ),
            "starter_code": (
                "def recommend_adaptation_strategy(\n"
                "    needs_fresh_facts: bool,\n"
                "    labeled_sft_examples: int,\n"
                "    preference_pairs: int,\n"
                "    style_or_format_drift: bool,\n"
                "    refusal_alignment_needed: bool = False,\n"
                ") -> str:\n"
                "    # Шаг 1: реализуйте дерево решений rag -> dpo -> lora_sft -> prompt\n"
                "    raise NotImplementedError('Implement recommend_adaptation_strategy')\n\n\n"
                "def evaluate_adapter_promotion(\n"
                "    base_scores: dict[str, dict[str, float]],\n"
                "    adapter_scores: dict[str, dict[str, float]],\n"
                "    min_domain_gain: float = 0.03,\n"
                "    max_general_drop: float = 0.02,\n"
                ") -> dict:\n"
                "    # Шаг 2: проверьте ключи domain/general, посчитайте avg_domain_gain, worst_general_drop и флаг promoted\n"
                "    raise NotImplementedError('Implement evaluate_adapter_promotion')\n"
            ),
            "reference_solution": (
                "def recommend_adaptation_strategy(\n"
                "    needs_fresh_facts: bool,\n"
                "    labeled_sft_examples: int,\n"
                "    preference_pairs: int,\n"
                "    style_or_format_drift: bool,\n"
                "    refusal_alignment_needed: bool = False,\n"
                ") -> str:\n"
                "    if needs_fresh_facts:\n"
                "        return 'rag'\n"
                "    if refusal_alignment_needed and preference_pairs >= 200:\n"
                "        return 'dpo'\n"
                "    if style_or_format_drift and labeled_sft_examples >= 300:\n"
                "        return 'lora_sft'\n"
                "    return 'prompt'\n\n\n"
                "def evaluate_adapter_promotion(\n"
                "    base_scores: dict[str, dict[str, float]],\n"
                "    adapter_scores: dict[str, dict[str, float]],\n"
                "    min_domain_gain: float = 0.03,\n"
                "    max_general_drop: float = 0.02,\n"
                ") -> dict:\n"
                "    for group in ('domain', 'general'):\n"
                "        b_grp = base_scores.get(group)\n"
                "        a_grp = adapter_scores.get(group)\n"
                "        if not isinstance(b_grp, dict) or not isinstance(a_grp, dict) or not b_grp:\n"
                "            raise ValueError(f'Missing or empty benchmark group: {group}')\n"
                "        if set(b_grp.keys()) != set(a_grp.keys()):\n"
                "            raise ValueError(f'Mismatched benchmark keys in {group}')\n\n"
                "    dom_keys = list(base_scores['domain'].keys())\n"
                "    avg_domain_gain = sum(\n"
                "        float(adapter_scores['domain'][k]) - float(base_scores['domain'][k])\n"
                "        for k in dom_keys\n"
                "    ) / len(dom_keys)\n\n"
                "    gen_keys = sorted(base_scores['general'].keys())\n"
                "    drops = {\n"
                "        k: float(base_scores['general'][k]) - float(adapter_scores['general'][k])\n"
                "        for k in gen_keys\n"
                "    }\n"
                "    worst_general_drop = max(0.0, max(drops.values()))\n"
                "    regressed = [k for k in gen_keys if drops[k] > max_general_drop + 1e-9]\n"
                "    catastrophic_forgetting = len(regressed) > 0\n"
                "    promoted = (avg_domain_gain + 1e-9 >= min_domain_gain) and not catastrophic_forgetting\n\n"
                "    return {\n"
                "        'promoted': promoted,\n"
                "        'avg_domain_gain': round(avg_domain_gain, 4),\n"
                "        'worst_general_drop': round(worst_general_drop, 4),\n"
                "        'catastrophic_forgetting': catastrophic_forgetting,\n"
                "        'regressed_benchmarks': regressed,\n"
                "    }\n"
            ),
            "test_code": (
                "import pytest\n"
                "from solution import evaluate_adapter_promotion, recommend_adaptation_strategy\n\n\n"
                "def test_strategy_decision_matrix():\n"
                "    assert recommend_adaptation_strategy(True, 1000, 500, True, True) == 'rag'\n"
                "    assert recommend_adaptation_strategy(False, 100, 250, False, True) == 'dpo'\n"
                "    assert recommend_adaptation_strategy(False, 500, 10, True, False) == 'lora_sft'\n"
                "    assert recommend_adaptation_strategy(False, 40, 20, True, True) == 'prompt'\n\n\n"
                "def test_promotion_gate_approves_healthy_and_blocks_forgetting():\n"
                "    base = {'domain': {'dsl': 0.70, 'json': 0.76}, 'general': {'mmlu': 0.68, 'code': 0.65}}\n"
                "    good = {'domain': {'dsl': 0.78, 'json': 0.80}, 'general': {'mmlu': 0.67, 'code': 0.66}}\n"
                "    res_ok = evaluate_adapter_promotion(base, good, min_domain_gain=0.04, max_general_drop=0.02)\n"
                "    assert res_ok['promoted'] is True\n"
                "    assert res_ok['catastrophic_forgetting'] is False\n"
                "    assert res_ok['avg_domain_gain'] == pytest.approx(0.06)\n\n"
                "    forget = {'domain': {'dsl': 0.85, 'json': 0.85}, 'general': {'mmlu': 0.61, 'code': 0.65}}\n"
                "    res_bad = evaluate_adapter_promotion(base, forget, min_domain_gain=0.04, max_general_drop=0.02)\n"
                "    assert res_bad['promoted'] is False\n"
                "    assert res_bad['catastrophic_forgetting'] is True\n"
                "    assert res_bad['regressed_benchmarks'] == ['mmlu']\n"
            ),
            "sql_setup": None,
            "hints": [
                {"level": 1, "penalty_pct": 15, "title": "Приоритет RAG для свежих фактов", "content": "Проверяйте `if needs_fresh_facts: return 'rag'` самым первым условием, даже если датасетов много."},
                {"level": 2, "penalty_pct": 30, "title": "Знак падения general-метрик", "content": "Падение считается как `base_score - adapter_score`: положительное значение означает регрессию относительно базы."},
                {"level": 3, "penalty_pct": 50, "title": "Допуск чисел с плавающей точкой", "content": "Используйте `drop > max_general_drop + 1e-9` и `avg_domain_gain + 1e-9 >= min_domain_gain`, чтобы избежать артефактов двоичного округления `0.68 - 0.66 = 0.020000000000000018`."},
            ],
        },
        {
            "id": "m14-l6-transformers-attention-classical-ml-gate",
            "order": 6,
            "title": "Self-Attention под капотом (QKᵀ/√d) и выбор Classical ML vs LLM",
            "lesson_type": "python",
            "xp": 155,
            "estimated_minutes": 28,
            "difficulty": "advanced",
            "theory_markdown": """### Две опоры Senior AI Engineer: механика Transformer и инженерный отказ от лишней LLM

#### 1. Scaled Dot-Product Self-Attention (`QKᵀ / √d_k`) и Causal Mask
Сердце любого современного трансформера — операция `torch.nn.functional.scaled_dot_product_attention` ([PyTorch Docs](https://pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)):

$$\\text{Attention}(Q, K, V) = \\text{softmax}\\!\\left(\\frac{QK^T}{\\sqrt{d_k}} + M\\right)V$$

- **Зачем делить на $\\sqrt{d_k}$?** Если координаты $q, k$ имеют нулевое среднее и дисперсию $1$, то дисперсия скалярного произведения $q \\cdot k$ равна $d_k$. При $d_k = 128$ скоры улетают в большие значения, `softmax` вырождается в one-hot `[0, ..., 1, ..., 0]`, а градиенты затухают. Деление на $\\sqrt{d_k}$ нормализует дисперсию обратно к $1$.
- **Численная стабильность `softmax`:** вычитание максимума строки $m_i = \\max_j s_{ij}$ перед `math.exp(s - m_i)` математически не меняет результат, но полностью устраняет `OverflowError` при больших логитах.
- **Каузальная маска (`causal=True`):** в decoder-only LLM (GPT, Llama, Qwen) токен $i$ может смотреть только на позиции $j \\le i$. Для всех будущих позиций $j > i$ до `softmax` добавляют $-\\infty$, чтобы `exp(-inf) == 0.0` (ноль утечки из будущего, а сумма весов прошлых токенов строго равна `1.0`). В PyTorch флаг `is_causal=True` автоматически включает аппаратные ядра FlashAttention / Memory-Efficient Attention.

#### 2. Метрики классического ML (Precision, Recall, F1, ROC-AUC)
На несбалансированных задачах (антифрод, спам, отток, триаж тикетов) `accuracy` обманчива. В `scikit-learn` ([roc_auc_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html), [precision_recall_fscore_support](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html)) используют:
- **Precision** $= \\frac{TP}{TP + FP}$, **Recall** $= \\frac{TP}{TP + FN}$, **F1** $= \\frac{2PR}{P + R}$ при выбранном пороге `threshold`.
- **ROC-AUC** — порогово-независимая метрика ранжирования: вероятность того, что случайный положительный объект получил скор выше случайного отрицательного (U-критерий Манна — Уитни с весом `0.5` для равных скоров, строго эквивалентный площади под ROC-кривой по правилу трапеций).

#### 3. Инженерный гейт: когда Classical ML / Rules бьют LLM
LLM — дорогой (в 100–1000x дороже GBDT), медленный (сотни мс – секунды) и стохастический компонент.
- **Точные шаблоны/правила без генерации** → `deterministic_rules` (`regex` / `BM25` / бизнес-правила): 0 галлюцинаций, субмиллисекундная задержка.
- **Табличные данные без генерации** → `classical_ml` ([LightGBM](https://lightgbm.readthedocs.io/en/latest/Features.html) / `XGBoost` / `LogisticRegression`): быстрее, дешевле, лучше откалиброваны и точнее LLM на структурированных признаках.
- **Жёсткий SLA (`<= 50 ms`), бюджет (`< $0.10 / 1k`) или высокий трафик (`>= 1M/мес`)**: при наличии разметки (`>= 1000`) — `classical_ml`, при холодном старте (`< 1000`) или необходимости генерации — `hybrid_ml_then_llm` (быстрый роутер / дистилляция + LLM только на сложный хвост).
""",
            "worked_example_markdown": """### Разобранный пример: Attention, ROC-AUC с ничьими и гейт ML vs LLM

**1. Causal Self-Attention (`d_k = 2`, `causal=True`):**
- `Q = [[1.0, 0.0], [0.0, 1.0]]`, `K = [[1.0, 0.0], [0.0, 1.0]]`, `V = [[10.0, 0.0], [0.0, 20.0]]`.
- Строка `i = 0`: разрешён только `j = 0` (`j = 1` замаскирован `-inf`) → `attn_weights[0] = [1.0, 0.0]`, `output[0] = V[0] = [10.0, 0.0]`. Будущий токен `V[1]` никак не протекает в `output[0]`!
- Строка `i = 1`: скоры `[0.0, 1 / sqrt(2)] ≈ [0.0, 0.7071]`, после стабильного `softmax` веса `≈ [0.3302, 0.6698]`, `output[1] ≈ [3.302, 13.396]`.

**2. Метрики с совпадающими скорами (ties):**
- `y_true = [1, 1, 0, 0]`, `y_score = [0.9, 0.5, 0.5, 0.1]`, `threshold = 0.5`:
- `y_pred = [1, 1, 1, 0]` → `tp=2, fp=1, fn=0, tn=1`, `precision = 2/3 ≈ 0.6667`, `recall = 1.0`, `f1 = 0.8`.
- Пары `(pos, neg)` (всего `2 * 2 = 4`): `(0.9 > 0.5 → 1)`, `(0.9 > 0.1 → 1)`, `(0.5 == 0.5 → 0.5)`, `(0.5 > 0.1 → 1)` → `roc_auc = 3.5 / 4 = 0.875`.

**3. Выбор архитектуры `choose_ml_or_llm`:**
- Антифрод по 45 табличным фичам → `approach = "classical_ml"` (`LightGBM`), `llm_required = False`.
- Высоконагруженная классификация текста (`2M/мес`, SLA `20 ms`), но пока лишь `120` размеченных тикетов → `approach = "hybrid_ml_then_llm"`, `llm_required = True`.
""",
            "official_docs": {
                "title": "PyTorch Docs — torch.nn.functional.scaled_dot_product_attention",
                "url": "https://pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html",
                "signature": "torch.nn.functional.scaled_dot_product_attention(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, enable_gqa=False)",
                "ru_explanation": "Эталонная реализация Scaled Dot-Product Attention в PyTorch: делит QK^T на sqrt(d_k), применяет нижнетреугольную каузальную маску при is_causal=True и автоматически выбирает FlashAttention / Memory-Efficient ядро.",
            },
            "notebook_prompt": {
                "note_number": "M14-06",
                "title": "Self-Attention (QKᵀ/√d + Causal Mask) и Гейт Classical ML vs LLM",
                "what_to_draw": "Слева: схема Q x Kᵀ -> /√d_k -> + Causal Mask (-inf выше диагонали) -> Stable Softmax (s - max) -> x V. Справа: дерево решений [Regex/BM25 -> Tabular LightGBM -> Strict SLA/Budget (ML или Hybrid) -> Generative LLM].",
                "why_it_matters": "На Senior AI собеседованиях одновременно проверяют глубину понимания трансформеров и зрелость архитектора — умение выбрать LightGBM/BM25 вместо дорогой LLM.",
            },
            "interview_trap": {
                "question": "Почему при causal masking верхний треугольник матрицы QKᵀ/√d_k заполняют именно -inf ДО softmax, а не нулями до или после softmax?",
                "ideal_answer": "Если записать 0 ДО softmax, то exp(0) = 1 — будущие токены получат ненулевой вес и модель будет подглядывать в ответ (data leakage). Если обнулить ПОСЛЕ softmax без перенормировки, сумма весов строки станет меньше 1 и сломается масштаб выхода. Маска -inf до softmax даёт exp(-inf) = 0, полностью отсекая будущее и автоматически нормируя оставшиеся прошлые веса в сумму 1.",
            },
            "task_markdown": """Реализуйте три функции на чистом Python (только `math` из stdlib):

1. **`scaled_dot_product_attention(Q, K, V, causal: bool = True) -> tuple[list[list[float]], list[list[float]]]`**:
   - Провалидируйте матрицы: `Q (L x d_k)`, `K (S x d_k)`, `V (S x d_v)` — непустые 2D-списки с одинаковой длиной строк внутри каждой матрицы, `d_k >= 1`, `d_v >= 1`, `len(Q[0]) == len(K[0])`, `len(K) == len(V)` (иначе `raise ValueError`).
   - Посчитайте скоры `dot(Q[i], K[j]) / math.sqrt(d_k)`.
   - Если `causal=True`, для всех `j > i` применяйте маску `-math.inf` (итоговый вес строго `0.0`).
   - Примените численно стабильный `softmax` по строкам (вычитайте максимум немаскированных элементов строки перед `math.exp`, чтобы не было `OverflowError` при больших значениях `Q`/`K`).
   - Вычислите `output = attn_weights @ V` размерности `(L, d_v)` и верните `(output, attn_weights)`.

2. **`compute_binary_metrics(y_true: list[int], y_score: list[float], threshold: float = 0.5) -> dict`**:
   - Провалидируйте входы: непустые списки одинаковой длины, все метки `y_true` строго в `{0, 1}`, и присутствуют оба класса (`0` и `1`), иначе `raise ValueError`.
   - Предсказания: `y_pred = 1 if score >= threshold else 0`.
   - Посчитайте `tp`, `fp`, `fn`, `tn` (целые) и `precision`, `recall`, `f1` (вещественные; `0.0` при делении на 0).
   - Посчитайте точный `roc_auc` (по правилу трапеций или эквивалентному U-критерию Манна — Уитни с весом `0.5` при равенстве скоров `s_pos == s_neg`, как в `sklearn.metrics.roc_auc_score`).
   - Верните `{"precision": ..., "recall": ..., "f1": ..., "roc_auc": ..., "tp": ..., "fp": ..., "fn": ..., "tn": ...}`.

3. **`choose_ml_or_llm(task_spec: dict) -> dict`**:
   - Ожидаемые поля `task_spec`:
     - `input_type`: `"tabular"` | `"unstructured_text"` | `"mixed"` (иначе `raise ValueError`),
     - `requires_generation`: `bool`,
     - `deterministic_pattern`: `bool` (по умолчанию `False`),
     - `latency_sla_ms`: `int` (`> 0`, иначе `raise ValueError`),
     - `monthly_requests`: `int` (`>= 0`, иначе `raise ValueError`),
     - `max_cost_per_1k_usd`: `float` (`>= 0`, иначе `raise ValueError`),
     - `labeled_examples`: `int` (`>= 0`, иначе `raise ValueError`).
   - Приоритет выбора (строго сверху вниз):
     1. `deterministic_pattern` и `not requires_generation` → `approach = "deterministic_rules"`, `recommended_stack = "regex / business_rules / BM25"`, `reasons = ["deterministic_pattern"]`.
     2. `input_type == "tabular"` и `not requires_generation` → `approach = "classical_ml"`, `recommended_stack = "LightGBM / XGBoost / LogisticRegression"`, `reasons = ["tabular_input", "sufficient_labeled_data" if labeled_examples >= 1000 else "cold_start_low_labels"]`.
     3. `not requires_generation` и есть хотя бы одно ограничение масштаба/экономики (`latency_sla_ms <= 50` → `"tight_latency_sla"`, `max_cost_per_1k_usd < 0.10` → `"tight_cost_budget"`, `monthly_requests >= 1_000_000` → `"high_volume"`):
        - при `labeled_examples >= 1000` → `approach = "classical_ml"`, `recommended_stack = "TF-IDF/BM25 + LightGBM / distilled encoder"`, в `reasons` добавьте `"sufficient_labeled_data"`;
        - иначе → `approach = "hybrid_ml_then_llm"`, `recommended_stack = "LLM silver labeling -> distill to LightGBM / small classifier"`, в `reasons` добавьте `"cold_start_low_labels"`.
     4. `requires_generation` и (`latency_sla_ms <= 50` или `max_cost_per_1k_usd < 0.10`) → `approach = "hybrid_ml_then_llm"`, `recommended_stack = "BM25/LightGBM router + template cache + LLM fallback"`, `reasons` включает `"open_ended_generation"` и сработавшие ограничения (`"tight_latency_sla"`, `"tight_cost_budget"`).
     5. Иначе → `approach = "llm"`, `recommended_stack = "Prompted LLM / RAG + Structured Outputs"`, `reasons = ["open_ended_generation"]` если `requires_generation` иначе `["unstructured_low_volume_within_budget"]`.
   - Верните `{"approach": approach, "recommended_stack": recommended_stack, "reasons": reasons, "llm_required": approach in ("llm", "hybrid_ml_then_llm")}`.
""",
            "starter_code": """from __future__ import annotations

import math


def scaled_dot_product_attention(
    Q: list[list[float]],
    K: list[list[float]],
    V: list[list[float]],
    causal: bool = True,
) -> tuple[list[list[float]], list[list[float]]]:
    # Шаг 1: проверь размерности Q (L x d_k), K (S x d_k), V (S x d_v)
    # Шаг 2: посчитай (Q @ K^T) / sqrt(d_k), наложи causal mask (-inf для j > i) и стабильный softmax (score - row_max)
    # Шаг 3: вычисли output = attn_weights @ V и верни (output, attn_weights)
    raise NotImplementedError


def compute_binary_metrics(
    y_true: list[int],
    y_score: list[float],
    threshold: float = 0.5,
) -> dict:
    # Шаг 1: проверь входные списки (непустые, равной длины, метки в {0, 1}, оба класса присутствуют)
    # Шаг 2: посчитай tp, fp, fn, tn, precision, recall, f1 и точный roc_auc (с учётом ties = 0.5)
    raise NotImplementedError


def choose_ml_or_llm(task_spec: dict) -> dict:
    # Шаг 1: провалидируй поля task_spec
    # Шаг 2: примени дерево решений deterministic_rules -> classical_ml -> hybrid_ml_then_llm -> llm
    raise NotImplementedError
""",
            "reference_solution": """from __future__ import annotations

import math

_VALID_INPUT_TYPES = {"tabular", "unstructured_text", "mixed"}


def _validate_matrix(mat: list[list[float]], name: str) -> tuple[int, int]:
    if not isinstance(mat, list) or not mat:
        raise ValueError(f"{name} must be a non-empty 2D list")
    first_row = mat[0]
    if not isinstance(first_row, list) or not first_row:
        raise ValueError(f"{name} rows must be non-empty lists")
    cols = len(first_row)
    for row in mat:
        if not isinstance(row, list) or len(row) != cols:
            raise ValueError(f"{name} has inconsistent row lengths")
    return len(mat), cols


def scaled_dot_product_attention(
    Q: list[list[float]],
    K: list[list[float]],
    V: list[list[float]],
    causal: bool = True,
) -> tuple[list[list[float]], list[list[float]]]:
    seq_q, d_k = _validate_matrix(Q, "Q")
    seq_k, k_dim = _validate_matrix(K, "K")
    seq_v, d_v = _validate_matrix(V, "V")
    if d_k != k_dim:
        raise ValueError(f"Q dim ({d_k}) must match K dim ({k_dim})")
    if seq_k != seq_v:
        raise ValueError(f"K length ({seq_k}) must match V length ({seq_v})")

    scale = 1.0 / math.sqrt(float(d_k))
    attn_weights: list[list[float]] = []

    for i in range(seq_q):
        q_row = Q[i]
        raw_scores: list[float] = []
        valid_scores: list[float] = []
        for j in range(seq_k):
            if causal and j > i:
                raw_scores.append(-math.inf)
            else:
                dot = sum(float(q_row[d]) * float(K[j][d]) for d in range(d_k)) * scale
                raw_scores.append(dot)
                valid_scores.append(dot)

        row_max = max(valid_scores)
        exps = [0.0 if s == -math.inf else math.exp(s - row_max) for s in raw_scores]
        denom = sum(exps)
        attn_weights.append([e / denom for e in exps])

    output: list[list[float]] = []
    for i in range(seq_q):
        w_row = attn_weights[i]
        out_row = [
            sum(w_row[j] * float(V[j][d]) for j in range(seq_k))
            for d in range(d_v)
        ]
        output.append(out_row)

    return output, attn_weights


def compute_binary_metrics(
    y_true: list[int],
    y_score: list[float],
    threshold: float = 0.5,
) -> dict:
    if not y_true or len(y_true) != len(y_score):
        raise ValueError("y_true and y_score must be non-empty lists of equal length")
    if any(y not in (0, 1) for y in y_true):
        raise ValueError("y_true must contain only 0 and 1")

    pos_scores = [float(s) for y, s in zip(y_true, y_score) if y == 1]
    neg_scores = [float(s) for y, s in zip(y_true, y_score) if y == 0]
    if not pos_scores or not neg_scores:
        raise ValueError("y_true must contain both positive (1) and negative (0) classes")

    tp = fp = fn = tn = 0
    for yt, s in zip(y_true, y_score):
        yp = 1 if float(s) >= threshold else 0
        if yt == 1 and yp == 1:
            tp += 1
        elif yt == 0 and yp == 1:
            fp += 1
        elif yt == 1 and yp == 0:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    concordant = 0.0
    for ps in pos_scores:
        for ns in neg_scores:
            if ps > ns:
                concordant += 1.0
            elif ps == ns:
                concordant += 0.5
    roc_auc = concordant / (len(pos_scores) * len(neg_scores))

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "roc_auc": roc_auc,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }


def choose_ml_or_llm(task_spec: dict) -> dict:
    input_type = str(task_spec.get("input_type", "")).strip().lower()
    if input_type not in _VALID_INPUT_TYPES:
        raise ValueError(f"Invalid input_type: {input_type!r}")

    requires_generation = bool(task_spec.get("requires_generation", False))
    deterministic_pattern = bool(task_spec.get("deterministic_pattern", False))
    latency_sla_ms = int(task_spec["latency_sla_ms"])
    monthly_requests = int(task_spec["monthly_requests"])
    max_cost_per_1k_usd = float(task_spec["max_cost_per_1k_usd"])
    labeled_examples = int(task_spec["labeled_examples"])

    if latency_sla_ms <= 0:
        raise ValueError("latency_sla_ms must be > 0")
    if monthly_requests < 0 or max_cost_per_1k_usd < 0.0 or labeled_examples < 0:
        raise ValueError("monthly_requests, max_cost_per_1k_usd, and labeled_examples must be >= 0")

    def _result(approach: str, stack: str, reasons: list[str]) -> dict:
        return {
            "approach": approach,
            "recommended_stack": stack,
            "reasons": reasons,
            "llm_required": approach in ("llm", "hybrid_ml_then_llm"),
        }

    if deterministic_pattern and not requires_generation:
        return _result("deterministic_rules", "regex / business_rules / BM25", ["deterministic_pattern"])

    if input_type == "tabular" and not requires_generation:
        label_reason = "sufficient_labeled_data" if labeled_examples >= 1000 else "cold_start_low_labels"
        return _result("classical_ml", "LightGBM / XGBoost / LogisticRegression", ["tabular_input", label_reason])

    constraints: list[str] = []
    if latency_sla_ms <= 50:
        constraints.append("tight_latency_sla")
    if max_cost_per_1k_usd < 0.10:
        constraints.append("tight_cost_budget")
    if monthly_requests >= 1_000_000:
        constraints.append("high_volume")

    if not requires_generation and constraints:
        if labeled_examples >= 1000:
            return _result(
                "classical_ml",
                "TF-IDF/BM25 + LightGBM / distilled encoder",
                constraints + ["sufficient_labeled_data"],
            )
        return _result(
            "hybrid_ml_then_llm",
            "LLM silver labeling -> distill to LightGBM / small classifier",
            constraints + ["cold_start_low_labels"],
        )

    gen_constraints = [c for c in constraints if c in ("tight_latency_sla", "tight_cost_budget")]
    if requires_generation and gen_constraints:
        return _result(
            "hybrid_ml_then_llm",
            "BM25/LightGBM router + template cache + LLM fallback",
            ["open_ended_generation"] + gen_constraints,
        )

    reason = "open_ended_generation" if requires_generation else "unstructured_low_volume_within_budget"
    return _result("llm", "Prompted LLM / RAG + Structured Outputs", [reason])
""",
            "test_code": """import math
import pytest
from solution import (
    choose_ml_or_llm,
    compute_binary_metrics,
    scaled_dot_product_attention,
)


def test_scaled_dot_product_attention_causal_and_no_future_leakage():
    Q = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
    K = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
    V_a = [[10.0, 0.0], [0.0, 20.0], [5.0, 5.0]]
    V_b = [[10.0, 0.0], [999.0, 999.0], [-500.0, 777.0]]

    out_a, w_a = scaled_dot_product_attention(Q, K, V_a, causal=True)
    out_b, w_b = scaled_dot_product_attention(Q, K, V_b, causal=True)

    # Upper triangle weights strictly 0.0; every row sums to 1.0
    for i in range(3):
        assert sum(w_a[i]) == pytest.approx(1.0)
        for j in range(i + 1, 3):
            assert w_a[i][j] == 0.0

    # Token 0 output must be completely unaffected by future token values V[1], V[2]
    assert out_a[0] == pytest.approx([10.0, 0.0])
    assert out_b[0] == pytest.approx(out_a[0])

    # Exact verification of row 1: scores [0, 1/sqrt(2)]
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    e0, e1 = math.exp(0.0 - inv_sqrt2), 1.0
    expected_w1 = [e0 / (e0 + e1), e1 / (e0 + e1), 0.0]
    assert w_a[1] == pytest.approx(expected_w1, rel=1e-6)
    assert out_a[1] == pytest.approx([expected_w1[0] * 10.0, expected_w1[1] * 20.0], rel=1e-6)

    # Non-causal attention allows attending to future positions
    _, w_bidir = scaled_dot_product_attention(Q, K, V_a, causal=False)
    assert w_bidir[0][2] > 0.0


def test_scaled_dot_product_attention_numerical_stability_and_validation():
    # Extreme logits (dot product ~1e6) must not trigger OverflowError or NaN
    Q = [[1000.0, 0.0], [1000.0, 1000.0]]
    K = [[1000.0, 0.0], [1000.0, 1000.0]]
    V = [[1.0, 2.0], [3.0, 4.0]]
    out, weights = scaled_dot_product_attention(Q, K, V, causal=True)
    assert weights[0] == pytest.approx([1.0, 0.0])
    assert weights[1] == pytest.approx([0.0, 1.0])
    assert out[1] == pytest.approx([3.0, 4.0])
    assert all(math.isfinite(val) for row in out for val in row)

    with pytest.raises(ValueError):
        scaled_dot_product_attention([[1.0, 2.0]], [[1.0]], [[1.0]])


def test_compute_binary_metrics_exact_precision_recall_f1_and_roc_auc_with_ties():
    y_true = [1, 1, 0, 0]
    y_score = [0.9, 0.5, 0.5, 0.1]
    res = compute_binary_metrics(y_true, y_score, threshold=0.5)
    assert res["tp"] == 2 and res["fp"] == 1 and res["fn"] == 0 and res["tn"] == 1
    assert res["precision"] == pytest.approx(2.0 / 3.0)
    assert res["recall"] == pytest.approx(1.0)
    assert res["f1"] == pytest.approx(0.8)
    assert res["roc_auc"] == pytest.approx(0.875)

    # Single-class y_true must raise ValueError (like sklearn.metrics.roc_auc_score)
    with pytest.raises(ValueError):
        compute_binary_metrics([1, 1, 1], [0.9, 0.8, 0.7])


def test_choose_ml_or_llm_decision_gate():
    regex_case = choose_ml_or_llm({
        "input_type": "unstructured_text",
        "requires_generation": False,
        "deterministic_pattern": True,
        "latency_sla_ms": 200,
        "monthly_requests": 100_000,
        "max_cost_per_1k_usd": 2.0,
        "labeled_examples": 0,
    })
    assert regex_case["approach"] == "deterministic_rules"
    assert regex_case["llm_required"] is False

    tabular_fraud = choose_ml_or_llm({
        "input_type": "tabular",
        "requires_generation": False,
        "deterministic_pattern": False,
        "latency_sla_ms": 150,
        "monthly_requests": 500_000,
        "max_cost_per_1k_usd": 5.0,
        "labeled_examples": 50_000,
    })
    assert tabular_fraud["approach"] == "classical_ml"
    assert "tabular_input" in tabular_fraud["reasons"]
    assert tabular_fraud["llm_required"] is False

    high_qps_labeled = choose_ml_or_llm({
        "input_type": "unstructured_text",
        "requires_generation": False,
        "deterministic_pattern": False,
        "latency_sla_ms": 25,
        "monthly_requests": 2_000_000,
        "max_cost_per_1k_usd": 0.05,
        "labeled_examples": 15_000,
    })
    assert high_qps_labeled["approach"] == "classical_ml"
    assert "sufficient_labeled_data" in high_qps_labeled["reasons"]
    assert high_qps_labeled["llm_required"] is False

    high_qps_cold = choose_ml_or_llm({
        "input_type": "unstructured_text",
        "requires_generation": False,
        "deterministic_pattern": False,
        "latency_sla_ms": 25,
        "monthly_requests": 2_000_000,
        "max_cost_per_1k_usd": 0.05,
        "labeled_examples": 150,
    })
    assert high_qps_cold["approach"] == "hybrid_ml_then_llm"
    assert "tight_latency_sla" in high_qps_cold["reasons"]
    assert "cold_start_low_labels" in high_qps_cold["reasons"]
    assert high_qps_cold["llm_required"] is True

    gen_tight_budget = choose_ml_or_llm({
        "input_type": "unstructured_text",
        "requires_generation": True,
        "deterministic_pattern": False,
        "latency_sla_ms": 400,
        "monthly_requests": 800_000,
        "max_cost_per_1k_usd": 0.05,
        "labeled_examples": 200,
    })
    assert gen_tight_budget["approach"] == "hybrid_ml_then_llm"
    assert "tight_cost_budget" in gen_tight_budget["reasons"]
    assert gen_tight_budget["llm_required"] is True

    gen_summary = choose_ml_or_llm({
        "input_type": "unstructured_text",
        "requires_generation": True,
        "deterministic_pattern": False,
        "latency_sla_ms": 2500,
        "monthly_requests": 15_000,
        "max_cost_per_1k_usd": 8.0,
        "labeled_examples": 20,
    })
    assert gen_summary["approach"] == "llm"
    assert gen_summary["llm_required"] is True
""",
            "sql_setup": None,
            "hints": [
                {
                    "level": 1,
                    "penalty_pct": 15,
                    "title": "Стабильный softmax и causal mask (-inf)",
                    "content": "Для строки `i` маскируйте все `j > i` значением `-math.inf` ДО softmax, найдите `row_max` среди немаскированных скоров и вычисляйте `0.0 if s == -math.inf else math.exp(s - row_max)`.",
                },
                {
                    "level": 2,
                    "penalty_pct": 30,
                    "title": "Точный ROC-AUC при совпадении скоров (ties)",
                    "content": "Разделите скоры на `pos_scores` (`y == 1`) и `neg_scores` (`y == 0`): каждая пара `ps > ns` добавляет `1.0`, каждая ничья `ps == ns` добавляет `0.5`, сумма делится на `len(pos_scores) * len(neg_scores)`.",
                },
                {
                    "level": 3,
                    "penalty_pct": 50,
                    "title": "Порядок проверок в choose_ml_or_llm",
                    "content": "Сначала отсеките `deterministic_pattern` (без генерации), затем `input_type == 'tabular'` (без генерации), затем ограничения SLA/бюджета/объёма (выбор `classical_ml` vs `hybrid_ml_then_llm` по `labeled_examples >= 1000`), затем генеративный гибрид при жёстком SLA/бюджете, и только в конце `llm`.",
                },
            ],
        },
    ],
}
