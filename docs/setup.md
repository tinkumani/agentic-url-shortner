# Setup

## Primitives

- Supported: JDK 21
- The repository does not currently have JDK 21 installed in this development environment; Java 27 is not the supported reproducibility target and 27-only observations are not clean-JDK-21 evidence.
- Maven 3 or the included Maven Wrapper
- Python 3.11+ and PyYAML/pytest for the orchestrator
- An optional H2 file database for the default application profile

Run `scripts/check_environment.sh` before setup. It fails closed unless `java` reports JDK 21 and Python 3.11+ is available.

Example JDK 21 setup: install JDK 21 from a trusted distribution (for example Temurin/Eclipse Adoptium) and set `JAVA_HOME`/`PATH` to that installation. Example macOS/Adoptium layout:

```bash
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:$PATH"
scripts/check_environment.sh
```

The exact JDK distribution/package name may vary by platform; pin JDK 21 in CI and team environments rather than relying on a machine default.

## URL shortener

```bash
./mvnw test
./mvnw -pl url-shortener spring-boot:run
```

The application listens on `http://localhost:8080`. When launched from the repository root with
the command above, the default H2 file database is rooted at `./data/url-shortener` (relative to
the process working directory). Flyway applies `V1__baseline.sql`; `spring.jpa.hibernate.ddl-auto`
is `validate`.

Java 27 was used to execute the repository's Java 21-targeted build successfully. This does not
change the project's Java 21 target.

If a local H2 database schema history has a Flyway checksum mismatch after migrations have been
changed, resolve it deliberately (for example, use a fresh database or run Flyway repair) before
starting; do not assume a mismatched existing database is safe to migrate.

OpenAPI/Swagger is provided by springdoc. With the application running:

- OpenAPI JSON: `http://localhost:8080/v3/api-docs`
- Swagger UI: `http://localhost:8080/swagger-ui/index.html`

The committed [OpenAPI artifact](openapi.yaml) is normalized to the implementation's actual HTTP
statuses and default server; runtime-generated output may differ in metadata/status details.

## Orchestrator

```bash
python3 -m pip install --user PyYAML pytest
cd orchestrator
PYTHONPATH=src python3 -m pytest -q
PYTHONPATH=src python3 -m sdlc run --scenario greenfield
PYTHONPATH=src python3 -m sdlc status --run-id <run-id>
```

For an orchestrator run, use the run identifier printed by `run` in place of `<run-id>`.

Live provider adapters:

```bash
# Anthropic API
ANTHROPIC_API_KEY=... ANTHROPIC_MODEL=claude-sonnet-4-20250514 \
  (cd orchestrator && PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider anthropic)

# OpenAI-compatible chat completions API
OPENAI_API_KEY=... OPENAI_MODEL=gpt-4o-mini \
  (cd orchestrator && PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider openai)
```

`ANTHROPIC_BASE_URL` and `OPENAI_BASE_URL` may be set for compatible endpoints (tests may use a local endpoint). Missing credentials fail the provider task and preserve the configured mock fallback behavior. Live-provider prose is written to run workspace provider artifacts; it is not evidence of repository engineering until inspected and validated independently.

## Reproducible HTTP smoke

With supported JDK 21:

```bash
./mvnw test
scripts/http_smoke.sh
```

The smoke script packages the application, starts it on port 18081 with isolated in-memory H2, and checks health, create/details, redirect, analytics, unknown, invalid URL and deactivation. It cleans up the started process and no persistent database is used.

## Observed validation

On the 2026-12-20 working tree based on commit `b40ec25eca73`,
`./mvnw test` completed successfully with 15 Java tests
(0 failures, 0 errors, 0 skipped) using Java 27.0.1.1 and Maven 3.9.11.
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src python3 -m pytest -p no:cacheprovider -q orchestrator/tests/test_orchestrator.py` completed successfully
with 32 Python tests (Python 3.13.2). Java 21 remains the application target;
this observed run used Java 27 only for validation.
The application and OpenAPI endpoint were also started successfully with an isolated in-memory
H2 override on port 18080 for documentation verification. The documented port 8080 command should
be used for normal operation; its local file database must have a compatible Flyway history.
