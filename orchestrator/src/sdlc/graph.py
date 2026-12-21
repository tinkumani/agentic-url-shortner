import yaml


def load_workflow(path):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict) or "tasks" not in data:
        raise ValueError("workflow must contain tasks")
    return data


def validate_dag(workflow):
    tasks = workflow["tasks"]
    ids = {t["id"] for t in tasks}
    if len(ids) != len(tasks):
        raise ValueError("duplicate task id")
    for task in tasks:
        missing = set(task.get("depends_on", [])) - ids
        if missing:
            raise ValueError(f"task {task['id']} missing dependencies: {sorted(missing)}")

    visiting, visited = set(), set()

    def visit(task_id):
        if task_id in visiting:
            raise ValueError("cycle detected")
        if task_id in visited:
            return
        visiting.add(task_id)
        task = next(t for t in tasks if t["id"] == task_id)
        for dep in task.get("depends_on", []):
            visit(dep)
        visiting.remove(task_id)
        visited.add(task_id)

    for task in tasks:
        visit(task["id"])

    # Gates are explicit workflow control points. Task references must be
    # members of the DAG so gate checks remain auditable and cannot drift.
    for gate_name in ("entry_gates", "exit_gates"):
        for gate in workflow.get(gate_name, []):
            if isinstance(gate, str):
                gate_tasks = [gate]
            elif isinstance(gate, dict):
                gate_tasks = gate.get("tasks", [])
            else:
                raise ValueError(f"{gate_name} must contain gate names or objects")
            missing = set(gate_tasks) - ids
            if missing:
                raise ValueError(f"{gate_name} missing task references: {sorted(missing)}")
    return True
