# BDG2 building classification: reproducing Raymand et al. (2023)

Classifies buildings from the **Building Data Genome Project 2** into Low / Medium / High
electricity performance classes from the shape of their hourly consumption, then measures how the
score changes as validation gets stricter.

**Base paper:** Raymand, Najafi, Haghighat Mamaghani, Moazami, Rinaldi (2023). *Machine learning-based
estimation of buildings' characteristics employing electrical and chilled water consumption data:
Pipeline optimization.* Energy and Buildings 295, 113327. https://doi.org/10.1016/j.enbuild.2023.113327

Deployed page: https://muhammadtalhazafar10.github.io/devproj/
Repository: https://github.com/MuhammadTalhaZafar10/devproj

Research and teaching prototype. It is not an energy audit and must not drive investment or compliance decisions.

**Versions:** Python 3.11 or newer (CI uses 3.12), Node 20 or newer (the Docker build uses Node 22), Angular 19.

## What is in the repo

| Path | Purpose |
|---|---|
| `backend/cls/` | Features, cohort and labels, four classifiers, evaluation protocols, paper reference numbers |
| `backend/scripts/run_cls_reproduction.py` | Reproduction: paper protocol on 1,470 buildings, plus the 100,000-row table |
| `backend/scripts/run_cls_novelty.py` | Novelty: random rows vs whole buildings vs whole sites |
| `backend/app.py` | Flask API (`/health`, `/model-info`, `/results`, `/novelty`, `/examples`, `/predict`) |
| `frontend/` | Angular 19 page: live classifier with a "Why this answer?" panel, CSV upload for your own week of readings, paper-vs-ours table, split comparison and a site-by-site chart |
| `docs/paper/` | The research paper: `paper.pdf` in IEEE conference format, built from `latex/main.tex` with `build_paper.sh`; `make_figures.py` draws the charts. `paper.md` is the earlier Markdown draft |
| `reports/` | `classification_results.json`, `cls_novelty_results.json`, `cls_improvement.json`, `cls_site_diagnosis.json`, `cls_examples.json` |
| `backend/ml/`, `reports/reproduction_metrics.*` | Earlier hourly-forecasting (regression) reproduction of Xie and Tummala (2025) |

## Data

`data/raw/` holds symlinks to the Kaggle BDG2 files (`electricity.csv`, `metadata.csv`, `weather.csv`),
fetched with `python -m backend.scripts.fetch_data`. Two tables are derived from them:

- **Building table**, 1,470 buildings x 66 features: the paper protocol (one row per building).
- **100k table**, 100,000 building-weeks x 59 columns (54 features): the course-scale dataset.

Class labels are terciles of mean kWh/m2/year. The paper does not publish its cutoffs and its code
repository is an empty placeholder, so this is an assumption. Every feature is computed on a series
divided by its own mean, so absolute consumption cannot leak into the label. A test enforces that.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python -m backend.scripts.fetch_data                 # BDG2 from Kaggle (about 260 MB)
python -m backend.scripts.run_cls_reproduction --rebuild
python -m backend.scripts.export_bundle              # adds typical values the page needs; writes the lab bundle
python -m backend.scripts.run_cls_novelty
python -m backend.scripts.sync_frontend_data         # copies result files into frontend/public
pytest backend/tests -q

python -m backend.app                                # API on http://127.0.0.1:5000
cd frontend && npm ci && npm start                   # page on http://localhost:4200 (proxies /api)
```

Without a trained artifact `/predict` answers 503. There is no fake fallback model.

## Run with Docker (Lab 13)

```bash
docker compose up --build        # builds both images, starts backend (5000) and frontend (4200)
docker compose ps                # both services should be Up; the backend should be (healthy)
# open http://localhost:4200  (the page calls the API through nginx at /api)
docker compose down              # stop and remove the containers and network
```

| File | Role |
|---|---|
| `compose.yaml` | Two services: `backend` (port 5000) and `frontend` (port 4200, waits for the backend health check) |
| `backend/Dockerfile` | Python 3.11 slim + gunicorn, runs as a non-root user, copies only the model, schema and result files it needs |
| `frontend/Dockerfile`, `frontend/nginx.conf` | Builds the Angular app, serves it with nginx and forwards `/api/*` to the backend |
| `.dockerignore`, `frontend/.dockerignore` | The backend context is a whitelist, so datasets, notebooks, PDFs and virtual environments never enter an image |
| `.github/workflows/docker-build.yml` | On every push or pull request to `main`: builds both images, starts them with Compose and smoke-tests the live API and the frontend proxy |

What the workflow proves: both images build on a clean GitHub-hosted runner, the containers start, the backend reports
healthy, `/predict` answers a real request and the frontend reaches the backend through the proxy. It does **not**
prove model accuracy, production readiness, a public deployment or continuous deployment. The served model
(`backend/models/cls_model.joblib`, 1.4 MB, public data) is committed so that the image works without a training step.

## Honest limits

- Not the paper's 374 features or its exact cohort (1,494 buildings), so compare sizes, not decimals.
- Gradient Boosting uses scikit-learn defaults: the paper does not list its tuned values.
- GitHub Pages is static, so the live classifier there needs the API running on your own computer (`docker compose up -d`,
  then allow the site to use apps on your device). `render.yaml` is for optional public hosting on Render. The backend
  container reads `PORT` (default 5000) and `WEB_CONCURRENCY` (default 2).
