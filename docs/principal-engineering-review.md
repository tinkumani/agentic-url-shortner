# Principal Engineering Review

## Scope

This review distinguishes repository behavior from externally unavailable
evidence. It must not be read as a live-provider or JDK 21 compliance claim.

Current repository evidence includes:

- Maven application tests and Java 27 HTTP/restart smoke scripts.
- Python orchestrator tests covering DAG/state behavior, gates, lineage/replan,
  approval/rework, timeout/cancel/rollback concepts, policy checks, audit, and
  provider protocol adapters.
- Mock scenario smokes. These are orchestration demonstrations, not real
  engineering or live-provider runs.

## Status reconciliation

| Area | Status | Evidence / boundary |
|---|---|---|
| Lifecycle gates | Repository implementation; needs full lifecycle evidence | Gate tasks block downstream work and passage is audited. |
| Lineage/replan | Repository implementation | Immutable binding records and dependent invalidation are tested locally. |
| Approvals/rework | Repository implementation | CLI/API methods cover approve/reject/request-changes/rework; human actors are harness inputs. |
| Timeout/cancellation/workspace | Repository partial implementation | Timeout/cancel and snapshot/restore hooks exist; provider threads and OS isolation are not a production isolation boundary. |
| Audit | Repository partial implementation | Hash-chain, sequence, timestamp/correlation, redaction and completeness reporting exist; external independent reconstruction remains. |
| Policy boundaries | Repository partial implementation | Command, file, workspace and network declarations are checked. Claude subprocesses can use OS wrapping; HTTP providers are in-process and not OS-sandboxed. |
| Metrics | Repository reconciled | Event formulas and fixtures are documented and tested; real-run and recovery semantics remain environment-dependent. |
| Scenarios | Mock/protocol only | External real-provider/real-SDLC evidence is not available. |
| Application contract | Java 27 local smoke/restart evidence | JDK 21 and clean-machine proof are unavailable. |

Primary repository links: [PDF traceability matrix](pdf-traceability.md),
[evidence index](evidence-index.md), [limitations](limitations.md), and
[testing](testing.md). The named PDF is not committed in this checkout, so
this review does not assert independent PDF-page verification.

## Open limitations

- Live Anthropic/OpenAI/Claude execution requires external credentials or CLI access.
- JDK 21 clean build/start/restart evidence requires JDK 21.
- Claude subprocesses have repository OS wrapping where supported; HTTP providers are in-process and not OS-sandboxed.
- Real-provider scenario artifacts and independent real-SDLC validation are unavailable.
- Audit append-control and full end-to-end reconstruction remain to be established
  independently.

## Claim hygiene

Mock, local protocol/stub, local HTTP smoke and live-provider evidence are separate.
The maintained [PDF traceability matrix](pdf-traceability.md) should be updated
with the exact commit, environment, command and artifact for each claim.
