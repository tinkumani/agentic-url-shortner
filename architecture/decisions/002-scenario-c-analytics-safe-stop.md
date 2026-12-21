# ADR 002: Scenario C Analytics and Location Safe-stop

- Status: Blocked — human decisions required.
- Date: 2026-12-20

## Context

REQ-C-001 and `requirements/ambiguous.md` require click/activity and location decisions for business analysis,
but privacy, identity, IP/geography, consent, retention, minimization, access, and disclosure choices are
unresolved decisions UD-003 through UD-006.

## Decision

Do not implement or accept a privacy/compliance policy by default. Scenario C implementation tasks affecting
collection, derivation, retention, deletion/anonymization, access, or disclosure must remain stopped.
Preserve existing non-location analytics and audit evidence without adding identity or geography.

## Consequences

- Scenario C cannot proceed to final implementation or compliance claims.
- The repository may continue bounded analytics work that is not dependent on unresolved decisions.
- Existing `countryCodeBreakdown` behavior must remain accurately described; do not claim trusted-country
  data unless configured and authorized.

## Compatibility and security escalation

Any change to collect IP, use identity, derive geography, retain additional click data, authorize analytics
roles/tenants, or expose country fields is security/privacy-sensitive. It requires explicit approval from
the human/business/privacy/security owners named in `requirements/ambiguity-report.md`.
No risk acceptance is made by this architecture package.
