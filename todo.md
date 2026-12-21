# Agentic URL Shortener: Work Plan to Cover the PDF Assignment

This plan converts the PDF assessment into implementation and evidence work. It
targets the PDF brief, not necessarily every extra item in `MASTER_PROMPT.md`.

## P0/P1/P2 scope index

| Tier | Scope position | Completion rule |
|---|---|---|
| P0 | Minimum assignment scope: runnable URL shortener/orchestration, P0 scenarios, approvals/audit/safe-stop, and core deliverables. | Not complete until executable evidence covers the P0 acceptance checklist and real or clearly separated mock execution boundaries are reproducible. |
| P1 | Hardening: Claude/other adapter, retries/backoff/fallback, rollback/recovery, impact-aware replanning, metrics and restart behavior. | Not complete until the listed P1 behavior is implemented and covered by observed tests or clearly documented as unavailable. |
| P2 | Optional Scenario D and expanded deliverables. | Optional to minimum P0/P1 completion, but repository evidence must state whether implemented/simulated/not demonstrated. |

This index is a scope tracker, not a completion claim. Items remain unchecked
unless repository code, tests or observed run evidence support them.

## Honest completion status

The repository is not at 100% evidence completion. On 2026-12-20, the working
tree based on commit `b40ec25eca73` was observed with 15 passing Java tests
and 29 passing Python tests (Java 27.0.1.1/Maven 3.9.11 and Python 3.13.2).
Real end-to-end agent
execution, complete recovery/rollback and several PDF/P0/P1/P2 controls remain
partial or not demonstrated. Checklist items below are retained as work items
rather than bulk-marked complete without evidence.

Status convention:

- [ ] Not started
- [~] Partial
- [x] Complete

Definition of done: every P0 item is executable or verifiable, the evidence
reported in the repository was observed, mock runs are not described as real
agent runs, and setup/CI instructions work from a clean checkout.

## 0. Baseline and project truth

- [ ] Create a clean baseline tag/commit for brownfield preconditions.
- [x] Document the exact current commit, runtime versions and test counts.
- [x] Reconcile stale test counts in `README.md` and `docs/setup.md`.
- [x] Remove or clearly label historical run artifacts that could be mistaken
  for current evidence.
- [x] Add a single evidence index listing commands run, timestamps, commit,
  environment, pass/fail and output locations.
- [ ] Separate mock demonstrations, simulated agents and real provider runs in
  all CLI output, summaries and reports.

Acceptance criteria:

- A clean checkout can identify one known baseline.
- A reviewer can reproduce the documented test/build commands.
- Documentation does not claim a test count or scenario result unless evidence
  exists.

## 1. Requirement understanding

- [ ] Create a canonical normalized requirements document derived only from the
  PDF plus explicit interview assumptions.
- [ ] Record ambiguities, questions, assumptions and decisions in a structured
  format.
- [ ] Assign every ambiguity an owner and resolution status.
- [ ] Convert resolved decisions into testable acceptance criteria.
- [ ] Add a traceability field from requirement → workflow task → artifact →
  test → release decision.
- [ ] Add ambiguous-requirement examples that demonstrate safe-stop and resume.

Suggested steps:

1. Review `requirements/normalized-requirements.json` and remove unsupported
   expanded-Prompt assumptions.
2. Define canonical identifiers for requirements and acceptance criteria.
3. Create one ambiguity that genuinely blocks execution and one that can be
   resolved locally.
4. Demonstrate: requirement change → decision → upstream artifact update →
   downstream replan.

Acceptance criteria:

- A downstream artifact can be traced to a source requirement.
- Ambiguous work cannot silently continue past a blocking decision.
- Human decisions resume execution with a recorded rationale.

## 2. Task decomposition and lifecycle design

- [ ] Define machine-readable task input/output contracts.
- [ ] Define entry criteria and exit criteria for every lifecycle task.
- [ ] Name required artifacts for requirements, architecture, implementation,
  tests, docs, security, release and approval stages.
- [ ] Explicitly model sequential and parallel paths.
- [ ] Add synchronization barriers for integration and release gates.
- [ ] Include dependencies for test and documentation invalidation.
- [ ] Add task owners and policy/autonomy levels.

