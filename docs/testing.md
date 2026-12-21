# Testing

Run application tests:

```bash
mvn -f url-shortener/pom.xml test
```

Run orchestrator tests:

```bash
cd orchestrator
PYTHONPATH=src python3 -m pytest -q
```

Only observed command results are reported. The Java suite now includes
analytics distribution and expiry checks, create-rate-limit boundaries, and a
restart smoke that verifies click-count persistence. Provider cache failure
fallback is covered separately. A local Temurin JDK 21.0.13.1/Maven 3.9.11
pass ran all 17 Maven tests; JDK 21 HTTP and file-H2 restart smokes also passed.
This evidence is recorded in `docs/evidence-index.md`, but is not a
clean-checkout or hosted-CI result.

The orchestrator tests include caller-supplied approval-identity rejection,
active cancellation, per-task workspace discard, bounded retry backoff,
provider failures, audit reconstruction, and metrics. Local HTTP fixture tests
are simulated provider-protocol evidence, not external live-provider evidence.

## Repository-local contract smokes

- Cache consistency tests cover database-side deactivation and expiration after a cache hit,
  deactivation through a separate service instance, changed destinations, cache read/write
  failures, database-read failure and configured TTL/size behavior. The tests use one local
  Spring/H2 environment, not independently deployed application processes.
- `scripts/scenario_smoke.sh` runs all repository workflows with the mock provider and verifies the audit hash chain plus mock-only claim labeling. Mock output is orchestration demonstration evidence, not real agent engineering.
- `workflows/local-engineering.yaml` and `workflows/local-brownfield.yaml` use the deterministic local engineering provider to write source-defined artifacts into per-task run workspaces and execute Python `unittest` suites. `workflows/ambiguous-local.yaml` safe-stops before implementation, then applies the exact human choice on resume. These are real local file/test executions, not LLM-generated or external live-provider runs; see `docs/local-engineering-scenarios.md`.
- `scripts/restart_contract_smoke.sh` starts the application against a dedicated file H2 database, creates a URL, restarts the process against the same database, and verifies details and redirect persistence. The script is repository-local evidence and should be reported separately from JDK 21 clean-machine validation.
- `scripts/check_environment.sh` is a fail-closed supported-environment gate. It passed with the recorded JDK 21/Maven artifacts; the default shell environment can still resolve Java 27 without Maven.
- `.github/workflows/ci.yml` runs on pushes, pull requests, and manual
  `workflow_dispatch`. It provisions Temurin JDK 21, Maven 3, and Python 3.11,
  then runs Java tests, both H2 HTTP smokes, repository OpenAPI reconciliation,
  Python tests, and all four mock scenario protocol smokes. Manual dispatch is
  a credential-free replay of the deterministic mock/fixture gates, not a live
  provider run. Test reports, command logs, and the reconciliation JSON are
  uploaded even when a gate fails. A workflow file is not evidence that CI has
  run successfully; no successful JDK 21 CI run is recorded yet.

## P0 application matrix (repository-local)

| Area | Repository check | Evidence boundary |
|---|---|---|
| Create/details/custom alias | Maven integration tests; `scripts/http_smoke.sh` | JDK 21 local run evidence; not clean-checkout or hosted-CI proof |
| Collision/idempotency | Maven tests; `scripts/http_smoke.sh` | Injected/local behavior; no external independent run |
| Redirect/unknown/deactivated | Maven tests; `scripts/http_smoke.sh` | Local HTTP/runtime evidence only |
| Expiration/analytics | Maven tests and application code | Full P0/live matrix remains to be demonstrated |
| Health/logging/security/correlation | Actuator configuration and repository checks | Live logging/correlation/security proof is incomplete |
| Controller/OpenAPI routes | `scripts/reconcile_contract.py` | Repository-only route reconciliation passed; runtime API was not compared |

This matrix is descriptive, not a completion claim.
