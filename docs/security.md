# Security

## Threat model

This prototype processes submitted destinations and aliases, click metadata,
provider output, workflow state, artifacts, approvals and local audit records.
Its trust boundaries are public API clients, destination browsers, configured
agent/provider processes, and the local OS account running the orchestrator.
The controls below reduce risk but do not constitute a production security
assessment.

| Threat | Current control | Residual risk / validation boundary |
|---|---|---|
| Malicious or deceptive redirect destination | HTTP(S)-only URL validation; aliases validated; user agent performs redirect | The service intentionally redirects to user-supplied external sites. It does not fetch destinations, but does not detect phishing, private-network targets, DNS rebinding, or later destination changes. |
| Alias enumeration, collisions, or creation abuse | Uniqueness constraints and bounded create rate limit | Rate limits are process-local; distributed abuse protection and load evidence are absent. |
| Provider output escaping task scope or affecting repository files | Task/result policy checks, isolated per-attempt workspaces, rejected-result cleanup | In-process providers are not a security sandbox; arbitrary provider code and external side effects are not contained. |
| Secret exposure in prompts, output, or audit | Credential values are not accepted in task contracts; audit key redaction; environment-based provider credentials | Redaction is key-name based; provider output/workspace files and crash dumps are not comprehensively scanned. |
| Forged, self, stale, or reused approval | Local effective-UID attribution; artifact-hash binding; replan supersedes approval; release approval requires completed gates | A local UID is not an independent reviewer identity, SSO, RBAC, or separation of duties. The owner can alter local files. |
| Audit or release-manifest tampering | Sequenced hash chain, append verification, create-only versioned release manifest | Local filesystem ownership can rewrite both state and records; no remote append-only store or signing key is configured. |
| Dependency or toolchain compromise | Supported toolchain checks and CI JDK pinning | Dependency review, provenance verification, and software-bill-of-materials enforcement are incomplete. |
| Analytics privacy exposure | Referrer and user-agent values are truncated; country is not inferred | Authorization, retention, consent, and deletion policy require production decisions. |
| Resource exhaustion or partial execution | Bounded retries, timeouts, rollback, cancellation and safe-stop states | A timed-out provider thread is not forcibly terminated; process-level resource limits and distributed quotas are absent. |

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
