<<<<<<< Updated upstream
# agentic-url-shortner
Agentic URL Shortner
=======
# Agentic URL Shortener

This repository is intended to contain the URL shortener prototype and an agentic SDLC orchestration platform described in `MASTER_PROMPT.md`.

> Current status: baseline and expanded URL shortener components, Caffeine redirect caching, and an executable orchestration prototype exist. The repository is a substantial working prototype, but the full P0/P1/P2 assignment is **not complete**: real end-to-end agent engineering for all scenarios and several governance/recovery controls remain outstanding.

## P0/P1/P2 scope status

| Tier | Repository position |
|---|---|
| P0 | Core application and orchestration building blocks exist, but the minimum assignment scope is not fully demonstrated (including complete P0 application/reliability evidence and real end-to-end scenarios). |
| P1 | Retry/state/replanning concepts and tests exist; bounded retries, provider fallback, recorded rollback, metrics and restart recovery are implemented with further workspace snapshot and impact-aware hardening outstanding. |
| P2 | Scenario D and optional expansion exist only partially; optional deliverables must not be treated as P0/P1 completion evidence. |

Current observed validation: 15 Java tests pass on the available Java 27 runtime,
and 32 Python orchestrator tests pass. JDK 21 is the supported target; JDK 27 observations
are not clean-JDK-21 evidence. Live Anthropic/OpenAI HTTP adapters are implemented, but
external credentials/provider runs cannot be claimed until executed in a credentialed environment.

## Assignment and prompt

- The PDF assignment defines the evaluated scope: a working URL shortener, an agentic orchestration lifecycle, three scenarios, and engineering deliverables.
- `MASTER_PROMPT.md` is an expanded proposal used for implementation planning; it is not a source of truth for determining PDF compliance.
- [PDF assignment coverage](docs/assignment-coverage.md) maps only the PDF brief to repository evidence.
- [Evidence index](docs/evidence-index.md) records the validation commands, environment and observed results.
- [Limitations](docs/limitations.md) records implemented, partial, simulated, and planned items without fabrication.
- [URL shortener system design requirements](docs/system-design-requirements.md) categorizes green, brown, and ambiguous requirements for interview preparation and rubric mapping.

## Repository state

The baseline Java application and Python orchestrator are runnable. Maven is available through `./mvnw`; Docker is not required for baseline local runs. JDK 21 is the supported target. The available environment currently only has JDK 27 and JDK 17, so supported-JDK clean validation remains outstanding.

Run `scripts/check_environment.sh` and use `scripts/http_smoke.sh` for the in-memory live HTTP scenario.

## Intended setup

The target setup is specified in `MASTER_PROMPT.md`:

1. Java 21, Maven, and Spring Boot for the URL shortener.
2. Python 3.11+ for the orchestration platform.
3. A Maven wrapper or documented Maven installation for reproducible builds.
4. H2 for development and tests.

## Baseline commands

```
cd orchestrator
PYTHONPATH=src python3 -m pytest -q
PYTHONPATH=src python3 -m sdlc run --scenario greenfield
```

The application can be started with `./mvnw -pl url-shortener spring-boot:run`.

## Validation policy

No test or build result should be reported as passed unless the relevant command was executed and observed. Passing tests prove only the behavior exercised by those tests; they do not by themselves establish full PDF compliance or production readiness.
>>>>>>> Stashed changes
