from __future__ import annotations

from typing import Any


def render_summary(events: list[dict[str, Any]], title: str) -> str:
    experiments = [e for e in events if e["type"] in {"experiment_result", "experiment_crash"}]
    valid = [e for e in experiments if isinstance(e.get("val_bpb"), (int, float)) and e.get("val_bpb", 0) > 0]
    best = min(valid, key=lambda e: e["val_bpb"]) if valid else None
    failures = [e for e in experiments if e.get("status") == "crash" or e["type"] == "experiment_crash"]
    lines = [f"# Memory Window: {title}", "", f"Events: {len(events)}", f"Experiments: {len(experiments)}", ""]
    lines += ["## Best Result", ""]
    if best:
        lines.append(f"- `{best.get('commit', 'unknown')}` — val_bpb `{best['val_bpb']:.6f}` — {best.get('description', '')}")
    else:
        lines.append("- No successful metric-bearing experiment was recorded.")
    lines += ["", "## Failed Ideas", ""]
    lines += [f"- `{e.get('commit', 'unknown')}` — {e.get('description', 'unspecified failure')}" for e in failures] or ["- None recorded."]
    lines += ["", "## Evidence", ""]
    for event in experiments:
        metric = f"val_bpb={event['val_bpb']:.6f}, " if isinstance(event.get("val_bpb"), (int, float)) else ""
        lines.append(f"- {event['ts']} `{event.get('commit', 'unknown')}`: {metric}status={event.get('status', 'unknown')}; {event.get('description', '')}")
    notes = [e for e in events if e["type"] in {"human_note", "agent_summary", "decision", "paper_note"}]
    if notes:
        lines += ["", "## Notes", ""] + [f"- {e.get('text') or e.get('description', '')}" for e in notes]
    lines += ["", "> Exact metrics and commits above are copied from stored events; conclusions remain advisory.", ""]
    return "\n".join(lines)
