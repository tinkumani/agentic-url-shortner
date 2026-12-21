# Assignment Coverage

This is the repository's evidence audit for the PDF assignment represented by
[`MASTER_PROMPT.md`](../MASTER_PROMPT.md). The PDF file itself is not committed
in this repository and was read locally, not sent to an external service.
`MASTER_PROMPT.md` is an expanded planning document, not a substitute for the
PDF or an authority for assessment scope. Stable PDF requirement IDs and
coverage boundaries are maintained in [pdf-traceability.md](pdf-traceability.md);
this broader audit retains historical prompt-level detail. Items are marked
only when repository code, configuration, tests, or run artifacts provide
evidence. An expanded proposal must not substitute for executable evidence.

## Status vocabulary

- **Implemented and validated**: repository code/configuration exists and a
  relevant test or command was observed.
- **Implemented, partial validation**: meaningful code exists, but one or more
  required behaviors or end-to-end checks are missing.
- **Partial**: only a subset of the requirement is represented.
- **Not demonstrated**: no sufficient repository evidence.
- **Mock/simulated**: an offline demonstration, not real engineering-agent or
  external-system execution.

Passing a unit or integration suite proves only the behavior exercised by that
suite. It does not establish production readiness or full assignment
compliance.

## Assignment-source coverage

The source PDF is not committed. The table below describes the expanded
[`MASTER_PROMPT.md`](../MASTER_PROMPT.md), not a claim that its added detail
matches or expands the PDF requirements.

| Prompt section | Repository coverage |
|---|---|
| 0 Execution protocol / 16 implementation phases | [runs/progress.md](../runs/progress.md) and repository history provide partial phase evidence; not every phase has a required commit/report/test sequence verified here. |
| 1-2 role/objective | [README](../README.md), [agent definitions](../agents), [workflows](../workflows), and the source modules; real end-to-end agent engineering remains incomplete. |
| 3 technology stack | Java/Spring/Maven/H2/Flyway and Python/YAML/JSON are represented; Docker/Redis are documented or out of scope rather than required dependencies. |
| 4-5 URL shortener architecture/functions/security | Application modules, migrations, configuration and tests; see the detailed matrices below. |
| 6 orchestration | Graph, engine, provider, state, governance, audit and scenario code; many P0/P1 properties are partial or not demonstrated. |
| 7 controlled autonomy | Executable/policy concepts and [autonomy.yaml](../policies/autonomy.yaml); enforceability is incomplete for the full agent contract and workspace boundary. |
| 8 scenarios A-D | Greenfield, brownfield, ambiguous and improvement workflows; see scenario evidence. |
| 9 testing strategy | Application and orchestrator tests plus [testing.md](testing.md); many prompt test categories are absent or not reproducible. |
| 10 repository structure | Core modules and directories exist; compare the prompt's target structure and this repository for exact layout. |
| 11 Markdown-driven agents | [agents/](../agents), [workflows/](../workflows), [policies/](../policies), and task/agent loading; Markdown is not treated as the enforcement mechanism. |
| 12 CLI | [cli.py](../orchestrator/src/sdlc/cli.py) and package entry point provide commands; compare each required command and provider behavior below. |
| 13 Claude adapter | Provider/adapter code exists; clear real-CLI availability/authentication evidence is environment-dependent and not assumed. |
| 14 final deliverables | Core deliverables exist, but final scenario reports and reproducibility are partial/mock-sensitive. |
| 15 quality bar | This audit applies claim boundaries and gap reporting; it is not proof of production readiness. |
| 17 acceptance criteria | Mapped in the completion checklist and tables in this document. |
| 18 independent review | [principal-engineering-review.md](principal-engineering-review.md) exists; findings require current repository/test revalidation before reuse. |
| 19 stop/final instructions | Repository evidence should remain honest; no fabricated run or pass is used in this audit. |

## Prompt 0-3 and repository foundation

