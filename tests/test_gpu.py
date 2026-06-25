from __future__ import annotations

import os
from unittest.mock import Mock, patch

from memory_system.gpu import list_gpus, select_gpu


def test_list_gpus_parses_nvidia_smi_csv():
    result = Mock(
        stdout=(
            "0, 1024, 81920, NVIDIA A100-SXM4-80GB\n"
            "1, 4096, 81920, NVIDIA A100-SXM4-80GB\n"
        )
    )
    with patch("subprocess.run", return_value=result):
        gpus = list_gpus()

    assert [gpu.index for gpu in gpus] == [0, 1]
    assert gpus[1].free_memory_mb == 4096


def test_select_gpu_chooses_most_free_memory(monkeypatch):
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    result = Mock(
        stdout=(
            "0, 5000, 81920, NVIDIA A100-SXM4-80GB\n"
            "1, 20000, 81920, NVIDIA A100-SXM4-80GB\n"
        )
    )
    with patch("subprocess.run", return_value=result):
        selected = select_gpu()

    assert selected is not None
    assert selected.index == 1
    assert os.environ["CUDA_VISIBLE_DEVICES"] == "1"


def test_select_gpu_respects_existing_visibility(monkeypatch):
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "3")
    with patch("subprocess.run") as run:
        assert select_gpu() is None
    run.assert_not_called()
