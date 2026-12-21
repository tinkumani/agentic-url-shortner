# Ambiguous Requirement

Collect user click activity and location information for business analysis. This requirement is intentionally unresolved; privacy, identity, IP, geography, consent, retention, minimization and access decisions require human input.

## Decisions requiring human ownership

- What activity data is collected and whether a user or account identity is associated with it.
- Whether IP addresses are retained or used to derive geography.
- Whether any geography is derived from a trusted source and what accuracy can be represented.
- Whether consent or notice is required.
- Retention period and deletion/anonymization behavior.
- Who may access analytics and whether tenant or account authorization applies.
- Whether country/geography fields may be exposed, and with which privacy and compliance controls.

Do not invent privacy or compliance decisions. Normalize the requirement, list risks and clarification questions, preserve completed work, safe-stop affected implementation tasks, and resume only after a human supplies decisions.

The cross-cutting ambiguity prompts are also summarized in [System Design Requirements](../docs/system-design-requirements.md), but this scenario is the repository-specific privacy/analytics requirement and its unresolved decisions take precedence for Scenario C.

## Repository evidence

- Executable workflow: [`ambiguous.yaml`](../workflows/ambiguous.yaml)
- Security boundary: [`security.md`](../docs/security.md)
- Scenario: [`scenarios/`](../scenarios/)