| Criterion | Evidence | Status |
|---|---|---|
| Phase-oriented execution and progress record | [runs/progress.md](../runs/progress.md) | Partial: progress exists, but not every prompt phase's test/commit/report sequence is proven in this audit. |
| P0/P1/P2 priority tiers | [MASTER_PROMPT.md](../MASTER_PROMPT.md), this document | Partial: repository work spans tiers, but tier completion is not established. |
| Senior/quality roles | [agents/](../agents) | Partial: role definitions exist; independent real execution and release accountability are not demonstrated. |
| Java 21/Spring Boot/Maven/H2/Flyway stack | [pom.xml](../pom.xml), [url-shortener/pom.xml](../url-shortener/pom.xml), application resources | Implemented, partial validation. |
| Python 3.11+ orchestration/YAML/JSON | [orchestrator/](../orchestrator), [workflows/](../workflows), run JSON/state | Implemented, partial validation. |
| Two independent integrated systems | Java module and Python orchestrator | Partial: repository integration exists conceptually/runtime artifacts, but full cross-system engineering execution is incomplete. |

## Agent roles and contract

The prompt's required role definitions are represented in [agents/](../agents).
Coverage is listed as:

| Role/contract item | Repository evidence | Status |
|---|---|---|
| Requirement Analyst | [requirement-analyst.md](../agents/requirement-analyst.md), requirements files | Partial; not a proven real adapter run. |
| Architecture Agent | [architect.md](../agents/architect.md), architecture docs/artifacts | Partial. |
| Planning Agent | [planner.md](../agents/planner.md), workflow/task representations | Partial. |
| Implementation Agent | [developer.md](../agents/developer.md), application and orchestrator code | Partial/mock-sensitive. |
| Test Engineer Agent | [qa-engineer.md](../agents/qa-engineer.md), test suites | Partial. |
| Security Reviewer Agent | [security-reviewer.md](../agents/security-reviewer.md), security docs/review artifacts | Partial. |
| Documentation Agent | [documentation-engineer.md](../agents/documentation-engineer.md), docs | Partial. |
| Release Reviewer Agent | [release-reviewer.md](../agents/release-reviewer.md); release is separate from approval | Partial/not demonstrated. |
| Structured input/output contract | Agent Markdown and engine/provider result handling | Partial: contract fields/concepts exist, but independent orchestrator validation of every prompt contract field is not fully demonstrated. |
| Agents must not claim success without verifiable output | Engine/provider/validation concepts | Partial/not audit-grade. |

## Executive assessment

| Area | Overall status | Assessment |
|---|---|---|
| URL-shortener prototype | **Implemented, partial validation** | A Spring Boot/H2/Flyway baseline exists. The 2026-12-20 local Temurin JDK 21.0.13.1/Maven 3.9.11 pass ran 17 Java tests; local HTTP and file-H2 restart smokes passed. Persistence across restart is observed locally; broader PDF/P0 edge cases and clean-checkout proof remain incomplete. |
| Stateful orchestration | **Partial** | DAG validation, persistent JSON state, thread-pool scheduling, audit JSONL, policies, artifact file propagation, human approval and deterministic local test execution exist. Durable/security-isolated execution, provider-generated engineering, and full governance remain incomplete. |
| Greenfield scenario | **Deterministic local engineering, partial** | `local-engineering` writes a Python domain module, docs and tests to an isolated run workspace; five local tests pass. Artifacts are workflow-source-defined, not LLM-generated or changes to the Java application. |
| Brownfield scenario | **Deterministic local engineering, partial** | `local-brownfield` tests an isolated baseline, records impact, obtains approval, implements host aggregation and passes three regression tests. It does not modify the repository Java service. |
| Ambiguous scenario | **Deterministic local decision/resume, partial** | `ambiguous-local` safe-stops before code, records a constrained human choice, resumes implementation and passes a local test; the reviewer is attributed by local UID, not enterprise identity. |
| P1/P2 hardening | **Partial / Not demonstrated** | Retry and replanning primitives exist; complete fallback, rollback/workspace recovery, event metrics and Scenario D are not fully demonstrated. |

This repository is a substantial working prototype, not a fully compliant P0/P1
implementation.

## Runnable prototype and setup

