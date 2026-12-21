#!/usr/bin/env bash
set -euo pipefail

fail=0
java_version=$(java -version 2>&1 | head -1 || true)
if [[ "$java_version" =~ \"21([.\"]|$) ]]; then
  echo "Java: OK ($java_version)"
else
  echo "Java: supported JDK 21 required (found: $java_version)" >&2
  fail=1
fi

python_version=$(python3 --version 2>&1 || true)
if python3 - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
then
  echo "Python: OK ($python_version)"
else
  echo "Python: 3.11+ required (found: $python_version)" >&2
  fail=1
fi

if command -v mvn >/dev/null 2>&1; then
  maven_version=$(mvn -version 2>&1 || true)
  maven_first_line=${maven_version%%$'\n'*}
  if [[ "$maven_first_line" =~ Apache\ Maven\ 3\. ]]; then
    echo "Maven: OK ($maven_first_line)"
  else
    echo "Maven: Maven 3 required (found: $maven_first_line)" >&2
    fail=1
  fi
else
  echo "Maven: missing" >&2
  fail=1
fi
exit "$fail"
