        # Agentic URL Shortener

This repository contains a URL shortener prototype and an agentic SDLC
orchestration prototype. It is not a production-ready system, and the complete
PDF assignment scope is not yet demonstrated.

## Status and evidence

| Area | Status |
|---|---|
| URL shortener | Core API, persistence, redirect caching, and integration tests exist. JDK 21/Maven tests, HTTP/restart smokes, and runtime-vs-committed OpenAPI reconciliation passed locally; clean-checkout and hosted-CI results are still outstanding. |
| Orchestrator | Workflow state, executable task/result contracts, mock execution, audit, approvals, retries, and recovery controls are implemented with 69 focused tests locally. |
| Scenarios | `local-engineering` and `local-brownfield` write real code/docs to isolated run workspaces and execute local tests; `ambiguous-local` safe-stops for a recorded human decision and resumes. They are deterministic/source-defined, not LLM-provider runs. Existing mock workflows remain protocol demonstrations. |
| External providers | Anthropic/OpenAI adapters exist. No external live run is claimed without an observed credentialed execution. |

JDK 21 is the supported Java target. A local Temurin JDK 21/Maven 3 validation
pass is recorded in the evidence index; earlier Java 27 results are not JDK 21
evidence. The default shell path may still resolve to Java 27 without Maven,
and no clean-checkout or hosted-CI pass is claimed. Use
`scripts/setup_java_maven.sh` and `scripts/check_environment.sh` to verify an
active supported toolchain.

- [Setup and observed environment](docs/setup.md)
- [URL shortener API](docs/api.md)
- [System architecture](docs/architecture.md)
- [PDF assignment traceability](docs/pdf-traceability.md)
- [Scenario completion status](docs/scenario-completion.md)
- [Deterministic local scenario guide](docs/local-engineering-scenarios.md)
- [Validation evidence index](docs/evidence-index.md)
- [Limitations](docs/limitations.md)

## Run locally

```bash
scripts/check_environment.sh
mvn -f url-shortener/pom.xml test
PYTHONPATH=orchestrator/src python3 -m pytest -q orchestrator/tests
```

Run the application with `mvn -f url-shortener/pom.xml spring-boot:run`.
The local scenario guide contains commands to run and approve the deterministic
engineering workflows. To run the mock orchestration protocol workflow:

```bash
cd orchestrator
PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider mock
```

Mock output validates orchestration behavior only. See `docs/testing.md` and
`docs/evidence-index.md` for evidence boundaries and observed results.

No test or build should be reported as passed unless its command was executed
and observed. Passing tests prove only the behavior they exercise.

## Project guide

This repository has two prototypes:

1. **URL-shortener application**: Java 21 and Spring Boot, H2/Flyway persistence,
   Caffeine caching, REST APIs and OpenAPI.
2. **Agentic orchestration prototype**: a Python dependency-graph engine with
   persistent state, audit lineage, approvals, retries and provider adapters.

The main implementation paths are:

- [URL controller](url-shortener/src/main/java/com/example/shortener/UrlController.java)
- [URL service](url-shortener/src/main/java/com/example/shortener/UrlService.java)
- [Orchestrator engine](orchestrator/src/sdlc/engine.py)
- [Workflow graph implementation](orchestrator/src/sdlc/graph.py)
- [Workflow definitions](workflows/)
- [Requirements](requirements/)
- [Implementation policies](policies/)
- [Architecture decisions](architecture/decisions/)

### How an orchestrated run works

```text
Workflow YAML
    ↓
Graph validation
    ↓
Entry gate
    ↓
Dependency-ready tasks
    ↓
Provider workspace
    ↓
Artifact/result validation
    ↓
Exit gate
    ↓
Human approval
    ↓
Release readiness
```

Workflow YAML in [workflows/](workflows/) declares task dependencies, autonomy
levels, approval requirements and entry/exit gates. The engine validates the
graph, schedules dependency-ready tasks, records state and audit events, and
prevents downstream tasks from running until their prerequisites complete.

- [greenfield.yaml](workflows/greenfield.yaml) demonstrates the lifecycle for a
  new feature.
- [brownfield.yaml](workflows/brownfield.yaml) demonstrates impact analysis and
  regression changes to an existing system.
