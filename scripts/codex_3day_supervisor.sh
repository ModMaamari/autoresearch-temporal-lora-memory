#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="${ROOT}/run_artifacts/current"
PROMPT="${ROOT}/automation/codex_3day_prompt.md"
DURATION_SECONDS="${AUTORESEARCH_DURATION_SECONDS:-259200}"
DEADLINE=$(( $(date +%s) + DURATION_SECONDS ))
mkdir -p "${RUN_DIR}/codex"
cd "${ROOT}" || exit 1
export PATH="${HOME}/.local/bin:${PATH}"

printf '%s supervisor_start deadline_epoch=%s\n' "$(date -u +%FT%TZ)" "${DEADLINE}" \
  >> "${RUN_DIR}/supervisor.log"

cycle=0
while [ "$(date +%s)" -lt "${DEADLINE}" ]; do
  cycle=$((cycle + 1))
  remaining=$((DEADLINE - $(date +%s)))
  log="${RUN_DIR}/codex/cycle_$(printf '%04d' "${cycle}")_$(date -u +%Y%m%dT%H%M%SZ).jsonl"
  printf '%s cycle=%s remaining=%s log=%s\n' "$(date -u +%FT%TZ)" "${cycle}" "${remaining}" "${log}" \
    >> "${RUN_DIR}/supervisor.log"
  timeout --signal=INT "${remaining}" \
    codex exec \
      --dangerously-bypass-approvals-and-sandbox \
      --dangerously-bypass-hook-trust \
      -C "${ROOT}" \
      -m gpt-5.5 \
      -c 'model_reasoning_effort="medium"' \
      --json \
      - < "${PROMPT}" >> "${log}" 2>&1
  code=$?
  printf '%s cycle=%s exit=%s\n' "$(date -u +%FT%TZ)" "${cycle}" "${code}" \
    >> "${RUN_DIR}/supervisor.log"
  [ "$(date +%s)" -ge "${DEADLINE}" ] && break
  sleep 20
done
printf '%s supervisor_end\n' "$(date -u +%FT%TZ)" >> "${RUN_DIR}/supervisor.log"
