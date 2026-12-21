# Brownfield scenario

This scenario adds redirect caching to the real URL-shortener repository.

## Precondition

The repository must contain the `v1-baseline` tag and that tag must contain no Caffeine or Spring Cache dependency/cache implementation. The shared orchestrator performs this check before executing Brownfield tasks.

## Required evidence

- [Impact analysis](impact-analysis.md)
- [Implementation evidence](evidence.md)
- [Brownfield workflow](../../workflows/brownfield.yaml)
- [Selective replanning test](../../orchestrator/tests/test_orchestrator.py)

The cache implementation must preserve redirect correctness:

1. redirect lookup may use Caffeine for active, unexpired URLs;
2. deactivation evicts the redirect entry;
3. expiration is checked for cached entries and expired entries are evicted;
4. cache/provider failures fall back to the database;
5. analytics are recorded on cache hits and misses.
