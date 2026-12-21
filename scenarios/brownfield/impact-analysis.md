# Brownfield impact analysis

## Baseline

`v1-baseline` is an ancestor of the Brownfield working implementation and was verified to contain neither Caffeine/Spring cache dependencies nor cache implementation classes.

## Redirect flow

`UrlController.redirect` -> `UrlService.lookupForRedirect` -> redirect lookup -> repository lookup in the baseline -> active/expiration checks -> click persistence -> 302 response.

## Impacted components

- `url-shortener/pom.xml`: Spring Cache and Caffeine dependencies.
- `CacheConfig`: process-local cache name, TTL and maximum size.
- `UrlService`: redirect lookup cache read/write, cache failure fallback, and deactivation eviction.
- `UrlController`: unchanged redirect contract; it continues to receive the resolved URL and analytics metadata.
- `ShortUrlRepository`: remains the authoritative source and fallback.
- URL-shortener integration tests: cache-hit, deactivation, expiration, fallback and throughput evidence.

## Consistency risks and controls

- **Deactivation stale entry:** deactivation evicts locally. Each cached lookup rechecks database
  state, so a lookup whose read starts after a committed deactivation rejects the entry even when
  peer caches or failed evictions retain it.
- **Expiration stale entry:** the current database expiration is checked on each cached lookup;
  changed cached metadata is refreshed before use.
- **Analytics on cache hit:** analytics recording remains outside cache resolution, so redirects continue to persist click events.
- **Cache failure:** cache operations are guarded and fall back to repository lookup.
- **Cache key contract:** the short code is the cache key; a key-contract change invalidates cache design, implementation and consistency-test work while unrelated creation/analytics work can be preserved.
- **Cache topology:** Caffeine is process-local; eviction affects only the current instance.
  Cross-instance correctness relies on all instances reading the authoritative database, not on
  cache invalidation. In-flight requests, replica lag, database outages and multi-process deployment
  need separate validation.

## Compatibility

The REST routes and response contracts are unchanged. The cache is internal and process-local.
