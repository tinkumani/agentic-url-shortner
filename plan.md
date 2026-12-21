# One-pass plan for complete PDF coverage

**Status:** execution plan, not a completion claim.

**Goal:** deliver and independently demonstrate every requirement in the
three-page assignment, with no critical gap hidden by mock results, unchecked
boxes, or documentation alone.

The PDF does not publish numerical weights. No plan can guarantee a human
evaluator's 100/100 score; the objective is complete, defensible coverage and
an honest independent assessment. Treat the PDF as the source of truth;
additional implementation hardening below supports it but is not itself a
stated PDF requirement.

## What one pass means

Run the workstreams below as one coordinated implementation effort, not a
succession of isolated, low-impact improvements. Finish the full dependency
chain before handing the result to an independent evaluator. Fix any failures
found during the same execution and rerun the affected gates. Do not stop
after a documentation pass, a small test increase, or a successful mock run.
External decisions or missing capabilities are blockers, not permission to
invent evidence; record them and complete the remaining independent work.

### Starting facts and constraints

- The working tree is shared and heavily modified. Preserve all existing
  tracked and untracked work; do not reset, clean, delete, overwrite unrelated
  files, commit, create/move tags, or mutate shared services without explicit
  authorization. Treat `plan.md` and `todo.md` as records, not proof.
- The existing JDK 21/Maven evidence reports 17 Java tests plus HTTP and
  restart smokes on a dirty worktree. The latest local Python report is 66
  passing tests. Re-run on the final candidate; do not assume those historical
  counts still apply.
- Current local-engineering scenarios execute source-defined files and tests
  in workspaces. They are useful deterministic regression evidence, **not**
  autonomous agent-generated engineering, an independent review, or a
  brownfield change to the Java application.
- Existing local approval attribution, create-only manifests, and hash chains
  are prototype controls, not independent identity, immutable storage, or a
  guarantee against an owner rewriting all evidence.
- The PDF calls for agentic execution and human oversight, but does not mandate
  an external model vendor, a particular URL API, hosted CI, or a numerical
  rubric. Do not make optional infrastructure a substitute for demonstrating
  the required behavior.
- Do not transmit the PDF, repository contents, credentials, or other sensitive
  information to third-party services. Use an authorized local agent/model
  where available. Never impersonate a human reviewer or label a scripted
  decision as a human decision.

## Execution contract and ownership

1. Assign an implementation lead with authority to finish **all** workstreams,
   integrate their changes, and run the complete verification matrix.
   Independent work may run in parallel only on non-overlapping files or
   explicitly coordinated interfaces; the lead owns integration.
2. Before edits, inventory the dirty tree, relevant untracked sources, current
   toolchain, and available local agent runtime. Record a candidate source
   manifest including hashes for tracked and required untracked source files.
   Exclude secrets, transient caches, generated build outputs, and run data
   unless they are deliberate evidence. Never capture secret values.
3. Use an isolated, explicitly scoped candidate workspace and run directory.
   Copy the **actual current candidate**, including required untracked files,
   without overwriting the user's workspace or using `git clean/reset`.
   Compare its manifest to the source candidate. A clean checkout of `HEAD`
   alone is not equivalent to this dirty candidate. Separately test a true
   clean checkout only after an authorized commit makes the candidate
   reproducible; otherwise mark that gate blocked.
4. Derive acceptance checks from the PDF itself. Record requirement ID,
   acceptance behavior, implementation, automated test, scenario/run evidence,
   status, and limitation in `docs/pdf-traceability.md`. A requirement becomes
   complete only when its required behavior is observed; an explicit
   limitation is a documented gap, not a passing result.
5. At the end, give an independent read-only evaluator the original PDF and
   candidate/evidence, not a suggested score. If the evaluator finds a
   substantive gap, fix it and re-run affected checks and assessment. Do not
   trade away correctness or call the work finished merely because the score
   rose.

## Workstream A: real agent execution and end-to-end scenarios

