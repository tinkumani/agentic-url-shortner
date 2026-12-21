# Greenfield Requirements

Build a URL shortener and an agentic SDLC orchestration prototype according to [`MASTER_PROMPT.md`](../MASTER_PROMPT.md), with human-governed workflow execution and verifiable evidence.

## Core URL-shortener acceptance

### Green: explicit/core requirements

These behaviors are directly required and must not depend on hidden interviewer
assumptions:

- Create short URLs from valid HTTP(S) URLs.
- Return an error for relative URLs, unsupported schemes, malformed URLs and
  destination strings longer than 2048 characters.
- Support optional custom aliases and collision-resistant generated short codes.
- Unique short codes and custom aliases must be enforced by the persistence
  boundary.
- Redirect active, unexpired URLs and apply an explicit redirect-status policy.
- Support expiration and deactivation.
- Unknown codes must have a documented response distinct from the response
  for expired or inactive codes.
- Record redirect activity and expose the implemented analytics surfaces.
- Provide validation, idempotency, rate limiting, health, structured operational evidence, persistence, API documentation and tests.

Repository normalized IDs: `REQ-A-001` through `REQ-A-009`.

### Explicit acceptance outcomes

- `POST /api/v1/urls` returns `201` for a valid HTTP(S) destination.
- The response includes the short code and usable short URL.
- `GET /{code}` redirects an active, unexpired code with a configured and
  documented HTTP redirect status.
- Unknown aliases return `404`; expired or inactive aliases return `410`.
- A custom alias follows the repository-defined syntax and uniqueness rules.
- Creation is not recorded when request validation fails.
- H2/Flyway persistence and documented API behavior are exercised by tests.

The repository implementation evidence and boundaries are in
[`assignment-coverage.md`](../docs/assignment-coverage.md). Passing source
code or a mock workflow is not sufficient; the relevant automated test or
observed command must also be recorded.

These are the repository implementation's explicit/core requirements. The broader interview-oriented Green/Brown/Ambiguous breakdown is maintained in [System Design Requirements](../docs/system-design-requirements.md); assignment-specific details and priorities remain authoritative in `MASTER_PROMPT.md`.

## Repository evidence

- Executable workflow: [`greenfield.yaml`](../workflows/greenfield.yaml)
- Application: [`url-shortener/`](../url-shortener/)
- Orchestrator: [`orchestrator/`](../orchestrator/)
- Shared evidence boundary: [`assignment-coverage.md`](../docs/assignment-coverage.md)
