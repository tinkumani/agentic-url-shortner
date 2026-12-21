# Brownfield Requirement

Improve redirect performance through Caffeine caching while correctly reflecting deactivation and expiration. Verify the `v1-baseline` precondition and perform impact analysis against the real repository.

## Acceptance constraints

- Verify that `v1-baseline` exists and contains no Caffeine/Spring Cache dependency or cache implementation.
- Analyze the real redirect, deactivation and expiration flows before editing.
- Introduce Caffeine caching for redirect lookups without making cache failures redirect outages.
- Evict or bypass stale entries on deactivation and expiration.
- Preserve analytics behavior for cache hits and misses.
- Add regressions for cache hits, misses, invalidation, TTL/size configuration and cache fallback.
- Report before/after measurements only when they are actually observed.

The general Brown (implied/needs-confirmation) system-design considerations are summarized in [System Design Requirements](../docs/system-design-requirements.md). This scenario should not copy unrelated interview questions; only caching assumptions and acceptance constraints that affect the brownfield change belong here.

## Repository evidence

- Executable workflow: [`brownfield.yaml`](../workflows/brownfield.yaml)
- Scenario: [`scenarios/brownfield/`](../scenarios/brownfield/)
- Caching impact and trade-offs: [`impact-analysis.md`](../scenarios/brownfield/impact-analysis.md), [`tradeoffs.md`](../docs/tradeoffs.md)