This is the highest-impact gap and the critical path. Build on existing
`orchestrator/src/sdlc/providers.py`, `engine.py`, workflow definitions and
scenario documentation; do not mistake the existing `local_files` templates
for an autonomous agent.

### A1. Executable agent contract

- Implement a provider-neutral, versioned task contract with role, goal,
  bounded context, allowed inputs, declared outputs, acceptance criteria,
  allowed actions, resource limits, and structured result/error. Validate
  requests and results before scheduling or accepting outputs.
- Connect an available authorized local agent runtime that can reason over the
  task, inspect its scoped inputs, and produce or change real files. Preserve
  the actual task inputs, agent responses, proposed patch, commands, results,
  and artifact hashes, redacting sensitive data. Clearly identify the runtime,
  model or agent version, execution type, and any human intervention.
- Run each task in a separate candidate workspace with explicit read/write
  scope. Validate the actual resulting diff against allowed paths, including
  symlinks, traversal, renames, and unexpected files; reject violations before
  artifacts become accepted. Run only allowlisted, bounded commands with
  timeouts and captured exit status. Fail closed if the promised isolation or
  command boundary cannot be enforced on the host. A subprocess or an
  allowlist alone is not a security sandbox.
- Run tests and validators independently of the agent's success message.
  Keep deterministic `mock` and `local-engineering` providers as explicitly
  labeled regression fixtures; never silently fall back to them to satisfy
  real-agent evidence.

**A1 acceptance:** a non-template agent task produces an inspectable change,
independent tests execute against that change, a forbidden path/command is
rejected, and a failed validator prevents downstream completion. If no
authorized local agent runtime is available, mark real-agent scenarios blocked
and still finish all other work; never fabricate the run.

### A2. Three complete, reviewable scenarios

Each scenario must retain its input, normalized requirements and ambiguity,
task DAG, architecture/impact decisions, actual agent work, reviewed diff,
tests, gate/approval decisions, audit, metrics and final summary. Every
artifact must be tied to the same candidate and run, with reproducible commands.

1. **Greenfield:** starting with a bounded URL-shortener requirement and no
   implementation in the isolated scenario workspace, agents produce the
   requirements, architecture, implementation, tests and docs. Run the
   service and exercise create, lookup/redirect, analytics and failures through
   its API. Show parallel implementation/test or documentation paths and a
   synchronization gate. Obtain an actual human review at the high-impact
   release gate; do not auto-approve.
2. **Brownfield:** use the real Java service or a verifiable cache-free
   historical baseline, not a small replacement Python demo. Capture its
   source hash and baseline tests, produce impact analysis covering modules,
   API, data flow, tests and operations, then implement an approved bounded
   enhancement (for example redirect caching if absent in that baseline).
   Show before/after behavior, unchanged contract and regression tests, then
   change an upstream input and prove that only affected work and approvals
   are invalidated. Do not modify the existing baseline tag without approval.
3. **Ambiguous:** introduce a genuine decision that changes implementation
   (for example analytics privacy). Demonstrate a stop **before** affected
   code or release, capture the decision and rationale from an actual human,
   bind it to the relevant inputs, resume, and test that the implementation
   reflects the choice. Show that the alternate input, rejection or stale
   approval cannot silently pass. If a human is unavailable, retain the
   blocked state and mark the human-decision proof incomplete.

**A2 acceptance:** all three are reproducible from documented inputs and
identify actual vs. simulated work. Each produces a real reviewable artifact,
an independently executed validation, a decision trail, and a final summary.
No live-provider, separate-reviewer, clean-checkout, or production claim is
made without corresponding observed evidence.

## Workstream B: complete stateful orchestration and recovery

1. Define and enforce graph schema, dependency ordering, entry/exit conditions,
   artifact input bindings, and state transitions for pending, ready, running,
   validating, completed, failed, retrying, approval-required, blocked,
   rolled-back and safe-stop. A dependent task cannot start from a missing,
   failed, invalid, stale or unapproved input.
