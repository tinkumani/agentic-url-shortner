# Brownfield Requirement

Improve redirect performance through Caffeine caching while correctly reflecting deactivation and expiration. Verify the `v1-baseline` precondition and perform impact analysis against the real repository.

## Acceptance constraints

### Brown: implied/standard assumptions

The repository documents these as engineering assumptions that should be
confirmed rather than silently promoted to production facts:

- Verify that `v1-baseline` exists and contains no Caffeine/Spring Cache dependency or cache implementation.
- Analyze the real redirect, deactivation and expiration flows before editing.
- Introduce Caffeine caching for redirect lookups without making cache failures redirect outages.
- Confirm or document the redirect-status policy and the tradeoffs among
  HTTP 301, 302, 307 and 308 before changing it.
- Assume availability and low latency are important unless the rubric provides
  a different priority.
- Assume links remain available according to a configured expiration or
  retention policy.
- Assume abuse prevention, rate limiting, observability and operational
  reliability are expected.
- State scale assumptions, including daily shortenings, redirect requests,
  read/write ratio, desired latency and availability target, before claiming
  production capacity.
- Cache read/write failure must fall back to database-authoritative state.
- Cache entries must never override deactivation or expiration.
- Evict or bypass stale entries on deactivation and expiration.
- Preserve analytics behavior for cache hits and misses.
- Add regressions for cache hits, misses, invalidation, TTL/size configuration and cache fallback.
- Process-local rate limiting is not equivalent to distributed enforcement.
- Measurements must report only values observed with a named command and
  environment.

Repository normalized IDs: `REQ-B-001` through `REQ-B-004`. Related
cross-cutting IDs include `REQ-A-003`, `REQ-A-007`, `REQ-A-008` and
`REQ-O-005`.

### Confirmed versus unresolved

Confirmed by implementation scope:

- The working branch uses process-local Caffeine caching.
- TTL and maximum-size properties are configurable.
- Cache hits query the authoritative database for current redirect state; cache
  failures fall back to a full database lookup. A database failure does not
  permit serving an unvalidated cached link.
- Deactivation, expiration and analytics behavior must continue to work.
- The current implementation uses immediate post-commit deactivation consistency.
  Requests whose database state read starts after the deactivation commits must
  not redirect; already in-flight requests are not cancelled.

Not yet production-validated:

- distributed cache consistency;
- database-failure and timeout behavior;
- high-scale or load targets;
- clean-checkout and hosted-CI behavior;
- a portable Redis/shared-cache or multi-instance invalidation design;
- availability, latency and throughput service-level objectives.

The general Brown (implied/needs-confirmation) system-design considerations are summarized in [System Design Requirements](../docs/system-design-requirements.md). This scenario should not copy unrelated interview questions; only caching assumptions and acceptance constraints that affect the brownfield change belong here.

## Repository evidence

- Executable workflow: [`brownfield.yaml`](../workflows/brownfield.yaml)
- Scenario: [`scenarios/brownfield/`](../scenarios/brownfield/)
- Caching impact and trade-offs: [`impact-analysis.md`](../scenarios/brownfield/impact-analysis.md), [`tradeoffs.md`](../docs/tradeoffs.md)
