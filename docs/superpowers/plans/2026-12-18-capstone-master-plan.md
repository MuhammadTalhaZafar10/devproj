# Capstone master plan (latestreq.pdf, due 2026-12-19 23:59 PKT)

Boss: Fable (plans, checks, merges). Workers: Sonnet for build work, Haiku for narrow checks,
Opus for the final independent review. Machine: 4 cores, 6.5 GB RAM, about 6 GB free disk, so
at most one Docker or Angular build runs at a time.

## Target layout

```
backend-php/   PHP 8 API (Slim 4, SQLite, Composer, PHPStan, PHPUnit, Dockerfile, .dockerignore)
ml-service/    Python Flask inference service (today's backend/, moved in wave 2)
frontend/      Angular 19 (auth, catalog, prediction, history; ESLint; unit + E2E tests)
dataset/       sample CSVs, data dictionary, preprocessing scripts, building catalog
ansible/       inventory.ini, install_monitoring.yml, run log
paper/         LaTeX source + Journal_Manuscript.pdf
.github/workflows/  backend-ci.yml, frontend-ci.yml, integration-e2e.yml (+ ml-ci.yml, pages.yml)
compose.yaml, .env.example, README.md
```

## Runtime architecture

Browser -> frontend (nginx, container port 80) -> `/api/*` -> backend-php (Apache, port 80)
-> `http://ml-service:5000` (Flask + LightGBM). One custom bridge network `bdg2-net`.
Container names: `bdg2-frontend`, `bdg2-php`, `bdg2-ml`. Host ports: frontend 80 (and 4200),
PHP 8080, ML not published. Images tagged `v1.0.0` and `latest`.

## PHP API contract (all under `/api`, JSON in and out)

Errors: `{"error": "<message>"}` with a 4xx/5xx status. Auth: `Authorization: Bearer <token>`,
an opaque random token stored in SQLite; passwords stored with `password_hash`.

| Method and path | Auth | Request | Success response |
|---|---|---|---|
| GET `/api/health` | no | | 200 `{"status":"ok","service":"backend-php","version":"1.0.0","ml":{"reachable":bool,"model_loaded":bool}}` |
| POST `/api/auth/register` | no | `{"name","email","password"}` (password >= 8 chars) | 201 `{"user":{"id","name","email"},"token"}`; 409 if email taken; 422 on bad input |
| POST `/api/auth/login` | no | `{"email","password"}` | 200 `{"user":{...},"token"}`; 401 on bad credentials |
| GET `/api/auth/me` | yes | | 200 `{"user":{...}}`; 401 without a valid token |
| POST `/api/auth/logout` | yes | | 204 |
| GET `/api/buildings` | no | query `site`, `use`, `class`, `q`, `page` (1), `per_page` (20, max 100) | 200 `{"items":[Building],"total","page","per_page","sites":[..],"uses":[..]}` |
| GET `/api/buildings/{id}` | no | | 200 `BuildingDetail`; 404 |
| POST `/api/predictions` | yes | `{"building_id"?: string, "hourly_kwh"?: number[168], "week_start"?: "YYYY-MM-DD"}`. With only `building_id`, PHP uses that building's `sample_week`. | 201 `Prediction` |
| GET `/api/predictions` | yes | | 200 `{"items":[Prediction]}` newest first, the caller's own only |
| GET `/api/predictions/{id}` | yes | | 200 `Prediction`; 404 if missing or another user's |
| POST `/api/predict` | no | same body the ML service takes | ML response passed through, not stored |
| GET `/api/model-info`, `/api/results`, `/api/novelty`, `/api/examples` | no | | ML response passed through (status code too) |

`Building` = `{"building_id","site_id","primary_use","sqm","performance_class","eui_kwh_m2_yr"}`.
`BuildingDetail` = `Building` + `{"sample_week":{"week_start":"YYYY-MM-DD","hourly_kwh":[168 numbers]}}`.
`Prediction` = `{"id","building_id"|null,"predicted_class","probabilities":{"Low","Medium","High"},
"actual_class"|null,"correct"|null,"explanation":[...],"created_at"}`.
If the ML service is down, prediction and pass-through routes answer 502 `{"error":"ML service unavailable"}`.

Environment variables (PHP): `ML_SERVICE_URL` (default `http://ml-service:5000`), `DB_PATH`
(default `/var/www/storage/app.sqlite`), `CATALOG_PATH` (default `/var/www/data/buildings_catalog.json`),
`CORS_ORIGINS` (comma list), `APP_ENV`.

ML service (unchanged): `GET /health`, `/model-info`, `/results`, `/novelty`, `/examples`,
`POST /predict` with `{"hourly_kwh":[168], "week_start"?}` returning
`{"prediction", "probabilities", "explanation", ...}`.

## Waves

1. (parallel) PHP backend; frontend pages + lint; dataset folder + catalog.
2. (serial, Docker) move backend/ to ml-service/; compose + .env + tags; three workflows with a
   deploy job gated on E2E; Playwright E2E; Ansible files, run and log.
3. Branches and pull requests; green runs and screenshots; AWS EC2 (needs the owner's AWS
   account); paper in journal format with the new section; README.
4. Independent Opus review against latestreq.pdf; fixes; final push.

## Known external dependency

Module 4 needs an AWS account (card and phone verification). Everything up to "run one
script with AWS keys" is prepared without it.
