# Repository closure pass

This document records repository-actionable closure work and is intentionally
separate from live-provider and clean-checkout acceptance. A local JDK 21 pass
is recorded below; mock/protocol runs remain separate from local engineering,
and none of these are live-provider evidence.

## Local evidence

- Orchestrator: run
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src python3 -m pytest -p no:cacheprovider -q orchestrator/tests`.
- Maven: run `mvn -B -f url-shortener/pom.xml test` with JDK 21 and record its
  exact runtime.
- HTTP/restart contracts: run `scripts/http_smoke.sh` and
  `scripts/restart_contract_smoke.sh` where their runtime prerequisites exist.
- Audit reconstruction: run
  `python3 scripts/reconstruct_audit.py <run-directory>` (run1.md is not an
  input or output of this check).
- Deterministic local scenarios: use
  [local-engineering-scenarios.md](local-engineering-scenarios.md); inspect run
  artifacts, approval/resume state, local test output and audit labels.

## Closure status

| Task | Repository status | Evidence / remaining boundary |
|---|---|---|
| 2 lifecycle gates/sync | Repository lifecycle gate/sync primitives and an approval-gated build/final-QC/release fixture exist; external independent human review remains unavailable. | `engine.py`, `test_orchestrator.py` |
| 3 immutable lineage/replan | Artifact hashes, input bindings and stale downstream invalidation are implemented; independently reviewed end-to-end reconstruction remains. | `engine.py`, stale replan tests |
| 4 approval/rework/QC | Approve/reject/request-changes/rework and self/stale checks exist; repository full lifecycle/final-QC fixture exists. External independent QC remains unavailable. | `engine.py`, approval tests |
| 5 retry/recovery | Retry/fallback/timeout/cancel/workspace hooks and tests exist; Claude subprocess wrapping is repository-local OS sandboxing, while HTTP-provider in-process isolation and external restart/provider acceptance remain bounded. | `engine.py`, `sandbox.py`, recovery tests |
| 6 controlled audit | Append validates prior sequence/chain/hash and refuses a tampered chain; repository completeness reporting and reconstruction exist, while external independent reconstruction remains. | `_audit`, completeness API, verify/reconstruction scripts |
| 7 enforced boundaries | PolicyEngine tests command, file, workspace, network, secret and change-control boundaries. OS/process/provider sandbox enforcement is not claimed. | `governance.py`, policy tests |
| 8 metrics | Audit-derived metrics and fixtures are reconciled in repository documentation; complete-run real-provider semantics require external evidence. | `Engine.metrics()`, `repository-reconciliation.md` |
| 9 application contract | 17 Java tests and local HTTP/restart smokes passed with Temurin JDK 21/Maven 3; clean-checkout and runtime-versus-committed OpenAPI proof remain. | `runs/toolchain-pass-20261220`, Maven tests/scripts, `reconcile_contract.py` |
| Local engineering scenarios | Greenfield, self-contained brownfield, and ambiguous decision/resume runs produced code/docs/test artifacts and passing tests; all are deterministic/source-defined. | `runs/bb310edf2c4e`, `runs/084a7c293b61`, `runs/054b9462f0ee` |
| 10 traceability/review | Traceability and principal-review documents are reconciled with repository evidence; independent disposition remains external. | `pdf-traceability.md`, principal review |

## External acceptance harness only

Live-provider and clean-checkout checks must not be inferred from
repository-local mock/protocol/HTTP or deterministic local engineering runs.

For live-provider acceptance, record: provider and account/CLI identity; commit;
authenticated environment check; workflow and scenario; start/end timestamps;
correlation/run IDs; source artifacts and hashes; independent acceptance
results; provider logs or an approved redacted export; and limitations. A
credentialed run must cover A/B/C (greenfield/brownfield/ambiguous), artifacts
through release readiness, and ambiguous human resume.

For independent JDK 21 acceptance, record `java -version`,
`scripts/check_environment.sh`, a clean checkout, Maven tests, application
start, HTTP smoke, restart smoke, runtime/committed OpenAPI comparison, and
OS/environment. The existing JDK 21 pass used the shared dirty worktree and
does not satisfy that clean-checkout gate.