| Requirement | Evidence | Status / evidence boundary |
|---|---|---|
| Spring Boot application builds/runs | [Application module](../url-shortener), [setup](setup.md) | **Implemented, partial validation**. A local Temurin JDK 21/Maven 3 run passed 17 Java tests, HTTP smoke and file-H2 restart smoke; no clean-checkout or hosted-CI result is claimed. |
| Java 21/Spring Boot/H2/Flyway | [pom.xml](../pom.xml), [application.yml](../url-shortener/src/main/resources/application.yml), Flyway migrations | **Implemented, partial validation**. JDK 21 test/H2/Flyway startup and local persistence restart evidence exist; a clean environment and runtime/OpenAPI comparison are outstanding. |
| Create short URL | Controller/service/repository code and integration tests | **Partial**. Creation behavior exists; confirm all P0 edge cases and idempotency from the detailed prompt. |
| Custom aliases and alias validation | Controller/service code and tests | **Implemented, partial validation**. |
| Short-code generation/collision handling | Service/repository code | **Implemented, partial validation**; collision recovery should be verified independently and at scale. |
| Redirect behavior | Controller/service code and integration tests | **Implemented, partial validation**. |
| Retrieve URL details | Controller/service code | **Partial**. Verify status and field contract against tests. |
| Expiration | Domain/service code and tests | **Implemented, partial validation**. |
| Deactivate | Controller/service code | **Implemented, partial validation**; soft-deactivation semantics need complete redirect/read tests. |
| Click analytics/daily analytics | Analytics entities/service/controller code | **Partial**. Persistence and read paths exist, but the full P0 analytics matrix is not fully demonstrated. |
| URL validation and unsafe schemes | Service/controller tests | **Implemented, partial validation**. |
| Idempotency | Application code/tests | **Partial**. |
| Rate limiting | Create-rate-limit filter and tests/configuration | **Implemented, partial validation**. |
| Health/structured logging/correlation IDs | Application and framework configuration | **Partial / Not demonstrated**. |
| OpenAPI/API documentation | Application/docs | **Partial / Not demonstrated**. |
| Persistence across application restarts | Repository/database configuration | **Not demonstrated**. |
| Clean-environment setup | [setup.md](setup.md), [README](../README.md), [environment check](../scripts/check_environment.sh) | **Partial**. A supported local JDK 21/Maven run exists, but clean-machine and hosted-CI setup evidence do not. |

## P0 URL-shortener test matrix

Repository tests provide evidence for:

- URL-shortener integration startup and H2/Flyway initialization;
- unsafe URL scheme rejection;
- create and redirect behavior;
- cache/deactivation behavior represented by the current integration suite;
- rate limiting where covered.

Not fully demonstrated in the maintained, reproducible suite:

- custom-alias duplicate/invalid cases as a complete matrix;
- collision retry under injected collisions;
- idempotency replay and key mismatch semantics;
- persistence across application restarts;
- full analytics dimensions and geolocation-source assumptions;
- unknown, expired and deactivated redirect behavior;
- database-failure/timeout behavior;
- security and logging cases for open redirects, alias abuse, log leakage and
  dependency/secrets risks;
- health endpoint and OpenAPI conformance.

No claim of these behaviors should be made solely from source code.

## Requirements understanding and scenarios

| Requirement | Evidence | Status |
|---|---|---|
| Requirements normalization and ambiguity | [requirements](../requirements), workflow entry tasks | **Partial** |
| Acceptance criteria/task decomposition | Scenario and workflow files, agent definitions | **Partial** |
| Greenfield graph | [greenfield.yaml](../workflows/greenfield.yaml) | **Mock/simulated**; loadable and executable through mock provider, not real agent engineering |
| Brownfield graph/preconditions | [brownfield.yaml](../workflows/brownfield.yaml), [brownfield requirements](../requirements/brownfield.md) | **Partial** |
| Ambiguous requirement/safe stop | [ambiguous.yaml](../workflows/ambiguous.yaml), [ambiguous requirements](../requirements/ambiguous.md) | **Partial**; tested safe-stop, incomplete resume |
| Scenario D improvement | [improvement.yaml](../workflows/improvement.yaml) | **Partial / Not demonstrated** |
| Engineering summaries | Run summaries and summary generation | **Partial**; summaries must not be represented as real agent-produced engineering unless an adapter run proves it |

## Orchestration: stateful DAG lifecycle

