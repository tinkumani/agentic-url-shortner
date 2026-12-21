# Evidence Index

This index records validation observed on 2026-12-20. It is not a claim of
clean-checkout or JDK 21 evidence: the repository target is JDK 21, while the
available development runtime observed here was Java 27.0.1.1.

| Time (2026-12-20) | Commit/worktree | Command | Environment | Result | Output |
|---|---|---|---|---|---|
| 16:50/16:51 | HEAD `b40ec25eca73`; working tree contained pre-existing and focused-pass changes | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src python3 -m pytest -p no:cacheprovider -q orchestrator/tests/test_orchestrator.py` | macOS; Python 3.13.2 | PASS; 32 tests | pytest console |
| 16:51 | HEAD `b40ec25eca73`; working tree contained pre-existing and focused-pass changes | `./mvnw -q test` | macOS; Java 27.0.1.1; Maven 3.9.11 | PASS; 15 tests, 0 failures/errors/skipped | Maven console and `url-shortener/target/surefire-reports/` |
| 16:51 | HEAD `b40ec25eca73`; working tree contained pre-existing and focused-pass changes | `python3 scripts/reconcile_contract.py` | macOS; Python 3.13.2 | PASS repository-only reconciliation; no route differences | script JSON; runtime comparison not performed |

Commands should be rerun and this index updated for a clean checkout or JDK 21
environment. Historical run directories under `runs/` are not current evidence
unless individually identified and reproduced.
