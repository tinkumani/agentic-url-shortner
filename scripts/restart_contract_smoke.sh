#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

PORT=${PORT:-18082}
DB_BASE="url-shortener/data/restart-contract-smoke-$$"
DB_URL="jdbc:h2:file:./${DB_BASE};AUTO_SERVER=TRUE"
LOG_DIR=${SMOKE_LOG_DIR:-.}
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/restart-app.log"
JAR=(url-shortener/target/url-shortener-*.jar)

cleanup() {
  local status=$?
  if [[ -n "${APP_PID:-}" ]] && kill -0 "$APP_PID" 2>/dev/null; then
    kill "$APP_PID" 2>/dev/null || true
    wait "$APP_PID" 2>/dev/null || true
  fi
  rm -f "$DB_BASE"*
  if (( status != 0 )); then
    echo "Restart smoke failed; application log follows:" >&2
    [[ -f "$LOG" ]] && cat "$LOG" >&2
  elif [[ -z "${SMOKE_LOG_DIR:-}" ]]; then
    rm -f "$LOG"
  fi
}
trap cleanup EXIT

rm -f "$DB_BASE"* "$LOG"
echo "Building application package for persistence restart smoke"
mvn -B -f url-shortener/pom.xml package -DskipTests
[[ -f "${JAR[0]}" ]] || { echo "Packaged application JAR not found" >&2; exit 1; }
java -jar "${JAR[0]}" --server.port="$PORT" --spring.datasource.url="$DB_URL" --spring.datasource.username=sa --spring.datasource.password= >"$LOG" 2>&1 &
APP_PID=$!
for _ in $(seq 1 60); do
  if curl -fsS "http://localhost:$PORT/actuator/health" >/dev/null; then break; fi
  kill -0 "$APP_PID" 2>/dev/null || { cat "$LOG" >&2; exit 1; }
  sleep 0.5
done
curl -fsS "http://localhost:$PORT/actuator/health" >/dev/null
CREATE=$(curl -fsS -H 'Content-Type: application/json' -H 'Idempotency-Key: restart-contract' -d '{"originalUrl":"https://example.com/restart-contract","customAlias":"restartContract"}' "http://localhost:$PORT/api/v1/urls")
printf '%s' "$CREATE" | jq -e '.shortCode == "restartContract"' >/dev/null
curl -sS -o /dev/null -D - "http://localhost:$PORT/restartContract" | grep -q '^Location: https://example.com/restart-contract'
kill "$APP_PID"
wait "$APP_PID" 2>/dev/null || true
unset APP_PID

java -jar "${JAR[0]}" --server.port="$PORT" --spring.datasource.url="$DB_URL" --spring.datasource.username=sa --spring.datasource.password= >>"$LOG" 2>&1 &
APP_PID=$!
for _ in $(seq 1 60); do
  if curl -fsS "http://localhost:$PORT/actuator/health" >/dev/null; then break; fi
  kill -0 "$APP_PID" 2>/dev/null || { cat "$LOG" >&2; exit 1; }
  sleep 0.5
done
curl -fsS "http://localhost:$PORT/api/v1/urls/restartContract" | jq -e '.originalUrl == "https://example.com/restart-contract"' >/dev/null
curl -fsS "http://localhost:$PORT/api/v1/urls/restartContract/analytics" | jq -e '.totalClicks == 1' >/dev/null
HEADERS=$(curl -sS -o /dev/null -D - "http://localhost:$PORT/restartContract")
printf '%s' "$HEADERS" | grep -q '^HTTP/1.1 302'
printf '%s' "$HEADERS" | grep -qi '^Location: https://example.com/restart-contract'
echo 'Restart contract smoke PASS: URL, redirect, and click analytics survived application restart'