2. Implement actual parallel execution with a join. Test overlap using barriers
   and prove the join waits for every required predecessor; a sleep-only timing
   assertion is insufficient.
3. Make persisted state and audit updates crash-recoverable. Use atomic,
   durable writes and explicit reconciliation of interrupted work; after
   process termination, resume without duplicating accepted side effects.
   Inject crashes at state/artifact/audit boundaries and verify deterministic
   recovery and no fabricated completed task.
4. Implement bounded retry/backoff, explicit non-mock fallback, timeout,
   cancellation, workspace rollback and safe-stop. If a provider runs in a
   subprocess, terminate and reap the scoped process tree on cancellation or
   timeout. Do not claim forced cancellation of arbitrary in-process threads.
   Test late output, malformed output, permanent failure, denied action,
   cleanup, fallback provenance and retry exhaustion.
5. Replan from changed artifact hashes, retain verified unaffected outputs,
   invalidate affected descendants, re-evaluate gates and policy, and require
   fresh approvals for changed inputs. Test the changed and unaffected branches
   and the old approval's rejection after restart.

**B acceptance:** automated focused tests prove each behavior, including
crash/restart, parallel join, rollback and selective replan. The real scenario
runs exercise the cross-stage path rather than merely declaring it in YAML.

## Workstream C: governance, traceability and metrics

1. Define an audit schema with monotonically ordered events, timestamp,
   run/task/attempt, actor, input/output hashes, policy result, gate/decision,
   reason, and provider/execution type. Record lifecycle, artifact, approval,
   policy, replan, retry, fallback, rollback, cancellation and safe-stop
   transitions. Redact secrets and sensitive content at every output boundary.
2. Bind approvals to exact artifact versions and source snapshot. Require an
   actual authorized reviewer and rationale for impactful changes and release;
   reject executor self-approval where independent identities are available.
   Record request/decision timestamps and measured wait. Local UID attribution
   is acceptable only as a transparently limited local prototype, not proof of
   independent identity or enterprise authorization.
3. Record an evidence manifest containing candidate source hashes, environment,
   commands, test exit codes and output hashes, artifacts, policy results,
   approvals, limitations and the audit-chain head. Make release conditional
   on verified current evidence, not merely a self-reported task success.
   Verify integrity and completeness independently; test altered/missing events,
   artifacts, stale approvals and test results. A local file or hash chain is
   not immutable against its owner: anchor the digest in an independently
   controlled store only if available and authorized, otherwise state the
   exact trust boundary.
4. Export metrics from events: success rate with denominator, failed
   validations, retries and rollbacks, recovered versus unresolved failures,
   MTTR with a stated start/end definition, end-to-end/stage/agent latency,
   approval wait, replans and provider usage. Include counts, mean/median and
   units; test zero samples, failures and deterministic regeneration.
5. Write a threat model and enforceable policies for file/command scope,
   secrets, network access, destructive operations, change control and
   untrusted provider output. Test policy denial and audit it. Separate
   prototype safeguards from controls requiring OS isolation or organizational
   infrastructure.

**C acceptance:** reconstruct a real scenario from retained artifacts; detect
tampering and missing evidence within the stated trust model; demonstrate that
denied actions, stale approvals and failed validation block release. Metrics
must be reproducible from the same events.

## Workstream D: URL-shortener engineering quality

Focus first on behavior needed for the scenarios and PDF, preserving existing
API contracts. Avoid treating every optional hardening feature as an explicit
PDF requirement.

1. Verify and complete creation, lookup, redirect, expiry, deactivation,
   custom-alias validation/conflict and idempotency. Cover malformed input,
   unknown/expired/deactivated links, duplicate aliases, concurrent requests,
   generated-code collision and bounded recovery.
2. Verify click/daily analytics, retained dimensions and privacy limitations;
   do not invent geolocation. Cover rate-limit boundary and reset, persistence
   across restart, cache invalidation and failure paths. Exercise fresh
   database migration and an incompatible-history failure where supported.
