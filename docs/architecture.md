# Architecture

The repository contains two systems:

1. `url-shortener`: Spring Boot REST application, JPA/H2 persistence, Flyway migrations and integration tests.
2. `orchestrator`: Python DAG and state prototype with mock/Claude provider abstractions, JSON state, JSONL audit and thread-pool execution.

The cache-free `v1-baseline` uses indexed short-code lookup and database persistence. The current
brownfield working implementation additionally uses process-local Caffeine caching. Cache-free
baseline provenance must be verified separately and must not be inferred from the current branch.
The orchestrator and application are independently runnable.

## URL shortener components

- `UrlController` exposes URL creation/details/deactivation/analytics and redirect routes.
- `UrlService` validates URLs, allocates or accepts aliases, resolves active URLs, records click
  events, and computes analytics.
- `ShortUrlRepository` supplies JPA persistence and short-code/idempotency-key lookup.
- H2 stores application data through JPA/Flyway. The default file database is configured in
  `application.yml`; tests use their test profile.
- Caffeine's `redirectUrls` cache is process-local. Each cache hit rechecks the ID, destination,
  active status and expiration against the database; a changed entry is reloaded. Cache failures
  fall back to a full repository lookup, and deactivation evicts the local entry.
- Cache TTL and maximum size come from `app.cache.ttl-seconds` and
  `app.cache.maximum-size`; the defaults are 60 seconds and 10,000 entries.
- `CreateRateLimitFilter` applies a process-local 10 POSTs-per-60-second limit per remote address
  to `POST /api/v1/urls`.

## Request flows

Creation validates HTTP(S), expiration and alias constraints, persists a short URL, and returns
201. An optional `Idempotency-Key` returns the same result for an equivalent request or 409 for
a conflicting reuse. A redirect performs active/expiration checks and, when analytics is enabled,
records click data before HTTP 302 is returned. Deactivation is a soft active=false update.

Analytics reads click events and daily aggregates; the country-code breakdown is currently an
empty object.

## Orchestrator

YAML workflows are loaded and cycle/dependency validated. Tasks become ready after dependencies
complete. Independent ready tasks are submitted to a bounded thread pool. State is persisted
atomically and append-only audit events are written per run.

## Boundaries and limitations

The cache is single-node and not a distributed cache. Every hit depends on an authoritative database
read, trading cache-only availability and some performance for post-commit consistency. Requests
already in flight when deactivation commits can still complete; actual multi-process behavior,
database failover and production-scale performance have not been independently validated.
Storage and run state are local/process concerns; no production authentication, authorization,
or multi-instance coordination is claimed.
Known outstanding and simulated items are tracked in `limitations.md`.

## Known gaps

This is not a production architecture claim. Approval, policy, isolated workspace, rollback, complete Claude integration, impact-aware replanning and full scenario execution remain incomplete and are tracked in `limitations.md`.
