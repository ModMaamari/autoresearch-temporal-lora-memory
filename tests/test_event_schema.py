import pytest

from memory_system.events import make_event, validate_event


def test_experiment_event_requires_audit_fields():
    with pytest.raises(ValueError, match="branch"):
        make_event("experiment_result", "test", val_bpb=1.0)


def test_note_is_valid():
    event = make_event("human_note", "test", text="remember this")
    validate_event(event)
    assert event["type"] == "human_note"