| PDF/P0/P1 capability | Evidence | Status |
|---|---|---|
| YAML DAG and cycle/dependency validation | [graph.py](../orchestrator/src/sdlc/graph.py), orchestrator tests | **Implemented and validated** |
| Sequential and parallel scheduling | [engine.py](../orchestrator/src/sdlc/engine.py), thread pool | **Implemented, partial validation**; synchronization exists, but an observed wall-clock overlap test is not maintained |
| Entry/exit gates | Engine task transitions | **Partial** |
| Persistent task/workflow state | JSON `state.json`, atomic writes | **Implemented, partial validation** |
| Restart recovery | Restart test | **Partial**; test covers a RUNNING task marked failed, not full restart/resume/reconciliation |
| Audit JSONL | Engine audit events | **Partial** |
| Cross-stage context/decision lineage | State/artifact concepts and run summaries | **Partial / Not demonstrated** |
| Artifact store/output validation | Run directories/engine/provider results | **Partial** |
| Human approval | Approval state and stale-version test | **Partial** |
| Approval artifact lineage | Version checks | **Partial**; immutable/hash-addressed artifact-bound approval lineage is incomplete |
| Retry/backoff/fallback | Retry policy/state handling | **Partial** |
| Rollback/workspace recovery | State entries/safe-stop concepts | **Not demonstrated** |
| Safe-stop | Ambiguous and brownfield tests | **Implemented, partial validation** |
| Impact-aware replanning | `replan()` and selective invalidation test | **Implemented, partial validation** |
| Policy enforcement | [policies](../policies), [governance.py](../orchestrator/src/sdlc/governance.py), tests | **Partial** |
| Metrics from actual events | Summary/basic event output | **Partial / Not demonstrated** |

## Required orchestration events and traceability

The engine/run format should be checked against the detailed assignment event
list; required events include workflow/task lifecycle, artifact, replan,
approval, rollback and safe-stop events. JSONL audit generation exists, but
full, reproducible event reconstruction and completeness are not demonstrated.

At minimum, a complete audit claim requires:

- timestamps and correlation IDs;
- append-only/controlled append behavior;
- secret/sensitive-value redaction;
- complete task lifecycle and policy/approval decisions;
- artifact identifiers and versions;
- replan/invalidated-work lineage;
- retry and rollback outcomes;
- a reconstruction that explains an end-to-end run.

Current evidence must not be described as audit-grade until those properties
are tested and observed.

## Governance, approvals and controlled autonomy

| Capability | Repository evidence | Status |
|---|---|---|
| Autonomy levels | [autonomy policy](../policies/autonomy.yaml), [governance](governance.md) | **Partial** |
| Security/compliance/change-control policies | YAML policies | **Partial** |
| Command/file scope enforcement | Policy engine/tests | **Partial** |
| Approval gate awaiting current artifact version | Engine and stale-approval test | **Partial** |
| Approval records | Approval state/result fields | **Partial** |
| Reject/request-changes rework | Workflow/engine concepts | **Not demonstrated** |
| Least-privilege agent filesystem and command access | Policy checks | **Partial** |
| Release authorization | Workflow task/policy | **Partial / Not demonstrated** |

Policy Markdown does not enforce behavior. Executable code and tests must
perform the control.

## Retry, fallback, rollback and replanning

The repository has retry-state handling, limits/configuration and selective
replanning tests. A complete P1 implementation should demonstrate:

- bounded retries and transient-failure classification;
- backoff/fallback and a recorded fallback decision;
- rollback or disposal of unaccepted workspace changes;
- safe-stop on exhausted retries or policy/approval failure;
- re-evaluation of policies and approvals after replanning;
- preservation of unaffected work;
- a demonstrated API-contract change causing implementation, test and
  documentation reconsideration;
- stale test/documentation invalidation;
- no silent reuse of stale results.

These behaviors are not fully demonstrated.

## Reliability and operational metrics

The detailed assignment requires metrics calculated from actual execution
events. Repository summaries/basic event counts are not sufficient evidence
for a complete metrics claim.

| Metric | Status |
|---|---|
| Task success rate | Partial/basic event data |
| Retry frequency | Partial/configuration and state, not complete run evidence |
| Rollback frequency | Not demonstrated |
| Mean time to recovery | Not demonstrated |
| End-to-end workflow latency | Not demonstrated |
| Agent execution duration | Not demonstrated |
| Approval wait duration | Not demonstrated |
| Replanning frequency | Partial |
| Failed-validation count | Partial |

Metric definitions and unresolved-failure versus recovered-failure handling
must be maintained and derived from observed runs.

## Provider and agent evidence

The mock provider enables deterministic offline demonstrations. The Claude
adapter invokes the Claude CLI and should fail clearly if unavailable or
unauthenticated. Mock runs and real-provider runs must remain distinct.

