from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from .intervals import format_timestamp, parse_timestamp, utc_now
from .scrub import scrub_text

EVENT_TYPES = {"experiment_started", "experiment_result", "experiment_crash", "human_note", "agent_summary", "code_diff", "paper_note", "decision", "window_closed", "adapter_trained", "adapter_skipped"}
EXPERIMENT_TYPES = {"experiment_result", "experiment_crash"}


def make_event(event_type: str, source: str, **fields: Any) -> dict[str, Any]:
    event = {"event_id": str(uuid.uuid4()), "ts": format_timestamp(utc_now()), "type": event_type, "source": source, **fields}
    validate_event(event)
    return event


def validate_event(event: dict[str, Any]) -> None:
    missing = {"event_id", "ts", "type", "source"} - event.keys()
    if missing:
        raise ValueError(f"Event missing required fields: {', '.join(sorted(missing))}")
    if event["type"] not in EVENT_TYPES:
        raise ValueError(f"Unsupported event type: {event['type']}")
    parse_timestamp(str(event["ts"]))
    if event["type"] in EXPERIMENT_TYPES:
        missing = {"branch", "commit", "status", "description"} - event.keys()
        if missing:
            raise ValueError(f"Experiment event missing fields: {', '.join(sorted(missing))}")


def append_event(path: Path, event: dict[str, Any]) -> None:
    validate_event(event)
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = scrub_text(json.dumps(event, sort_keys=True, ensure_ascii=False))
    with path.open("a", encoding="utf-8") as handle:
        handle.write(serialized + "\n")


def read_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]
