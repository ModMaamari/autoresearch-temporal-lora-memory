from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MEMORY_DIR = ROOT / "memory"
CONFIG_PATH = MEMORY_DIR / "config.yaml"
EXAMPLE_CONFIG_PATH = MEMORY_DIR / "config.example.yaml"


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("Install memory dependencies with: uv sync --extra memory") from exc
    if not path.exists():
        raise FileNotFoundError("Memory is not initialized. Run: autoresearch-memory init")
    with path.open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}
    return config


def save_config(config: dict[str, Any], path: Path = CONFIG_PATH) -> None:
    import yaml
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(config, handle, sort_keys=False)


def initialize(interval: str | None = None) -> dict[str, Any]:
    for directory in (MEMORY_DIR / "raw" / "logs", MEMORY_DIR / "raw" / "notes", MEMORY_DIR / "windows", MEMORY_DIR / "registry"):
        directory.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        shutil.copyfile(EXAMPLE_CONFIG_PATH, CONFIG_PATH)
    config = load_config()
    if interval is not None:
        config["memory"]["interval"] = interval
        save_config(config)
    return config
