"""Single-GPU selection helpers.

Selection happens before importing torch/transformers so CUDA observes a
single logical device. An explicitly configured CUDA_VISIBLE_DEVICES is
respected unless force=True.
"""

from __future__ import annotations

import csv
import os
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class GPUInfo:
    index: int
    free_memory_mb: int
    total_memory_mb: int
    name: str


def list_gpus() -> list[GPUInfo]:
    command = [
        "nvidia-smi",
        "--query-gpu=index,memory.free,memory.total,name",
        "--format=csv,noheader,nounits",
    ]
    try:
        completed = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return []

    gpus: list[GPUInfo] = []
    for row in csv.reader(completed.stdout.splitlines(), skipinitialspace=True):
        if len(row) != 4:
            continue
        try:
            gpus.append(
                GPUInfo(
                    index=int(row[0]),
                    free_memory_mb=int(row[1]),
                    total_memory_mb=int(row[2]),
                    name=row[3].strip(),
                )
            )
        except ValueError:
            continue
    return gpus


def select_gpu(*, force: bool = False) -> GPUInfo | None:
    """Expose only the physical GPU with the most free memory."""
    if not force and os.environ.get("CUDA_VISIBLE_DEVICES"):
        return None

    gpus = list_gpus()
    if not gpus:
        return None

    selected = max(gpus, key=lambda gpu: (gpu.free_memory_mb, -gpu.index))
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ["CUDA_VISIBLE_DEVICES"] = str(selected.index)
    os.environ["AUTORESEARCH_PHYSICAL_GPU"] = str(selected.index)
    return selected


def selection_message(selected: GPUInfo | None) -> str | None:
    if selected is None:
        return None
    return (
        f"Selected physical GPU {selected.index}: {selected.name} "
        f"({selected.free_memory_mb} MiB free of {selected.total_memory_mb} MiB)"
    )
