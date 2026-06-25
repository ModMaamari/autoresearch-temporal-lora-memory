from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
from typing import Any

from .events import read_events
from .summarize import render_summary

SYSTEM = "You are a research-memory assistant for an AutoResearch project. Use only provided evidence. Distinguish exact facts from learned patterns."


def _evidence(events: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(e, sort_keys=True) for e in events)


def build_examples(events: list[dict[str, Any]], previous_summary: str | None = None) -> list[dict[str, Any]]:
    evidence = _evidence(events)
    summary = render_summary(events, "dataset source")
    prompts = [
        ("Summarize this window's research progress.", summary),
        ("What happened in this time window? Give exact commit-level facts.", summary),
        ("Propose the next low-risk experiment, with rationale, risk, expected metric direction, and evidence.", summary),
    ]
    failures = [e for e in events if e.get("status") == "crash"]
    experiments = [
        e for e in events
        if e.get("type") in {"experiment_result", "experiment_crash"}
    ]
    for event in experiments:
        commit = event.get("commit", "unknown")
        description = event.get("description", "unspecified experiment")
        metric = event.get("val_bpb")
        exact = (
            f"Commit {commit} tested: {description}. "
            f"Status: {event.get('status', 'unknown')}."
        )
        if isinstance(metric, (int, float)):
            exact += f" Exact val_bpb: {metric:.6f}."
        prompts.append((
            f"What exactly happened in experiment {commit}?",
            exact,
        ))
        prompts.append((
            f"What lesson should influence the next experiment after {commit}?",
            (
                f"Use commit {commit} as evidence. The change was '{description}' "
                f"and its recorded status was {event.get('status', 'unknown')}. "
                "Prefer a small follow-up that isolates one variable; verify all "
                "exact metrics against the retrieved event."
            ),
        ))
    for event in failures:
        prompts.append((f"Should we retry this idea unchanged: {event.get('description', '')}?", f"Do not retry unchanged. The recorded attempt at commit {event.get('commit', 'unknown')} crashed. Investigate the exact log and try a smaller, testable variant."))
    if previous_summary:
        prompts.append((f"Compare this window with the previous window:\n\n{previous_summary}", summary))
    return [{"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"{prompt}\n\n<events>\n{evidence}\n</events>"}, {"role": "assistant", "content": answer}]} for prompt, answer in prompts]


def build_dataset(window_dir: Path, previous_summary: str | None = None, max_examples: int = 2000) -> dict[str, Any]:
    events = read_events(window_dir / "events.jsonl")
    summary = render_summary(events, window_dir.name)
    (window_dir / "summary.md").write_text(summary, encoding="utf-8")
    examples = build_examples(events, previous_summary)[:max_examples]
    rng = random.Random(42)
    rng.shuffle(examples)
    split = max(1, int(len(examples) * 0.8)) if len(examples) > 1 else len(examples)
    train, eval_items = examples[:split], examples[split:]
    for name, rows in (("train.jsonl", train), ("eval.jsonl", eval_items)):
        with (window_dir / name).open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    digest = hashlib.sha256((window_dir / "train.jsonl").read_bytes()).hexdigest()
    return {"events": len(events), "train_examples": len(train), "eval_examples": len(eval_items), "dataset_sha256": digest}
