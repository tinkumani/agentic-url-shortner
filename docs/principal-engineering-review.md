# Principal Engineering Review

## Scope

This review distinguishes repository behavior from externally unavailable
evidence. It must not be read as a live-provider or JDK 21 compliance claim.

Current repository evidence includes:

- 17 Maven application tests and JDK 21 HTTP/restart smokes from a local
  Temurin 21/Maven 3 run; no clean-checkout or hosted-CI result is claimed.
- Python orchestrator tests covering DAG/state behavior, gates, lineage/replan,
  approval/rework, timeout/cancel/rollback concepts, policy checks, audit, and
  provider protocol adapters.
- Mock scenario smokes, plus deterministic local engineering scenarios that
  create source/test/documentation artifacts, run local tests, and record
  approval/resume evidence. These are not LLM-generated or live-provider runs.

## Status reconciliation

| Area | Status | Evidence / boundary |
|---|---|---|
| Lifecycle gates | Repository implementation; needs full lifecycle evidence | Gate tasks block downstream work and passage is audited. |
| Lineage/replan | Repository implementation | Immutable binding records and dependent invalidation are tested locally. |
| Approvals/rework | Repository implementation | CLI/API methods cover approve/reject/request-changes/rework; approval attribution uses local POSIX UID and does not provide SSO/RBAC or a separately authenticated reviewer. |
| Timeout/cancellation/workspace | Repository partial implementation | Timeout/cancel and snapshot/restore hooks exist; provider threads and OS isolation are not a production isolation boundary. |
| Audit | Repository partial implementation | Hash-chain, sequence, timestamp/correlation, redaction and completeness reporting exist; external independent reconstruction remains. |
| Policy boundaries | Repository partial implementation | Command, file, workspace and network declarations are checked. Claude subprocesses can use OS wrapping; HTTP providers are in-process and not OS-sandboxed. |
| Metrics | Repository reconciled | Event formulas and fixtures are documented and tested; real-run and recovery semantics remain environment-dependent. |
| Scenarios | Deterministic local execution plus mock/protocol | Source-defined artifacts and local test commands execute, but no external real-provider/LLM run is available. |
| Application contract | JDK 21 local smoke/restart evidence | Clean-checkout and hosted-CI proof remain outstanding. |

Primary repository links: [PDF traceability matrix](pdf-traceability.md),
[evidence index](evidence-index.md), [limitations](limitations.md), and
[testing](testing.md). The assessment PDF was read locally and is not committed
in this checkout; its exact traceability is summarized in the maintained matrix.

## Open limitations

- Live Anthropic/OpenAI/Claude execution requires external credentials or CLI access.
- A JDK 21 local build/start/restart pass exists; clean-checkout and hosted-CI
  evidence remain unavailable.
- Claude subprocesses have repository OS wrapping where supported; HTTP providers are in-process and not OS-sandboxed.
- External live-provider scenario artifacts and independent real-SDLC validation are unavailable.
- Audit append-control and full end-to-end reconstruction remain to be established
  independently.

## Claim hygiene

Mock, local protocol/stub, local HTTP smoke and live-provider evidence are separate.
The maintained [PDF traceability matrix](pdf-traceability.md) should be updated
with the exact commit, environment, command and artifact for each claim.
