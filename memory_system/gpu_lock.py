"""Cross-process lock that serializes AutoResearch and memory GPU jobs."""

from __future__ import annotations

import fcntl
import os
import time
from pathlib import Path
from typing import TextIO

LOCK_PATH = Path(os.environ.get("AUTORESEARCH_GPU_LOCK", "/tmp/autoresearch-gpu.lock"))


def acquire_gpu_lock(label: str) -> TextIO:
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    handle = LOCK_PATH.open("a+", encoding="utf-8")
    started = time.monotonic()
    print(f"[gpu-lock] {label}: waiting for {LOCK_PATH}", flush=True)
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    waited = time.monotonic() - started
    handle.seek(0)
    handle.truncate()
    handle.write(f"pid={os.getpid()} label={label}\n")
    handle.flush()
    print(f"[gpu-lock] {label}: acquired after {waited:.1f}s", flush=True)
    return handle
