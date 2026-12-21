        # Agentic URL Shortener

This repository contains a URL shortener prototype and an agentic SDLC
orchestration prototype. It is not a production-ready system, and the complete
PDF assignment scope is not yet demonstrated.

## Status and evidence

| Area | Status |
|---|---|
| URL shortener | Core API, persistence, redirect caching, and integration tests exist. JDK 21/Maven tests, HTTP/restart smokes, and runtime-vs-committed OpenAPI reconciliation passed locally; clean-checkout and hosted-CI results are still outstanding. |
| Orchestrator | Workflow state, executable task/result contracts, mock execution, audit, approvals, retries, and recovery controls are implemented with 67 focused tests locally. |
| Scenarios | `local-engineering` and `local-brownfield` write real code/docs to isolated run workspaces and execute local tests; `ambiguous-local` safe-stops for a recorded human decision and resumes. They are deterministic/source-defined, not LLM-provider runs. Existing mock workflows remain protocol demonstrations. |
| External providers | Anthropic/OpenAI adapters exist. No external live run is claimed without an observed credentialed execution. |

JDK 21 is the supported Java target. A local Temurin JDK 21/Maven 3 validation
pass is recorded in the evidence index; earlier Java 27 results are not JDK 21
evidence. The default shell path may still resolve to Java 27 without Maven,
and no clean-checkout or hosted-CI pass is claimed. Use
`scripts/setup_java_maven.sh` and `scripts/check_environment.sh` to verify an
active supported toolchain.

- [Setup and observed environment](docs/setup.md)
- [URL shortener API](docs/api.md)
- [System architecture](docs/architecture.md)
- [PDF assignment traceability](docs/pdf-traceability.md)
- [Scenario completion status](docs/scenario-completion.md)
- [Deterministic local scenario guide](docs/local-engineering-scenarios.md)
- [Validation evidence index](docs/evidence-index.md)
- [Limitations](docs/limitations.md)

## Run locally

```bash
scripts/check_environment.sh
mvn -f url-shortener/pom.xml test
PYTHONPATH=orchestrator/src python3 -m pytest -q orchestrator/tests
```

Run the application with `mvn -f url-shortener/pom.xml spring-boot:run`.
The local scenario guide contains commands to run and approve the deterministic
engineering workflows. To run the mock orchestration protocol workflow:

```bash
cd orchestrator
PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider mock
```

Mock output validates orchestration behavior only. See `docs/testing.md` and
`docs/evidence-index.md` for evidence boundaries and observed results.

No test or build should be reported as passed unless its command was executed
and observed. Passing tests prove only the behavior they exercise.
