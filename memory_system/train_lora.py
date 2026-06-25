from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .config import ROOT, load_config
from .gpu import select_gpu, selection_message
from .gpu_lock import acquire_gpu_lock
from .intervals import format_timestamp, utc_now
from .registry import register
from .window_manager import WINDOWS_DIR, list_windows


def inspect_linear_modules(model_name: str, revision: str | None = None) -> list[str]:
    selected = select_gpu()
    if message := selection_message(selected):
        print(message)
    try:
        from transformers import AutoModelForCausalLM
    except ImportError as exc:
        raise RuntimeError("Install memory dependencies with: uv sync --extra memory") from exc
    model = AutoModelForCausalLM.from_pretrained(model_name, revision=revision, device_map="cpu", trust_remote_code=False)
    return sorted({name.rsplit(".", 1)[-1] for name, module in model.named_modules() if module.__class__.__name__ == "Linear"})


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _portable_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def latest_closed_window() -> str:
    closed = [window for window in list_windows() if window["status"] == "closed"]
    if not closed:
        raise RuntimeError("No closed memory window exists")
    return closed[-1]["window_id"]


def train_window(window_id: str) -> dict[str, Any]:
    gpu_lock = acquire_gpu_lock(f"memory-lora:{window_id}")
    selected = select_gpu()
    if message := selection_message(selected):
        print(message)
    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, DataCollatorForLanguageModeling, Trainer, TrainingArguments, set_seed
    except ImportError as exc:
        raise RuntimeError("Install memory dependencies with: uv sync --extra memory") from exc

    config = load_config()
    memory_cfg, lora = config["memory"], config["lora"]
    window_dir = WINDOWS_DIR / window_id
    manifest = json.loads((window_dir / "manifest.json").read_text(encoding="utf-8"))
    train_rows, eval_rows = _load_jsonl(window_dir / "train.jsonl"), _load_jsonl(window_dir / "eval.jsonl")
    if manifest["event_count"] < memory_cfg["min_events_for_lora"] or len(train_rows) < memory_cfg["min_train_examples_for_lora"]:
        raise RuntimeError("Window does not meet min_events_for_lora/min_train_examples_for_lora")
    set_seed(lora["seed"])
    quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16) if lora["load_in_4bit"] else None
    model = AutoModelForCausalLM.from_pretrained(lora["base_research_model"], revision=lora.get("base_model_revision"), quantization_config=quantization, device_map={"": 0}, dtype=torch.bfloat16 if lora["bf16"] else None, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(lora["base_research_model"], revision=lora.get("base_model_revision"), trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    available = {name.rsplit(".", 1)[-1] for name, _ in model.named_modules()}
    missing = sorted(set(lora["target_modules"]) - available)
    if missing:
        raise RuntimeError(f"Could not find target modules: {', '.join(missing)}. Run `autoresearch-memory inspect-model --model <name>`.")
    if lora["load_in_4bit"]:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=lora["gradient_checkpointing"])
    model = get_peft_model(model, LoraConfig(r=lora["rank"], lora_alpha=lora["alpha"], lora_dropout=lora["dropout"], target_modules=lora["target_modules"], task_type="CAUSAL_LM"))

    def tokenize(row: dict[str, Any]) -> dict[str, Any]:
        text = tokenizer.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=False)
        return tokenizer(text, truncation=True, max_length=lora["max_seq_len"])

    train_dataset = Dataset.from_list(train_rows).map(tokenize, remove_columns=["messages"])
    eval_dataset = Dataset.from_list(eval_rows).map(tokenize, remove_columns=["messages"]) if eval_rows else None
    output = window_dir / "adapter"
    args = TrainingArguments(output_dir=str(output), num_train_epochs=lora["epochs"], learning_rate=lora["learning_rate"], per_device_train_batch_size=1, per_device_eval_batch_size=1, gradient_accumulation_steps=8, bf16=lora["bf16"], logging_steps=1, save_strategy="no", eval_strategy="epoch" if eval_dataset else "no", report_to=[], seed=lora["seed"], gradient_checkpointing=lora["gradient_checkpointing"])
    trainer = Trainer(model=model, args=args, train_dataset=train_dataset, eval_dataset=eval_dataset, data_collator=DataCollatorForLanguageModeling(tokenizer, mlm=False))
    train_result = trainer.train()
    eval_metrics = trainer.evaluate() if eval_dataset else {}
    model.save_pretrained(output, safe_serialization=True)
    tokenizer.save_pretrained(output)
    (output / "training_args.json").write_text(json.dumps(args.to_dict(), indent=2, default=str) + "\n", encoding="utf-8")
    metrics = {"window_id": window_id, "base_model": lora["base_research_model"], "base_model_revision": lora.get("base_model_revision"), "train_examples": len(train_rows), "eval_examples": len(eval_rows), "train_loss": train_result.training_loss, "eval_loss": eval_metrics.get("eval_loss"), "eval_perplexity": math.exp(eval_metrics["eval_loss"]) if eval_metrics.get("eval_loss", 100) < 20 else None, "rank": lora["rank"], "alpha": lora["alpha"], "dropout": lora["dropout"], "dataset_sha256": manifest.get("dataset_sha256"), "seed": lora["seed"], "created_at": format_timestamp(utc_now())}
    (window_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    record = {"adapter_id": f"lora_{window_id}", "window_id": window_id, "start_ts": manifest["start_ts"], "end_ts": manifest["end_ts"], "interval": manifest["interval"], "base_model": lora["base_research_model"], "adapter_path": _portable_path(output), "summary_path": _portable_path(window_dir / "summary.md"), "event_count": manifest["event_count"], "train_examples": len(train_rows), "eval_loss": metrics["eval_loss"], "status": "trained", "created_at": metrics["created_at"]}
    register(record)
    del gpu_lock
    return metrics
