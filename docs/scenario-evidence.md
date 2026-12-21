# Scenario evidence and external steps

`scripts/scenario_smoke.sh` provides reproducible mock/simulated orchestration
demonstrations for greenfield, brownfield, ambiguous and improvement workflows.
It verifies orchestration status and audit structure only. It is not evidence
of real engineering work or independent scenario artifact validation.

Repository-actionable brownfield and ambiguous harness checks should remain
offline: baseline-tag precondition tests, ambiguous human-decision safe-stop,
audit/summary labeling and independent result-shape checks. Live-provider runs
require credentials/access or an authenticated CLI and must record provider,
commit, environment and timestamps in their output.

External run procedure:

1. Run a supported JDK 21 environment.
2. Authenticate the selected provider and verify access outside this repository.
3. Execute each greenfield, brownfield and ambiguous scenario through the
   external provider.
4. Preserve inspectable task artifacts, audit/state files and independent
   validation output.
5. Report provider, commit, environment, timestamps and limitations; do not use
   mock or protocol runs as live-provider evidence.
