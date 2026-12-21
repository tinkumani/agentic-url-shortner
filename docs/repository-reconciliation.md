# Repository reconciliation

This pass reconciles repository-local implementation, tests, metrics, and review
statements. It is not an external acceptance pass.

## Independent lifecycle and final-QC evidence

`orchestrator/tests/test_orchestrator.py` contains a repository fixture that
executes build → approval-gated final QC → release with the mock provider,
verifies approval request/grant and workflow completion audit events, and checks
repository audit completeness. The fixture is deterministic repository evidence;
it is not an independent human organization review or live-provider execution.

## OS/provider sandbox

`orchestrator/src/sdlc/sandbox.py` provides optional OS wrapping for provider
subprocesses. Claude subprocess execution uses a required OS sandbox and a
restricted environment. HTTP provider execution occurs in-process and cannot
honestly be represented as OS-sandboxed by this wrapper. Therefore HTTP
provider isolation remains a documented limitation; provider policy/network
declarations are not equivalent to OS process isolation.

## Contract reconciliation

Run `python3 scripts/reconcile_contract.py`. It compares Spring controller route
declarations with committed `docs/openapi.json` routes. It proves
repository-source route agreement only. It does not compare a running application,
nor is it JDK 21/OpenAPI runtime conformance evidence.

## Metrics reconciliation

`Engine.metrics()` is audit-derived:

- `task_success_rate`: completed task events divided by completed plus failed task events.
- `workflow_success`: one if `WORKFLOW_COMPLETED` exists.
- `task_retries`: `RETRY_STARTED` count.
- `rollback_frequency`/`rollback_count`: rollback started/completed counts.
- `mean_time_to_recovery_seconds`: mean retry-to-later-task-completion interval.
- `workflow_latency_seconds`: workflow start-to-completed interval.
- Remaining counts are direct event counts. Real-provider denominators and
  recovery semantics remain unavailable until externally observed complete runs.

## Principal review reconciliation

Repository implementation and test findings are reconciled in
`principal-engineering-review.md` and `repository-closure-pass.md`. Remaining
independent-review, live-provider, OS HTTP-provider, JDK 21, clean-environment,
and external real-SDLC claims are blockers or limitations, not passes.
