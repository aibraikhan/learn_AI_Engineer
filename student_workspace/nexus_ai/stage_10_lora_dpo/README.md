# NexusAI Stage 10 — SFT/DPO Dataset Pipeline & LoRA Adapter Gate (`boss-m14`)

В этом этапе вы реализуете математическое ядро **LoRA / 4-bit QLoRA / DPO**, конвейер очистки обучающих выборок от **train/eval leakage** и автоматический релизный гейт против **catastrophic forgetting**.

## Файлы для реализации

1. **`lora_math.py`**
   - `LoRALinear(W, r, alpha=16.0, A=None, B=None)` — низкоранговый прямой проход `W @ x + (alpha / r) * B @ (A @ x)`, нулевая инициализация `B`, слияние весов `merge_weights()` и доля параметров `trainable_ratio_pct()`.
   - `quantize_blockwise_int4`, `dequantize_blockwise_int4`, `quantization_mse` — блочное симметричное 4-bit квантование `[-7..7]`, защищающее веса от выбросов (outliers).
   - `estimate_training_vram_gb` — расчёт памяти под веса, градиенты и состояния `AdamW` для `full_fp16`, `lora` и `qlora` с проверкой вместимости в `16 GB` Colab T4 (`<= 15.0 GB`).
   - `compute_dpo_loss` — численно стабильный расчёт неявных наград, `margin` и `softplus(-margin)`.

2. **`dataset_pipeline.py`**
   - `curate_sft_dataset` — проверка структуры `messages` (финальный непустой `assistant`), фильтр утечек против `eval_prompts` и дедупликация по 3-граммному коэффициенту Жаккара.
   - `validate_dpo_triples` — очистка пар предпочтений `(prompt, chosen, rejected)` от пустых полей и вырожденных дублей (`chosen == rejected`).
   - `recommend_adaptation_strategy` и `evaluate_adapter_promotion` — архитектурный выбор (`rag` / `dpo` / `lora_sft` / `prompt`) и блокировка адаптеров с деградацией общих бенчмарков.

---

## Реальный запуск QLoRA SFT + DPO на Google Colab Free T4 (`Unsloth` + `TRL`)

После локальной проверки пайплайна перенесите очищенные `sft_clean.jsonl` и `dpo_clean.jsonl` в ноутбук Google Colab с GPU **Tesla T4 (16 GB)**:

```bash
pip install -U "unsloth[colab-new]" trl peft transformers datasets bitsandbytes
```

```python
from datasets import load_dataset
from unsloth import FastLanguageModel
from trl import DPOConfig, DPOTrainer, SFTConfig, SFTTrainer

# 1. Загружаем 4-bit QLoRA базу (~5.2 GB VRAM вместо 114 GB Full SFT)
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/Qwen2.5-7B-Instruct-bnb-4bit",
    max_seq_length=2048,
    load_in_4bit=True,
)
model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    lora_alpha=32,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
)

# 2. SFT дообучение на очищенных примерах
sft_ds = load_dataset("json", data_files="sft_clean.jsonl", split="train")
SFTTrainer(
    model=model,
    tokenizer=tokenizer,
    train_dataset=sft_ds,
    args=SFTConfig(
        output_dir="./out_sft",
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        max_steps=120,
        learning_rate=2e-4,
        fp16=True,
    ),
).train()

# 3. DPO выравнивание (ref_model=None переиспользует замороженную 4-bit базу без удвоения VRAM)
dpo_ds = load_dataset("json", data_files="dpo_clean.jsonl", split="train")
DPOTrainer(
    model=model,
    ref_model=None,
    tokenizer=tokenizer,
    train_dataset=dpo_ds,
    args=DPOConfig(
        output_dir="./out_dpo",
        beta=0.1,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        max_steps=80,
        learning_rate=5e-6,
    ),
).train()

# 4. Экспорт после прохождения Forgetting Gate:
# Вариант A — слитые FP16 веса для vLLM:
model.save_pretrained_merged("nexus-qwen2.5-7b-merged", tokenizer, save_method="merged_16bit")
# Вариант B — GGUF Q4_K_M для локального Ollama / llama.cpp:
model.save_pretrained_gguf("nexus-qwen2.5-7b-gguf", tokenizer, quantization_method="q4_k_m")
```
