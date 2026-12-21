# Greenfield Requirements

Build a URL shortener and an agentic SDLC orchestration prototype according to [`MASTER_PROMPT.md`](../MASTER_PROMPT.md), with human-governed workflow execution and verifiable evidence.

## Core URL-shortener acceptance

- Create short URLs from valid HTTP(S) URLs.
- Support optional custom aliases and collision-resistant generated short codes.
- Redirect active, unexpired URLs and apply an explicit redirect-status policy.
- Support expiration and deactivation.
- Record redirect activity and expose the implemented analytics surfaces.
- Provide validation, idempotency, rate limiting, health, structured operational evidence, persistence, API documentation and tests.

These are the repository implementation's explicit/core requirements. The broader interview-oriented Green/Brown/Ambiguous breakdown is maintained in [System Design Requirements](../docs/system-design-requirements.md); assignment-specific details and priorities remain authoritative in `MASTER_PROMPT.md`.

## Repository evidence

- Executable workflow: [`greenfield.yaml`](../workflows/greenfield.yaml)
- Application: [`url-shortener/`](../url-shortener/)
- Orchestrator: [`orchestrator/`](../orchestrator/)
- Shared evidence boundary: [`assignment-coverage.md`](../docs/assignment-coverage.md)
