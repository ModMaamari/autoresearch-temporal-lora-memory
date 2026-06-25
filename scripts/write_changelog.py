#!/usr/bin/env python3
"""Write an audit log for the current commit after each Codex change."""

from __future__ import annotations

import argparse
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="run_artifacts/changelogs")
    args = parser.parse_args()

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    commit = git("rev-parse", "HEAD").strip()
    output = output_dir / f"changelog_{timestamp}.log"
    body = [
        f"timestamp_utc: {timestamp}",
        f"commit: {commit}",
        "",
        "=== COMMIT ===",
        git("show", "--no-ext-diff", "--format=fuller", "--stat", "--patch", "HEAD"),
        "=== WORKTREE AFTER COMMIT ===",
        git("status", "--short"),
    ]
    output.write_text("\n".join(body), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
