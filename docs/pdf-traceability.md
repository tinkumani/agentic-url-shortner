# PDF traceability and evidence hygiene

This matrix separates repository evidence from external execution. Commands
and paths below do not establish JDK 21, live-provider, or real-SDLC proof.

| Area | Repository evidence | Commands / artifacts | Boundary |
|---|---|---|---|
| 1 lifecycle gates | [engine](../orchestrator/src/sdlc/engine.py), [gate tests](../orchestrator/tests/test_orchestrator.py) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src python3 -m pytest -p no:cacheprovider -q orchestrator/tests/test_orchestrator.py` | local protocol/mock evidence |
| 2 lineage/replan | [engine](../orchestrator/src/sdlc/engine.py), [lineage/replan tests](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest; run `audit.jsonl` | mock execution only |
| 3 approval/rework | [engine](../orchestrator/src/sdlc/engine.py), [approval tests](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest | human actors are harness inputs |
| 4 recovery/workspace/timeout | [engine](../orchestrator/src/sdlc/engine.py), [recovery tests](../orchestrator/tests/test_orchestrator.py), [environment check](../scripts/check_environment.sh) | orchestrator pytest | provider threads/sandbox and real provider controls not claimed |
| 5 audit reconstruction | [engine](../orchestrator/src/sdlc/engine.py), [audit tests](../orchestrator/tests/test_orchestrator.py), [reconstruction script](../scripts/reconstruct_audit.py) | orchestrator pytest; run audit JSONL | append-control/completeness remain local/partial |
| 6 policy boundaries | [governance](../orchestrator/src/sdlc/governance.py), [policy tests](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest | provider side-effect sandboxing not fully live |
| 7 metrics | [engine](../orchestrator/src/sdlc/engine.py), [metrics test](../orchestrator/tests/test_orchestrator.py) | orchestrator pytest | formulas are derived from audit events; real-run semantics remain bounded |
| 8 scenarios | [workflows](../workflows), [scenario smoke](../scripts/scenario_smoke.sh) | `bash scripts/scenario_smoke.sh` | mock/simulated, not real engineering or provider proof |
| 9 application contract | [Maven tests](../url-shortener/src/test), [HTTP/restart scripts](../scripts) | Maven and scripts; JDK 21 check is external | Java 27 observations are not JDK 21 clean proof |
| 10 claim hygiene | [this matrix](pdf-traceability.md), [limitations](limitations.md), [setup](setup.md), [testing](testing.md), [evidence index](evidence-index.md) | command/artifact review | external/live claims require external evidence |

## Required evidence labels

Reports must label commit, environment, provider/execution type, timestamp,
artifacts and limitations. Permitted labels include `mock/simulated`,
`local protocol/stub`, `local HTTP smoke (runtime named)`, and
`external live provider` only when actual external evidence exists.

The PDF named in prior repository assessments is not committed in this
checkout. Links above therefore trace repository-identified represented
requirements, not independently verified PDF page contents.
