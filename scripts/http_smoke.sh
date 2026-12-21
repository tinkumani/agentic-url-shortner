#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

PORT=18081
LOG=.http-smoke.log
rm -f "$LOG"
cleanup() {
  if [[ -n "${APP_PID:-}" ]] && kill -0 "$APP_PID" 2>/dev/null; then kill "$APP_PID"; wait "$APP_PID" 2>/dev/null || true; fi
  rm -f "$LOG"
}
trap cleanup EXIT

java -version >/dev/null
./mvnw -q -pl url-shortener -am package -DskipTests
JAR=(url-shortener/target/url-shortener-*.jar)
java -jar "${JAR[0]}" --server.port="$PORT" --spring.datasource.url='jdbc:h2:mem:http-smoke;DB_CLOSE_DELAY=-1' --spring.datasource.username=sa --spring.datasource.password= >"$LOG" 2>&1 &
APP_PID=$!

for _ in $(seq 1 60); do
  if curl -fsS "http://localhost:$PORT/actuator/health" >/dev/null; then break; fi
  if ! kill -0 "$APP_PID" 2>/dev/null; then cat "$LOG" >&2; exit 1; fi
  sleep 0.5
done
curl -fsS "http://localhost:$PORT/actuator/health" >/dev/null

CREATE=$(curl -fsS -H 'Content-Type: application/json' -H 'Idempotency-Key: smoke-key' -d '{"originalUrl":"https://example.com/http-smoke","customAlias":"smokeCheck"}' "http://localhost:$PORT/api/v1/urls")
printf '%s' "$CREATE" | jq -e '.shortCode == "smokeCheck"' >/dev/null
curl -fsS -H 'Content-Type: application/json' -H 'Idempotency-Key: smoke-key' -d '{"originalUrl":"https://example.com/http-smoke","customAlias":"smokeCheck"}' "http://localhost:$PORT/api/v1/urls" |
  jq -e '.shortCode == "smokeCheck"' >/dev/null
curl -sS -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d '{"originalUrl":"https://example.com/other","customAlias":"smokeCheck"}' "http://localhost:$PORT/api/v1/urls" |
  grep -Eq '^(409|400)$'
curl -fsS "http://localhost:$PORT/api/v1/urls/smokeCheck" | jq -e '.originalUrl == "https://example.com/http-smoke"' >/dev/null
HEADERS=$(curl -sS -o /dev/null -D - "http://localhost:$PORT/smokeCheck")
printf '%s' "$HEADERS" | grep -q '^HTTP/1.1 302'
printf '%s' "$HEADERS" | grep -qi '^Location: https://example.com/http-smoke'
curl -fsS "http://localhost:$PORT/api/v1/urls/smokeCheck/analytics" | jq -e '.totalClicks >= 1' >/dev/null
curl -sS -o /dev/null -w '%{http_code}' "http://localhost:$PORT/unknown-code" | grep -q '^404$'
curl -sS -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d '{"originalUrl":"ftp://example.com"}' "http://localhost:$PORT/api/v1/urls" | grep -q '^400$'
curl -fsS -X DELETE "http://localhost:$PORT/api/v1/urls/smokeCheck" >/dev/null
curl -sS -o /dev/null -w '%{http_code}' "http://localhost:$PORT/smokeCheck" | grep -q '^410$'
echo 'HTTP smoke PASS: health, create/details, idempotency/collision, redirect, analytics, unknown, invalid, deactivate'
