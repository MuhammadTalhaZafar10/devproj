#!/usr/bin/env bash
# API smoke test: curl + python3 JSON checks, no jq needed.
# Usage: FRONTEND_URL=http://localhost PHP_URL=http://localhost:8080 bash e2e/smoke.sh
set -euo pipefail

FRONTEND_URL="${FRONTEND_URL:-http://localhost}"
PHP_URL="${PHP_URL:-http://localhost:8080}"
EMAIL="smoke-$(date +%s)-$RANDOM@example.com"
PASSWORD='Smoke-Passw0rd!'

pass() { echo "PASS: $1"; }
fail() { echo "FAIL: $1" >&2; exit 1; }

# json_get <json> <python expression on d>; prints the value.
json_get() { python3 -c 'import json,sys; d=json.loads(sys.argv[1]); print(eval(sys.argv[2]))' "$1" "$2"; }
# json_ok <json> <python expression on d>; exit 0 when truthy.
json_ok() { python3 -c 'import json,sys; d=json.loads(sys.argv[1]); sys.exit(0 if eval(sys.argv[2]) else 1)' "$1" "$2" 2>/dev/null; }

# check <label> <json> <expression>
check() { json_ok "$2" "$3" && pass "$1" || fail "$1 (response: ${2:0:300})"; }

get()  { curl -fsS --max-time 60 "$@"; }

# 1. health through both ports
body=$(get "$PHP_URL/api/health") || fail "health via PHP port"
check "health via PHP port ($PHP_URL), ML reachable" "$body" "d['status']=='ok' and d['ml']['reachable'] is True"
body=$(get "$FRONTEND_URL/api/health") || fail "health via frontend proxy"
check "health via frontend proxy ($FRONTEND_URL)" "$body" "d['status']=='ok'"

# 2. frontend index
get "$FRONTEND_URL/" | grep -q '<app-root' && pass "frontend index contains <app-root" || fail "frontend index contains <app-root"

# 3. register
body=$(get -X POST "$PHP_URL/api/auth/register" -H 'Content-Type: application/json' \
  -d "{\"name\":\"Smoke Test\",\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}") || fail "register"
check "register" "$body" "d['token'] and d['user']['email']=='$EMAIL'"

# 4. login
body=$(get -X POST "$PHP_URL/api/auth/login" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}") || fail "login"
check "login" "$body" "bool(d['token'])"
TOKEN=$(json_get "$body" "d['token']")

# 5. list buildings
body=$(get "$PHP_URL/api/buildings?per_page=5") || fail "list buildings"
check "list buildings (5 items, total > 0)" "$body" "len(d['items'])==5 and d['total']>0"
BUILDING_ID=$(json_get "$body" "d['items'][0]['building_id']")

# 6. building detail
body=$(get "$PHP_URL/api/buildings/$BUILDING_ID") || fail "building detail"
check "building detail $BUILDING_ID (168-hour sample week)" "$body" "d['building_id']=='$BUILDING_ID' and len(d['sample_week']['hourly_kwh'])==168"

# 7. create prediction
body=$(get -X POST "$PHP_URL/api/predictions" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d "{\"building_id\":\"$BUILDING_ID\"}") || fail "create prediction"
check "create prediction" "$body" "d['predicted_class'] in ('Low','Medium','High') and abs(sum(d['probabilities'].values())-1)<0.02"
PRED_ID=$(json_get "$body" "d['id']")

# 8. history contains it
body=$(get "$PHP_URL/api/predictions" -H "Authorization: Bearer $TOKEN") || fail "prediction history"
check "history contains prediction $PRED_ID" "$body" "any(str(i['id'])=='$PRED_ID' for i in d['items'])"

# 9. pass-through results
body=$(get "$PHP_URL/api/results") || fail "pass-through /api/results"
check "pass-through /api/results returns JSON" "$body" "isinstance(d,(dict,list))"

echo "All smoke checks passed."
