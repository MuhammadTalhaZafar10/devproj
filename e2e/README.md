# End-to-end tests

Playwright browser tests and a curl smoke script for the three-service stack
(Angular frontend, PHP API, Python ML service).

## Run locally

Start the stack from the repository root and wait until all containers are healthy:

    docker compose up -d --build
    docker compose ps

API smoke test (needs only bash, curl and python3):

    bash e2e/smoke.sh

Browser tests:

    cd e2e
    npm ci
    npx playwright install --with-deps chromium
    npx playwright test
    npx playwright show-report

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `E2E_BASE_URL` | `http://localhost` | Playwright (frontend; `/api` is proxied to PHP) |
| `E2E_CORS_ORIGIN` | unset | CORS preflight test, skipped when unset |
| `FRONTEND_URL` | `http://localhost` | smoke.sh |
| `PHP_URL` | `http://localhost:8080` | smoke.sh |

Tests: `auth` (register, logout, wrong password, login), `catalog` (list, search, detail),
`research-flow` (classify a building, history, API check) and `api` (health, 401, pagination,
prediction, CORS).

The same checks run in CI in `.github/workflows/integration-e2e.yml`; the deploy job only starts
when they pass.
