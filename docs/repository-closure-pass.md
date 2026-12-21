# Repository closure pass

This document records repository-actionable closure work and is intentionally
separate from live-provider and JDK 21 acceptance. It makes no claim that mock,
protocol, HTTP-smoke or Java 27 evidence is real-SDLC or JDK 21 proof.

## Local evidence

- Orchestrator: run
  `cd orchestrator && PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider -q`.
- Maven: run `./mvnw test` on an environment that records its exact JDK.
- HTTP/restart contracts: run `scripts/http_smoke.sh` and
  `scripts/restart_contract_smoke.sh` where their runtime prerequisites exist.
- Audit reconstruction: run
  `python3 scripts/reconstruct_audit.py <run-directory>` (run1.md is not an
  input or output of this check).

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
| 9 application contract | Java and HTTP/restart harnesses exist; repository controller/committed-OpenAPI route reconciliation exists, while runtime-versus-committed and JDK 21 clean proof remain bounded. | Maven tests/scripts, `reconcile_contract.py` |
| 10 traceability/review | Traceability and principal-review documents are reconciled with repository evidence; independent disposition remains external. | `pdf-traceability.md`, principal review |

## External acceptance harness only

Live-provider and JDK 21 checks must not be inferred from repository-local
mock/protocol/HTTP or Java 27 runs.

For live-provider acceptance, record: provider and account/CLI identity; commit;
authenticated environment check; workflow and scenario; start/end timestamps;
correlation/run IDs; source artifacts and hashes; independent acceptance
results; provider logs or an approved redacted export; and limitations. A
credentialed run must cover A/B/C (greenfield/brownfield/ambiguous), artifacts
through release readiness, and ambiguous human resume.

For JDK 21 acceptance, record `java -version`, `scripts/check_environment.sh`,
clean checkout, `./mvnw test`, application start, HTTP smoke, restart smoke,
runtime/committed OpenAPI comparison, and OS/environment. JDK 21 unavailable
locally is not a pass.
