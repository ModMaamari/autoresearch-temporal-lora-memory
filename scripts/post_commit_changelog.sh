#!/usr/bin/env bash
set -u
cd "$(git rev-parse --show-toplevel)" || exit 0
mkdir -p run_artifacts
uv run python scripts/write_changelog.py >> run_artifacts/changelog_hook.log 2>&1 || true
