from __future__ import annotations

from .config import ROOT
from .generate_context import render_context
from .gpu import select_gpu, selection_message
from .router import route


def answer(query: str, *, use_adapter: bool = True, max_new_tokens: int = 512) -> str:
    selected = route(query)
    evidence = render_context(query, selected)
    if not use_adapter or not selected.adapter:
        return evidence
    gpu = select_gpu()
    if message := selection_message(gpu):
        print(message)
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    except ImportError as exc:
        raise RuntimeError("Install memory dependencies with: uv sync --extra memory") from exc
    record = selected.adapter
    adapter_path = ROOT / record["adapter_path"]
    tokenizer = AutoTokenizer.from_pretrained(adapter_path, trust_remote_code=False)
    quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForCausalLM.from_pretrained(record["base_model"], quantization_config=quantization, device_map={"": 0}, trust_remote_code=False)
    model = PeftModel.from_pretrained(model, adapter_path)
    messages = [
        {"role": "system", "content": "You are an AutoResearch memory assistant. Use only supplied evidence. Never invent commits or metrics. State uncertainty."},
        {"role": "user", "content": f"Question: {query}\n\n{evidence}"},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        generated = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(generated[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True)
