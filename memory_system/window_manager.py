from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import MEMORY_DIR, load_config
from .dataset_builder import build_dataset
from .events import append_event, make_event, read_events
from .intervals import format_timestamp, parse_interval, parse_timestamp, utc_now, window_id
from .registry import register

WINDOWS_DIR = MEMORY_DIR / "windows"
RAW_EVENTS_PATH = MEMORY_DIR / "raw" / "events.jsonl"


def _write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def list_windows() -> list[dict[str, Any]]:
    manifests = []
    if not WINDOWS_DIR.exists():
        return manifests
    for path in sorted(WINDOWS_DIR.glob("*/manifest.json")):
        manifests.append(json.loads(path.read_text(encoding="utf-8")))
    return manifests


def get_open_window() -> dict[str, Any] | None:
    open_windows = [window for window in list_windows() if window["status"] == "open"]
    if len(open_windows) > 1:
        raise RuntimeError("Multiple open memory windows found; manual repair is required")
    return open_windows[0] if open_windows else None


def create_window(start: datetime | None = None, interval: str | None = None) -> dict[str, Any]:
    config = load_config()
    interval = interval or config["memory"]["interval"]
    start = start or utc_now()
    end = start + parse_interval(interval)
    identifier = window_id(start, end)
    directory = WINDOWS_DIR / identifier
    directory.mkdir(parents=True, exist_ok=False)
    manifest = {
        "window_id": identifier,
        "start_ts": format_timestamp(start),
        "end_ts": format_timestamp(end),
        "interval": interval,
        "status": "open",
        "event_count": 0,
    }
    _write_manifest(directory / "manifest.json", manifest)
    (directory / "events.jsonl").touch()
    return manifest


def ensure_open_window(now: datetime | None = None) -> dict[str, Any]:
    window = get_open_window()
    if window is not None:
        return window
    return create_window(start=now)


def record_event(event: dict[str, Any]) -> dict[str, Any]:
    append_event(RAW_EVENTS_PATH, event)
    window = ensure_open_window(parse_timestamp(event["ts"]))
    directory = WINDOWS_DIR / window["window_id"]
    append_event(directory / "events.jsonl", event)
    window["event_count"] = len(read_events(directory / "events.jsonl"))
    _write_manifest(directory / "manifest.json", window)
    return window


def close_window(window: dict[str, Any] | None = None, *, reason: str = "manual", closed_at: datetime | None = None) -> dict[str, Any]:
    config = load_config()
    window = window or get_open_window()
    if window is None:
        raise RuntimeError("No open memory window")
    directory = WINDOWS_DIR / window["window_id"]
    stats = build_dataset(directory, max_examples=config["memory"]["max_train_examples_per_window"])
    window.update({"status": "closed", "closed_at": format_timestamp(closed_at or utc_now()), "close_reason": reason, **stats})
    _write_manifest(directory / "manifest.json", window)
    event = make_event("window_closed", "window_manager", window_id=window["window_id"], event_count=window["event_count"], reason=reason)
    append_event(RAW_EVENTS_PATH, event)
    enough = window["event_count"] >= config["memory"]["min_events_for_lora"] and stats["train_examples"] >= config["memory"]["min_train_examples_for_lora"]
    if not enough:
        register({
            "adapter_id": f"lora_{window['window_id']}", "window_id": window["window_id"],
            "start_ts": window["start_ts"], "end_ts": window["end_ts"], "interval": window["interval"],
            "summary_path": str((directory / "summary.md").relative_to(MEMORY_DIR.parent)),
            "event_count": window["event_count"], "train_examples": stats["train_examples"], "status": "skipped",
            "reason": "insufficient_data",
        })
    elif config["memory"].get("auto_train_on_close", False):
        from .train_lora import train_window
        try:
            train_window(window["window_id"])
        except Exception as exc:
            register({
                "adapter_id": f"lora_{window['window_id']}",
                "window_id": window["window_id"],
                "start_ts": window["start_ts"],
                "end_ts": window["end_ts"],
                "interval": window["interval"],
                "event_count": window["event_count"],
                "train_examples": stats["train_examples"],
                "status": "failed",
                "reason": f"{type(exc).__name__}: {exc}",
            })
            (directory / "adapter_error.log").write_text(
                f"{type(exc).__name__}: {exc}\n", encoding="utf-8"
            )
    return window


def tick(now: datetime | None = None) -> tuple[dict[str, Any], bool]:
    now = now or utc_now()
    window = ensure_open_window(now)
    if now < parse_timestamp(window["end_ts"]):
        return window, False
    close_window(window, reason="expired", closed_at=now)
    return create_window(start=now), True
