from __future__ import annotations

import json
from pathlib import Path

import typer

from .collector import collect_experiment
from .config import initialize, load_config, save_config
from .dataset_builder import build_dataset
from .events import make_event
from .generate_context import build_context
from .intervals import parse_interval
from .query import answer
from .registry import list_records
from .train_lora import inspect_linear_modules, latest_closed_window, train_window
from .window_manager import WINDOWS_DIR, close_window, ensure_open_window, get_open_window, list_windows, record_event, tick

app = typer.Typer(no_args_is_help=True, help="Temporal LoRA memory for AutoResearch.")


@app.command("init")
def init_command(interval: str = typer.Option("1d")) -> None:
    parse_interval(interval)
    initialize(interval)
    window = ensure_open_window()
    typer.echo(f"Initialized memory with window {window['window_id']}")


@app.command()
def status() -> None:
    config = load_config()
    window = ensure_open_window()
    trained = [record for record in list_records() if record.get("status") == "trained"]
    typer.echo(f"Memory enabled: {str(config['memory']['enabled']).lower()}")
    typer.echo(f"Current interval: {config['memory']['interval']}")
    typer.echo(f"Current window: {window['window_id']}")
    typer.echo(f"Window status: {window['status']}")
    typer.echo(f"Events in current window: {window['event_count']}")
    typer.echo(f"Next close: {window['end_ts']}")
    typer.echo(f"Last trained adapter: {trained[-1]['adapter_path'] if trained else 'none'}")


@app.command("set-interval")
def set_interval(interval: str) -> None:
    parse_interval(interval)
    config = load_config()
    current = get_open_window()
    if current and current["event_count"]:
        close_window(current, reason="interval_changed")
    elif current:
        current_path = WINDOWS_DIR / current["window_id"] / "manifest.json"
        current["status"] = "closed"
        current["close_reason"] = "interval_changed_empty"
        current_path.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    config["memory"]["interval"] = interval
    save_config(config)
    window = ensure_open_window()
    typer.echo(f"Interval set to {interval}; opened {window['window_id']}")


@app.command()
def record(run_log: Path = typer.Option(Path("run.log")), results: Path = typer.Option(Path("results.tsv")), description: str = typer.Option(...), status: str | None = None) -> None:
    event = collect_experiment(run_log, results, description, status)
    window = record_event(event)
    typer.echo(f"Recorded {event['type']} {event['event_id']} in {window['window_id']}")


@app.command()
def note(text: str) -> None:
    event = make_event("human_note", "cli", text=text)
    window = record_event(event)
    typer.echo(f"Recorded note in {window['window_id']}")


@app.command("tick")
def tick_command() -> None:
    window, closed = tick()
    build_context("What should we try next?")
    typer.echo(f"{'Closed expired window and opened' if closed else 'Current window'}: {window['window_id']}")


@app.command("close-now")
def close_now() -> None:
    closed = close_window(reason="manual")
    opened = ensure_open_window()
    typer.echo(f"Closed {closed['window_id']}; opened {opened['window_id']}")


@app.command("build-dataset")
def build_dataset_command(window: str) -> None:
    stats = build_dataset(WINDOWS_DIR / window)
    typer.echo(json.dumps(stats, indent=2))


@app.command("list-windows")
def list_windows_command() -> None:
    for window in list_windows():
        typer.echo(f"{window['window_id']}\t{window['status']}\t{window['event_count']}")


@app.command("list-adapters")
def list_adapters_command() -> None:
    for record in list_records():
        typer.echo(f"{record.get('adapter_id')}\t{record.get('status')}\t{record.get('adapter_path', '-')}")


@app.command("build-context")
def build_context_command(query: str = typer.Option("What should we try next?")) -> None:
    path, selected = build_context(query)
    typer.echo(f"Wrote {path} using {len(selected.window_ids)} window(s)")


@app.command("query")
def query_command(query: str, use_adapter: bool = typer.Option(True, "--use-adapter/--rag-only")) -> None:
    typer.echo(answer(query, use_adapter=use_adapter))


@app.command("train-lora")
def train_lora_command(window: str | None = typer.Option(None), latest_closed_window_flag: bool = typer.Option(False, "--latest-closed-window")) -> None:
    identifier = latest_closed_window() if latest_closed_window_flag or window is None else window
    typer.echo(json.dumps(train_window(identifier), indent=2))


@app.command("inspect-model")
def inspect_model_command(model: str) -> None:
    for module in inspect_linear_modules(model):
        typer.echo(module)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
