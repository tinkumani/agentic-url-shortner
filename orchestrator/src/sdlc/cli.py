import argparse
import json
import os
from pathlib import Path

from .engine import Engine
from .providers import (
    MockProvider, LocalEngineeringProvider, ClaudeProvider,
    AnthropicProvider, OpenAIProvider,
)


def main():
    parser = argparse.ArgumentParser(prog="python -m sdlc")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    run = sub.add_parser("run")
    run.add_argument("--scenario", required=True)
    run.add_argument("--provider", choices=["mock", "local-engineering", "claude",
                                             "anthropic", "openai"], default="mock")
    status = sub.add_parser("status"); status.add_argument("--run-id", required=True)
    for name in ("approve", "reject", "request-changes"):
        cmd = sub.add_parser(name); cmd.add_argument("--run-id", required=True)
        cmd.add_argument("--task-id", required=True)
        if name == "approve":
            cmd.add_argument("--artifact-version", type=int)
            cmd.add_argument("--rationale", required=True)
            cmd.add_argument("--role", default="human-reviewer")
        if name in ("reject", "request-changes"): cmd.add_argument("--reason", required=True)
    rework = sub.add_parser("rework"); rework.add_argument("--run-id", required=True)
    rework.add_argument("--task-id", required=True)
    cancel = sub.add_parser("cancel"); cancel.add_argument("--run-id", required=True)
    cancel.add_argument("--reason", default="cancel requested")
    resume = sub.add_parser("resume"); resume.add_argument("--run-id", required=True)
    metrics = sub.add_parser("metrics"); metrics.add_argument("--run-id", required=True)
    release = sub.add_parser("release-approve")
    release.add_argument("--run-id", required=True)
    release.add_argument("--rationale", required=True)
    audit = sub.add_parser("audit"); audit.add_argument("--run-id", required=True)
    audit.add_argument("--verify", action="store_true")
    audit.add_argument("--completeness", action="store_true")
    graph = sub.add_parser("graph"); graph.add_argument("--run-id", required=True)
    replan = sub.add_parser("replan"); replan.add_argument("--run-id", required=True)
    replan.add_argument("--changed-task-id", required=True)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[3]
    workflows = root / "workflows"
    run_dir = Path(os.environ.get("SDLC_RUN_DIR", root / "runs"))

    if args.command == "init":
        print("Repository initialized for SDLC orchestration")
        return
    if args.command == "run":
        providers = {"mock": MockProvider, "local-engineering": LocalEngineeringProvider,
                     "claude": ClaudeProvider,
                     "anthropic": AnthropicProvider, "openai": OpenAIProvider}
        provider = providers[args.provider]()
        engine = Engine(run_dir, provider)
        workflow = workflows / f"{args.scenario}.yaml"
        run_id = engine.init(workflow)
        engine.run(run_id)
        print(run_id)
        return
    if args.command == "resume":
        provider_name = Engine(run_dir).status(args.run_id).get("provider")
        providers = {"mock": MockProvider, "local-engineering": LocalEngineeringProvider,
                     "claude": ClaudeProvider,
                     "anthropic": AnthropicProvider, "openai": OpenAIProvider}
        if provider_name not in providers:
            parser.error(f"cannot resume unknown provider {provider_name!r}")
        engine = Engine(run_dir, providers[provider_name]())
    else:
        engine = Engine(run_dir)
    if args.command == "status":
        print(json.dumps(engine.status(args.run_id), indent=2))
    elif args.command == "approve":
        engine.approve(args.run_id, args.task_id, artifact_version=args.artifact_version,
                       rationale=args.rationale, role=args.role)
    elif args.command == "resume":
        engine.run(args.run_id)
    elif args.command == "metrics":
        print(json.dumps(engine.metrics(args.run_id), indent=2))
    elif args.command == "release-approve":
        print(json.dumps(engine.release_approve(args.run_id, args.rationale), indent=2))
    elif args.command == "audit":
        path = run_dir / args.run_id / "audit.jsonl"
        if args.verify:
            print(json.dumps(Engine(run_dir).verify_audit(args.run_id), indent=2))
        elif args.completeness:
            print(json.dumps(Engine(run_dir).audit_completeness(args.run_id), indent=2))
        else:
            print(path.read_text() if path.exists() else "")
    elif args.command == "graph":
        state = engine.status(args.run_id)
        print(json.dumps({"run_id": args.run_id,
                          "tasks": {task_id: {"state": item["state"],
                                              "depends_on": item["task"].get("depends_on", [])}
                                    for task_id, item in state["tasks"].items()}}, indent=2))
    elif args.command == "replan":
        print(json.dumps(engine.replan(args.run_id, args.changed_task_id)))
    elif args.command == "reject":
        engine.reject(args.run_id, args.task_id, rationale=args.reason)
    elif args.command == "request-changes":
        engine.request_changes(args.run_id, args.task_id, rationale=args.reason)
    elif args.command == "rework":
        engine.rework(args.run_id, args.task_id)
    elif args.command == "cancel":
        print(json.dumps(engine.cancel(args.run_id, args.reason)))


if __name__ == "__main__":
    main()
