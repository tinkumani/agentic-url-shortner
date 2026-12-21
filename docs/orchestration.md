# Orchestration

The orchestrator is a Python/DAG engine that persists JSON state, schedules dependency-ready tasks, executes eligible work in a thread pool, and appends JSONL audit events. Workflow YAML validation rejects malformed task IDs/dependencies, missing references, cycles, malformed input-artifact declarations, and inputs that do not name an upstream task. When entry or exit gates are declared, every root task must be covered by an entry gate and every terminal task by an exit gate, preventing disconnected work from being silently ignored. State transitions are defined in code.

The mock provider enables deterministic offline demonstrations. The Claude adapter invokes the CLI; if unavailable or unauthenticated it fails clearly rather than representing the run as Claude execution. Provider names are recorded in task results; local HTTP response-fixture tests are simulated protocol tests, not external live runs.

The separate `local-engineering` provider is deterministic and source-defined,
not an LLM or external provider. It writes declared files only within the
per-attempt workspace, stages content from hash-verified upstream artifacts,
and can execute Python `unittest` discovery with a timeout and credential-free
environment. Workspace output paths must match each task's
`workspace_write_paths`; returned file content becomes hash-addressed run
artifacts. Audit input-binding events contain artifact IDs/hashes, not file
contents. The provider does not edit the repository's Java application and is
not a security sandbox for arbitrary untrusted test code.

Provider fallback must be explicitly configured through the engine API; it is
never automatically substituted with mock. Mixed runs are labeled accordingly.
Resume uses the original configured provider. Replanning supersedes approvals for
invalidated tasks and requests fresh approval against fresh artifact bindings.
Approval attribution is derived from the POSIX effective UID and local account;
the CLI does not accept a caller-selected actor name. This is local account
attribution only, not SSO, reviewer-role authorization, or an independent
human-approval service. Approval, rejection and request-changes decisions require
a rationale; request and decision timestamps and measured wait duration are
persisted in both run state and audit events.

After all tasks and exit gates complete, `release-approve` can write a
versioned, create-only release manifest. It requires a non-empty rationale,
current human approvals for approval-gated tasks, intact non-stale artifacts,
and valid/complete audit evidence. The manifest binds artifact hashes, policy
decision events, approvals, the audit-chain head and the observed Git commit
and worktree cleanliness. Replanning marks prior release approvals superseded
without changing the historical manifest; a new release requires a completed
rerun and fresh approval. Example:

```bash
(cd orchestrator && PYTHONPATH=src python3 -m sdlc release-approve \
  --run-id <run-id> --rationale "Reviewed current artifacts and validation")
```

For `local-engineering` runs, the manifest records successful declared test
commands, output hashes, and the artifact hash containing their transcripts;
other workflows report tests as unattested unless they provide equivalent
evidence. Local test definitions are source-defined and not independently
reviewed. Task completion is not proof of production readiness. Create-only
filesystem permissions and local UID
attribution are not a tamper-proof store, SSO, or independent reviewer control.

Metrics are derived from audit events. Task success is completed events divided
by completed plus failed events (attempt events, not distinct tasks); the
denominator is exported. Task duration and approval wait report sample count,
mean and median. MTTR measures retry-to-next-completion, not operational
incident duration; an unrecovered retry is excluded.

This prototype is not production orchestration: it has limited durable
transaction isolation. Tasks use separate per-attempt workspaces; failed or
timed-out workspaces are checked and removed after the provider returns, so a failed
parallel task does not restore over a successful sibling. This is not a
security sandbox for arbitrary Python providers, and a timed-out provider
thread is not forcibly stopped: execution waits for it to return. Cancellation
safe-stops running tasks, rejects their late results and removes their isolated
workspaces after they return; it does not forcibly kill arbitrary in-process
provider work. Mock workflow tasks do not perform engineering operations.
