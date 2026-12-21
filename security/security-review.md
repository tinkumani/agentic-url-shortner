# Security Review

## Summary

The review covered URL validation and redirects, data handling and analytics,
configuration, authentication boundaries, and Maven dependency risk. It found
four issues: one HIGH and three MEDIUM. No deployment approval or production
risk acceptance is provided.

## Findings

### 1. HIGH - Unauthenticated URL deactivation

- **Affected path:** `url-shortener/src/main/java/com/example/shortener/UrlController.java:27-29`
- **Evidence:** `deactivate()` calls `UrlService.deactivate(code)` directly. The
  module has no authentication or authorization boundary, Spring Security
  dependency, `SecurityFilterChain`, or `@PreAuthorize` check.
- **Risk:** Any caller that knows or can enumerate a short code may deactivate
  the corresponding redirect.
- **Remediation:** Require authenticated ownership or an authorized service
  principal and enforce a server-side ownership/authorization check before
  deactivation.
- **Confidence:** 10/10

### 2. MEDIUM - Sensitive referrer data exposed through analytics

- **Affected paths:** `url-shortener/src/main/java/com/example/shortener/UrlService.java:88-92,102-121`
  and `url-shortener/src/main/java/com/example/shortener/UrlController.java:45-47`
- **Evidence:** Raw `Referer` values are retained up to 2048 characters and
  grouped by the public analytics endpoint without an authorization check.
- **Risk:** Analytics may disclose sensitive URLs or query parameters and
  browsing context.
- **Remediation:** Restrict analytics to the URL owner or an authorized role.
  Strip query parameters and credentials, minimize or remove raw retention, and
  define retention/deletion policy and consent.
- **Confidence:** 9/10

### 3. MEDIUM - H2 database configuration lacks production safeguards

- **Affected path:** `url-shortener/src/main/resources/application.yml:4-8`
- **Evidence:** The file-backed H2 URL uses `AUTO_SERVER=TRUE`, with user `sa`
  and a blank password.
- **Risk:** Prototype database transport and credentials are not suitable for
  production and may expose data if configuration or files are accessible.
- **Remediation:** Use a production database, require environment-provided
  credentials, restrict network exposure, and remove blank passwords and
  `AUTO_SERVER` for production.
- **Confidence:** 8/10

### 4. MEDIUM - Maven dependency provenance and scanning controls are incomplete

- **Affected path:** `url-shortener/pom.xml:7-28`
- **Evidence:** The repository has no dependency lockfile, SBOM configuration,
  vulnerability-scan configuration, or provenance verification. Only Maven
  dependency declarations were found.
- **Risk:** Transitive dependency versions may vary and vulnerable or substituted
  dependencies may enter builds without detection.
- **Remediation:** Pin reproducible resolution, generate and retain an SBOM,
  scan dependencies in CI, and add dependency-update and provenance-review
  controls.
- **Confidence:** 9/10

## Unresolved

- Ownership and authentication policy
- Analytics consent, retention, and authorization
- Production database and credential model
- Dependency scanning, SBOM, and provenance enforcement
