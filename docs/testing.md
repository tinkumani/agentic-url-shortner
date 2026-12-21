# Testing

Run application tests:

```bash
./mvnw test
```

Run orchestrator tests:

```bash
cd orchestrator
PYTHONPATH=src python3 -m pytest -q
```

Only observed command results are reported. The baseline application integration suite covers creation, unsafe schemes and cache invalidation where executed. The orchestrator suite covers DAG validation, transitions, persistent execution/audit, approval version checks, restart recovery, and executable policy checks.

## Repository-local contract smokes

- `scripts/scenario_smoke.sh` runs all repository workflows with the mock provider and verifies the audit hash chain plus mock-only claim labeling. Mock output is orchestration demonstration evidence, not real agent engineering.
- `scripts/restart_contract_smoke.sh` starts the application against a dedicated file H2 database, creates a URL, restarts the process against the same database, and verifies details and redirect persistence. The script is repository-local evidence and should be reported separately from JDK 21 clean-machine validation.
- `scripts/check_environment.sh` is a fail-closed supported-environment gate. Absence of JDK 21 is an environment limitation, not a passing JDK 21 result.

## P0 application matrix (repository-local)

| Area | Repository check | Evidence boundary |
|---|---|---|
| Create/details/custom alias | Maven integration tests; `scripts/http_smoke.sh` | Java 27/local smoke, not JDK 21 clean proof |
| Collision/idempotency | Maven tests; `scripts/http_smoke.sh` | Injected/local behavior; no external independent run |
| Redirect/unknown/deactivated | Maven tests; `scripts/http_smoke.sh` | Local HTTP/runtime evidence only |
| Expiration/analytics | Maven tests and application code | Full P0/live matrix remains to be demonstrated |
| Health/logging/security/correlation | Actuator configuration and repository checks | Live logging/correlation/security proof is incomplete |
| Controller/OpenAPI routes | `scripts/reconcile_contract.py` | Repository-only route reconciliation passed; runtime API was not compared |

This matrix is descriptive, not a completion claim.
