# Impact Analysis

## Brownfield cache change

**Baseline precondition:** the `v1-baseline` Git tag exists. Static inspection of the ref shows no Caffeine
or Spring Cache implementation symbols in the application sources; the tag does contain references to
Caffeine in `MASTER_PROMPT.md`, since the baseline requirement explicitly reserves caching for Scenario B.
See `requirements/brownfield.md` and `scenarios/brownfield/` for the release review evidence. Final baseline
approval must be performed from the exact ref and CI artifacts, not from working-branch assumptions.

### Real flow impact

`UrlController.redirect` -> `UrlService.lookupForRedirect` -> cache lookup/fallback ->
`ShortUrlRepository.findByShortCode` -> active/expired checks -> click persistence -> 302.
Deactivation enters `UrlService.deactivate`, changes URL state, saves, and evicts.

### Affected repository paths

- `url-shortener/pom.xml`: Spring Cache/Caffeine dependencies.
- `url-shortener/src/main/java/com/example/shortener/CacheConfig.java`: process-local cache, TTL, size,
  and statistics.
- `url-shortener/src/main/java/com/example/shortener/UrlService.java`: cache read/write/fallback,
  database revalidation on cache hits, and local deactivation eviction.
- `url-shortener/src/main/java/com/example/shortener/UrlController.java`: redirect route unchanged;
  status remains 302 in the working code.
- `url-shortener/src/main/resources/application.yml`: defines cache TTL and maximum-size properties.
- `url-shortener/src/main/resources/db/migration/V1__baseline.sql`: authoritative URL/click schema.
- `url-shortener/src/test/java/com/example/shortener/UrlServiceBrownfieldTest.java` and
  `UrlShortenerIntegrationTest.java`: cache and URL behavior tests.

## Cross-component impacts

| Area | Impact | Risk/control |
|---|---|---|
| Redirect lookup | Cache becomes read optimization; repository remains fallback/authority | Guard cache failures and query current database state on cache hits |
| Deactivation | State change plus local eviction | Peers revalidate cached state against the database; in-flight requests can complete |
| Expiration | Check database expiration at lookup | Time/source and TTL semantics must be consistent |
| Analytics | Click persistence should occur for cache hits/misses | Keep recording outside cache resolution; test parity |
| Horizontal scaling | Caffeine is local to JVM | Correctness depends on authoritative database reads; replica lag and multi-process behavior remain unverified |
| Configuration | TTL/size come from application properties with code defaults | Validate deployed values and document startup compatibility |

## Compatibility

- REST routes and response shapes in `UrlController` are not intentionally changed.
- 302 behavior is unchanged in working code but UD-001 remains unresolved.
- Cache internals are not a REST contract.
- Process-local eviction is not a globally consistent invalidation guarantee. Cache-hit database
  revalidation enforces the chosen post-commit policy only with an up-to-date authoritative read.
- New cache dependencies/configuration can affect deployment packaging and start-up.
- Cache failures are caught by `UrlService.findForRedirect` and `evict`, but database fallback and cache
  eviction failure are separate behaviors. A cache failure must not change 404/410 semantics or analytics
  recording; this package has not approved a production deployment policy.

## Required validation

Execute focused tests covering:

- cache hit and miss;
- deactivation and expiration invalidation;
- TTL/size configuration;
- cache/provider failure fallback;
- analytics for hit/miss; and
- baseline and working behavior.

No before/after performance claims should be made unless measurements are actually captured and cited.

## Greenfield/orchestrator impact

Changes to workflow YAML or `orchestrator/src/sdlc/` graph/engine/model contracts can affect `workflows/*`,
CLI behavior, `runs/*`, and tests. Contract migrations require versioning and compatibility review.
Approval/audit changes are governance/security-sensitive and require separate authorization review.

## Escalation

- API-breaking redirect or alias behavior: stop and obtain project-owner approval.
- Analytics/IP/geography/identity or authorization/disclosure: stop; UD-003 through UD-006 unresolved.
- Shared-cache semantics or invalidation protocol: architecture review; process-local Caffeine is not enough
  for guaranteed cross-instance consistency.