Suggested steps:

1. Start with `workflows/greenfield.yaml`.
2. Add entry/exit data to each task or a separate graph schema.
3. Validate graph inputs/outputs before execution.
4. Apply the same contract approach to brownfield and ambiguous workflows.

Acceptance criteria:

- No task starts unless entry artifacts and dependencies satisfy its gate.
- No task completes unless exit artifacts satisfy its schema/check.
- Parallel branches synchronize before integration/release.

## 3. Brownfield codebase reasoning

- [ ] Validate the cache-free baseline tag and baseline inspection precondition.
- [ ] Produce an impact analysis covering modules, APIs, data flows, tests,
  docs and operational concerns.
- [ ] Demonstrate baseline → proposed change → implementation → test evidence.
- [ ] Demonstrate one upstream API or requirement change that invalidates
  implementation, tests and docs.
- [ ] Preserve unaffected downstream work during selective replanning.
- [ ] Document cache consistency, failure and invalidation assumptions.

Acceptance criteria:

- A clean run can inspect the intended baseline and safely stop if it differs.
- Impact analysis identifies changed and unchanged components.
- A replan run records exactly what was preserved and invalidated.

## 4. Agentic orchestration

### 4.1 DAG and execution

- [x] Make entry/exit gate evaluation executable.
- [x] Validate parallel scheduling with a test that demonstrates overlap.
- [x] Add synchronization/barrier tasks.
- [x] Make task and workflow terminal states explicit.
- [ ] Reject orphan, missing-dependency, cycle and invalid-contract graphs.
- [x] Prevent completed workflow runs from emitting false `WORKFLOW_COMPLETED`
  events when tasks safe-stopped or failed.

### 4.2 Real agent execution

- [ ] Define a provider-neutral agent/task execution contract.
- [ ] Execute at least one full greenfield scenario through real agent/provider
  adapters.
- [ ] Execute at least one brownfield change and at least one ambiguous
  safe-stop/resume flow.
- [ ] Ensure agents read/write through declared workspace scope only.
- [ ] Validate every agent result against schemas and required artifacts.
- [ ] Prevent provider success claims unless output artifacts are verified.
- [ ] Keep mock-provider runs clearly marked and limited to deterministic
  demonstrations.

### 4.3 Stateful recovery

- [ ] Define crash-safe state transition rules.
- [x] Reconcile RUNNING tasks after restart.
- [ ] Support resumable workflow state rather than merely retrying from a task.
- [ ] Add workspace checkpoints.
- [ ] Implement rollback or explicit disposal of unaccepted failed work.
- [ ] Implement bounded retries with transient/permanent failure classification.
- [ ] Add backoff and documented fallback behavior.
- [ ] Safe-stop on exhausted retries or unrecoverable policy/provider failures.

Acceptance criteria:

- Kill/restart tests can reconcile known in-flight tasks.
- Failed/unaccepted workspace changes cannot silently become final.
- Retry, fallback, rollback and safe-stop outcomes appear in audit evidence.

## 5. Human approvals and controlled autonomy

- [ ] Define approval levels and which actions require human approval.
- [x] Bind approvals to immutable artifact ID, hash and version.
- [ ] Include actor, timestamp, rationale, policy result and decision.
- [x] Reject stale approvals when an artifact changes.
- [x] Implement approved, rejected and request-changes outcomes.
- [x] Resume from request-changes/rejection without stale downstream work.
- [ ] Re-evaluate approvals and policies after replanning.
- [ ] Add final release-human approval.
- [ ] Define least privilege for commands, files and provider access.

Acceptance criteria:

- An approval cannot apply to a changed artifact.
- Human decisions can approve, reject or request rework.
- A downstream task cannot run after rejection or stale approval.

## 6. Policy, security, compliance and change control

- [ ] Define executable policy checks for security, privacy, secrets,
  compliance and change control.
- [ ] Enforce allowed/denied commands and workspace paths.
- [ ] Prevent provider/agent output from exfiltrating secrets or writing outside
  declared scope.
- [x] Redact sensitive values from audit output.
- [ ] Add policy decisions to audit records.
- [ ] Add threat-model and compliance evidence.
- [ ] Gate release on required security/release checks.
- [ ] Document escalation and emergency safe-stop procedures.

