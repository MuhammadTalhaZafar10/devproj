# Environment and reproducibility notes

## PHP API (`backend-php/`)
- PHP 8.2 or newer (developed on 8.2, CI and the image use 8.3) with `pdo_sqlite`, `mbstring` and `curl`. Composer 2.
- Slim 4, PHPStan (level 8) and PHPUnit; see `backend-php/README.md`.

## Model service (Python package `backend/`, image built from `ml-service/Dockerfile`)
- Python 3.11 or newer (developed on 3.11.2, CI uses 3.12).
- Key packages (see `backend/requirements.txt`): Flask, pandas, numpy, scikit-learn, LightGBM, XGBoost, joblib, pyarrow, pytest.
- Training scripts use 4 CPU threads. Do not run two training jobs at once: LightGBM and XGBoost slow down by orders of magnitude when threads are oversubscribed.

## Frontend (`frontend/`)
- Angular 19 standalone app. Node 20 or newer (developed on Node 24, CI and the image use Node 22).
- The results page reads static JSON from `frontend/public/` (copied with `python -m backend.scripts.sync_frontend_data`), so it also renders on GitHub Pages without a backend.
- The API address is set in `frontend/public/config.json` (`apiBase`, default `/api`). `ng serve` forwards `/api` to the PHP API on port 8080.

## Docker
- `docker compose up -d --build` starts three containers on the bridge network `bdg2-net`: the frontend (host port 80), the PHP API (host port 8080) and the model service (port 5000, not published). Verified with Docker Engine 29.10.1 and Compose 5.8.1.
- Base images: `php:8.3-apache`; `python:3.11-slim` with the pinned `backend/requirements-serve.txt`; `node:22-alpine` to build and `nginx:1.27-alpine` to serve the frontend.

## CI
- `backend-ci.yml`, `frontend-ci.yml` and `ml-ci.yml` each run only when their own folder changes.
- `integration-e2e.yml` builds the three images, starts them with Docker Compose and runs the API smoke script and the Playwright tests; its `deploy` job needs that job to pass.
- The Python tests run without private files: the API tests build a small model inside the test.

## Time and size
- `run_cls_reproduction` took about 85 minutes on 4 cores while other jobs ran (Gradient Boosting on 80,000 rows alone took 13 to 16 minutes per split).
- `data/processed/` is about 65 MB and `data/raw` links into a Kaggle cache of about 700 MB once unpacked.
