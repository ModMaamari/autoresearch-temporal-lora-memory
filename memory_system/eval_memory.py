from __future__ import annotations

import re
from typing import Any


COMMIT_PATTERN = re.compile(r"\b[0-9a-f]{7,40}\b")
METRIC_PATTERN = re.compile(r"\b(?:val_bpb\s*[=:]?\s*)?([0-9]+\.[0-9]{4,})\b")


def score_exact_recall(answer: str, expected_commit: str, expected_val_bpb: float) -> dict[str, Any]:
    commits = set(COMMIT_PATTERN.findall(answer.lower()))
    metrics = {round(float(value), 6) for value in METRIC_PATTERN.findall(answer)}
    commit_ok = expected_commit.lower() in commits
    metric_ok = round(expected_val_bpb, 6) in metrics
    return {"exact_fact_accuracy": (int(commit_ok) + int(metric_ok)) / 2, "commit_correct": commit_ok, "metric_correct": metric_ok}


def hallucination_rates(answer: str, allowed_commits: set[str], allowed_metrics: set[float]) -> dict[str, float]:
    commits = set(COMMIT_PATTERN.findall(answer.lower()))
    metrics = {round(float(value), 6) for value in METRIC_PATTERN.findall(answer)}
    unknown_commits = commits - {commit.lower() for commit in allowed_commits}
    unknown_metrics = metrics - {round(value, 6) for value in allowed_metrics}
    return {"hallucinated_commit_rate": len(unknown_commits) / max(1, len(commits)), "hallucinated_metric_rate": len(unknown_metrics) / max(1, len(metrics))}
