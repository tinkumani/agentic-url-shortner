# Brownfield evidence

## Baseline precondition

Verified locally:

- `v1-baseline` exists.
- `v1-baseline` contains no Caffeine/Spring cache dependency or cache implementation.

The orchestrator's Brownfield precondition implementation also safe-stops when the tag is absent or cache code is present.

## Implementation

- Caffeine redirect cache with 60-second write TTL and 10,000-entry maximum.
- Short-code cache key.
- Database fallback when cache/provider operations fail.
- Deactivation eviction.
- Cached expiration check and eviction.
- Analytics remain recorded independently of cache hits.

## Replanning

`test_selective_replanning_invalidates_dependents_only` demonstrates that changing upstream task `A` invalidates only its dependents (`B`, `C`) while unrelated completed task `D` is preserved. The Brownfield workflow applies the same engine behavior to cache-contract/design changes.

## Validation

From the repository root:

```sh
./mvnw test
cd orchestrator && PYTHONPATH=src python3 -m pytest -q
```

The application suite includes cache hit/miss behavior, deactivation invalidation, cached expiration, cache failure fallback and a single-node throughput demonstration.

## Before/after measurement

`redirectThroughputDemonstratesSingleNodeReadCapacity` measures 1,000 redirects on the implemented Spring/H2 test node and enforces at least 100 redirects/second. A final reproducible before/after report should run the same redirect load against `v1-baseline` and the Brownfield implementation in isolated worktrees and record elapsed time and request rate; repository prose must not claim a comparison without those recorded measurements.

The valid redirect-only comparison uses `app.analytics.enabled=false` on the
working build and the analytics-free `v1-baseline` behavior. Both builds then
measure redirect lookup/HTTP response without analytics writes.

One isolated run using `ab -n 10000 -c 20`, separate in-memory H2 databases,
and a warmed redirect URL recorded:

| Build | Time | Requests/second |
|---|---:|---:|
| `v1-baseline` | 2.654 s | 3,767.30 |
| Working/Caffeine | 1.467 s | 6,816.72 |

This run indicates 81% higher request throughput (about 1.81x) for the working
build under the redirect-only smoke workload. It is a single-node local smoke
measurement, not a production capacity or latency benchmark.
