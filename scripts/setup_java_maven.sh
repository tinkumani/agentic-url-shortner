#!/usr/bin/env bash
set -euo pipefail

if command -v brew >/dev/null 2>&1; then
  brew install --cask temurin@21
  brew install maven
  if [[ -x /usr/libexec/java_home ]]; then
    export JAVA_HOME=$(/usr/libexec/java_home -v 21)
    export PATH="$JAVA_HOME/bin:$PATH"
  fi
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y openjdk-21-jdk maven
else
  echo "No supported package manager found. Install JDK 21 and Maven 3, then rerun scripts/check_environment.sh." >&2
  exit 1
fi

scripts/check_environment.sh
if [[ -n "${JAVA_HOME:-}" ]]; then
  printf 'For this shell, use: export JAVA_HOME=%q; export PATH="$JAVA_HOME/bin:$PATH"\n' "$JAVA_HOME"
fi