- [ambiguous.yaml](workflows/ambiguous.yaml) demonstrates clarification and
  human decision safe-stop behavior.
- [local-engineering.yaml](workflows/local-engineering.yaml) runs a
  source-defined, credential-free implementation in an isolated run workspace.

For a greenfield workflow run:

```bash
cd orchestrator
PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider mock
```

Copy the printed run ID, then inspect and resume it:

```bash
PYTHONPATH=src python3 -m sdlc status --run-id <run-id>
PYTHONPATH=src python3 -m sdlc resume --run-id <run-id>
```

Mock and deterministic providers are demonstrations, not evidence that a real
LLM generated and reviewed repository code. The deterministic local scenario
guide is in [docs/local-engineering-scenarios.md](docs/local-engineering-scenarios.md).

### Current requirements

The repository's current normalized requirements are maintained in
[requirements/normalized-requirements.json](requirements/normalized-requirements.json).
The file is the planning inventory for the implemented and partially
implemented work; it is not an application runtime configuration file.

The scenario-specific source documents are:

- [Greenfield requirements](requirements/greenfield.md): create URLs, custom
  aliases, redirects, expiration/deactivation, analytics and operational APIs.
- [Brownfield requirements](requirements/brownfield.md): Caffeine caching,
  database fallback, cache invalidation and focused regressions.
- [Ambiguous requirements](requirements/ambiguous.md): human-owned analytics
  privacy, identity, geography, retention and access decisions.
- [System design requirements](docs/system-design-requirements.md):
  cross-cutting URL-shortener and orchestration considerations.

The normalized inventory currently contains the following requirement groups:

| IDs | Scenario | Current scope |
|---|---|---|
| `REQ-A-001` to `REQ-A-009` | Greenfield/baseline | URL creation, aliases, redirect status, expiration/deactivation, details, analytics, idempotency/rate limiting, persistence/operations/docs/tests and the cache-free baseline constraint. |
| `REQ-B-001` to `REQ-B-004` | Brownfield | Baseline verification, Caffeine configuration and fallback, stale-entry invalidation and measured, focused regression coverage. |
| `REQ-C-001` | Ambiguous | Safe-stop and human approval before analytics/location implementation; no privacy or compliance choice may be invented. |
| `REQ-O-001` to `REQ-O-005` | Orchestration | Valid DAG scheduling, persistent state/lineage, human approvals, safe-stop/recovery and bounded retry/replan behavior. |
| `REQ-L-001` | Deterministic local exercise | Dependency-free isolated Python shortener behavior used to demonstrate implementation, testing and release evidence without modifying the Spring application. |

Representative requirements include:

- Create links for valid absolute HTTP(S) destinations and reject malformed
  destinations.
- Support custom aliases and collision-resistant generated codes.
- Redirect active, unexpired links with an explicit `301`, `302`, `307`, or
  `308` policy.
- Support expiration and soft deactivation.
- Expose details and implemented analytics surfaces without inventing
  identity, IP, consent or geography behavior.
- Prevent duplicate creation with idempotency keys and apply the documented
  process-local create rate limit.
- Provide persistence, Flyway migrations, health/errors, OpenAPI, tests and
  observed operational evidence.
- Keep the cache-free baseline separate from the working-branch Caffeine
  implementation.
- Preserve database authority and reject stale cache entries after
  deactivation or expiration.
- Require dependency validation, persistent state, audit lineage, approval
  gates, bounded retries and impact-aware replanning in the orchestrator.
- Safe-stop unresolved privacy/compliance decisions until a human decision is
  supplied.

The normalized file also records unresolved decisions `UD-001` through
`UD-011`, assumptions `ASM-001` through `ASM-008`, and risks `RSK-001`
through `RSK-005`. Human-owned decisions include redirect policy, expiration
semantics, alias ownership, activity data, IP/geography handling, consent and
retention, and analytics access.

Executable task and workflow coverage is maintained in
[planning/task-plan.json](planning/task-plan.json), [planning/dependency-graph.yaml](planning/dependency-graph.yaml),
and [workflows/](workflows/). A normalized requirement is not complete merely
because it appears in this JSON: implementation, tests and evidence must match
the documented requirement.

