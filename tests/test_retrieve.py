from memory_system.events import append_event, make_event
from memory_system import retrieve


def test_search_returns_exact_matching_event(tmp_path, monkeypatch):
    window_id = "2026-01-01T00-00-00Z__2026-01-02T00-00-00Z"
    window_dir = tmp_path / window_id
    window_dir.mkdir()
    append_event(window_dir / "events.jsonl", make_event(
        "experiment_crash", "test", branch="main", commit="deadbee",
        status="crash", description="double model width OOM",
    ))
    monkeypatch.setattr(retrieve, "WINDOWS_DIR", tmp_path)
    monkeypatch.setattr(retrieve, "list_windows", lambda: [{"window_id": window_id, "status": "closed"}])
    hits = retrieve.search("width OOM", top_k_windows=1, top_k_events_per_window=1)
    assert hits[0].event["commit"] == "deadbee"
    assert hits[0].event["status"] == "crash"
