# Limitations and Implementation Status

Status vocabulary:

- **Implemented and tested**: code exists and an executed test or command proves it.
- **Implemented but not fully validated**: code exists but validation is incomplete.
- **Simulated**: behavior is an offline demonstration, not a real external integration.
- **Planned**: not implemented.

## Current repository status

| Area | Status | Evidence and limitation |
|---|---|---|
| URL shortener application | Implemented but not fully validated | Spring Boot baseline exists and 15 Java tests across four test classes pass in the 2026-12-20 working tree based on commit `b40ec25eca73`; broader reliability and independent clean-environment validation remain incomplete. |
| Baseline H2/Flyway | Implemented but not fully validated | Flyway/H2 startup and tests pass; restart and database-failure tests are incomplete. |
| Core URL APIs | Implemented but not fully validated | Create, retrieve, redirect and deactivate endpoints exist; redirect test and full analytics are incomplete. |
| Orchestrator | Implemented but not fully validated | DAG validation, persistent state, mock execution, thread-pool scheduling and audit exist; approval/recovery controls are partial. |
| Agent definitions and policies | Planned | Detailed prompt exists; enforceable agent/policy definitions are incomplete. |
| Scenarios A-C | Partial | Executable workflows exist; Scenario A runs through mock tasks, while A/B/C do not yet represent full engineering execution. |
| Documentation suite | Partial | Core audit docs exist; architecture, setup and governance docs remain incomplete. |
| Evaluation matrix | Partial | Coverage matrix exists, but it is not a passing implementation evidence matrix. |
| Baseline tag | Planned | Implementation should be committed and tagged only after baseline review. |
| Caching | Implemented but not fully validated | Caffeine is process-local, on the working branch, and cache invalidation/deactivation coverage is added; baseline tag remains cache-free, pending full validation. |
| Analytics and rate limiting | Implemented but not fully validated | Redirect click events/daily aggregate reads and creation rate limiting exist; broader limit/reconciliation edge-case tests remain. |
| Retry and selective replanning | Implemented but not fully validated | Retry-state handling, provider fallback, recorded rollback, and selective invalidation exist with tests; exponential jitter/backoff tuning and real workspace snapshot recovery remain incomplete. |
| Agent definitions and policies | Implemented but not fully validated | Markdown contracts and YAML policies exist; executable policy enforcement remains narrower than the prompt. |
| Improvement workflow | Implemented but not fully validated | `workflows/improvement.yaml` exists; production-file policy for Scenario D is not fully demonstrated. |
| Dynamic replanning/retries/rollback | Implemented but not fully validated | Selective invalidation, bounded retries, provider fallback and recorded rollback execute; real workspace snapshot/restore and more advanced impact-aware replanning remain incomplete. |
| Live provider integration | Adapter implemented; external execution unverified | Anthropic and OpenAI HTTP adapters plus local HTTP protocol tests exist. No Claude executable/API credentials are installed in the observed environment, so external live-provider runs and real three-scenario engineering outcomes remain unclaimed. |
| Supported clean environment | Documented; JDK 21 unavailable in observed environment | JDK 21/Python environment check and HTTP smoke scripts exist. The observed machine has JDK 27/JDK 17, not JDK 21, so clean-JDK-21 evidence remains outstanding. |

## Known environment limitations

- Maven was initially unavailable; a Maven Wrapper is now included and verified.
- Java 27 was used to validate code targeting Java 21.
- Docker was not found in the inspected environment.
- Python 3.13 was used; the target prompt specifies Python 3.11+.

## Not production-ready

The repository is not a production-ready prototype and should not be presented as one.
