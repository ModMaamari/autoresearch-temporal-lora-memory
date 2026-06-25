#!/usr/bin/env python3
"""Close/train two-hour memory windows and refresh active context."""

from __future__ import annotations

import argparse
import json
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from memory_system.generate_context import build_context
from memory_system.window_manager import tick


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="run_artifacts/current")
    parser.add_argument("--poll-seconds", type=int, default=60)
    parser.add_argument("--duration-hours", type=float, default=72)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + args.duration_hours * 3600
    log = output_dir / "memory_daemon.jsonl"
    while time.time() < deadline:
        record = {"ts": now()}
        try:
            window, closed = tick()
            context_path, route = build_context("What should the next experiment be?")
            record.update({
                "ok": True,
                "closed_window": closed,
                "current_window": window["window_id"],
                "context_path": str(context_path),
                "selected_windows": route.window_ids,
                "adapter": route.adapter,
            })
        except Exception as exc:
            record.update({
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(),
            })
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        time.sleep(args.poll_seconds)


if __name__ == "__main__":
    main()
