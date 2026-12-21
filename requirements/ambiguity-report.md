# Ambiguity and Assumptions Report

## Scope

This report records unresolved decisions, assumptions, and risks evidenced by repository requirements and implementation documentation. It does not make privacy, compliance, security, or architecture decisions.

## Unresolved decisions

### UD-001: Redirect status policy

- **Sources:** `requirements/greenfield.md`; `url-shortener/src/main/resources/application.yml`; `docs/openapi.yaml`; `url-shortener/src/main/java/com/example/shortener/UrlController.java`
- **Decision needed:** Confirm which status is authoritative for redirects: fixed 302, configurable 301/302/307/308, or case-specific behavior.
- **Human owner:** Repository/project owner.
- **Effect:** Blocks finalization of a single definitive redirect acceptance policy.
- **Repository-safe fact:** The default and committed OpenAPI response are 302; the implementation also validates configured 301/302/307/308 values.

### UD-002: Expiration and retention

- **Sources:** `requirements/greenfield.md`; `requirements/brownfield.md`; `docs/system-design-requirements.md`
- **Decision needed:** Confirm expiration semantics, retention or cleanup behavior, and whether deactivation and expiration have any distinct lifecycle behavior beyond existing 410 responses.
- **Human owner:** Repository/project owner.
- **Effect:** The link lifetime policy remains partially underspecified.

### UD-003: Analytics scope and identity

- **Source:** `requirements/ambiguous.md`
- **Decision needed:** Which click/activity fields are collected and whether a user or account identity is associated.
- **Human owner:** Human privacy/business/compliance owner.
- **Effect:** Scenario C implementation remains stopped until a decision is supplied.

### UD-004: IP retention and geography

- **Sources:** `requirements/ambiguous.md`; `docs/openapi.yaml`
- **Decision needed:** Whether IP addresses are retained or used for geography, which trusted source is acceptable, and what accuracy may be represented.
- **Human owner:** Human privacy/business/compliance owner.
- **Effect:** Geography and country analytics remain unavailable or unresolved.
- **Repository-safe fact:** The implementation exposes an empty country-code breakdown and does not implement geolocation.

### UD-005: Consent, notice, retention, deletion, and anonymization

- **Source:** `requirements/ambiguous.md`
- **Decision needed:** Whether consent or notice applies and what retention, deletion, minimization, or anonymization behavior is required.
- **Human owner:** Human privacy/business/compliance owner.
- **Effect:** Scenario C cannot define data-handling behavior or a compliance disposition.
- **Boundary:** This report selects no compliance rule.

### UD-006: Analytics access and disclosure

- **Source:** `requirements/ambiguous.md`
- **Decision needed:** Who may access analytics, whether tenant/account authorization applies, and whether country/geography fields may be exposed.
- **Human owner:** Human privacy/security/compliance owner.
- **Effect:** Analytics authorization and disclosure remain unresolved.

### UD-007: Custom-alias reservation and ownership

- **Sources:** `docs/system-design-requirements.md`; `docs/api.md`
- **Decision needed:** Confirm whether aliases may be claimed, by whom, and whether account or tenant ownership/authorization applies.
- **Human owner:** Repository/project owner.
- **Effect:** Alias format and uniqueness are explicit, but reservation authority is unresolved.

### UD-008: Scale, retention, availability, and latency

- **Sources:** `docs/system-design-requirements.md`; `requirements/brownfield.md`
- **Decision needed:** Confirm daily shortenings, redirect and read/write volume, desired latency, availability target, retention period and storage lifetime.
- **Human owner:** Repository/project owner and operations owner.
- **Effect:** Capacity, caching, database, retention and performance decisions remain unbounded.

### UD-009: Authentication and tenant/account ownership

- **Sources:** `docs/system-design-requirements.md`; `docs/security.md`
- **Decision needed:** Confirm whether authentication is required and whether links or analytics are owned by users or tenants.
- **Human owner:** Repository/project/security owner.
- **Effect:** Alias claiming, private links, analytics authorization and tenant isolation remain unresolved.

