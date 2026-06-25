from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .intervals import parse_timestamp
from .registry import list_records
from .retrieve import SearchHit, search
from .window_manager import list_windows


@dataclass
class Route:
    window_ids: list[str]
    adapter: dict | None
    hits: list[SearchHit]


def _time_matches(start: datetime, end: datetime) -> list[str]:
    return [window["window_id"] for window in list_windows() if window["status"] == "closed" and parse_timestamp(window["start_ts"]) < end and parse_timestamp(window["end_ts"]) > start]


def route(query: str, *, start: datetime | None = None, end: datetime | None = None, top_k_windows: int = 3, top_k_events_per_window: int = 20) -> Route:
    candidates = _time_matches(start, end) if start and end else None
    hits = search(query, window_ids=candidates, top_k_windows=top_k_windows, top_k_events_per_window=top_k_events_per_window)
    window_ids = list(dict.fromkeys(hit.window_id for hit in hits))
    if not window_ids:
        closed = [window for window in list_windows() if window["status"] == "closed"]
        if candidates is not None:
            closed = [window for window in closed if window["window_id"] in candidates]
        window_ids = [window["window_id"] for window in closed[-1:]]
    trained = [record for record in list_records() if record.get("status") == "trained" and record.get("window_id") in window_ids]
    adapter = trained[-1] if trained else None
    return Route(window_ids=window_ids, adapter=adapter, hits=hits)
