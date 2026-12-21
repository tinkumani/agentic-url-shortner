#!/usr/bin/env python3
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {".git", ".pytest_cache", "__pycache__", "target", "runs"}
EXCLUDED_SUFFIXES = {".pyc", ".log"}


def candidate_files():
    try:
        tracked = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z"],
            check=True, capture_output=True,
        ).stdout.split(b"\0")
        names = {item.decode("utf-8", "replace") for item in tracked if item}
    except (FileNotFoundError, subprocess.CalledProcessError):
        names = set()
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.suffix in EXCLUDED_SUFFIXES:
            continue
        names.add(relative.as_posix())
    return sorted(names)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    files = []
    for name in candidate_files():
        path = ROOT / name
        if path.is_file():
            files.append({"path": name, "sha256": sha256(path), "bytes": path.stat().st_size})
    manifest = {
        "schema_version": 1,
        "root": str(ROOT),
        "file_count": len(files),
        "files": files,
        "manifest_sha256": None,
    }
    encoded = json.dumps({key: value for key, value in manifest.items()
                          if key != "manifest_sha256"},
                         sort_keys=True, separators=(",", ":")).encode("utf-8")
    manifest["manifest_sha256"] = hashlib.sha256(encoded).hexdigest()
    output = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if len(sys.argv) > 1:
        destination = Path(sys.argv[1])
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(output, encoding="utf-8")
        print(destination)
    else:
        sys.stdout.write(output)


if __name__ == "__main__":
    main()
