# Limitations and Implementation Status

Status vocabulary:

- **Implemented and tested**: code exists and an executed test or command proves it.
- **Implemented but not fully validated**: code exists but validation is incomplete.
- **Simulated**: behavior is an offline demonstration, not a real external integration.
- **Planned**: not implemented.

## Current repository status

| Area | Status | Evidence and limitation |
|---|---|---|
| URL shortener application | Implemented and locally validated | A local Temurin JDK 21.0.13.1/Maven 3.9.11 pass recorded 17 Java tests; local HTTP, file-H2 restart, and runtime-vs-committed OpenAPI checks passed. Broader failure injection and independent clean-checkout validation remain incomplete. |
| Baseline H2/Flyway | Implemented but not fully validated | Flyway/H2 startup and tests pass; the local restart contract smoke passed; database-failure coverage remains incomplete. |
| Core URL APIs | Implemented but not fully validated | Create, retrieve, redirect and deactivate endpoints exist; redirect test and full analytics are incomplete. |
| Orchestrator | Implemented but not fully validated | DAG validation, executable agent/result contracts, persistent state, mock execution, thread-pool scheduling and audit exist; approval identity is bound to the local POSIX UID, but production SSO/RBAC and independent reviewer authentication are absent. |
| Agent definitions and policies | Planned | Detailed prompt exists; enforceable agent/policy definitions are incomplete. |
| Scenarios A-C | Partial | New deterministic local workflows create and test isolated code artifacts, including a brownfield baseline/change and ambiguous decision/resume. These do not modify the repository Java service or use an LLM; the original workflows remain mock-only. |
| Documentation suite | Partial | Core audit docs exist; architecture, setup and governance docs remain incomplete. |
| Evaluation matrix | Partial | Coverage matrix exists, but it is not a passing implementation evidence matrix. |
| Baseline tag | Implemented but not fully validated | `v1-baseline` exists and passed the local brownfield precondition check; independent clean-clone verification remains outstanding. |
| Caching | Implemented but not fully validated | Caffeine is process-local. Hits revalidate state against the database, including changes made outside the local cache; independently deployed instances, in-flight request races and scale remain unverified. Database unavailability fails closed rather than serving an unvalidated cached link. |
| Analytics and rate limiting | Implemented but not fully validated | Redirect click events/daily aggregate reads and creation rate limiting exist; broader limit/reconciliation edge-case tests remain. |
| Retry and selective replanning | Implemented but not fully validated | Retry-state handling, provider fallback, bounded exponential backoff, recorded rollback, and selective invalidation exist with tests; real workspace snapshot recovery remains incomplete. |
| Agent definitions and policies | Implemented but not fully validated | Markdown contracts and YAML policies exist; executable policy enforcement remains narrower than the prompt. |
| Improvement workflow | Implemented but not fully validated | `workflows/improvement.yaml` exists; production-file policy for Scenario D is not fully demonstrated. |
| Dynamic replanning/retries/rollback | Implemented but not fully validated | Selective invalidation, bounded retries, provider fallback and verified per-attempt workspace deletion execute; arbitrary in-process providers cannot be force-killed and no durable source-tree snapshot/restore exists. |
| Live provider integration | Adapter implemented; external execution unverified | Anthropic and OpenAI HTTP adapters plus replayable local response fixtures exist. The fixture tests are simulated protocol evidence. No external credentialed provider run or real three-scenario engineering outcome is claimed. |
| Supported clean environment | JDK 21 locally validated; clean checkout/hosted CI outstanding | A recorded local JDK 21/Maven pass exists. The default shell may still resolve Java 27 without Maven, and no clean-checkout or hosted-CI result is claimed. |

## Known environment limitations

- The default shell environment may not find Maven or JDK 21; use the verified local toolchain artifacts or install a supported toolchain before rerunning Java tests.
- Earlier Java 27 results do not substitute for the separately recorded JDK 21 pass.
- Docker was not found in the inspected environment.
- Python 3.13 was used; the target prompt specifies Python 3.11+.
- Approval attribution uses the POSIX effective UID and local account name. This is not a substitute for enterprise identity, role-based authorization, or a separately authenticated human approval service.
- Cancellation prevents late provider outputs from being accepted and deletes the isolated attempt workspace after provider completion; it does not forcibly terminate arbitrary in-process provider code.

## Not production-ready

The repository is not a production-ready prototype and should not be presented as one.
