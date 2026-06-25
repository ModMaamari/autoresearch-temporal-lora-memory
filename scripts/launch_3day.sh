#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SESSION="${AUTORESEARCH_TMUX_SESSION:-autoresearch-3d}"
PORT="${AUTORESEARCH_DASHBOARD_PORT:-8876}"
RUN_DIR="${ROOT}/run_artifacts/current"
cd "${ROOT}"

if tmux has-session -t "${SESSION}" 2>/dev/null; then
  echo "tmux session ${SESSION} already exists" >&2
  exit 1
fi

mkdir -p "${RUN_DIR}" "${ROOT}/run_artifacts/changelogs"
git config core.hooksPath .githooks

tmux new-session -d -s "${SESSION}" -n codex \
  "cd '${ROOT}' && bash scripts/codex_3day_supervisor.sh"
tmux new-window -t "${SESSION}" -n monitor \
  "cd '${ROOT}' && uv run python scripts/monitor_dashboard.py --duration-hours 72 --interval-seconds 300 --output-dir '${RUN_DIR}' >> '${RUN_DIR}/monitor_console.log' 2>&1"
tmux new-window -t "${SESSION}" -n memory \
  "cd '${ROOT}' && uv run --extra memory python scripts/memory_daemon.py --duration-hours 72 --poll-seconds 60 --output-dir '${RUN_DIR}' >> '${RUN_DIR}/memory_console.log' 2>&1"
tmux new-window -t "${SESSION}" -n dashboard \
  "cd '${ROOT}' && uv run python -m http.server '${PORT}' --bind 127.0.0.1 --directory '${RUN_DIR}' >> '${RUN_DIR}/dashboard_server.log' 2>&1"

echo "Started ${SESSION}"
echo "Attach: tmux attach -t ${SESSION}"
echo "Dashboard: ${RUN_DIR}/index.html"
echo "Dashboard URL on this host: http://127.0.0.1:${PORT}"
