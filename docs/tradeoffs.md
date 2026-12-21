# Trade-offs

- Java/Spring Boot is appropriate for the URL shortener because it provides mature web, persistence, validation and test integration.
- Python is appropriate for the orchestrator because workflow/state tooling is lightweight and provider adapters are easy to isolate.
- H2 is used only for this local prototype; it is not a substitute for a production relational database.
- Caffeine is process-local and suitable for demonstration caching. Redis/shared cache and a distributed database are future scale extensions.
- Claude CLI is behind a provider abstraction, while deterministic mock execution keeps offline tests reproducible.
