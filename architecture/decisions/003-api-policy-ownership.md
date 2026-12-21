# ADR 003: Redirect and Alias Policy Ownership

- Status: Proposed; blocked for final acceptance by UD-001 and UD-007.
- Date: 2026-12-20

## Context

The working `UrlController.redirect` in
`url-shortener/src/main/java/com/example/shortener/UrlController.java` emits 302.
MASTER_PROMPT.md states 302 as the default, while UD-001 remains unresolved for a definitive policy.
Alias uniqueness and validation are implemented, but UD-007 leaves reservation/ownership authority unresolved.

## Decision boundary

Architecture will not select a redirect status for all cases or invent alias ownership.
Interim repository evidence may state: working code is 302 and aliases are validated/unique at the
implemented service boundary.

## Consequences

- 301/302 or configurable redirect policy remains a compatibility decision.
- Authentication, account/tenant alias ownership, reservation, and transfer policies may alter API or
  authorization behavior.
- Custom alias rules and uniqueness should not be described as full reservation policy.

## Escalation

Changing 302 behavior or alias ownership/reservation/authentication is API or authorization-breaking and
requires project-owner approval. Final acceptance should reference the approved policy, not an assumption.
