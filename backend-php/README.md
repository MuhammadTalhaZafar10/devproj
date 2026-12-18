# backend-php

PHP 8.2+ REST API (Slim 4, PDO SQLite) for the BDG2 building energy classification capstone.
It handles users, bearer-token sessions, the building catalog and stored predictions, and calls
the Python ML service for the classification itself. The Angular app talks only to this API.

Routes are listed under "PHP API contract" in
`docs/superpowers/plans/2026-12-18-capstone-master-plan.md`.

## Install

```bash
composer install
```

Needs PHP 8.2 or newer with `curl`, `mbstring`, `pdo_sqlite` and `zip`.

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `ML_SERVICE_URL` | `http://ml-service:5000` | Base URL of the Flask service |
| `DB_PATH` | `/var/www/storage/app.sqlite` | SQLite file, created on first use |
| `CATALOG_PATH` | `/var/www/data/buildings_catalog.json` | Building catalog JSON |
| `CORS_ORIGINS` | `http://localhost,http://localhost:4200` | Comma separated allowed origins |
| `APP_ENV` | `prod` | `dev` adds error details and traces to 500 responses |

Relative paths are resolved against this folder.

## Run locally

```bash
DB_PATH=storage/app.sqlite CATALOG_PATH=data/buildings_catalog.json \
ML_SERVICE_URL=http://127.0.0.1:5000 APP_ENV=dev \
php -S 127.0.0.1:8080 -t public
curl http://127.0.0.1:8080/api/health
```

## Quality checks

```bash
composer lint   # php -l over src, public, tests
composer stan   # PHPStan level 8
composer test   # PHPUnit (in-process app, temporary SQLite file, fake ML client)
```

## Docker

```bash
docker build -t bdg2-php:v1.0.0 .
docker run --rm -p 8080:80 -e ML_SERVICE_URL=http://host.docker.internal:5000 bdg2-php:v1.0.0
```

Mount a volume on `/var/www/storage` to keep users and predictions across restarts. The real
catalog replaces `data/buildings_catalog.json` (about 1,470 buildings); the file in this
repository is a three-building fixture.
