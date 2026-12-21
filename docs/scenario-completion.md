# Scenario completion status

This document distinguishes repository implementation from external evidence.
Mock and deterministic providers are not live-agent or independent-review proof.

## Greenfield

Implemented in the repository:

- Requirements, architecture, planning, implementation, test design,
  documentation, integration testing, security review, quality validation,
  release readiness and human approval stages.
- DAG validation, parallel scheduling, persistent state, retries, fallback,
  audit lineage, artifact hashing and rework controls.

External evidence still required:

- Authenticated live provider execution.
- Independently reviewed generated source and API changes.
- Clean-checkout hosted CI.

## Brownfield

Implemented in the repository:

- Baseline inspection, impact analysis, cache design approval,
  implementation, regression testing, documentation, security review and final
  human approval stages.
- The brownfield baseline precondition prevents cache code in `v1-baseline`.
- Deterministic local brownfield execution preserves a baseline contract and
  verifies a host-only analytics enhancement.

External evidence still required:

- A live provider modifying and reviewing the repository's Java application.
- Independent cache failure, database failure and distributed-cache validation.

## Ambiguous

Implemented in the repository:

- Requirement normalization, privacy clarification, implementation, testing,
  documentation, security review and final human approval stages.
- Safe-stop behavior before implementation.
- Exact human choices are captured in the approval rationale and bound to
  downstream implementation artifacts.
- Deterministic implementation verifies `track_referrer=yes/no` behavior.

External evidence still required:

- Independent enterprise reviewer identity and role separation.
- Authenticated live-provider execution.
- Independent privacy and compliance disposition.

## Implemented control improvements

- Governance approvals now carry an explicit local-review role.
- Audit records support an optional HMAC using `SDLC_AUDIT_HMAC_KEY`.
- Workflow initialization records the Git commit and worktree-dirty snapshot.
- Metrics include success, retry, rollback, recovery, replanning, task duration,
  approval wait and workflow latency.
- Local greenfield, brownfield and ambiguous workflows include final release
  approval; mock workflows now cover security and quality stages.