| Item | Status |
|---|---|
| Provider abstraction/mock provider | Implemented and used |
| Claude adapter | Exists/adapter-backed; availability/authentication-dependent |
| Real engineering task execution | Not fully demonstrated for P0 scenarios |
| Agent output validation | Partial |
| Real parallel agent execution | Mock/engine scheduling evidence; no complete real-agent parallel run |

Mock workflow runs must be labeled “mock/simulated” in summaries and demos.

## Scenario evidence

### Scenario A: Greenfield

**Target:** normalize requirements, identify assumptions, define acceptance
criteria, generate architecture and a DAG, execute implementation and
validation, review security, produce release readiness, request approval and
tag `v1-baseline`.

**Current evidence:** loadable workflow, application code, mock engine run,
tests and summaries.

**Gap:** complete real-agent/adapter execution and real engineering outputs;
complete P0 application behaviors; architecture/ADR/task-plan/artifact lineage;
security/release approval evidence; cache-free `v1-baseline` tag and
validation.

### Scenario B: Brownfield

**Target:** start from the cache-free `v1-baseline`, verify the precondition,
inspect real code, implement caching and invalidation, run regression tests,
measure before/after and demonstrate impact-aware replanning.

**Current evidence:** Caffeine/cache code exists on the working branch,
brownfield workflow/precondition checks and tests are represented.

**Gap:** clean cache-free baseline tag; complete real baseline/Brownfield
loop; deactivation/expiration cache correctness; before/after benchmark;
upstream change/replan preservation evidence.

### Scenario C: Ambiguous

**Target:** identify ambiguity, classify risk, request human input, safe-stop
without invented decisions and resume after decisions.

**Current evidence:** ambiguous workflow and safe-stop test/behavior.

**Gap:** human decision/resume loop, downstream revalidation and complete
decision/artifact lineage.

### Scenario D: Improvement

**Target:** test/documentation improvement with file-scope policy enforcement.

**Current evidence:** improvement workflow/policy test.

**Gap:** complete Scenario D run and demonstrated file-scope enforcement.

## Documentation and engineering deliverables

| Deliverable | Evidence | Status |
|---|---|---|
| Architecture overview | [architecture.md](architecture.md) | Partial |
| Orchestration design | [orchestration.md](orchestration.md) | Partial |
| Governance | [governance.md](governance.md) | Partial |
| Security | [security.md](security.md) | Partial |
| Setup | [setup.md](setup.md) | Partial |
| Testing | [testing.md](testing.md) | Partial |
| Limitations/trade-offs | [limitations.md](limitations.md), [tradeoffs.md](tradeoffs.md) | Implemented as caveat documents |
| Evaluation mapping | [evaluation-rubric.md](evaluation-rubric.md) | Partial |
| Demo script | [demo-script.md](demo-script.md) | Partial |
| Final engineering summaries | Run summary files | Partial/mock-sensitive |

## Observed validation commands

The following commands were observed during this audit on 2026-12-20:

```text
./mvnw test
cd orchestrator && PYTHONPATH=src python3 -m pytest -q
```

Observed results:

- Maven integration suite: 5 tests, 0 failures, 0 errors, 0 skipped.
- Python orchestrator suite: 12 passed in 0.29s.

These results prove only their represented behaviors. They do not prove every
P0/P1 item in this document. Results should be refreshed before external
submission and recorded with environment, date and exact command.

## CLI and Claude integration coverage

The prompt's [execution interface](../MASTER_PROMPT.md) requires init/run/status,
graph, approval/rejection, resume, metrics and audit commands, plus mock/Claude
provider selection. Repository evidence must be tied to observed command help
and executed runs, not assumed from function names.

| Interface item | Status / boundary |
|---|---|
| `init`, `run`, `status`, `graph` | Entry-point/CLI code exists; execute/record each command and error path before treating it as complete. |
| `approve`, `reject`, `resume` | CLI/engine concepts exist; current-artifact checks and rework/resume behavior require end-to-end evidence. |
| `metrics`, `audit` | CLI/engine output concepts exist; event-derived complete metrics and audit reconstruction are not demonstrated. |
| `--provider mock\|claude` | Provider abstraction/mock/adapter code exists; verify default and fallback behavior in reproducible runs. |
| Genuine Claude CLI adapter | Code is environment-dependent; installation/authentication absence must be a clear classified failure, not a mock success. |
| Captured stdout/stderr/exit/timeout metadata | Partial/not fully demonstrated across all failure classes. |
| Allowed tools/paths and secret-safe prompts/logs | Partial: policy concepts exist; not enough evidence for an audit-grade implementation. |

