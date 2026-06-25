from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

INTERVAL_PATTERN = re.compile(r"^([1-9][0-9]*)(h|d|w)$")


def parse_interval(value: str) -> timedelta:
    match = INTERVAL_PATTERN.fullmatch(value)
    if not match:
        raise ValueError("Interval must match <positive integer>h, d, or w (for example 6h, 1d, 2w)")
    amount = int(match.group(1))
    return {
        "h": timedelta(hours=amount), "d": timedelta(days=amount), "w": timedelta(weeks=amount)
    }[match.group(2)]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def format_timestamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def window_id(start: datetime, end: datetime) -> str:
    compact = lambda dt: format_timestamp(dt).replace(":", "-")
    return f"{compact(start)}__{compact(end)}"
