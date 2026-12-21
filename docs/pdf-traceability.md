# PDF traceability and evidence hygiene

The original three-page assessment PDF (sections 4–7) was available locally and
consulted as the source for the stable IDs below; it is not copied into this
repository. It defines the URL-shortener assignment and core engineering
expectations, but not URL API details or a particular provider; those are
engineering assumptions. This matrix separates repository evidence from
external execution. Commands and paths below do not establish hosted-CI,
live-provider, or real-SDLC proof.

| PDF ID | Requirement and acceptance boundary | Evidence and status |
|---|---|---|
| PDF-01 | Understand and normalize intent, identify ambiguity | [requirements](../requirements), [ambiguous workflow](../workflows/ambiguous.yaml); partial, mock decisions |
| PDF-02 | Decompose into actionable dependent tasks | [workflows](../workflows), [graph validator](../orchestrator/src/sdlc/graph.py); implemented, mock execution |
| PDF-03 | Brownfield impact across modules, services, APIs and data flow | [brownfield workflow](../workflows/brownfield.yaml); partial, real change not demonstrated |
| PDF-04 | Stateful graph, gates, parallelism, lineage, approval, recovery, policy, audit, metrics and replanning | [engine](../orchestrator/src/sdlc/engine.py), [tests](../orchestrator/tests/test_orchestrator.py); partial; deterministic local code/test artifacts now execute across stages, while isolation and provider-generated engineering remain unproven |
| PDF-05 | Code, API/schema, tests and docs | [application](../url-shortener), [OpenAPI](openapi.yaml), [testing](testing.md); implemented locally; 17 Java tests, HTTP/restart smokes and runtime-vs-committed `/v3/api-docs` reconciliation passed on Temurin JDK 21; clean-checkout and hosted-CI remain outstanding |
| PDF-06 | Risks, trade-offs, failures and validation | [security](security.md), [trade-offs](tradeoffs.md), [limitations](limitations.md); partial, operational failure tests outstanding |
| PDF-07 | Controlled agent autonomy and human final oversight | [governance](governance.md), [orchestration](orchestration.md); partial, approvals use caller-provided identity and agents are not fully isolated |
| PDF-08 | Engineering summary: plan, rationale, artifacts, risks, validation, assumptions, limitations | [closure report](repository-closure-pass.md), per-run engineering summary; partial, no independently verified real scenario runs |
| PDF-09 | Runnable prototype, architecture, three scenarios, setup and testing | [architecture](architecture.md), [setup](setup.md), [scenarios](../workflows), [local scenario guide](local-engineering-scenarios.md), [testing](testing.md); partial, deterministic local scenarios produce/validate artifacts but are not LLM/live-provider execution |

| Area | Repository evidence | Commands / artifacts | Boundary |
|---|---|---|---|
| 1 lifecycle gates | [engine](../orchestrator/src/sdlc/engine.py), [gate tests](../orchestrator/tests/test_orchestrator.py) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src python3 -m pytest -p no:cacheprovider -q orchestrator/tests/test_orchestrator.py` | local protocol/mock evidence |
| 2 lineage/replan | [engine](../orchestrator/src/sdlc/engine.py), [lineage/replan tests](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest; run `audit.jsonl` | mock execution only |
| 3 approval/rework | [engine](../orchestrator/src/sdlc/engine.py), [approval tests](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest | CLI attribution uses the local POSIX UID; no SSO/RBAC or separate reviewer identity is provided |
| 4 recovery/workspace/timeout | [engine](../orchestrator/src/sdlc/engine.py), [recovery tests](../orchestrator/tests/test_orchestrator.py), [environment check](../scripts/check_environment.sh) | orchestrator pytest | provider threads/sandbox and real provider controls not claimed |
| 5 audit reconstruction | [engine](../orchestrator/src/sdlc/engine.py), [audit tests](../orchestrator/tests/test_orchestrator.py), [reconstruction script](../scripts/reconstruct_audit.py) | orchestrator pytest; run audit JSONL | append-control/completeness remain local/partial |
| 6 policy boundaries | [governance](../orchestrator/src/sdlc/governance.py), [policy tests](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest | provider side-effect sandboxing not fully live |
| 7 metrics | [engine](../orchestrator/src/sdlc/engine.py), [metrics test](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest | formulas are derived from audit events; real-run semantics remain bounded |
| 8 scenarios | [workflows](../workflows), [scenario smoke](../scripts/scenario_smoke.sh) | `bash scripts/scenario_smoke.sh` | mock/simulated, not real engineering or provider proof |
| 9 application contract | [Maven tests](../url-shortener/src/test), [HTTP/restart scripts](../scripts) | 17 Maven tests plus HTTP/restart smokes passed with local Temurin JDK 21/Maven; no clean-checkout/hosted-CI or runtime-vs-committed OpenAPI proof |
| 10 claim hygiene | [this matrix](pdf-traceability.md), [limitations](limitations.md), [setup](setup.md), [testing](testing.md), [evidence index](evidence-index.md) | command/artifact review | external/live claims require external evidence |

## Required evidence labels

Reports must label commit, environment, provider/execution type, timestamp,
artifacts and limitations. Permitted labels include `mock/simulated`,
`local protocol/stub`, `local HTTP smoke (runtime named)`, and
`external live provider` only when actual external evidence exists.

The supplied PDF is external to this checkout and is not included in the repository.