Acceptance criteria:

- Policy-denied actions are tested and cannot execute.
- Secret and sensitive values are absent from logs and audit artifacts.
- Release cannot proceed without required policy/approval evidence.

## 7. Audit, traceability and observability

Implement complete events for:

- [ ] Workflow started/completed/failed/safe-stopped.
- [ ] Task pending/ready/running/validating/completed/failed/retried.
- [ ] Artifact create/update/delete/version/hash.
- [ ] Approval requested/granted/rejected/request-changes/stale.
- [ ] Policy allowed/denied/evaluated.
- [ ] Replan started/completed and task invalidation.
- [ ] Fallback, rollback and workspace checkpoints.
- [ ] Provider identity and execution type.
- [ ] Correlation/run/task/attempt IDs and timestamps.

Other work:

- [x] Make audit append behavior controlled and tamper-evident or clearly
  document local-file limitations.
- [x] Add an audit reconstruction command that explains an end-to-end run.
- [ ] Attach artifact lineage to tasks and upstream decisions.
- [x] Test that a run’s required events are complete.

Acceptance criteria:

- A reviewer can reconstruct task, artifact, policy and approval lineage from
  run evidence.
- Audit events include enough identity and time data for reconstruction.

## 8. Dynamic replanning

- [x] Define dependency invalidation semantics.
- [ ] Detect upstream requirement/API/artifact changes.
- [x] Mark affected tasks invalidated and stale.
- [x] Preserve verified unaffected work.
- [ ] Re-run affected implementation/tests/docs.
- [ ] Re-evaluate policy and approval state.
- [ ] Require reapproval where a policy or human gate is affected.
- [ ] Demonstrate API-contract change → downstream implementation/test/docs
  replan.

Acceptance criteria:

- No stale downstream task result is silently reused.
- Replan output identifies changed upstream artifact, affected tasks and
  preserved tasks.

## 9. Reliability metrics

- [x] Define metric formulas and denominators.
- [x] Calculate task success rate from execution events.
- [x] Calculate retry and rollback frequency.
- [x] Calculate mean time to recovery.
- [ ] Calculate end-to-end and per-stage latency.
- [ ] Calculate agent execution duration.
- [ ] Calculate approval wait duration.
- [x] Calculate replan and failed-validation counts.
- [ ] Distinguish recovered failures from unresolved failures.
- [ ] Add run/metric export and tests.

Acceptance criteria:

- Metrics can be reproduced from audit/state files.
- Metric tests cover recovered and unresolved failures.

## 10. URL-shortener implementation and validation

### Core behavior

- [ ] Document and test create, retrieve, redirect and deactivate behavior.
- [ ] Complete custom-alias duplicate/invalid cases.
- [ ] Verify short-code collision handling with injected collisions.
- [ ] Verify idempotency replay and key mismatch semantics.
- [ ] Test expiration and unknown/deactivated/expired redirects.
- [ ] Verify analytics dimensions and aggregate semantics.
- [ ] Verify rate limiting and reset behavior.
- [ ] Verify unsafe URL schemes/open redirect handling.
- [ ] Verify correlation IDs and structured logging.
- [ ] Verify health/readiness/liveness behavior.

### Reliability and operations

- [ ] Test persistence across application restart.
- [ ] Test database outage/timeout/recovery.
- [ ] Test cache outage/fallback and consistency.
- [ ] Test Flyway migration/rollback/compatible fresh-database startup.
- [ ] Test concurrency and collision behavior.
- [ ] Document deployment and operational assumptions.
- [ ] Add load/baseline numbers with methodology or clearly mark them non-
  representative.

### API

- [ ] Make runtime OpenAPI output and committed artifacts agree.
- [ ] Conformance-test status codes and response schemas.
- [ ] Add examples and error schemas.
- [ ] Add Swagger/OpenAPI availability to setup verification.

Acceptance criteria:

- An executable test matrix covers the URL service’s important success and
  failure paths.
- Persistence/restart and failure behavior are observed, not inferred.
- Committed API docs are validated against runtime.

## 11. Scenarios