## Independent-review checklist

The Appendix review prompt should be answered against current evidence for:

1. real stateful DAG versus sequential prompt chaining;
2. genuinely overlapping real-agent or real-task parallel execution;
3. executable policy enforcement rather than Markdown-only controls;
4. enforceable autonomy boundaries and out-of-scope modification rejection;
5. approval binding to immutable/current artifact versions;
6. restart recovery and reconciliation;
7. selective replanning with preserved and invalidated work;
8. retries, rollback/workspace recovery and safe-stop;
9. audit reconstruction;
10. common-engine scenario execution;
11. cache-free `v1-baseline` and real brownfield change;
12. runnable and tested URL shortener; and
13. event-derived metrics.

Any of these is a PASS only with exact code/test/run evidence. The repository's
existing [independent engineering review](principal-engineering-review.md)
should be refreshed against the current tree and test run; stale review claims
must not be copied into this document.

## Prompt acceptance and prioritization

The prompt's P0/P1/P2 organization is used to bound the remainder:

- **P0 application:** Java application, H2/Flyway, core APIs and test matrix,
  baseline no-cache tag, and brownfield caching after that baseline.
- **P0 orchestration:** normalized requirements/ambiguity, DAG/dependencies,
  parallel synchronization, persisted state/output validation, approvals,
  safe-stop/audit, and three P0 scenarios with summaries.
- **P1 hardening:** Claude/other adapter, retry/fallback/rollback,
  lineage/replanning, metrics and recovery.
- **P2:** Scenario D and optional expanded deliverables (for example deeper
  analytics, Docker and extra diagrams).

An item may be classified as:

- **implemented and tested**: code/configuration plus an observed relevant
  test or command;
- **implemented but not fully validated**: meaningful implementation with
  incomplete or insufficient evidence;
- **simulated**: deterministic/mock or offline demonstration;
- **planned but not implemented**: not represented by sufficient repository
  code or an executable result.

## Completion checklist

The repository should not be represented as fully complete until all items
below are demonstrably satisfied:

### P0 application

- [ ] Java application builds and runs in a clean supported environment.
- [ ] H2/Flyway initializes and data persists across restart.
- [ ] Create, custom aliases, redirect, expiration, deactivation and analytics
  work in the complete test matrix.
- [ ] Idempotency, collision, validation, rate-limit and security cases pass.
- [ ] A cache-free baseline is reviewed, committed and tagged `v1-baseline`.
- [ ] Cache invalidation and brownfield regressions pass from that baseline.

### P0 orchestration

- [ ] Requirements normalize and ambiguity is classified.
- [ ] DAG, dependencies, synchronization and real parallel execution are
  demonstrated.
- [ ] State survives restart and stale/invalid states are reconciled safely.
- [ ] Human approvals are enforceable and bound to current artifact versions.
- [ ] Safe-stop and audit reconstruction are demonstrated.
- [ ] Greenfield, brownfield and ambiguous scenarios execute end to end with
  real or clearly adapter-backed work.
- [ ] All scenarios generate engineering summaries.
- [ ] Mock runs are never presented as real agent engineering.

### P1 hardening

- [ ] Claude/other adapter execution and fallback are demonstrated.
- [ ] Retry limits, transient classification and fallback are tested.
- [ ] Rollback/workspace recovery or disposal works and is audited.
- [ ] Cross-stage decision/artifact lineage is preserved and versioned.
- [ ] Impact-aware replanning preserves unaffected work and invalidates stale
  results.
- [ ] Event-derived metrics are maintained and not fabricated.
- [ ] Policy bypass, stale artifact, approval, parallel-conflict and recovery
  tests pass.

### P2/documentation

- [ ] Scenario D runs and enforces file-scope policy.
- [ ] Setup is clean-environment verified.
- [ ] Evaluation mapping, demo and final report are reproducible.
- [ ] Architecture, operations, security, testing, limitations and trade-offs
  cite exact evidence.

## Claim boundary

A final answer or presentation should distinguish:

1. code that exists;
2. code that is tested;
3. behavior observed in a reproducible run;
4. mock/simulated demonstrations;
5. real adapter/agent execution;
6. production readiness.

Only the first should be inferred from repository presence. Only the third,
with exact commands and observed output, supports a validated behavior claim.
