# Autonomous AutoResearch Run

Operate this repository continuously until the external 72-hour supervisor stops
you. Do not ask the user questions and do not pause for permission.

Read `program.md`, `README.md`, `results.tsv`, and
`memory/active_context.md` before selecting experiments.

Rules:

1. Only change `train.py` for research experiments. Never change `prepare.py`,
   the evaluation metric, `memory_system/`, automation scripts, or monitoring.
2. Establish a baseline first if `results.tsv` has no experiment rows.
3. Make one focused experimental change at a time, then commit it before
   training.
4. After every commit run `uv run python scripts/write_changelog.py`. A
   post-commit hook also provides a backup audit log.
5. Run each experiment with `uv run train.py > run.log 2>&1`.
6. Parse `val_bpb` and `peak_vram_mb`, append a valid tab-separated row to
   `results.tsv`, and classify it as `keep`, `discard`, or `crash`.
7. Record every experiment:

   `uv run autoresearch-memory record --run-log run.log --results results.tsv --description "<description>" --status <status>`

8. Run `uv run autoresearch-memory tick` and rebuild context after each result:

   `uv run autoresearch-memory build-context --query "What should the next experiment be?"`

9. Keep improvements. For non-improvements, return `train.py` to the best known
   committed state using a targeted restore of `train.py`. Never use
   `git reset --hard`, and never delete logs, results, memory artifacts,
   monitoring, or changelogs.
10. Continue proposing and running new experiments. If a command fails, diagnose
    it from logs and recover autonomously. Never wait for user input.

The optimized metric is validation bits per byte (`val_bpb`), and lower is
better. Respect the shared GPU lock; waiting for a two-hour LoRA memory job is
normal.
