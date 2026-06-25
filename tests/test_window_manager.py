from datetime import datetime, timezone

from memory_system import window_manager
from memory_system.events import make_event


CONFIG = {
    "memory": {
        "interval": "1h", "max_train_examples_per_window": 100,
        "min_events_for_lora": 10, "min_train_examples_for_lora": 32,
        "auto_train_on_close": False,
    }
}


def test_window_lifecycle(tmp_path, monkeypatch):
    windows = tmp_path / "windows"
    monkeypatch.setattr(window_manager, "WINDOWS_DIR", windows)
    monkeypatch.setattr(window_manager, "MEMORY_DIR", tmp_path / "memory")
    monkeypatch.setattr(window_manager, "RAW_EVENTS_PATH", tmp_path / "raw.jsonl")
    monkeypatch.setattr(window_manager, "load_config", lambda: CONFIG)
    monkeypatch.setattr(window_manager, "register", lambda record: None)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    window_manager.create_window(start=start)
    event = make_event("human_note", "test", text="baseline")
    event["ts"] = "2026-01-01T00:10:00Z"
    recorded = window_manager.record_event(event)
    assert recorded["event_count"] == 1
    current, closed = window_manager.tick(datetime(2026, 1, 1, 1, 1, tzinfo=timezone.utc))
    assert closed is True
    assert current["status"] == "open"
    assert window_manager.list_windows()[0]["status"] == "closed"