3. Add focused reliability tests for database/cache failures and timeouts;
   provide correlation IDs, actionable structured errors and redacted logs;
   verify health/readiness/liveness. Avoid logging full sensitive URLs or
   credentials. Document single-node limits and load-test methodology or
   explicitly state load evidence is unavailable.
4. Reconcile committed OpenAPI with running endpoints and response schemas,
   including success and error statuses. Exercise actual HTTP requests, not
   repository route comparison alone. Update tests/docs with intentional
   contract changes only.

**D acceptance:** supported JDK build/tests pass; isolated HTTP and restart
smokes demonstrate required behavior; API schema matches observed runtime;
failures and limitations are explicit.

## Workstream E: reproducible delivery and independent verification

1. Pin/document supported JDK 21, Maven and Python/dependencies; use existing
   setup and environment checks. Validate the exact candidate snapshot in an
   isolated workspace. Do not install dependencies unless missing or a
   dependency manifest changed. Do not assume the invoking shell resolves the
   retained local toolchain.
2. Run, observe and retain logs for at least:

   ```bash
   scripts/check_environment.sh
   PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src \
     python3 -m pytest -p no:cacheprovider -q orchestrator/tests
   mvn -B -f url-shortener/pom.xml test
   bash scripts/http_smoke.sh
   bash scripts/restart_contract_smoke.sh
   python3 scripts/reconcile_contract.py
   bash scripts/scenario_smoke.sh
   git diff --check
   ```

   The contract reconciliation currently checks repository declarations only:
   add and run a runtime comparison before claiming runtime conformance.
   Existing scenario smoke is mock-only: also run the three real-agent
   scenarios from A2 and audit reconstruction using their documented commands.
   Record exact toolchain, source manifest, start/end timestamps, command,
   exit code, outputs and run IDs. Run all tests in isolated paths so generated
   reports do not overwrite existing user data.
3. Document architecture, graph/control flow, agent boundaries, setup, testing,
   scenarios, risks, trade-offs, limitations, and a reviewer walkthrough from
   one PDF requirement through code, tests, audit and artifact. Reconcile
   `README.md`, `docs/limitations.md`, `docs/pdf-traceability.md`,
   `docs/evidence-index.md`, scenario guides and final engineering summary;
   remove stale or contradictory claims without erasing historical evidence.
4. Configure CI to execute reproducible required gates where available. A
   workflow file is not a successful hosted run. If no hosted run or authorized
   clean commit is available, mark those observations blocked; do not invent
   one or treat it as an explicit PDF requirement.
5. Run independent PDF-only assessment. The evaluator should inspect original
   requirements, actual source, candidate snapshot and retained outputs, run
   non-destructive checks, identify each partial/missing requirement and
   explain any optional subjective score. Do not let the evaluator approve
   its own implementation.

## Integration order and stop conditions

1. Inventory, source-manifest and PDF acceptance matrix.
2. In parallel where safe: agent contract/scenario foundation (A1), state
   machine/recovery (B), governance/evidence (C), Java contract/reliability
   (D), and candidate/toolchain setup (E1). Merge interfaces continuously.
3. Integrate and run all three real scenarios (A2), including actual human
   decisions and release gates. Fix cross-workstream failures immediately.
4. Run the complete final validation matrix (E2), reconcile documentation
   (E3), independently assess (E5), and address any actionable findings.

**Definition of done:** every PDF requirement has observed, traceable evidence;
all three real-agent scenarios pass their acceptance criteria; required human
decisions and governance controls are demonstrated; candidate tests, API
smokes, recovery, audit reconstruction and metrics pass; setup and limitations
are honest; and independent review finds no unresolved critical requirement.
Record any optional score as the evaluator's judgment, not a guarantee.

**Blocked, not done:** unavailable authorized local agent runtime, genuine
human decision/approval, required isolation, or reproducible candidate
prevents the corresponding proof. Report what passed, what remains, and the
specific prerequisite. Do not simulate the missing proof, expose sensitive
data, alter the shared worktree destructively, or claim 100%.
