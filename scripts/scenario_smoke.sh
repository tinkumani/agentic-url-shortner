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
  state="../runs/$run_id/state.json"
  case "$scenario" in
    greenfield)
      jq -e '.tasks.HUMAN_APPROVAL.state == "APPROVAL_REQUIRED" and .tasks.RELEASE_READINESS.state == "COMPLETED"' "$state" >/dev/null
      outcome="approval required"
      ;;
    brownfield)
      if jq -e '.tasks.INSPECT_BASELINE.state == "SAFE_STOP"' "$state" >/dev/null; then
        outcome="baseline blocked: $(jq -r '.safe_stop_reason' "$state")"
      else
        jq -e '.tasks.CACHE_DESIGN.state == "APPROVAL_REQUIRED" and .tasks.IMPLEMENT_CACHE.state == "PENDING"' "$state" >/dev/null
        outcome="approval required"
      fi
      ;;
    ambiguous)
      jq -e '.tasks.PRIVACY_CLARIFICATION.state == "SAFE_STOP" and .tasks.IMPLEMENTATION.state == "PENDING"' "$state" >/dev/null
      outcome="human decision required"
      ;;
    improvement)
      jq -e 'all(.tasks[]; .state == "COMPLETED")' "$state" >/dev/null
      outcome="mock tasks completed"
      ;;
  esac
  echo "$scenario $run_id protocol PASS ($outcome; mock only)"
done
