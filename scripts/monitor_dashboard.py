#!/usr/bin/env python3
"""Continuously log GPUs and refresh the val_bpb dashboard."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def read_results(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def gpu_snapshot() -> list[dict[str, str]]:
    result = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=index,name,memory.used,memory.free,utilization.gpu,temperature.gpu",
            "--format=csv,noheader,nounits",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    rows = []
    for line in result.stdout.splitlines():
        values = [value.strip() for value in line.split(",", 5)]
        if len(values) == 6:
            rows.append(dict(zip(
                ["index", "name", "memory_used_mb", "memory_free_mb", "utilization_percent", "temperature_c"],
                values,
            )))
    return rows


def render(output_dir: Path, rows: list[dict[str, str]], gpus: list[dict[str, str]]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    successful = []
    for index, row in enumerate(rows, 1):
        try:
            value = float(row["val_bpb"])
        except (KeyError, TypeError, ValueError):
            continue
        if value > 0:
            successful.append((index, value, row))

    figure, axes = plt.subplots(2, 1, figsize=(12, 9))
    ax = axes[0]
    if successful:
        x = [item[0] for item in successful]
        y = [item[1] for item in successful]
        best = []
        current = float("inf")
        for value in y:
            current = min(current, value)
            best.append(current)
        ax.plot(x, y, "o-", alpha=0.55, label="experiment val_bpb")
        ax.plot(x, best, "-", linewidth=2.5, label="best so far")
        ax.set_title(f"AutoResearch optimization — lower is better — best {min(y):.6f}")
        ax.legend()
    else:
        ax.text(0.5, 0.5, "Waiting for the first completed experiment", ha="center", va="center")
        ax.set_title("AutoResearch val_bpb")
    ax.set_xlabel("experiment number")
    ax.set_ylabel("val_bpb")
    ax.grid(alpha=0.25)

    gpu_ax = axes[1]
    if gpus:
        labels = [f"GPU {gpu['index']}" for gpu in gpus]
        used = [float(gpu["memory_used_mb"]) / 1024 for gpu in gpus]
        gpu_ax.bar(labels, used)
        gpu_ax.set_ylabel("VRAM used (GiB)")
        gpu_ax.set_ylim(0, 80)
    gpu_ax.set_title(f"GPU snapshot at {now()}")
    gpu_ax.grid(axis="y", alpha=0.25)
    figure.tight_layout()
    figure.savefig(output_dir / "metric_live.png", dpi=150)
    plt.close(figure)

    best_row = min(
        successful, key=lambda item: item[1], default=None
    )
    status = {
        "updated_at": now(),
        "experiment_count": len(rows),
        "successful_count": len(successful),
        "best": best_row[2] if best_row else None,
        "gpus": gpus,
    }
    (output_dir / "latest_status.json").write_text(
        json.dumps(status, indent=2) + "\n", encoding="utf-8"
    )
    html = f"""<!doctype html><meta http-equiv="refresh" content="300">
<title>AutoResearch live dashboard</title>
<h1>AutoResearch live dashboard</h1>
<p>Updated: {status['updated_at']}</p>
<p>Experiments: {len(rows)}; successful: {len(successful)}</p>
<img src="metric_live.png?ts={time.time_ns()}" style="max-width:100%">
<pre>{json.dumps(status, indent=2)}</pre>
"""
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="results.tsv")
    parser.add_argument("--output-dir", default="run_artifacts/current")
    parser.add_argument("--interval-seconds", type=int, default=300)
    parser.add_argument("--duration-hours", type=float, default=72)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + args.duration_hours * 3600
    log_path = output_dir / "monitor.jsonl"
    while time.time() < deadline:
        rows = read_results(Path(args.results))
        gpus = gpu_snapshot()
        snapshot = {"ts": now(), "results": rows, "gpus": gpus}
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(snapshot) + "\n")
        try:
            render(output_dir, rows, gpus)
        except Exception as exc:
            with (output_dir / "monitor_errors.log").open("a", encoding="utf-8") as handle:
                handle.write(f"{now()} {type(exc).__name__}: {exc}\n")
        time.sleep(args.interval_seconds)


if __name__ == "__main__":
    main()
