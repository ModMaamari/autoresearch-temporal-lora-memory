import json

from memory_system.dataset_builder import build_dataset
from memory_system.events import append_event, make_event


def test_dataset_is_deterministic_and_keeps_exact_evidence(tmp_path):
    event = make_event(
        "experiment_result", "test", branch="main", commit="abc1234",
        status="keep", description="baseline", val_bpb=0.9979,
    )
    append_event(tmp_path / "events.jsonl", event)
    first = build_dataset(tmp_path)
    first_bytes = (tmp_path / "train.jsonl").read_bytes()
    second = build_dataset(tmp_path)
    assert first["dataset_sha256"] == second["dataset_sha256"]
    assert first_bytes == (tmp_path / "train.jsonl").read_bytes()
    assert "abc1234" in (tmp_path / "summary.md").read_text()
    row = json.loads((tmp_path / "train.jsonl").read_text().splitlines()[0])
    assert row["messages"][0]["role"] == "system"
