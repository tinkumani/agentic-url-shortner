#!/usr/bin/env python3
"""Repository-only reconciliation of controller route declarations and committed OpenAPI JSON."""
import json
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / "url-shortener/src/main/java/com/example/shortener/UrlController.java"
OPENAPI = ROOT / "docs/openapi.json"


def spring_routes(text):
    operations = set()
    pattern = re.compile(r'@(Get|Post|Put|Patch|Delete)Mapping(?:\(\s*"([^"]*)"\))?')
    for match in pattern.finditer(text):
        method = match.group(1).lower()
        route = (match.group(2) or "").strip()
        if route:
            route = route if route.startswith("/") else "/" + route
            operations.add((method, route))
    return operations


def openapi_routes(document):
    operations = set()
    for route, path_item in document.get("paths", {}).items():
        for method in ("get", "post", "put", "patch", "delete"):
            if method in path_item:
                operations.add((method, route))
    return operations


def main():
    runtime_url = sys.argv[1] if len(sys.argv) > 1 else None
    if not CONTROLLER.exists() or not OPENAPI.exists():
        raise SystemExit("contract reconciliation inputs missing")
    source_operations = spring_routes(CONTROLLER.read_text(encoding="utf-8"))
    committed_operations = openapi_routes(json.loads(OPENAPI.read_text(encoding="utf-8")))
    missing_from_openapi = sorted(source_operations - committed_operations)
    missing_from_source = sorted(committed_operations - source_operations)
    required_p0 = {
        ("post", "/api/v1/urls"),
        ("get", "/api/v1/urls/{code}"),
        ("delete", "/api/v1/urls/{code}"),
        ("get", "/{code}"),
        ("get", "/api/v1/urls/{code}/analytics"),
    }
    matrix = [
        {
            "operation": f"{method.upper()} {route}",
            "p0": (method, route) in required_p0,
            "controller": (method, route) in source_operations,
            "committed_openapi": (method, route) in committed_operations,
        }
        for method, route in sorted(required_p0)
    ]
    result = {
        "controller_operations": [f"{method.upper()} {route}" for method, route in sorted(source_operations)],
        "committed_openapi_operations": [f"{method.upper()} {route}" for method, route in sorted(committed_operations)],
        "p0_contract_matrix": matrix,
        "missing_from_committed_openapi": [f"{method.upper()} {route}" for method, route in missing_from_openapi],
        "missing_from_controller": [f"{method.upper()} {route}" for method, route in missing_from_source],
        "repository_only": True,
        "runtime_not_compared": runtime_url is None,
    }
    if runtime_url:
        runtime_url = runtime_url.rstrip("/") + "/v3/api-docs"
        try:
            with urllib.request.urlopen(runtime_url, timeout=5) as response:
                runtime_document = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, TimeoutError) as ex:
            print(json.dumps({"error": f"runtime OpenAPI unavailable: {ex}"}, indent=2), file=sys.stderr)
            return 2
        runtime_operations = openapi_routes(runtime_document)
        runtime_missing_from_committed = sorted(runtime_operations - committed_operations)
        committed_missing_from_runtime = sorted(committed_operations - runtime_operations)
        result.update({
            "runtime_url": runtime_url,
            "runtime_operations": [f"{method.upper()} {route}" for method, route in sorted(runtime_operations)],
            "runtime_missing_from_committed_openapi": [
                f"{method.upper()} {route}" for method, route in runtime_missing_from_committed
            ],
            "committed_missing_from_runtime": [
                f"{method.upper()} {route}" for method, route in committed_missing_from_runtime
            ],
            "repository_only": False,
            "runtime_not_compared": False,
        })
        if runtime_missing_from_committed or committed_missing_from_runtime:
            print(json.dumps(result, indent=2))
            return 1
    print(json.dumps(result, indent=2))
    if missing_from_openapi or missing_from_source:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
