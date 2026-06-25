# Temporal LoRA Memory

This optional sidecar records AutoResearch experiments into UTC windows, keeps
exact evidence for retrieval, and can train one LoRA adapter per closed window.

Start with `uv sync --extra memory` and `autoresearch-memory init --interval 1d`.
Generated logs, windows, adapters, indexes, configuration, and active context
are intentionally gitignored.

Each closed window contains a manifest, frozen events, deterministic train/eval
JSONL, a Markdown summary, and—when thresholds are met—an `adapter/` directory
plus `metrics.json`. Exact facts come from retrieval; adapter output is always
advisory.

The interval grammar is `<positive integer>h|d|w`. Changing it closes the
current window and applies the new interval only going forward. `tick` is safe
for cron and refreshes `memory/active_context.md`.
