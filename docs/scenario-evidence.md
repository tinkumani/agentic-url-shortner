# Scenario evidence and external steps

`scripts/scenario_smoke.sh` provides reproducible mock/simulated orchestration
demonstrations for the original greenfield, brownfield, ambiguous and
improvement workflows. It verifies orchestration status and audit structure
only. Separate deterministic local workflows now create and test actual
workspace artifacts; they are source-defined, not LLM or live-provider runs.

Observed local runs on 2026-12-20/21:

| Workflow | Run | Observed outcome | Boundary |
|---|---|---|---|
| `local-engineering` | `bb310edf2c4e` | Requirements/design, Python domain implementation/tests/docs, five passing `unittest` cases, release readiness, human approval/resume and manifest with test-output hash | Deterministic source-defined artifacts, isolated workspace; not an LLM/provider run or Java-service change |
| `local-brownfield` | `084a7c293b61` | Baseline test, impact analysis, human approval, host-only analytics enhancement, three passing regression tests, docs and release manifest | Brownfield is an isolated generated baseline, not the repository's Java service or `v1-baseline` history |
| `ambiguous-local` | `054b9462f0ee` | Safe-stop before implementation, exact human choice `track_referrer=no`, resume, policy artifact and one passing test; audit verified complete | Deterministic local decision flow; not an external reviewer or live provider |

Artifacts are under `runs/<run-id>/workspaces/`; state, hash-linked audit,
engineering summary, and (where requested) release manifests are alongside.
These runs were observed in a dirty shared worktree and do not establish clean
checkout reproducibility.

Repository-actionable brownfield and ambiguous harness checks should remain
offline: baseline-tag precondition tests, ambiguous human-decision safe-stop,
audit/summary labeling and independent result-shape checks. Live-provider runs
require credentials/access or an authenticated CLI and must record provider,
commit, environment and timestamps in their output.

External run procedure:

1. Run a supported JDK 21 environment.
2. Authenticate the selected provider and verify access outside this repository.
3. Execute each greenfield, brownfield and ambiguous scenario through the
   external provider.
4. Preserve inspectable task artifacts, audit/state files and independent
   validation output.
5. Report provider, commit, environment, timestamps and limitations; do not use
   mock or protocol runs as live-provider evidence.
