# Ambiguity and Assumptions Report

## Scope

This report records unresolved decisions, assumptions, and risks evidenced in repository requirements and documentation. It does not make privacy, compliance, or architecture decisions.

## Unresolved decisions

### UD-001: Redirect status policy

- **Source:** `requirements/greenfield.md` requires an explicit redirect-status policy; `MASTER_PROMPT.md` section 5.1 says 302 is the default, while `docs/system-design-requirements.md` describes 301 versus 302 as something to clarify.
- **Decision needed:** Confirm whether the implemented policy is fixed at 302, configurable, or uses another status for specific cases.
- **Human owner:** Repository/project owner.
- **Effect:** Blocks finalizing a definitive redirect-status acceptance policy.
- **Repository-safe interim:** 302 is recorded as the stated default, not as a confirmed policy for every case.

### UD-002: Expiration and retention policy

- **Source:** `requirements/greenfield.md` and `docs/system-design-requirements.md`.
- **Decision needed:** Confirm required expiration semantics, configured retention policy, and whether deletion/deactivation distinctions have additional behavior.
- **Human owner:** Repository/project owner.
- **Effect:** Scope and acceptance criteria for link lifetime remain partially underspecified.

### UD-003: Analytics scope and identity

- **Source:** `requirements/ambiguous.md`.
- **Decision needed:** What click/activity data is collected and whether a user or account identity is associated.
- **Human owner:** Human/business/privacy owner.
- **Effect:** Scenario C work must remain stopped or limited until decisions are supplied.

### UD-004: IP retention and geography

- **Source:** `requirements/ambiguous.md`.
- **Decision needed:** Whether IP addresses are retained or used to derive geography, and which trusted source and accuracy is acceptable.
- **Human owner:** Human/business/privacy owner.
- **Effect:** Country/geography analytics implementation and claims are unresolved.

### UD-005: Consent, notice, retention, deletion, and anonymization

- **Source:** `requirements/ambiguous.md`.
- **Decision needed:** Whether consent or notice is required, and which retention, deletion, and anonymization behavior applies.
- **Human owner:** Human/business/privacy/compliance owner.
- **Effect:** Scenario C cannot safely define implementation or compliance behavior.
- **Boundary:** This report does not select a compliance decision.

### UD-006: Analytics access and disclosure

- **Source:** `requirements/ambiguous.md`.
- **Decision needed:** Who may access analytics, whether tenant/account authorization applies, and whether country/geography fields may be exposed.
- **Human owner:** Human/business/privacy/security owner.
- **Effect:** Analytics authorization and exposure remain unresolved.

### UD-007: Custom-alias reservation and ownership

- **Source:** `docs/system-design-requirements.md` asks who may reserve or claim aliases if aliases are supported.
- **Decision needed:** Confirm alias reservation/ownership policy and whether authentication or account/tenant ownership applies.
- **Human owner:** Repository/project owner.
- **Effect:** Alias validation and uniqueness behavior are explicit, but reservation authority is unresolved.

## Assumptions

- **ASM-001:** `MASTER_PROMPT.md` states HTTP 302 as the default redirect status.
- **ASM-002:** Scenario A is intended to be cache-free and caching is introduced only in Scenario B.
- **ASM-003:** The documented target stack is Java 21/Spring Boot, Python 3.11+, Maven, and H2 for development/tests; README separately notes environment-specific validation used Java 27 and Python 3.13.

These assumptions do not resolve policy decisions.

## Risks

- **RSK-001:** README and `docs/limitations.md` indicate that the full P0/P1/P2 assignment and several governance/recovery controls are incomplete or partial.
- **RSK-002:** Brownfield preconditions and baseline/tag claims require branch/ref evidence; a cache exists on the working branch according to repository limitations.
- **RSK-003:** Scenario C is privacy-sensitive and unresolved; collecting or exposing analytics/location data without decisions may exceed the repository's authorized scope.

## Escalation and safe-stop

Scenario C decisions UD-003 through UD-006 require human ownership. Affected implementation should remain stopped or non-committal until decisions are supplied. UD-001 and UD-007 should be resolved by the project owner before final acceptance policies are considered complete.

## Internal consistency

The normalized JSON records UD-001 through UD-007 and REQ-C-001 references UD-003 through UD-006. This report covers every unresolved decision ID. No privacy/compliance decision is selected.
