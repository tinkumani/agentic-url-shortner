#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cd orchestrator
for scenario in greenfield brownfield ambiguous improvement; do
  run_id=$(PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m sdlc run --scenario "$scenario" --provider mock)
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m sdlc status --run-id "$run_id" >/dev/null
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m sdlc audit --run-id "$run_id" --verify |
    jq -e '.valid == true' >/dev/null
  jq -e 'has("run_id") and has("scenario") and has("commit") and has("timestamp") and
         has("environment") and has("task_state_counts") and has("limitations")' \
    "../runs/$run_id/engineering-summary.json" >/dev/null
  jq -e '.execution_type == "mock" and (.limitations | contains("demonstrate"))' \
    "../runs/$run_id/engineering-summary.json" >/dev/null
  echo "$scenario $run_id PASS"
done
