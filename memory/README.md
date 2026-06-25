# Temporal LoRA Memory

This optional sidecar records AutoResearch experiments into UTC windows, keeps
exact evidence for retrieval, and can train one LoRA adapter per closed window.

Start with `uv sync --extra memory` and `autoresearch-memory init --interval 1d`.
Generated logs, windows, adapters, indexes, configuration, and active context
are intentionally gitignored.
