# Setup

## Primitives

- Supported: JDK 21
- Maven 3 (the repository does not include a Maven wrapper)
- Python 3.11+ and PyYAML/pytest for the orchestrator
- An optional H2 file database for the default application profile

Run `scripts/setup_java_maven.sh` to install JDK 21 and Maven 3 using Homebrew
or APT, then run `scripts/check_environment.sh`. The setup script reports
unsupported package managers instead of silently continuing. CI pins Temurin
JDK 21 and installs Maven 3 on Ubuntu. The environment check fails closed
unless the active `java` reports JDK 21 and Maven 3 and Python 3.11+ is available.

If neither package manager is available, install JDK 21 from a trusted
distribution (for example Temurin/Eclipse Adoptium) and install Maven 3. Set
`JAVA_HOME`/`PATH` to that installation. Example macOS/Adoptium layout:

```bash
export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:$PATH"
scripts/check_environment.sh
```

The exact JDK distribution/package name may vary by platform; pin JDK 21 in CI and team environments rather than relying on a machine default.

## URL shortener

```bash
mvn -f url-shortener/pom.xml test
mvn -f url-shortener/pom.xml spring-boot:run
```

The application listens on `http://localhost:8080`. When launched from the repository root with
the command above, the default H2 file database is rooted at `./data/url-shortener` (relative to
the process working directory). Flyway applies `V1__baseline.sql`; `spring.jpa.hibernate.ddl-auto`
is `validate`.

If a local H2 database schema history has a Flyway checksum mismatch after migrations have been
changed, resolve it deliberately (for example, use a fresh database or run Flyway repair) before
starting; do not assume a mismatched existing database is safe to migrate.

OpenAPI/Swagger is provided by springdoc. With the application running:

- OpenAPI JSON: `http://localhost:8080/v3/api-docs`
- Swagger UI: `http://localhost:8080/swagger-ui/index.html`

The committed [OpenAPI artifact](openapi.yaml) is normalized to the implementation's actual HTTP
statuses and default server; runtime-generated output may differ in metadata/status details.
The default redirect status is `302`. It can be changed to `301`, `307`, or `308` with
`--app.redirect-status=<status>` or the `APP_REDIRECT_STATUS` environment variable.

## Orchestrator

```bash
python3 -m pip install --user PyYAML pytest
cd orchestrator
PYTHONPATH=src python3 -m pytest -q
PYTHONPATH=src python3 -m sdlc run --scenario greenfield
PYTHONPATH=src python3 -m sdlc status --run-id <run-id>
```

For an orchestrator run, use the run identifier printed by `run` in place of `<run-id>`.
Set `SDLC_RUN_DIR` to change the run storage directory for every CLI command.

Provider adapters (live adapters require real credentials; use no credentials
for mock protocol tests):

```bash
# Anthropic API
(cd orchestrator && ANTHROPIC_API_KEY=... ANTHROPIC_MODEL=claude-sonnet-4-20250514 \
  PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider anthropic)

# OpenAI-compatible chat completions API
(cd orchestrator && OPENAI_API_KEY=... OPENAI_MODEL=gpt-4o-mini \
  PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider openai)
```

`ANTHROPIC_BASE_URL` and `OPENAI_BASE_URL` may be set for compatible endpoints.
Missing credentials fail the provider task; no mock fallback is selected
implicitly. Resume reconstructs the run's configured provider. Provider
responses are written to run workspaces; they are not evidence of repository
engineering until inspected and validated independently.

The replayable response payloads in
`orchestrator/tests/fixtures/providers/` drive local HTTP protocol tests. Those
tests are **simulated**, not external-provider runs. Mock workflows are labeled
**mock**. **External live** evidence requires a separate credentialed run and
must identify its provider and captured run artifacts.

For source-defined, deterministic local engineering executions (no external
provider or credentials), follow
[the local scenario guide](local-engineering-scenarios.md). These workflows
write and test run-workspace artifacts; they do not edit the Java service and
must not be described as LLM-generated or live-provider execution.

## Reproducible HTTP smoke

With supported JDK 21:

```bash
mvn -f url-shortener/pom.xml test
scripts/http_smoke.sh
```

The smoke script packages the application, starts it on port 18081 with isolated in-memory H2, and checks health, create/details, redirect, analytics, unknown, invalid URL and deactivation. It cleans up the started process and no persistent database is used.

## Observed validation

Observed validation is recorded in [the evidence index](evidence-index.md).
The evidence index records a pass using the checked-in JDK 21/Maven artifacts,
including the Java suite and local HTTP/restart smokes. This is not a
clean-checkout or hosted-CI result. The default shell path may still resolve to
Java 27 without Maven; run `scripts/check_environment.sh` and follow the
toolchain-specific evidence before treating the default environment as
supported-JDK validation.
