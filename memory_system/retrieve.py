from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from .events import read_events
from .window_manager import WINDOWS_DIR, list_windows

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_.-]+")


@dataclass
class SearchHit:
    window_id: str
    score: float
    event: dict[str, Any]


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_PATTERN.findall(text)]


def _event_text(event: dict[str, Any]) -> str:
    return " ".join(str(value) for value in event.values() if value is not None)


def _fallback_scores(query: str, documents: list[str]) -> list[float]:
    query_counts = Counter(_tokens(query))
    scores = []
    for document in documents:
        counts = Counter(_tokens(document))
        norm = math.sqrt(sum(value * value for value in counts.values())) or 1.0
        scores.append(sum(counts[token] * weight for token, weight in query_counts.items()) / norm)
    return scores


def search(query: str, *, window_ids: list[str] | None = None, top_k_windows: int = 3, top_k_events_per_window: int = 20) -> list[SearchHit]:
    windows = [window for window in list_windows() if window["status"] == "closed"]
    if window_ids is not None:
        windows = [window for window in windows if window["window_id"] in window_ids]
    rows: list[tuple[str, dict[str, Any], str]] = []
    for window in windows:
        for event in read_events(WINDOWS_DIR / window["window_id"] / "events.jsonl"):
            rows.append((window["window_id"], event, _event_text(event)))
    if not rows:
        return []
    documents = [row[2] for row in rows]
    try:
        from rank_bm25 import BM25Okapi
        scores = BM25Okapi([_tokens(document) for document in documents]).get_scores(_tokens(query)).tolist()
    except ImportError:
        scores = _fallback_scores(query, documents)
    hits = [SearchHit(window_id=row[0], score=float(score), event=row[1]) for row, score in zip(rows, scores)]
    hits.sort(key=lambda hit: (hit.score, hit.event.get("ts", "")), reverse=True)
    selected_windows: list[str] = []
    counts: Counter[str] = Counter()
    selected: list[SearchHit] = []
    for hit in hits:
        if hit.window_id not in selected_windows:
            if len(selected_windows) >= top_k_windows:
                continue
            selected_windows.append(hit.window_id)
        if counts[hit.window_id] < top_k_events_per_window:
            selected.append(hit)
            counts[hit.window_id] += 1
    return selected
