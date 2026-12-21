# Security

## Implemented controls

- URL schemes restricted to HTTP(S) and host validation.
- Alias format and uniqueness checks.
- Custom alias and short-code constraints.
- Caching is process-local and evicted on deactivation.
- Creation rate limiting at the HTTP filter boundary.
- Correlation/user-agent/referrer values are truncated before persistence.
- Orchestrator policy checks for prohibited commands, autonomy and file scope.

## Data handling

The application stores referrer, user agent and optional correlation ID. Country is not derived or claimed because no trusted country source is configured. Click collection and retention require an explicit privacy decision in production.

## Remaining risks

- Distributed rate limiting is not implemented.
- Secrets, audit redaction and Claude workspace restrictions need hardening.
- Dependency and supply-chain review is not complete.
- Analytics and application endpoints need broader authorization/threat-model review.
- H2 and process-local cache are prototype choices, not production scaling controls.
