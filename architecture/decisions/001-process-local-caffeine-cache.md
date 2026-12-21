# ADR 001: Process-local Caffeine Cache for Redirects

- Status: Implemented on the working branch; proposed architecture, not approved for deployment.
- Date: 2026-12-20

## Context

REQ-B-002 and REQ-B-003 call for Caffeine caching of redirect lookups with TTL/size configuration,
fallback, and stale-state controls. The working implementation is in
`url-shortener/src/main/java/com/example/shortener/CacheConfig.java` and
`url-shortener/src/main/java/com/example/shortener/UrlService.java`.

## Decision

Use Caffeine as a read-through optimization keyed by short code, with `ShortUrlRepository` authoritative and
the fallback source for cache failures or misses. Keep active/expired/deactivated checks after resolution.
Evict on deactivation and expired-entry detection.

## Consequences

- Positive: lower repository lookup cost for hot codes.
- Negative: local cache state can be inconsistent across JVM instances.
- Constraint: TTL and maximum size must be configurable for deployment rather than code constants for complete
  acceptance.
- Constraint: cache failures must not become redirect availability failures; they must fall back to the DB.

## Compatibility

No route or response contract change is intended. Cache behavior is internal. Horizontal scaling changes
consistency semantics and is incompatible with a single-instance invalidation guarantee.

## Alternatives

- Database-only baseline: satisfies Scenario A and avoids cache consistency complexity.
- Shared distributed cache: stronger cross-instance invalidation potential, but requires additional topology,
  failure, security, and operational decisions not established here.

## Escalation

Adoption of shared-cache or guaranteed cross-instance invalidation is an architecture/security/operations
decision requiring approval. The process-local implementation should not be represented as that guarantee.
No cache consistency, availability, or cache-failure risk is accepted by this ADR.