### UD-010: Extended URL-shortener feature scope

- **Sources:** `docs/system-design-requirements.md`
- **Decision needed:** Confirm whether geographic redirects, link previews, QR codes or bulk/API access are in scope.
- **Human owner:** Repository/project owner.
- **Effect:** Schema, API, storage, operational and security scope remain open for these optional features.

### UD-011: Abuse and collision policy

- **Sources:** `docs/system-design-requirements.md`; `docs/api.md`
- **Decision needed:** Confirm identifier-generation policy, reserved aliases, collision retries, abuse detection, blacklist rules and distributed rate-limit policy.
- **Human owner:** Repository/project/security owner.
- **Effect:** Link creation, collision handling and abuse controls are only partially defined.

## Assumptions

- **ASM-001:** HTTP 302 is the application default and is represented in the committed OpenAPI; this does not resolve UD-001.
- **ASM-002:** Scenario A is the cache-free baseline and caching belongs to Scenario B; this follows the repository scenario separation.
- **ASM-003:** Java 21/Spring Boot and Python 3.11+ are documented targets, and H2 is used for development and tests.
- **ASM-004:** The create rate limit is process-local: 10 requests per remote address per 60 seconds.
- **ASM-005:** No production scale or service-level target is established by the repository.
- **ASM-006:** Authentication and tenant/account ownership are not included in the implemented baseline.
- **ASM-007:** Geographic redirects, previews, QR codes and bulk/API access are not confirmed as in-scope features.
- **ASM-008:** Process-local abuse controls are not evidence of distributed abuse prevention.

No assumption is an approval or replacement for an unresolved human decision.

## Risks

- **RSK-001:** The repository explicitly describes itself as not production-ready and documents partial/full assignment scope gaps.
- **RSK-002:** Independent clean-checkout, hosted-CI, distributed-cache, database-failure, and live-provider evidence is incomplete or bounded to local observations.
- **RSK-003:** Scenario C is privacy-sensitive; UD-003 through UD-006 require human ownership.
- **RSK-004:** Local POSIX UID/account approval attribution is not enterprise-authenticated identity or RBAC.
- **RSK-005:** Mock and deterministic local scenarios demonstrate protocol behavior, not live external-provider execution or independent review.

## Acceptance criteria summary

- URL creation: valid HTTP(S), 2048-character maximum, alias rules, collision and idempotency behavior.
- Redirects: active/unexpired lookup, explicit status, 404 unknown, 410 inactive/expired.
- Deactivation and expiration: future expiration, soft deactivation, no stale redirect.
- Analytics: implemented totals/daily/referrer/user-agent surfaces; country breakdown remains empty.
- Caching: only after baseline verification; configurable TTL/size; database fallback; invalidation.
- Orchestration: DAG validation, dependency enforcement, persistence/audit, approvals, safe-stop, bounded retry/recovery.
- Local exercise: isolated dependency-free Python behavior without editing the Spring application.

## Escalation and safe-stop

- UD-003 through UD-006 require human privacy/security/compliance ownership. Scenario C implementation remains stopped until those decisions are supplied and bound to downstream artifacts.
- UD-001 and UD-007 require repository/project owner decisions.
- UD-002 requires a project/owner retention and lifecycle decision.
- UD-008 requires scale, availability, latency, and retention decisions.
- UD-009 requires authentication and tenant/account ownership decisions.
- UD-010 requires confirmation of optional geographic redirects, previews, QR codes, or bulk/API scope.
- UD-011 requires abuse, collision, identifier, blacklist, and distributed-rate-limit decisions.
- No security, privacy, or compliance decision is selected by this report.

## Internal consistency

The normalized JSON records every unresolved decision from UD-001 through UD-011. Scenario C requirements link UD-003 through UD-006. Every normalized requirement has a repository-relative source reference or explicitly records that no unresolved decision applies.
