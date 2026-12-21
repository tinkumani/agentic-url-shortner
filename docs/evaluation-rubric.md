# Evaluation Rubric Mapping

This table distinguishes executable evidence from remaining prompt scope. "Partial" means code exists but full assignment behavior or real engineering execution is not proven.

## Priority scope

| Tier | Position |
|---|---|
| P0 | Minimum viable assignment scope. Core application, orchestration, P0 scenarios and deliverables are represented, but not all P0 acceptance evidence is complete. |
| P1 | Hardening scope. Retry/recovery/replanning/metrics concepts have partial implementation or tests; complete behavior is not established. |
| P2 | Optional expansion scope. Scenario D and extra deliverables are partial or not demonstrated and are not used to infer P0/P1 completion. |

| Criterion | Status | Repository evidence |
|---|---|---|
| Runnable URL shortener | Partial | Maven module, Flyway/H2, REST and integration tests; analytics/rate limiting incomplete in breadth |
| Architecture overview | Partial | `architecture.md`, `orchestration.md`, `governance.md`, `tradeoffs.md` |
| Greenfield scenario | Partial | Deterministic local workflow writes a Python domain component, docs and tests to an isolated run workspace and executes five tests; source is workflow-defined, not LLM-generated or the Java application |
| Brownfield scenario | Partial | Deterministic local workflow runs a baseline, impact analysis, approved host-aggregation enhancement, and three regression tests in an isolated artifact; repository Java cache change remains separate |
| Ambiguous scenario | Partial | Local workflow safe-stops, records `track_referrer=no`, resumes implementation and runs a test; reviewer is the local OS account, not an independent/SSO identity |
| DAG validation | Implemented and tested | `graph.py` and orchestrator tests |
| Parallel scheduling | Implemented and tested | ThreadPoolExecutor; wall-clock overlap test not complete |
| Persistent state/restart | Implemented and tested | Atomic JSON writes and restart test |
| Approvals | Partial | Version checks and stale approval test; immutable artifact hashes incomplete |
| Policies | Partial | Executable command/autonomy/file checks; policy breadth incomplete |
| Replanning | Implemented but not fully validated | `replan()` dependent invalidation test |
| Retries | Partial | retry state handling and limits incomplete around real transient classification/backoff |
| Rollback/safe-stop | Partial | Safe-stop and state entries; real workspace rollback incomplete |
| Audit/metrics | Partial | JSONL audit, summary and basic event metrics; full durations/approval wait/MTTR incomplete |
| Setup/testing/trade-offs/limitations | Implemented | Setup, testing, trade-off and limitations documents |
