# Architecture Assessment

## Scope and evidence

This assessment covers the repository's URL-shortener prototype and agentic SDLC orchestrator using
`requirements/normalized-requirements.json`, `requirements/greenfield.md`, `requirements/brownfield.md`,
`requirements/ambiguous.md`, and `requirements/ambiguity-report.md` as inputs. Repository evidence includes:

- URL shortener: `url-shortener/pom.xml`, `url-shortener/src/main/java/com/example/shortener/`,
  `url-shortener/src/main/resources/`, and `url-shortener/src/test/`.
- Orchestrator: `orchestrator/src/sdlc/`, `orchestrator/tests/test_orchestrator.py`, and `workflows/`.
- Governance and evidence: `policies/`, `runs/`, `docs/governance.md`, `docs/security.md`, and
  `docs/assignment-coverage.md`.

No production implementation is included in this architecture package.

## Current architecture

### URL shortener

Spring Boot exposes REST routes from `url-shortener/src/main/java/com/example/shortener/UrlController.java`.
`UrlService` owns create, lookup, redirect activity, analytics, and deactivation behavior.
`ShortUrlRepository` is the persistence boundary and H2/Flyway are configured under
`url-shortener/src/main/resources/application.yml` and `db/migration/V1__baseline.sql`.
The redirect route in `UrlController` applies 302 (`SC_FOUND`) after `UrlService.lookupForRedirect`.

The working branch has a process-local Caffeine cache named `redirectUrls`, implemented in
`url-shortener/src/main/java/com/example/shortener/CacheConfig.java` and read/written in `UrlService`.
TTL and maximum size are supplied from `app.cache.ttl-seconds` and `app.cache.maximum-size` in
`url-shortener/src/main/resources/application.yml`, with code defaults of 60 seconds and 10,000 entries in
`CacheConfig.java`. Cache operations are guarded with database fallback. The cache is an optimization:
`ShortUrlRepository` remains authoritative for URL state and the redirect path rechecks active/expired
state after cache or database lookup.

### Orchestrator

The Python orchestrator in `orchestrator/src/sdlc/` provides workflow graph, execution, model, provider,
CLI, and governance modules. Executable scenario graphs are under `workflows/`; generated execution evidence
is under `runs/`. Persistent execution/audit architecture and human approval behavior must be assessed
against implemented code and not inferred from workflow YAML alone.

## Requirements to architecture mapping

- REQ-A-001 through REQ-A-009: controller/service/repository/persistence boundaries plus H2/Flyway and
  baseline cache-free constraint.
- REQ-O-001 through REQ-O-005: workflow graph and engine boundaries in `orchestrator/src/sdlc/`,
  workflow definitions in `workflows/`, and evidence under `runs/`.
- REQ-B-001 through REQ-B-004: redirect/deactivation/expiration in `UrlService`, Caffeine at
  `CacheConfig`, repository fallback, and focused tests in `url-shortener/src/test/`.
- REQ-C-001: no implementation architecture is authorized until UD-003 through UD-006 are resolved.

## Target component boundaries

1. **HTTP adapter** — `UrlController`: route/transport and status mapping; avoid putting cache policy here.
2. **Application service** — `UrlService`: lifecycle, redirect-state checks, analytics recording, and cache
   consistency policy.
3. **Persistence** — `ShortUrlRepository`/JDBC and Flyway migrations: authoritative URL state and click data.
4. **Redirect cache** — process-local Caffeine for Brownfield, behind an internal boundary that can fall back
   to persistence. The cache must not become the authority for active/expired/deactivated state.
5. **Orchestration engine** — graph validation, dependency scheduling, execution state, output validation,
   evidence/audit, and approval gating across `orchestrator/src/sdlc/`.

## Cross-cutting controls

- Correlation and structured logging are operational requirements, but claim validation should cite
  implemented code/tests rather than configuration alone.
- Database-authoritative redirect checks should remain the fallback and stale-state safeguard.
- Cache invalidation is process-local: a Caffeine cache on multiple instances cannot coordinate invalidation
  with peers.
- Scenario C analytics/location processing must remain behind human decisions and must not be represented as
  a product default.

## Compatibility risks

- **REST/redirect status:** `UrlController.redirect` currently emits 302. Changing to 301/302/configurable
  behavior affects bookmarks, clients, SEO, and tests; UD-001 requires owner approval.
- **Aliases:** alias rules and collision behavior are implemented, but ownership/reservation remains UD-007.
  Adding auth/tenant ownership or alias immutability could be API or authorization-breaking.
- **Cache topology/configuration:** TTL and size are configurable. Changes to deployed values can
  affect cache behavior and require operational review.
- **Cache data:** process-local Caffeine is not shared. Cached entries are revalidated against the
  database; replica lag and database outages remain deployment risks.
- **Analytics:** adding identity/IP/geography fields or exposing analytics to additional roles is
  security/privacy-sensitive and blocked by UD-003 through UD-006.
- **Orchestrator:** changing workflow schemas, artifact contracts, or approval APIs may break YAMLs, CLI
  consumers, and existing `runs/`; version and migrate contracts before release.
- **Cache consistency:** process-local entries can differ across replicas. Deactivation evicts only the
  local cache; subsequent cache hits consult the authoritative database before returning a URL.
  Requests already in flight and database replica consistency need separate consideration.
- **Redirect authority:** adding cache-only active checks or bypassing `ShortUrl.isExpired` would change
  redirect semantics and could expose deactivated or expired links.
- **Security boundary:** redirect destinations and analytics data are security-sensitive. URL scheme
  validation and correlation handling are in `UrlService` and the controller/filter; policy changes require
  review rather than silent fallback.

## Explicit escalation

The following changes require human approval and are not accepted as risk:

- Any redirect-status contract change or change that makes behavior configurable where clients depend on 302.
- Any alias ownership, reservation, authentication, tenant, or authorization model change.
- Collection, retention, derivation, or disclosure of click identity/IP/geography/analytics data.
- Any analytics authorization or exposure change.
- Any shared-cache topology or invalidation protocol intended to change consistency across replicas.
- Cache configuration or deployment changes that alter availability behavior, invalidate state, or affect
  redirect latency across replicas. This architecture package does not approve a topology change.

UD-001 and UD-007 are unresolved project-owner decisions. UD-003 through UD-006 are unresolved
privacy/security/business decisions and trigger Scenario C safe-stop.