### Adding a new requirement

To add a requirement, use a new stable ID and capture it as an engineering
contract. For example, the following is hypothetical and is not currently
part of the normalized requirements:

```text
REQ-A-010

Title: Custom URL expiration
Description: API callers can specify an expiration time when creating a URL.

Acceptance criteria:
- Accept an optional RFC3339 expiration timestamp.
- Reject timestamps in the past.
- Return 400 for malformed timestamps.
- Return 410 when a redirect is attempted after expiration.
- Preserve existing behavior when expiration is omitted.
```

Before implementation:

1. Add the normalized requirement to
   [requirements/normalized-requirements.json](requirements/normalized-requirements.json).
2. Record unresolved decisions in an ambiguity document, for example
   timezone policy, maximum duration or whether expiration is mutable.
3. Perform brownfield impact analysis across the controller, service,
   entity/repository, migration, cache, API contract and tests.
4. Update [planning/task-plan.json](planning/task-plan.json) with task
   dependencies and explicit output contracts.
5. Add or update the relevant workflow under [workflows/](workflows/).

A task should include dependencies, an owner, an autonomy level, an approval
requirement when appropriate, and a measurable output contract. Example:

```json
{
  "id": "A11-CUSTOM-EXPIRATION",
  "title": "Add optional custom URL expiration",
  "owner": "developer",
  "dependencies": ["A02-POLICY-DECISIONS"],
  "requirements": ["REQ-A-010"],
  "approval_required": true,
  "output_contract": {
    "artifact": "implementation-report",
    "required_fields": [
      "changed_files",
      "migration",
      "validation_behavior",
      "test_results",
      "openapi_changes"
    ],
    "validation": "Past or malformed expiration is rejected and expired links return 410."
  }
}
```

The dependency must already exist in the graph. Downstream work must not start
until all prerequisite tasks complete.

### Implementing a requirement

For a Spring application requirement, follow a small end-to-end sequence:

1. Update the request DTO and validation rules.
2. Update the domain entity and add a Flyway migration if persistence changes.
3. Update `UrlService` and repository operations.
4. Preserve database-authoritative behavior in the redirect path.
5. Ensure cache entries cannot override expiration or deactivation.
6. Update `UrlController`, error responses and OpenAPI.
7. Add unit and integration coverage.
8. Update API, architecture, security and testing documentation.
9. Record commands, observed results, risks and limitations.
10. Obtain the required human approval before release.

Keep code changes reviewable: add tests for the behavior introduced by the
requirement, rather than changing every layer in a single unreviewed batch.

### Testing a change

Run the smallest relevant suite first:

```bash
mvn -B -f url-shortener/pom.xml test
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src \
  python3 -m pytest -p no:cacheprovider -q orchestrator/tests
```

For application contract validation, run:

```bash
bash scripts/http_smoke.sh
bash scripts/restart_contract_smoke.sh
python3 scripts/reconcile_contract.py
```

Additional guidance is in [docs/testing.md](docs/testing.md). Only report a
result as passed after executing the command and observing the result.

### Approvals and evidence

An approval should be explicit and rationale-backed:

```bash
PYTHONPATH=src python3 -m sdlc approve \
  --run-id <run-id> \
  --task-id HUMAN_APPROVAL \
  --rationale "Reviewed implementation, tests and security evidence"

PYTHONPATH=src python3 -m sdlc resume --run-id <run-id>

PYTHONPATH=src python3 -m sdlc release-approve \
  --run-id <run-id> \
  --rationale "Approved current artifact bindings and validation evidence"
```

Run artifacts under [runs/](runs/) include `state.json`, `audit.jsonl`,
task workspaces and optional release manifests. Approval in this repository
uses the local POSIX UID and is not an enterprise SSO or role-based reviewer
system.

Before handoff, reconcile your changes with:

- [PDF traceability](docs/pdf-traceability.md)
- [Scenario completion](docs/scenario-completion.md)
- [Repository closure status](docs/repository-closure-pass.md)
- [Limitations](docs/limitations.md)

Do not describe mock, fixture-based, deterministic-local or dirty-worktree
results as live-provider, independent-review or clean-checkout evidence.
