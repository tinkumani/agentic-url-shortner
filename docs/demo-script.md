# Demo Script

1. Run `./mvnw test`.
2. Run `cd orchestrator && PYTHONPATH=src python3 -m pytest -q`.
3. Run `cd orchestrator && PYTHONPATH=src python3 -m sdlc run --scenario greenfield --provider mock`.
4. Record the run ID printed by the CLI.
5. Inspect `runs/<run-id>/state.json` and `runs/<run-id>/audit.jsonl`.
6. Start the application with `./mvnw -pl url-shortener spring-boot:run`.
7. Create a URL and retrieve, redirect and deactivate it using the API.

Do not report Scenario B/C as complete unless their real implementation and evidence exist; this repository currently contains partial scenario workflows and mock task execution.
