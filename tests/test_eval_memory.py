from memory_system.eval_memory import hallucination_rates, score_exact_recall


def test_exact_recall_scoring():
    score = score_exact_recall("Commit a1b2c3d reached val_bpb 0.997900", "a1b2c3d", 0.9979)
    assert score["exact_fact_accuracy"] == 1.0


def test_hallucination_scoring():
    rates = hallucination_rates("a1b2c3d 0.997900 and deadbee 1.234567", {"a1b2c3d"}, {0.9979})
    assert rates["hallucinated_commit_rate"] == 0.5
    assert rates["hallucinated_metric_rate"] == 0.5
