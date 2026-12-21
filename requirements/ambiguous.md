# Ambiguous Requirement

Collect user click activity and location information for business analysis. This requirement is intentionally unresolved; privacy, identity, IP, geography, consent, retention, minimization and access decisions require human input.

## Decisions requiring human ownership

### Ambiguous requirements

These areas must be clarified before affected implementation proceeds:

- Are custom aliases supported, and who may reserve or claim them?
- Are aliases immutable or transferable?
- Are links configurable with expiration, deletion or activation status?
- What expiration/retention/deletion policy is authoritative?
- What scale, retention period and availability target are required?
- Is analytics required, and which events and dimensions are collected?
- Is authentication or tenant/account ownership required?
- Are geographic redirects, link previews, QR codes or bulk/API access in scope?
- What privacy, consent, retention, minimization and access controls apply?
- Is IP retention permitted, or may it only be used transiently?
- May geography be inferred and, if so, from a trusted source and at what
  accuracy?
- Who may view analytics, and is tenant or account authorization required?
- What abuse-prevention, alias-collision and identifier-generation policies
  apply?
- What redirect status policy is authoritative for browser and client behavior?

Affected implementation must remain in safe-stop until the relevant unresolved
decision has an explicit human owner and artifact-bound decision.

Repository normalized IDs: `REQ-C-001` and related unresolved decisions
`UD-001` through `UD-007`.

### Required human decisions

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
