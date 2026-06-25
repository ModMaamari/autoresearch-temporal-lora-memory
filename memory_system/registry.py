from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import MEMORY_DIR
from .events import read_events

REGISTRY_PATH = MEMORY_DIR / "registry" / "adapters.jsonl"


def register(record: dict[str, Any]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    import json
    with REGISTRY_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def list_records(path: Path = REGISTRY_PATH) -> list[dict[str, Any]]:
    return read_events(path)
