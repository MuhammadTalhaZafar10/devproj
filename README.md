# BDG2 Building Performance Classification: a Three-Tier DevOps Capstone

Capstone for "End-to-End Multi-Technology DevOps & Reproducible Research". Author: Muhammad Talha Zafar, Air University, Islamabad.
Repository: https://github.com/MuhammadTalhaZafar10/devproj

The project classifies buildings of the Building Data Genome Project 2 (BDG2) into Low, Medium and High electricity
performance classes from the shape of one week of hourly meter readings. It reproduces Raymand et al. (2023) and then
re-evaluates the classifier under stricter validation protocols (the research contribution). The classifier is served
by a three-tier application: an Angular frontend, a PHP REST API (Slim 4, SQLite) and a Python ML inference service
(Flask behind gunicorn). The three tiers run as Docker containers on one Compose network, are tested by three GitHub
Actions workflows, are configured by an Ansible playbook, and are deployed to one AWS EC2 instance by scripts and by a gated GitHub Actions job. The
research is written up as an IEEE Transactions-format manuscript in `paper/`.

Research and teaching prototype. It is not an energy audit and must not drive investment or compliance decisions.

## Quick links for grading

| What | Link |
|---|---|
| **Live application on AWS EC2** | <http://3.25.146.207/> |
| Live PHP API health (shows the model service reachable) | <http://3.25.146.207/api/health> |
| Live PHP API: building catalog | <http://3.25.146.207/api/buildings?per_page=5> |
| GitHub repository | <https://github.com/MuhammadTalhaZafar10/devproj> |
| All pipeline runs (Actions) | <https://github.com/MuhammadTalhaZafar10/devproj/actions> |
| Pipeline 1: PHP backend CI | [backend-ci.yml](.github/workflows/backend-ci.yml) · [green run](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50232612581) · [all runs](https://github.com/MuhammadTalhaZafar10/devproj/actions/workflows/backend-ci.yml) |
| Pipeline 2: frontend CI | [frontend-ci.yml](.github/workflows/frontend-ci.yml) · [green run](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50232612631) · [all runs](https://github.com/MuhammadTalhaZafar10/devproj/actions/workflows/frontend-ci.yml) |
| Pipeline 3: combined E2E quality gate | [integration-e2e.yml](.github/workflows/integration-e2e.yml) · [green run](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50232612670) · [all runs](https://github.com/MuhammadTalhaZafar10/devproj/actions/workflows/integration-e2e.yml) |
| Automated deploy run (E2E gate passed, then deployed to EC2) | <https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50490745796> |
| Deploy with SSH closed to the internet | <https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50506576015> |
| Pull requests (feature → develop → main) | <https://github.com/MuhammadTalhaZafar10/devproj/pulls?q=is%3Apr+is%3Amerged> |
| Branches (`main`, `develop`, `feature/*`) | <https://github.com/MuhammadTalhaZafar10/devproj/branches/all> |
| PHP backend | [backend-php/](backend-php/) · [Dockerfile](backend-php/Dockerfile) · [tests](backend-php/tests/) |
| Frontend (Angular) | [frontend/](frontend/) · [Dockerfile](frontend/Dockerfile) |
| ML service (Python) | [ml-service/](ml-service/) · [Dockerfile](ml-service/Dockerfile) |
| Docker Compose and environment | [compose.yaml](compose.yaml) · [.env.example](.env.example) |
| End-to-end tests | [e2e/](e2e/) |
| Dataset and data dictionary | [dataset/](dataset/) · [DATA_DICTIONARY.md](dataset/DATA_DICTIONARY.md) |
| Ansible | [inventory.ini](ansible/inventory.ini) · [install_monitoring.yml](ansible/install_monitoring.yml) · [run log](ansible/playbook_run.log) |
| AWS deploy scripts and proof | [deploy/](deploy/) · [instance facts](deploy/ec2_state.env) · [deploy check output](docs/evidence/aws_deploy_check.txt) |
| Journal manuscript (PDF) | [Version 2.0](paper/Journal_Manuscript_v2.pdf) (current, 12 pages) · [LaTeX source](paper/main.tex) · [Version 1](paper/archive/v1/Journal_Manuscript.pdf) (kept for reference) |
| Screenshots and evidence | [docs/evidence/](docs/evidence/) |

## Table of contents

1. [Research Contribution & Dataset](#1-research-contribution--dataset)
2. [Multi-Technology Architecture](#2-multi-technology-architecture)
3. [Local & Docker Compose Guide](#3-local--docker-compose-guide)
4. [Decoupled & Combined CI/CD Evidence](#4-decoupled--combined-cicd-evidence)
5. [AWS EC2 & Ansible Proof-of-Work](#5-aws-ec2--ansible-proof-of-work)
6. [Research Manuscript & Citation](#6-research-manuscript--citation)
7. [Repository layout](#7-repository-layout) | [API reference](#8-api-reference) | [Testing summary](#9-testing-summary) | [Branching model](#10-branching-model) | [Known limitations](#11-known-limitations)

---

## 1. Research Contribution & Dataset

**Research title.** Reproducing a Smart-Meter Building Performance-Class Classifier on BDG2 and Evaluating It on Unseen
Buildings and Unseen Sites.

**Problem statement.** Raymand et al. report a weighted F1 of 0.604 (Random Forest) and 0.622 (best pipeline) for
classifying BDG2 buildings into performance classes. Their test set is a random 20 % of buildings and the paper does not
describe grouping by site, so training and test buildings most likely share sites. A score obtained that way may not
describe how the model behaves on a building, or a whole site, it has never seen. This project asks how much of the
score survives stricter validation.

**Baseline paper.** Raymand, F., Najafi, B., Haghighat Mamaghani, A., Moazami, A., Rinaldi, F. (2023). Machine
learning-based estimation of buildings' characteristics employing electrical and chilled water consumption data:
Pipeline optimization. *Energy and Buildings* 295, 113327. https://doi.org/10.1016/j.enbuild.2023.113327

**Approved novel contribution: a protocol ladder.** The same classifiers are re-evaluated under four increasingly strict
splits of the building-week table, each with a use-type-only baseline and a majority-class baseline:

| Protocol | What is held out | Weighted F1 (building level) |
|---|---|---|
| P1 random rows | random building-weeks | 0.73 to 0.77 |
| P1b later weeks | later weeks of the same buildings | 0.70 to 0.72 |
| P2 whole buildings | buildings never seen in training | 0.59 |
| P3 whole sites | entire sites never seen in training | 0.53 to 0.55 |
| Baseline: use type only | | 0.34 (P3) |
| Baseline: majority class | | 0.16 |

Part of the drop from P1 to P2 is built into the data, because every week of a building carries the same label. The
P2-to-P3 step (0.04 to 0.06) is small and is not firmly separable from noise; per-site scores range from 0.05 to 0.86.
The manuscript states these caveats in full. The ladder was run on a 30,000-row sample of the 100,000-row table.

**Reproduction of the baseline** (building table, 1,470 buildings, random stratified 80/20 split, five seeds,
mean test weighted F1 and standard deviation):

| Model | Ours | Paper |
|---|---|---|
| Random Forest | 0.604 ± 0.015 | 0.604 (all features) |
| Gradient Boosting | 0.602 ± 0.015 | not given as a test score (CV 0.60 in its Fig. 6a) |
| LightGBM | 0.595 ± 0.013 | not in paper |
| XGBoost | 0.607 ± 0.019 | not in paper |

The paper's best pipeline (0.622) was not exceeded by the first improvement attempt (best mean 0.604). A second attempt (149 extra scale-free meter and weather features, ensembles, then site climate and public metadata) gave a mean test weighted F1 of 0.635 over 15 random splits (95% bootstrap interval 0.627 to 0.644) for the variant that also uses metadata (use type, year built, floors) the paper's pipeline did not take as explicit inputs. That is numerically above the paper's 0.622, which comes from a single split, but within one split-to-split standard deviation of it, so the two cannot be told apart; the firm result is the paired gain over our own reproduction on identical splits (+0.038, 95% interval 0.031 to 0.044, better on all 15). The pooled 15-split summary is post hoc (not in the plan). The pre-specified rule (mean above 0.622 by more than one sd) was not met by any variant, and the meter-only variants (pooled means 0.610 to 0.625) were level with the paper. Our cohort (1,470 vs 1,494 buildings) and tercile cutoffs are our own, so this is not a head-to-head comparison. Details: `reports/cls_improvement2.json` and the manuscript.

**Dataset.** Building Data Genome Project 2: Miller, C. et al. (2020), "The Building Data Genome Project 2, energy meter
data from the ASHRAE Great Energy Predictor III competition", *Scientific Data* 7, 368,
https://doi.org/10.1038/s41597-020-00712-x. Hourly electricity readings for 2016 to 2017.

| Item | Value |
|---|---|
| Cohort | 1,470 buildings on 18 sites, 16 primary space uses (cohort rules in [dataset/README.md](dataset/README.md)) |
| Label | Terciles of mean electricity in kWh/m2/year: Low, Medium, High, 490 buildings each. Cut-offs 77.7 and 158.3 kWh/m2/yr. The paper does not publish its cut-offs, so terciles are an assumption |
| Building table | 1,470 rows x 66 features, one row per building (the paper protocol) |
| Building-week table | 100,000 building-weeks x 59 columns (54 features); one row is 168 hourly readings |
| Features | Computed on the series divided by its own mean, so absolute consumption and floor area cannot leak into the label (a test enforces this) |
| Committed in `dataset/` | Full building table, a 10,000-row sample of the building-week table, the 1,469-building catalogue used by the app, a data dictionary and the script that regenerates them |

The raw files are not redistributed (the raw `electricity.csv` is 174 MB) and the full 100,000-row table is not
committed; see [dataset/README.md](dataset/README.md) and [dataset/DATA_DICTIONARY.md](dataset/DATA_DICTIONARY.md).

**Empirical evaluation metrics.**

- Weighted F1 (primary), also accuracy.
- 5-fold cross-validation on the training part, repeated over five random seeds (mean ± standard deviation).
- Building-level 95 % bootstrap confidence intervals over buildings for the protocol ladder.
- Two baselines per protocol: use type only, and majority class (about 1/6 = 0.167 for balanced classes).
- Per-site scores under the whole-site protocol (leave-one-site-out).

The number files are `reports/classification_results.json` and `reports/cls_novelty_results.json`; the manuscript tables
are generated from them.

## 2. Multi-Technology Architecture

```mermaid
flowchart LR
    B["Browser"] -->|"HTTP :80"| FE
    subgraph NET["Docker bridge network: bdg2-net"]
        FE["frontend<br/>Angular app served by nginx<br/>container bdg2-frontend, port 80"]
        PHP["backend-php<br/>PHP 8.3 + Apache, Slim 4<br/>container bdg2-php, port 80"]
        ML["ml-service<br/>Flask + gunicorn, LightGBM model<br/>container bdg2-ml, port 5000 (internal)"]
        FE -->|"/api/* proxied to http://backend-php:80"| PHP
        PHP -->|"HTTP JSON http://ml-service:5000"| ML
    end
    PHP --- DB[("SQLite file<br/>volume bdg2-php-storage<br/>users, sessions, predictions")]
    PHP --- CAT[/"buildings_catalog.json<br/>bind mount, read only"/]
    B -.->|"optional direct access: host port 8080"| PHP
```

Delivery flow:

```mermaid
flowchart LR
    F["feature/* branch"] -->|"pull request"| PR["PR into develop or main"]
    PR --> BCI["backend-ci.yml<br/>(only if backend-php/ changed)"]
    PR --> FCI["frontend-ci.yml<br/>(only if frontend/ changed)"]
    PR --> E2E["integration-e2e.yml, job e2e<br/>(Compose stack + smoke + Playwright)"]
    BCI --> M["merge"]
    FCI --> M
    E2E --> M
    M -->|"push to main"| E2E2["job e2e runs again"]
    E2E2 -->|"needs: e2e"| D["job deploy<br/>(SSH redeploy)"]
    D --> EC2["AWS EC2 instance<br/>docker compose up -d --build"]
```

**How the tiers communicate.**

1. **Browser to frontend.** The Angular single-page app is built into static files and served by nginx on port 80.
   Unknown paths fall back to `index.html` so the Angular router handles them.
2. **Frontend to PHP.** The app calls relative URLs under `/api`. nginx (`frontend/nginx.conf`) forwards `/api/*`
   unchanged, including the `Authorization` header, to `http://backend-php:80` using Docker's embedded DNS. The browser
   therefore talks to one origin only. During `ng serve`, `frontend/proxy.conf.json` plays the same role and forwards
   `/api` to `http://127.0.0.1:8080`.
3. **PHP to ML service.** The PHP API owns users, bearer-token sessions, the building catalogue and stored predictions.
   For a classification it builds the 168-hour week (from the catalogue or from the request) and calls the ML service
   over HTTP JSON at `ML_SERVICE_URL` (default `http://ml-service:5000`, 10 s timeout). If the ML service is
   unreachable, PHP answers 502 `{"error":"ML service unavailable"}`. The ML service has no host port and is reachable
   only inside `bdg2-net`.
4. **Storage.** SQLite lives in the named volume `bdg2-php-storage`, so data survives container rebuilds. The real
   catalogue (`dataset/buildings_catalog.json`) is bind-mounted read-only over the 3-building fixture in the image.
5. **Start order.** `compose.yaml` uses health checks: `backend-php` waits for a healthy `ml-service`, and `frontend`
   waits for a healthy `backend-php`.

**CORS.** In the normal path the browser calls `/api` on the same origin as the page, so no cross-origin request happens.
Cross-origin calls (for example a page on another origin calling port 8080 directly) are governed by the PHP
`CorsMiddleware`: it echoes the `Origin` header only if it is listed in `CORS_ORIGINS` (comma separated), allows
`GET, POST, OPTIONS` and the `Content-Type` and `Authorization` headers, and answers `OPTIONS` preflight with 204.
When deploying to a server, add `http://<server-ip>` to `CORS_ORIGINS` (the deploy script does this).

## 3. Local & Docker Compose Guide

Prerequisites: Git; Docker with the Compose plugin for part (a); for part (b) additionally PHP 8.2+ with `curl`,
`mbstring`, `pdo_sqlite` and `zip` plus Composer, Python 3.11+ and Node 20+ (CI uses PHP 8.3, Python 3.12 and Node 22).

### (a) Docker Compose

```bash
git clone https://github.com/MuhammadTalhaZafar10/devproj.git
cd devproj
cp .env.example .env              # optional: every variable has a default
docker compose up -d --build      # builds and starts the three services
docker compose ps                 # all three should be Up and (healthy)
```

Open:

- Application: http://localhost (frontend, port `FRONTEND_PORT`, default 80)
- API through the frontend proxy: http://localhost/api/health
- API directly: http://localhost:8080/api/health (port `PHP_PORT`)
- The ML service has no host port. Inspect it from inside the network, for example
  `docker compose exec backend-php php -r "echo file_get_contents('http://ml-service:5000/health');"`.

Stop:

```bash
docker compose down        # stop and remove containers and the network; the SQLite volume is kept
docker compose down -v     # also delete the volume (users and stored predictions)
```

Optional checks against the running stack: `bash e2e/smoke.sh` (needs bash, curl, python3) and the Playwright tests in
[e2e/README.md](e2e/README.md).

Environment variables (`.env.example`; Compose reads `.env` automatically; `.env` itself is gitignored and holds no secrets):

| Variable | Default | Meaning |
|---|---|---|
| `APP_VERSION` | `v1.0.0` | Image tag for `bdg2-frontend`, `bdg2-backend-php` and `bdg2-ml-service`; `latest` is added too |
| `FRONTEND_PORT` | `80` | Host port of the frontend (nginx) |
| `PHP_PORT` | `8080` | Host port of the PHP API |
| `APP_ENV` | `prod` | PHP environment; `dev` adds error details to 500 responses |
| `ML_SERVICE_URL` | `http://ml-service:5000` | Where PHP reaches the ML service |
| `DB_PATH` | `/var/www/storage/app.sqlite` | SQLite file inside the PHP container (volume) |
| `CATALOG_PATH` | `/var/www/data/buildings_catalog.json` | Building catalogue inside the PHP container |
| `CORS_ORIGINS` | `http://localhost,http://localhost:4200,http://127.0.0.1` | Browser origins the PHP API accepts |
| `WEB_CONCURRENCY` | `2` | gunicorn workers in the ML service (use 1 on a small machine) |

The ML service's own `PORT` is fixed to 5000 in `compose.yaml`, and its model path is fixed in the image, so neither is in `.env`.

### (b) Each tier locally, without Docker

Start the tiers in this order, each in its own terminal, from the repository root.

**1. ML service (Flask, port 5000).** Details in [ml-service/README.md](ml-service/README.md).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python -m backend.app                       # http://127.0.0.1:5000/health
```

**2. PHP API (built-in server, port 8080).** Details in [backend-php/README.md](backend-php/README.md).

```bash
cd backend-php
composer install
DB_PATH=storage/app.sqlite CATALOG_PATH=data/buildings_catalog.json \
ML_SERVICE_URL=http://127.0.0.1:5000 APP_ENV=dev \
php -S 127.0.0.1:8080 -t public             # http://127.0.0.1:8080/api/health
```

To use the full catalogue instead of the 3-building fixture, set `CATALOG_PATH=../dataset/buildings_catalog.json`.

**3. Angular frontend (`ng serve`, port 4200, proxy to the PHP API).**

```bash
cd frontend
npm ci
npm start                                   # ng serve --proxy-config proxy.conf.json; open http://localhost:4200
```

`proxy.conf.json` forwards `/api` to `http://127.0.0.1:8080`. `CORS_ORIGINS` already lists `http://localhost:4200`.

## 4. Decoupled & Combined CI/CD Evidence

Workflows live in `.github/workflows/`. The Actions page is https://github.com/MuhammadTalhaZafar10/devproj/actions.

| Workflow file | Trigger and path filter | What it runs | Artifacts |
|---|---|---|---|
| [`backend-ci.yml`](.github/workflows/backend-ci.yml) | push and pull request on `main`, `develop`, only when `backend-php/**` or the workflow file changes; manual dispatch | PHP 8.3 setup, `composer validate`, `composer install`, `composer lint` (php -l), `composer stan` (PHPStan level 8), `composer test` (PHPUnit) | `backend-php-build`: `junit.xml` and a source tarball |
| [`frontend-ci.yml`](.github/workflows/frontend-ci.yml) | push and pull request on `main`, `develop`, only when `frontend/**` or the workflow file changes; manual dispatch | Node 22, `npm ci`, ESLint, `tsc --noEmit`, Karma unit tests in headless Chrome, production build | `angular-dist`: the built app |
| [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) | push and pull request on `main`, `develop`, no path filter; manual dispatch | Job `e2e`: `docker compose config`, `docker compose up -d --build`, wait for healthy containers, `e2e/smoke.sh`, Playwright tests. Job `deploy`: open SSH for the runner only, SSH redeploy to EC2, close SSH | `playwright-report`, `smoke-log` |

Two further workflows exist outside the assignment's three: `ml-ci.yml` (pytest, only when `backend/**` or `ml-service/**`
changes) and `pages.yml` (publishes the static Angular build to GitHub Pages on push to `main`).

**Failure isolation.** The PHP and Angular pipelines are separate workflow files with their own `paths:` filters and
their own concurrency groups. A change under `backend-php/` starts only `backend-ci.yml`, and a failure there is
reported on that workflow alone: it cannot turn the frontend run red, and a broken frontend does not block PHP feedback.
Each workflow also runs only the checks of its own tier. Cross-tier problems are caught by the separate combined
workflow, which is the only one that starts all three containers.

**Deployment gate.** In `integration-e2e.yml` the `deploy` job declares `needs: e2e` and runs only on a push to `main`
(`if: github.event_name == 'push' && github.ref == 'refs/heads/main'`, environment `production`). GitHub therefore never
starts it unless every smoke check and Playwright test passed. The job reads the five repository secrets `EC2_HOST`, `EC2_USER`,
`EC2_SSH_KEY`, `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` (names only; no values are in the repository). Port 22 of
the instance is closed to the internet, so the job first runs the step "Open SSH for this runner only" (it looks up
the runner's public address and adds an inbound rule for port 22 for that single address, `/32`; the AWS keys belong to an
IAM user whose only permissions are `ec2:AuthorizeSecurityGroupIngress` and `ec2:RevokeSecurityGroupIngress` on this one
security group). If `EC2_HOST` is not set it prints a notice and skips the SSH steps, otherwise it redeploys
(`git fetch` of `main`, then `sudo docker compose up -d --build`), polls `/api/health` on the instance and runs the
Ansible playbook on the server's containers. The last step, "Close SSH for this runner" (`if: always()`), removes the
rule again, also after a failed deploy. The secrets are now set: in run
[50490745796](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50490745796) on `main` (commit `f656b20`,
19 Dec 2026) the `e2e` job passed and the `deploy` job then ran for real (see section 5).

**Green-check screenshots** (captured from the Actions page into `docs/evidence/`):

| Backend CI | Frontend CI |
|---|---|
| ![backend-ci.yml run](docs/evidence/ci_backend.png) | ![frontend-ci.yml run](docs/evidence/ci_frontend.png) |

| Integration and E2E gate | Actions overview |
|---|---|
| ![integration-e2e.yml run](docs/evidence/ci_integration_e2e.png) | [All runs on GitHub](https://github.com/MuhammadTalhaZafar10/devproj/actions) |

Application screenshots: ![Building catalog](docs/evidence/ui_catalog.png) ![Prediction result](docs/evidence/ui_prediction.png) ![Saved prediction history](docs/evidence/ui_history.png)

Container evidence already in the repository (local run): [docs/evidence/docker_compose_ps.txt](docs/evidence/docker_compose_ps.txt)
(three services healthy) and [docs/evidence/docker_images.txt](docs/evidence/docker_images.txt) (images tagged `v1.0.0` and `latest`).

## 5. AWS EC2 & Ansible Proof-of-Work

### EC2 instance

Status: **deployed and live.** The instance was provisioned with `deploy/ec2_provision.sh` and the stack was first
deployed by hand with `deploy/ec2_deploy.sh`, both run from AWS CloudShell in the project's region. Since workflow run
50490745796 the gated `deploy` job also deploys automatically (next subsection). The deploy script's own check and an
independent request from the development machine both returned HTTP 200 from `/`, `/api/health` (PHP reports the model
service reachable and the model loaded) and `/api/buildings` (1,469 buildings).

| Item | Value |
|---|---|
| Status | Running |
| Region | `ap-southeast-2` (Sydney) |
| Instance type | `t3.small` (2 GB RAM) |
| AMI | `ami-086edc449e231b99d`: Ubuntu Server 24.04 LTS, amd64, resolved from the public SSM parameter `/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id` |
| Disk | 16 GB gp3 root volume (`/dev/sda1`), deleted on termination; plus a 2 GB swap file created on first boot |
| Metadata service | IMDSv2 required |
| Name tag, key pair, security group | `bdg2-capstone`, `bdg2-capstone`, `bdg2-capstone-sg` (`sg-0a85dbeb5bf48c0ff`) |
| Instance id | `i-0e79a0056700928c8` |
| Public IP | `3.25.146.207` |

Live URL: <http://3.25.146.207/> (API health: <http://3.25.146.207/api/health>)

**Automated deployment.** On 19 Dec 2026 [workflow run 50490745796](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50490745796)
on `main` (commit `f656b20`) passed the `e2e` job, and the `deploy` job (`needs: e2e`) then ran for real:

| Step | Result | Time |
|---|---|---|
| Redeploy over SSH | `git fetch` of `main`, `sudo docker compose up -d --build` | 93 s |
| Verify the deployed API | `GET http://3.25.146.207/api/health` returned status ok | 1 s |
| Configure the deployed containers with Ansible | `bdg2-frontend`, `bdg2-ml`, `bdg2-php`: each `ok=7 changed=1 unreachable=0 failed=0` | 65 s |

The whole `deploy` job took 2 min 41 s (13:06:02 to 13:08:43 UTC). `changed=1` on the server is expected: the rebuilt
containers had lost the tools that the playbook installs. Several more automated deployments followed on the same day
(among them runs 50491486116 and 50492081887). The latest, [run 50506576015](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/50506576015)
on `main` (deploy job 16:22:29 to 16:22:52 UTC), deployed successfully with port 22 closed to the internet: the job opened the
port for the runner, redeployed, the health check passed, Ansible on the server reported `ok=6 changed=0` on all three
containers, and the job closed the port again. From the development machine port 22 was unreachable both before and after
that run. Earlier on 19 Dec 2026 the port had been briefly open to all addresses (key-only login) so that the first
automated deployments could run; that rule was then removed and replaced by the open-for-the-runner-only step. That a
failing E2E test blocks a deploy follows from `needs: e2e` and was not shown with a deliberately failing run.

Response times measured from the development machine in Pakistan to the instance in Sydney on 2026-12-18, one request
at a time with `curl` (median, minimum to maximum): `GET /api/health` 0.45 s (0.41 to 0.55, 20 requests);
`GET /api/buildings?per_page=20` 0.44 s (0.42 to 0.50, 10 requests); `POST /api/predictions` 0.46 s (0.45 to 0.55,
10 requests, all HTTP 201). These times include the network path, which is most of the total.

![Live application on EC2: building catalog](docs/evidence/aws_live_app.png)

![Live application on EC2: a classification served through the PHP API](docs/evidence/aws_live_prediction.png)

![Live PHP API health on EC2](docs/evidence/aws_live_api_health.png)

### Security Group inbound rules (`bdg2-capstone-sg`)

| Port | Protocol | Source | Purpose |
|---|---|---|---|
| 22 | TCP | Closed to the internet. The only standing rule is the single address from which the instance was first provisioned | SSH. The `deploy` job opens port 22 for its own runner's address only (`/32`) for the length of a deployment and closes it again (`if: always()`). The earlier rule `0.0.0.0/0` on port 22 was removed on 19 Dec 2026 |
| 80 | TCP | `0.0.0.0/0` | The application (nginx frontend, plain HTTP) |
| 443 | TCP | `0.0.0.0/0` | Opened, but the stack serves HTTP on port 80 only |

Port 8080 (PHP) and 5000 (ML) are not opened. Outbound traffic is the AWS default (all allowed).


### Deploy commands

```bash
export AWS_ACCESS_KEY_ID=...          # from your AWS account / Learner Lab
export AWS_SECRET_ACCESS_KEY=...
export AWS_SESSION_TOKEN=...          # only for temporary credentials
export AWS_REGION=ap-southeast-2      # the project's region

./deploy/ec2_provision.sh             # key pair, security group, instance; prints instance id and public IP
./deploy/ec2_deploy.sh <public-ip>    # clone repo, write .env, docker compose up -d --build, check the URLs
./deploy/ec2_teardown.sh              # terminate instance, delete security group and key pair
```

`ec2_provision.sh` installs Docker Engine and the Compose plugin through user data on first boot.
`ec2_deploy.sh` writes an `.env` with `CORS_ORIGINS=http://<ip>,http://localhost` and `WEB_CONCURRENCY=1`, waits for the
three containers to be healthy and then requests `/`, `/api/health` and `/api/buildings?per_page=1` through the public IP.
The first deployment was manual. Now that the repository secrets `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY`, `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are set, a push to `main` that passes the E2E job redeploys through the gated `deploy` job.

### Ansible

[`ansible/install_monitoring.yml`](ansible/install_monitoring.yml) installs and verifies `curl`, `htop` and `ps`
(package `procps`) in all three running application containers in one execution.

- **Inventory** ([`ansible/inventory.ini`](ansible/inventory.ini)): group `app_containers` with the hosts `bdg2-frontend`,
  `bdg2-php` and `bdg2-ml`. The connection is `community.docker.docker` (it runs `docker exec` on the local Docker
  daemon, so no SSH server or Python is needed in the containers) as `root`, because installing packages needs it.
- **Playbook design:** `gather_facts: false` and only the `raw` module, because two of the images contain no Python. The
  shell chooses `apt-get` (Debian: PHP and ML images) or `apk` (Alpine: nginx image).
- **Idempotent:** a `command -v` pre-check lists missing tools and the install task runs only if something is missing.
- **Verification:** each tool is run and its output is asserted.

```bash
# prerequisites: stack is up; ansible and the community.docker collection are installed
ansible-galaxy collection install community.docker
cd ansible
../.venv/bin/ansible-playbook install_monitoring.yml     # run 1: installs (changed)
../.venv/bin/ansible-playbook install_monitoring.yml     # run 2: changed=0 everywhere
```

**Automated:** the combined pipeline ([`integration-e2e.yml`](.github/workflows/integration-e2e.yml)) runs this playbook twice on
the containers it has just built, on every push and pull request. It fails unless the second run reports `changed=0`,
and it uploads both logs as the `ansible-run-logs` artifact. The deploy job runs the same playbook on the EC2 server's
containers after each redeploy (observed in run 50490745796: `ok=7 changed=1` on all three hosts; in later runs such as 50506576015: `ok=6 changed=0`).

Full terminal output of both runs: [ansible/playbook_run.log](ansible/playbook_run.log). The play recaps, verbatim:

```text
PLAY RECAP *********************************************************************
bdg2-frontend              : ok=7    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
bdg2-ml                    : ok=7    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
bdg2-php                   : ok=7    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   

PLAY RECAP *********************************************************************
bdg2-frontend              : ok=6    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0   
bdg2-ml                    : ok=6    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0   
bdg2-php                   : ok=6    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0   
```

The first recap is run 1 (one change per container), the second is run 2 (nothing changed, the install task skipped).
This run targets the containers of the Docker daemon on the development machine, where the same three images run.
On the EC2 instance the deploy job runs the same playbook after each redeploy (see the runs above).

## 6. Research Manuscript & Citation

- **Compiled PDF:** [paper/Journal_Manuscript.pdf](paper/Journal_Manuscript.pdf) (version 2.0, same file as [Journal_Manuscript_v2.pdf](paper/Journal_Manuscript_v2.pdf)); the old [version 1](paper/archive/v1/) is kept with its sources
- **LaTeX sources:** [paper/main.tex](paper/main.tex) (`\documentclass[journal]{IEEEtran}`), [paper/references.bib](paper/references.bib), figures in [paper/figures/](paper/figures)
- **Target journal:** IEEE Access (IEEEtran journal template). The manuscript has not been submitted or published.

Compile (needs TeX Live with `IEEEtran`, `tikz`, `algorithms`, `algorithmicx`, `stfloats`, `microtype`, `latexmk`; `paper/.latexmkrc` selects pdfLaTeX and BibTeX):

```bash
cd paper
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
cp main.pdf Journal_Manuscript.pdf && cp main.pdf Journal_Manuscript_v2.pdf
```

On Overleaf: upload the `paper/` folder as a zip, set the compiler to pdfLaTeX and the main document to `main.tex`.

Cite the manuscript:

```bibtex
@unpublished{zafar2026bdg2,
  author = {Zafar, Muhammad Talha},
  title  = {Reproducing a Smart-Meter Building Performance-Class Classifier on {BDG2} and Evaluating It on Unseen Buildings and Unseen Sites},
  note   = {Unpublished manuscript, Department of Creative Technologies, Air University, Islamabad. Version 2.0, prepared in IEEE (IEEEtran journal) format},
  year   = {2026},
  url    = {https://github.com/MuhammadTalhaZafar10/devproj/blob/main/paper/Journal_Manuscript.pdf}
}
```

Baseline paper and dataset:

```bibtex
@article{raymand2023,
  author  = {Raymand, F. and Najafi, B. and Haghighat Mamaghani, A. and Moazami, A. and Rinaldi, F.},
  title   = {Machine learning-based estimation of buildings' characteristics employing electrical and chilled water consumption data: Pipeline optimization},
  journal = {Energy and Buildings},
  volume  = {295},
  pages   = {113327},
  year    = {2023},
  doi     = {10.1016/j.enbuild.2023.113327}
}

@article{miller2020,
  author  = {Miller, C. and Kathirgamanathan, A. and Picchetti, B. and others},
  title   = {The {Building Data Genome Project 2}, energy meter data from the {ASHRAE Great Energy Predictor III} competition},
  journal = {Scientific Data},
  volume  = {7},
  pages   = {368},
  year    = {2020},
  doi     = {10.1038/s41597-020-00712-x}
}
```

## 7. Repository layout

```text
.
├── backend-php/          PHP 8.x REST API: Slim 4, PDO SQLite, auth, catalogue, predictions; PHPUnit tests, PHPStan config, Dockerfile
├── ml-service/           Dockerfile and documentation of the Python ML inference service (code is in backend/, see below)
├── backend/              Python package "backend" = the ML service code: Flask app, cls/ (features, labels, models, protocols), scripts/, models/, tests/
├── frontend/             Angular 19 app (catalog, login/register, prediction, history), nginx.conf, Dockerfile, proxy.conf.json
├── dataset/              Derived BDG2 tables, 1,469-building catalogue, data dictionary, make_dataset_folder.py
├── ansible/              ansible.cfg, inventory.ini, install_monitoring.yml, playbook_run.log
├── deploy/               EC2 provision, deploy and teardown scripts and their README
├── e2e/                  Playwright tests and smoke.sh for the three-service stack
├── paper/                IEEE manuscript: main.tex, references.bib, figures/, tables/, make_figures.py, make_tables.py, Journal_Manuscript.pdf (version 2.0), archive/v1/
├── reports/              Result JSON files the ML service serves and the manuscript tables come from
├── docs/
│   ├── evidence/         docker_compose_ps.txt, docker_images.txt and the CI / UI / AWS screenshots
│   ├── superpowers/plans/  capstone master plan with the PHP API contract
│   └── technical_report.md, novelty.md, model_provenance.md, environment.md   research and environment notes
├── .github/workflows/
│   ├── backend-ci.yml        PHP pipeline
│   ├── frontend-ci.yml       Angular pipeline
│   ├── integration-e2e.yml   Compose stack + E2E + gated deploy job
│   ├── ml-ci.yml             pytest for the Python service
│   └── pages.yml             static GitHub Pages copy of the frontend
├── compose.yaml          Three services on network bdg2-net, health checks, SQLite volume
├── .env.example          Every environment variable with its default
├── data/                 Raw BDG2 files (symlinks, not committed); fetch with python -m backend.scripts.fetch_data
└── README.md
```

**Python package note.** The ML service's Python code lives in `backend/` (importable package name `backend`, started as
`backend.app:app`). `ml-service/` holds only its Dockerfile and documentation. The Dockerfile is built with the
repository root as build context (`docker build -f ml-service/Dockerfile -t bdg2-ml-service .`) because the image needs
files from both `backend/` and `reports/`; the root `.dockerignore` is a whitelist of what may enter the build.

To regenerate the research results (needs Kaggle access for about 260 MB of raw data):

```bash
python -m backend.scripts.fetch_data
python -m backend.scripts.run_cls_reproduction --rebuild
python -m backend.scripts.run_cls_novelty
```

## 8. API reference

All routes are under `/api`, JSON in and out; errors are `{"error": "<message>"}` with a 4xx or 5xx status. Authentication
is `Authorization: Bearer <token>` (opaque random token stored hashed in SQLite with an expiry; passwords use `password_hash`).
This route list was checked against `backend-php/src/AppBuilder.php`.

| Method and path | Auth | Purpose and result |
|---|---|---|
| `GET /api/health` | no | `{"status":"ok","service":"backend-php","version","ml":{"reachable","model_loaded"}}` |
| `POST /api/auth/register` | no | `{name,email,password}` (password at least 8 chars); 201 with user and token; 409 if the email exists; 422 on bad input |
| `POST /api/auth/login` | no | `{email,password}`; 200 with user and token; 401 on bad credentials |
| `GET /api/auth/me` | yes | Current user; 401 without a valid token |
| `POST /api/auth/logout` | yes | 204 |
| `GET /api/buildings` | no | Paginated catalogue; query `site`, `use`, `class`, `q`, `page` (1), `per_page` (20, max 100); also returns the lists of sites and uses |
| `GET /api/buildings/{id}` | no | Building with its 168-hour `sample_week`; 404 if unknown |
| `POST /api/predictions` | yes | `{building_id}` or `{hourly_kwh[168], week_start?}`; 201 with class, probabilities, explanation; stored |
| `GET /api/predictions` | yes | The caller's own predictions, newest first |
| `GET /api/predictions/{id}` | yes | One prediction; 404 if missing or another user's |
| `POST /api/predict` | no | Body forwarded to the ML service, response passed through, not stored |
| `GET /api/model-info`, `/api/results`, `/api/novelty`, `/api/examples` | no | ML service response passed through |

ML service (internal): `GET /health`, `/model-info`, `/results`, `/novelty`, `/examples` and `POST /predict` with
`{"hourly_kwh":[168 numbers],"week_start"?}`. Full contract: [docs/superpowers/plans/2026-12-18-capstone-master-plan.md](docs/superpowers/plans/2026-12-18-capstone-master-plan.md).

## 9. Testing summary

| Suite | Count and tool | Command | Status of the number |
|---|---|---|---|
| PHP unit and API tests | 61 tests, 353 assertions (PHPUnit, in-process app, temporary SQLite, fake ML client) | `cd backend-php && composer test` | Run while writing this README: OK |
| PHP static analysis | PHPStan level 8 (`phpstan.neon`); `php -l` lint | `composer stan`, `composer lint` | Level read from config; run by backend CI |
| Angular unit tests | 57 `it()` cases in 13 spec files (Karma, headless Chrome) | `cd frontend && npm run test:ci` | Counted from the sources, not run here; run by frontend CI |
| Python ML tests | 56 tests (pytest) | `pytest backend/tests -q` | Run by `ml-ci.yml` on every change to the Python service |
| Playwright E2E | 8 tests in 4 files: auth, catalog, research flow, API (health, 401, pagination, prediction, CORS) | `cd e2e && npx playwright test` | Listed with `--list`, not run here; run by the integration workflow |
| API smoke script | 10 checks (health directly and via proxy, frontend index, register, login, list, detail, prediction, history, pass-through) | `bash e2e/smoke.sh` | Counted from the script; run by the integration workflow |

## 10. Branching model

`main` (released, deployable), `develop` (integration) and short-lived `feature/*` branches (for example
`feature/php-backend`, `feature/docker-compose`, `feature/ci-pipelines`, `feature/ansible-deploy`,
`feature/paper-journal`). Work is merged by pull request, feature to `develop` and then `develop` to `main`. The capstone
pull requests are #16 to #33 and later on GitHub. CI runs on pushes and pull requests to `main` and `develop`, and only the
push to `main` can reach the deploy job.

## 11. Known limitations

- The public GitHub Pages copy (https://muhammadtalhazafar10.github.io/devproj/) is a static build with no PHP or ML
  backend behind it. The full application needs the Compose stack.
- The first EC2 deployment (section 5) was made by hand with the scripts in `deploy/` from AWS CloudShell. Since run
  50490745796 the `deploy` job of `integration-e2e.yml` deploys automatically, but the several automated deployments were all observed on one day (19 Dec 2026) on one
  instance, and a failing E2E test blocking a deploy was not demonstrated with a deliberately failing run.
- The stack serves plain HTTP only. Port 443 is open in the security group but nothing listens on it.
- Packages installed by Ansible go into each container's writable layer and are lost when a container is recreated
  (`--force-recreate`, a rebuild); run the playbook again.
- Storage is a single SQLite file in one Docker volume: fine for a demo, not for several PHP instances or heavy writes.
- The ML service has no authentication of its own; it relies on being reachable only inside `bdg2-net`.
- Research caveats: not the paper's 374 features or its 1,494-building cohort, so compare bands, not decimals; class
  cut-offs are assumed terciles; Gradient Boosting uses scikit-learn defaults; all weeks of a building share its label,
  so the P1-to-P2 drop is partly built into the data; the P3 whole-site result is a single run and its step from P2 is
  not firmly separable from noise; the ladder uses a 30,000-row sample of the 100,000-row table; the dataset licence
  terms were not re-checked.
- The manuscript has not been submitted to a journal.
