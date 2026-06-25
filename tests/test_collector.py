from memory_system.collector import parse_run_log


def test_parse_run_log_metrics():
    metrics = parse_run_log("""---
val_bpb:          0.997900
training_seconds: 300.1
peak_vram_mb:     45060.2
num_steps:        953
depth:            8
""")
    assert metrics["val_bpb"] == 0.9979
    assert metrics["peak_vram_mb"] == 45060.2
    assert metrics["num_steps"] == 953
    assert metrics["depth"] == 8