### Greenfield

- [ ] Provide a real or clearly labeled mock run.
- [ ] Show requirement → architecture/design → implementation → tests → docs →
  security → release.
- [ ] Demonstrate parallel test/documentation branches synchronizing.
- [ ] Produce final engineering summary and limitations.

### Brownfield

- [ ] Provide baseline precondition check.
- [ ] Provide impact analysis.
- [ ] Perform cache or other specified enhancement.
- [ ] Provide regression evidence.
- [ ] Demonstrate selective replan or state why no upstream change occurred.

### Ambiguous

- [ ] Define a requirement with genuinely blocking ambiguity.
- [ ] Demonstrate safe-stop before implementation.
- [ ] Capture human decision.
- [ ] Resume and revalidate downstream work.
- [ ] Document assumptions and limitations.

Acceptance criteria:

- All three scenarios have decomposition, orchestration, validation and final
  output evidence.
- Scenario limitations distinguish real execution from mock/simulated work.

## 12. Documentation and setup

- [ ] Update architecture overview with components, control flow and key decisions.
- [ ] Update orchestration model with states, gates and recovery.
- [ ] Add an end-to-end demo script.
- [ ] Add clean-checkout setup for Java, Maven wrapper and Python.
- [ ] Add Docker or document why Docker is optional.
- [ ] Provide test commands and expected evidence.
- [ ] Add testing approach and reproducible failure cases.
- [ ] Update limitations/trade-offs/assumptions.
- [ ] Add final engineering summary template.
- [ ] Include a PDF-only coverage matrix.

Suggested clean-environment steps:

1. Fresh clone/copy.
2. Verify required runtimes.
3. Run application tests.
4. Run Python tests.
5. Start URL application.
6. Exercise create/details/redirect/OpenAPI.
7. Run orchestrator mock and real-adapter smoke tests.
8. Run at least one scenario and audit reconstruction.

## 13. CI and release evidence

- [ ] Add CI or a maintained script for Java tests.
- [ ] Add CI or maintained script for Python tests.
- [ ] Build URL application.
- [ ] Run application smoke test.
- [ ] Run API/OpenAPI conformance.
- [ ] Run orchestrator graph/state tests.
- [ ] Run mock scenario smoke tests.
- [ ] Verify real-provider run labels and credentials are handled safely.
- [ ] Add artifact/evidence generation.
- [ ] Add release readiness gate.

Acceptance criteria:

- CI or documented scripts generate reproducible evidence.
- The release gate fails on missing tests, policy, audit or approval evidence.

## 14. Final PDF coverage checklist

- [ ] Requirement understanding is demonstrated.
- [ ] Task decomposition and sequencing are demonstrated.
- [ ] Brownfield codebase reasoning is demonstrated.
- [ ] Explicit dependency graph and gates exist.
- [ ] Sequential and parallel paths synchronize.
- [ ] Cross-stage context and decision lineage are preserved.
- [ ] Human approval checkpoints exist for high-impact actions.
- [ ] Retries, fallback, rollback and safe-stop are implemented and tested.
- [ ] Security, compliance and change-control policies are executable.
- [ ] Audit-grade traceability is complete and reconstructible.
- [ ] Success, retry, rollback, MTTR and latency metrics come from actual events.
- [ ] Dynamic replan occurs for upstream changes under governance.
- [ ] Production-quality application code/APIs/tests/docs exist.
- [ ] Risks, failure scenarios and guardrails are documented and tested.
- [ ] Controlled autonomy and human final quality control are demonstrated.
- [ ] Final summary includes plan/rationale, artifacts, risks/trade-offs,
  validation, assumptions and limitations.
- [ ] Working prototype can run end-to-end.
- [ ] Three scenarios are complete.
- [ ] Setup, testing approach, limitations and trade-offs are documented.

## Recommended execution order

1. Baseline truth and stale documentation.
2. Canonical requirements and traceability.
3. Task contracts and executable gates.
4. Approval, policy and audit foundations.
5. Durable state/recovery/rollback.
6. Real provider execution and real scenario artifacts.
7. Dynamic replan and metrics.
8. URL shortener test matrix and API conformance.
9. Clean setup/CI/release evidence.
10. Final PDF coverage audit; do not mark 100% until evidence is reproducible.

