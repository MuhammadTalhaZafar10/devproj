#!/usr/bin/env bash
# Deploy the stack to the instance made by ec2_provision.sh.
#   ./deploy/ec2_deploy.sh <public-ip> [branch]        (branch defaults to main)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IP="${1:-}"
BRANCH="${2:-main}"
REPO_URL="https://github.com/MuhammadTalhaZafar10/devproj.git"
KEY_FILE="${KEY_FILE:-$HERE/bdg2-key.pem}"

[[ "$IP" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || { echo "usage: $0 <public-ip> [branch]" >&2; exit 2; }
[ -f "$KEY_FILE" ] || { echo "SSH key $KEY_FILE not found (run ec2_provision.sh first)" >&2; exit 1; }

SSH_OPTS=(-i "$KEY_FILE" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 -o ServerAliveInterval=30)
remote() { ssh "${SSH_OPTS[@]}" "ubuntu@$IP" "$@"; }

echo "Waiting for SSH and for the first-boot Docker install on $IP ..."
for _ in $(seq 1 60); do
  if remote 'test -f /var/lib/bdg2-ready' 2>/dev/null; then break; fi
  sleep 10
done
remote 'test -f /var/lib/bdg2-ready' || { echo "Instance is not ready after 10 minutes (see /var/log/bdg2-bootstrap.log on it)." >&2; exit 1; }

echo "Cloning or updating $REPO_URL ($BRANCH) and starting the stack ..."
# The unquoted heredoc expands REPO_URL, BRANCH and IP here; everything else is escaped for the server.
remote 'bash -s' <<REMOTE
set -euo pipefail
cd "\$HOME"
if [ -d devproj/.git ]; then
  git -C devproj fetch --depth 1 origin "$BRANCH"
  git -C devproj checkout -B "$BRANCH" FETCH_HEAD
else
  git clone --depth 1 --branch "$BRANCH" "$REPO_URL" devproj
fi
cd devproj
cat > .env <<ENVFILE
APP_VERSION=v1.0.0
FRONTEND_PORT=80
PHP_PORT=8080
APP_ENV=prod
ML_SERVICE_URL=http://ml-service:5000
DB_PATH=/var/www/storage/app.sqlite
CATALOG_PATH=/var/www/data/buildings_catalog.json
CORS_ORIGINS=http://$IP,http://localhost
WEB_CONCURRENCY=1
ENVFILE
sudo docker compose up -d --build

echo "Waiting for the three containers to become healthy ..."
for _ in \$(seq 1 60); do
  bad=0
  for c in bdg2-ml bdg2-php bdg2-frontend; do
    [ "\$(sudo docker inspect -f '{{.State.Health.Status}}' "\$c" 2>/dev/null)" = healthy ] || bad=1
  done
  [ "\$bad" = 0 ] && break
  sleep 5
done
sudo docker compose ps
[ "\$bad" = 0 ] || { echo "Containers did not become healthy" >&2; exit 1; }
REMOTE

echo
echo "Checking the public URL from this machine ..."
fail=0
check() {
  local code
  code="$(curl -sS -o /tmp/bdg2_check.out -w '%{http_code}' --max-time 20 "$1" || true)"
  echo "$code  $1"
  head -c 300 /tmp/bdg2_check.out; echo
  [ "$code" = 200 ] || fail=1
}
check "http://$IP/"
check "http://$IP/api/health"
check "http://$IP/api/buildings?per_page=1"
rm -f /tmp/bdg2_check.out
[ "$fail" = 0 ] && echo "OK: the app is live at http://$IP/" || { echo "One or more checks failed." >&2; exit 1; }
