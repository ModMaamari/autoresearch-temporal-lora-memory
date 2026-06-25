from __future__ import annotations

from pathlib import Path

from .config import ROOT, load_config
from .intervals import format_timestamp, utc_now
from .router import Route, route
from .window_manager import WINDOWS_DIR


def _evidence_line(event: dict) -> str:
    commit = event.get("commit", "no-commit")
    metric = f" val_bpb={event['val_bpb']:.6f};" if isinstance(event.get("val_bpb"), (int, float)) else ""
    return f"- `{commit}`:{metric} status={event.get('status', event.get('type'))}; {event.get('description') or event.get('text', '')}"


def render_context(query: str, selected: Route) -> str:
    lines = ["# Active Temporal Memory Context", "", f"Generated: {format_timestamp(utc_now())}", f"Query: {query}", "", "Selected windows:"]
    lines += [f"- `{identifier}`" for identifier in selected.window_ids] or ["- None"]
    lines += ["", "## Window Summaries", ""]
    for identifier in selected.window_ids:
        path = WINDOWS_DIR / identifier / "summary.md"
        if path.exists():
            lines += [f"### {identifier}", "", path.read_text(encoding="utf-8").strip(), ""]
    lines += ["## Retrieved Exact Evidence", ""]
    lines += [_evidence_line(hit.event) for hit in selected.hits] or ["- No matching event evidence was found."]
    lines += ["", "## Adapter Routing", ""]
    if selected.adapter:
        lines.append(f"- Selected one adapter: `{selected.adapter['adapter_path']}`")
    else:
        lines.append("- No trained adapter matched; use retrieval-only context.")
    lines += ["", "## Guidance", "", "Use the evidence above to propose one small, testable next experiment. Do not repeat a recorded crash unchanged. Verify exact facts against `results.tsv`, logs, and git before acting.", "", "> This context is advisory. LoRA-derived patterns are lossy; retrieved commits and metrics are the exact-memory layer.", ""]
    return "\n".join(lines)


def build_context(query: str, output: Path | None = None) -> tuple[Path, Route]:
    config = load_config()
    selected = route(query, top_k_windows=config["retrieval"]["top_k_windows"], top_k_events_per_window=config["retrieval"]["top_k_events_per_window"])
    output = output or ROOT / config["context_generation"]["output_file"]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_context(query, selected), encoding="utf-8")
    return output, selected
