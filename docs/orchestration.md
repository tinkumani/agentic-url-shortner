# Orchestration

The orchestrator is a Python/DAG engine that persists JSON state, schedules dependency-ready tasks, executes eligible work in a thread pool, and appends JSONL audit events. Workflow YAML is validated for dependencies and cycles. State transitions are defined in code.

The mock provider enables deterministic offline demonstrations. The Claude adapter invokes the CLI; if unavailable or unauthenticated it fails clearly rather than representing the run as Claude execution. Mock and real provider runs are identified in task results and audit evidence.

This prototype is not production orchestration: it has limited durable transaction isolation and its mock workflow tasks do not perform all engineering operations described in the master prompt.
