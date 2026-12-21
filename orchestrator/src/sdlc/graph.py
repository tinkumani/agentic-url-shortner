import re

import yaml


def load_workflow(path):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict) or "tasks" not in data:
        raise ValueError("workflow must contain tasks")
    return data


def _validate_gates(workflow, gate_name, task_ids):
    gates = workflow.get(gate_name, [])
    if not isinstance(gates, list):
        raise ValueError(f"{gate_name} must be a list")

    covered = set()
    gate_ids = set()
    for gate in gates:
        if isinstance(gate, str):
            gate_id = gate
            gate_tasks = [gate]
        elif isinstance(gate, dict):
            gate_id = gate.get("id")
            gate_tasks = gate.get("tasks")
            if not isinstance(gate_id, str) or not gate_id.strip():
                raise ValueError(f"{gate_name} gate must have a non-empty id")
            if not isinstance(gate_tasks, list) or not gate_tasks:
                raise ValueError(f"{gate_name} gate {gate_id} must have a non-empty tasks list")
            if any(not isinstance(task_id, str) or not task_id.strip() for task_id in gate_tasks):
                raise ValueError(f"{gate_name} gate {gate_id} has an invalid task reference")
        else:
            raise ValueError(f"{gate_name} must contain gate names or objects")

        if not gate_id.strip():
            raise ValueError(f"{gate_name} gate name must not be empty")
        if gate_id in gate_ids:
            raise ValueError(f"duplicate {gate_name} gate id: {gate_id}")
        gate_ids.add(gate_id)

        missing = set(gate_tasks) - task_ids
        if missing:
            raise ValueError(f"{gate_name} missing task references: {sorted(missing)}")
        covered.update(gate_tasks)
    return covered


def validate_dag(workflow):
    if not isinstance(workflow, dict):
        raise ValueError("workflow must be an object")
    tasks = workflow.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("workflow tasks must be a non-empty list")

    by_id = {}
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("each task must be an object")
        task_id = task.get("id")
        if not isinstance(task_id, str) or not task_id.strip() or task_id != task_id.strip():
            raise ValueError("task id must be a non-empty trimmed string")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", task_id):
            raise ValueError(f"task id contains unsafe characters: {task_id}")
        if task_id in by_id:
            raise ValueError(f"duplicate task id: {task_id}")
        by_id[task_id] = task

        dependencies = task.get("depends_on", [])
        if not isinstance(dependencies, list) or any(
                not isinstance(dep, str) or not dep.strip() or dep != dep.strip()
                for dep in dependencies):
            raise ValueError(f"task {task_id} depends_on must be a list of task ids")
        if len(set(dependencies)) != len(dependencies):
            raise ValueError(f"task {task_id} has duplicate dependencies")
        if task_id in dependencies:
            raise ValueError(f"task {task_id} cannot depend on itself")
        if "requires_approval" in task and not isinstance(task["requires_approval"], bool):
            raise ValueError(f"task {task_id} requires_approval must be a boolean")
        contract = task.get("agent_contract")
        if contract is not None:
            if not isinstance(contract, dict):
                raise ValueError(f"task {task_id} agent_contract must be an object")
            required = (
                "version", "role", "goal", "bounded_context", "allowed_inputs",
                "declared_outputs", "acceptance_criteria", "allowed_actions",
                "resource_limits",
            )
            missing = [name for name in required if name not in contract]
            if missing:
                raise ValueError(
                    f"task {task_id} agent_contract is missing fields: {sorted(missing)}"
                )
            if not isinstance(contract["version"], str) or not contract["version"].strip():
                raise ValueError(f"task {task_id} agent_contract version must be text")
            list_fields = (
                "allowed_inputs", "declared_outputs", "acceptance_criteria",
                "allowed_actions",
            )
            for name in list_fields:
                if not isinstance(contract[name], list) or not contract[name]:
                    raise ValueError(
                        f"task {task_id} agent_contract {name} must be a non-empty list"
                    )
            for name in ("role", "goal"):
                if not isinstance(contract[name], str) or not contract[name].strip():
                    raise ValueError(
                        f"task {task_id} agent_contract {name} must be text"
                    )
            bounded_context = contract["bounded_context"]
            if not (
                isinstance(bounded_context, str) and bounded_context.strip()
            ) and not (
                isinstance(bounded_context, list) and bounded_context
                and all(isinstance(item, str) and item.strip() for item in bounded_context)
            ):
                raise ValueError(
                    f"task {task_id} agent_contract bounded_context must be text or a non-empty list"
                )
            if not isinstance(contract["resource_limits"], dict):
                raise ValueError(
                    f"task {task_id} agent_contract resource_limits must be an object"
                )

        if "result_contract" in task:
            result_contract = task["result_contract"]
            if not isinstance(result_contract, dict):
                raise ValueError(f"task {task_id} result_contract must be an object")
            if "required_artifacts" in result_contract and not isinstance(
                    result_contract["required_artifacts"], list):
                raise ValueError(
                    f"task {task_id} result_contract required_artifacts must be a list"
                )
            if "required_fields" in result_contract and not isinstance(
                    result_contract["required_fields"], list):
                raise ValueError(
                    f"task {task_id} result_contract required_fields must be a list"
                )

        if "inputs" in task and "input_artifacts" in task:
            raise ValueError(f"task {task_id} cannot declare both inputs and input_artifacts")

    task_ids = set(by_id)
    for task_id, task in by_id.items():
        missing = set(task.get("depends_on", [])) - task_ids
        if missing:
            raise ValueError(f"task {task_id} missing dependencies: {sorted(missing)}")

    visiting, visited = set(), set()

    def visit(task_id):
        if task_id in visiting:
            raise ValueError("cycle detected")
        if task_id in visited:
            return
        visiting.add(task_id)
        for dep in by_id[task_id].get("depends_on", []):
            visit(dep)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in by_id:
        visit(task_id)

    ancestors = {}

    def get_ancestors(task_id):
        if task_id not in ancestors:
            result = set()
            for dep in by_id[task_id].get("depends_on", []):
                result.add(dep)
                result.update(get_ancestors(dep))
            ancestors[task_id] = result
        return ancestors[task_id]

    for task_id, task in by_id.items():
        declarations = task.get("input_artifacts", task.get("inputs", []))
        if isinstance(declarations, dict):
            inputs = declarations.items()
        elif isinstance(declarations, list):
            inputs = ((source, source) for source in declarations)
        else:
            raise ValueError(f"task {task_id} input contract must be a list or object")
        upstream_tasks = get_ancestors(task_id)
        for name, source in inputs:
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"task {task_id} input contract has an invalid name")
            if not isinstance(source, str) or not source.strip():
                raise ValueError(f"task {task_id} input {name} must name a source task")
            if source not in task_ids:
                raise ValueError(f"task {task_id} input {name} references unknown task {source}")
            if source not in upstream_tasks:
                raise ValueError(f"task {task_id} input {name} must reference an upstream dependency")

    entry_tasks = _validate_gates(workflow, "entry_gates", task_ids)
    exit_tasks = _validate_gates(workflow, "exit_gates", task_ids)
    roots = {task_id for task_id, task in by_id.items() if not task.get("depends_on", [])}
    sinks = task_ids - {dep for task in by_id.values() for dep in task.get("depends_on", [])}
    if entry_tasks and not roots.issubset(entry_tasks):
        raise ValueError(f"orphan root tasks not covered by entry_gates: {sorted(roots - entry_tasks)}")
    if exit_tasks and not sinks.issubset(exit_tasks):
        raise ValueError(f"orphan terminal tasks not covered by exit_gates: {sorted(sinks - exit_tasks)}")
    return True
