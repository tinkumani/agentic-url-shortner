# Demo Script

1. Run `scripts/check_environment.sh`; use JDK 21 and Maven 3.
2. Run `mvn -f url-shortener/pom.xml test`.
3. Run `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=orchestrator/src python3 -m pytest -p no:cacheprovider -q orchestrator/tests`.
4. Run the deterministic local workflow in [local-engineering-scenarios.md](local-engineering-scenarios.md), approve its release gate, and inspect its run-workspace source/tests and release manifest.
5. Run `scripts/http_smoke.sh` and `scripts/restart_contract_smoke.sh` to exercise the Java service locally.

Do not present deterministic source-defined runs as LLM/live-provider execution.
The local brownfield exercise modifies its own baseline artifact, not the
repository's Java service. External provider and hosted-CI evidence remain
unavailable.
