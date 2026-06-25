from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path
from typing import Any

from .config import MEMORY_DIR, ROOT, load_config
from .events import make_event
from .scrub import scrub_text

METRIC_PATTERN = re.compile(r"^(val_bpb|training_seconds|total_seconds|peak_vram_mb|mfu_percent|total_tokens_M|num_steps|num_params_M|depth):\s*([0-9.]+)\s*$", re.M)


def parse_run_log(text: str) -> dict[str, float | int]:
    metrics: dict[str, float | int] = {}
    integer_fields = {"num_steps", "depth"}
    for name, value in METRIC_PATTERN.findall(text):
        metrics[name] = int(float(value)) if name in integer_fields else float(value)
    return metrics


def latest_result(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return rows[-1] if rows else {}


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True, timeout=30).stdout.strip()


def collect_experiment(run_log: Path, results: Path, description: str, status: str | None = None) -> dict[str, Any]:
    config = load_config()
    text = run_log.read_text(encoding="utf-8", errors="replace") if run_log.exists() else ""
    metrics = parse_run_log(text)
    row = latest_result(results)
    branch = _git("branch", "--show-current")
    commit = _git("rev-parse", "--short", "HEAD")
    status = status or row.get("status") or ("keep" if "val_bpb" in metrics else "crash")
    event_type = "experiment_crash" if status == "crash" or "val_bpb" not in metrics else "experiment_result"
    logs_dir = MEMORY_DIR / "raw" / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    fields: dict[str, Any] = {"branch": branch, "commit": commit, "status": status, "description": description, **metrics}
    if config["collection"]["collect_run_log"] and text:
        archived = logs_dir / f"{commit}_run.log"
        archived.write_text(scrub_text(text), encoding="utf-8")
        fields["run_log_path"] = str(archived.relative_to(ROOT))
    if config["collection"]["collect_git_diff"]:
        diff = logs_dir / f"{commit}.diff"
        try:
            content = _git("show", "--stat", "--patch", "--format=fuller", "HEAD")
        except subprocess.CalledProcessError:
            content = _git("diff")
        diff.write_text(scrub_text(content) + "\n", encoding="utf-8")
        fields["git_diff_path"] = str(diff.relative_to(ROOT))
    if "peak_vram_mb" in metrics:
        fields["memory_gb"] = round(float(metrics["peak_vram_mb"]) / 1024, 1)
    return make_event(event_type, "record_experiment", **fields)