## Exact steps to target 100%

These steps add the minimum evidence and controls needed to claim full PDF
assignment coverage. "Done" means executable or verifiable, not merely
documented.

### 1. Freeze scope and acceptance criteria

- [ ] Commit a PDF-derived, machine-readable requirements matrix.
- [ ] Map every core requirement and deliverable to an acceptance test.
- [ ] Define canonical identifiers for requirements and acceptance criteria.
- [ ] Add traceability: PDF requirement → design decision → code → test →
  run artifact.
- [ ] Record all unresolved ambiguities, assumptions and interview decisions.
- [ ] Obtain an evaluator-approved ambiguity baseline.

**Exit gate:** no PDF item lacks a traceability entry; no item is satisfied
only from documentation or source inspection.

### 2. Complete the runnable URL-shortener product

- [ ] Implement and test create, custom alias, collision-safe generation,
  redirect, details, expiration and deactivate behavior.
- [ ] Implement and test idempotency replay and key mismatch behavior.
- [ ] Implement and test aggregate/daily/click analytics and documented
  collection semantics.
- [ ] Implement and test unknown, expired, deactivated, invalid and unsafe
  redirect behavior.
- [ ] Add alias-abuse and unsafe-scheme protections.
- [ ] Add correlation IDs, structured logging, health/readiness/liveness and
  sensitive-log redaction.
- [ ] Add injected-collision, database outage/timeout/recovery,
  cache outage/fallback and migration-failure tests.
- [ ] Add duplicate-alias, invalid-input, oversized-input and rate-limit
  boundary tests.
- [ ] Add restart persistence proof: create a URL and analytics records,
  stop/start on supported JDK 21, then verify persistence.
- [ ] Generate runtime and committed OpenAPI 3 artifacts and make them agree.
- [ ] Run clean-machine setup and HTTP smoke scripts from an empty environment.

**Exit gate:** clean JDK 21 build/test pass; restart smoke passes; OpenAPI
conformance passes; setup is reproducible.

### 3. Complete orchestration behavior

- [ ] Make workflow dependency/entry/exit gates executable rather than
  descriptive.
- [ ] Implement and test sequential and parallel execution and synchronization
  barriers.
- [ ] Implement explicit terminal states and prevent false workflow completion
  after failed or safe-stopped tasks.
- [ ] Implement crash-consistent/persistent state and full restart/resume
  reconciliation.
- [ ] Preserve cross-stage context and immutable decision lineage.
- [x] Implement approval, rejection, request-changes and stale-approval flows.
- [x] Bind approvals to immutable artifact ID, hash and version.
- [ ] Implement bounded retries, transient/permanent classification, backoff
  and provider fallback.
- [ ] Implement workspace snapshots, rollback/disposal and cancellation.
- [ ] Safe-stop on exhausted retries or unrecoverable policy/provider failures.
- [ ] Re-evaluate policies and approvals after replanning.
- [ ] Add a wall-clock test proving parallel branches overlap and synchronize.
- [ ] Demonstrate upstream API-contract change invalidating affected
  implementation, tests and documentation while preserving unaffected work.

**Exit gate:** deterministic tests prove graph, gates, concurrency, recovery,
replanning and approvals.

### 4. Make governance audit-grade

- [ ] Define a canonical event schema for workflow/task lifecycle, gates,
  artifacts, approvals, policies, replans, retries, fallback, rollback,
  safe-stop and provider identity.
- [ ] Include sequence, timestamp, correlation/run/task/attempt ID and actor
  fields.
- [x] Implement append control and integrity: sequence validation, hash chain
  and controlled append behavior.
- [x] Add sensitive-value redaction and audit completeness validation.
- [x] Add an independent audit reconstruction command that explains an
  end-to-end run.
- [ ] Enforce executable command, file, workspace, network and least-privilege
  boundaries.
- [ ] Add tests proving denied policies and stale/rejected approvals cannot
  execute downstream work.

**Exit gate:** an independent reconstruction script explains a run and detects
tampering, missing events and stale approvals.

### 5. Replace mock-only SDLC claims with real execution evidence

- [ ] Run real, credentialed greenfield, brownfield and ambiguous scenarios
  through a supported real provider.
- [ ] Keep mock runs explicitly labeled as offline protocol demonstrations.
- [ ] For every real run, retain inputs, normalized requirements,
  decomposition/DAG, agent outputs, intermediate artifacts/hashes,
  tests/build results, audit and final engineering summary.
- [ ] Demonstrate the brownfield baseline precondition and impact analysis.
- [ ] Complete ambiguous handling: human decision resumes or safely stops,
  and downstream artifacts are regenerated consistently.
- [ ] Prefer replayable/recorded fixtures so reviewer reproduction does not
  depend solely on live credentials.

**Exit gate:** the evaluator can reproduce all three scenarios or replay their
recorded real-run artifacts.

### 6. Implement operational metrics from actual events

- [ ] Define metric formulas and denominators.
- [ ] Calculate task success rate.
- [ ] Calculate retry and rollback frequency.
- [ ] Calculate MTTR/recovery time.
- [ ] Calculate end-to-end and per-stage latency.
- [ ] Calculate agent execution duration.
- [ ] Calculate approval wait duration.
- [ ] Calculate replan and failed-validation counts.
- [ ] Calculate provider/fallback usage.
- [ ] Distinguish attempted vs recovered failures and mean vs median latency.
- [ ] Export and test metrics from audit/state files.

**Exit gate:** metrics are reproducible from real events and not hard-coded or
based only on illustrative runs.

### 7. Complete all three required scenarios

#### Greenfield

- [ ] Cover requirements, architecture/design, implementation, tests, docs,
  security and release in the observed run.
- [ ] Demonstrate parallel test/documentation branches synchronizing.
- [ ] Produce a final engineering summary and limitations.

#### Brownfield

- [ ] Run baseline precondition and impact analysis.
- [ ] Implement the specified change.
- [ ] Run cache consistency/fallback and regression evidence.
- [ ] Demonstrate selective replan or document why no upstream change occurred.

#### Ambiguous

- [ ] Define genuinely blocking ambiguity.
- [ ] Demonstrate safe-stop before implementation.
- [ ] Capture human decision and rationale.
- [ ] Resume and revalidate downstream work.

**Exit gate:** each scenario has a reproducible command, observed run, audit,
artifacts, tests and limitations.

### 8. Complete documentation and release evidence

- [ ] Update architecture/components/control-flow/key-decision documentation.
- [ ] Update orchestration states, gates and recovery documentation.
- [ ] Add an end-to-end demo script.
- [ ] Add clean-checkout setup for Java 21, Maven wrapper and Python.
- [ ] Document Docker optionality.
- [ ] Update testing, API, security/threat-model and operational documentation.
- [ ] Update limitations, trade-offs and assumptions.
- [ ] Complete final engineering summary and release-readiness report.
- [ ] Include human release authorization and required policy evidence.
- [ ] Add a PDF-only requirement coverage matrix.

**Exit gate:** a reviewer can setup, run, assess and reproduce the result from
the maintained repository documentation.

### 9. Run independent quality gates

- [ ] Run `./mvnw clean test` on supported JDK 21.
- [ ] Run the Python orchestrator suite.
- [ ] Run application HTTP smoke/restart tests.
- [ ] Run all three scenario runs.
- [ ] Run audit verification/reconstruction.
- [ ] Run dependency/security checks.
- [ ] Run API/OpenAPI conformance.
- [ ] Run clean-checkout setup and smoke from scratch.
- [ ] Record exact commit, OS, JDK/Python versions, commands, timestamps and
  artifacts.

**Exit gate:** all commands are reproducible and pass in a clean environment,
or failures are current, honest and not hidden.

### 10. Independent assessment rehearsal

- [ ] Request independent senior-engineering review against the PDF only.
- [ ] Require one artifact per criterion.
- [ ] Resolve every finding marked partial, mock/simulated or not demonstrated.
- [ ] Repeat until no criterion lacks executable evidence.

**Exit gate:** independent review finds no unsupported critical claim or
missing required scenario/artifact. This is required for a credible perfect
score; repository evidence alone cannot guarantee an evaluator's 100/100.

