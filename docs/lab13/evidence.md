# Lab 13 evidence: local Docker Compose run

Captured 2026-12-11 08:07 PKT on the development machine (Debian 12, Docker Desktop), commit `9f624ab`, branch `lab13-docker`.

## Tool versions
```
Docker Engine 29.10.1
Docker Compose version v5.8.1
```
## Images built by `docker compose build` (finished in 4 min 50 s, exit code 0)
```
REPOSITORY    TAG       SIZE
jc-frontend   latest    74.3MB
jc-backend    latest    718MB
```
## `docker compose ps`
```
NAME            SERVICE    STATUS                    PORTS
bdg2-backend    backend    Up 53 seconds (healthy)   0.0.0.0:5000->5000/tcp, [::]:5000->5000/tcp
bdg2-frontend   frontend   Up 47 seconds             0.0.0.0:4200->4200/tcp, [::]:4200->4200/tcp
```
## Smoke tests against the running containers
`GET http://localhost:5000/health`
```json
{"classes":["Low","Medium","High"],"feature_count":54,"inference_mode":"model","model":"LightGBM","status":"ok"}
```
`GET http://localhost:4200/api/health`
```json
{"classes":["Low","Medium","High"],"feature_count":54,"inference_mode":"model","model":"LightGBM","status":"ok"}
```
`POST http://localhost:4200/api/predict` (body: backend/test_payload.json, true class Low)
```json
{"disclaimer":"Research/teaching prototype only. Classes are terciles of kWh per m2 per year.","inference_mode":"model","model":"LightGBM","prediction":"Low","probabilities":{"High":0.0017,"Low":0.9943,"Medium":0.004},"task":"classification"}
```
## Backend log (last requests)
```
127.0.0.1 - - [11/Dec/2026:03:07:36 +0000] "GET /health HTTP/1.1" 200 113 "-" "Python-urllib/3.11"
172.18.0.3 - - [11/Dec/2026:03:07:39 +0000] "POST /predict HTTP/1.0" 200 243 "http://localhost:4200/" "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/156.0.0.0 Safari/537.36"
127.0.0.1 - - [11/Dec/2026:03:07:46 +0000] "GET /health HTTP/1.1" 200 113 "-" "Python-urllib/3.11"
192.168.65.1 - - [11/Dec/2026:03:07:53 +0000] "GET /health HTTP/1.1" 200 113 "-" "curl/7.88.1"
172.18.0.3 - - [11/Dec/2026:03:07:53 +0000] "GET /health HTTP/1.0" 200 113 "-" "curl/7.88.1"
172.18.0.3 - - [11/Dec/2026:03:07:53 +0000] "POST /predict HTTP/1.0" 200 243 "-" "curl/7.88.1"
```
## Screenshots
- ![Application served by the containers](1_app_running_in_docker.png)
- ![Prediction returned through the API](2_prediction_through_api.png)

## GitHub Actions results

| Run | Commit | Result |
|---|---|---|
| [Full Stack Docker Build, pull request #15](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/48704658390) | `69a0bee` | Passed in 54 s (image build 39 s). Backend healthy on the first check; `/health`, `/predict`, frontend page and `/api` proxy all passed |
| [Full Stack Docker Build, `main`](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/48704846653) | `488e9e7` | Passed |
| [CI (backend tests + Angular build), `main`](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/48704846601) | `488e9e7` | Passed |
| [Deploy to GitHub Pages, `main`](https://github.com/MuhammadTalhaZafar10/devproj/actions/runs/48704846606) | `488e9e7` | Passed |

## Issues met and how they were resolved

1. No running Docker engine on the development machine: Docker Desktop was installed and started.
2. GitHub rejected the first push of the workflow file because the access token lacked the Workflows permission: a token with that permission was issued.
3. The model file was git-ignored, so an image built from the repository would have had no model: the 1.4 MB file was committed.
4. Handled in advance: Flask listens only on loopback by default (the container uses gunicorn on all interfaces), and LightGBM needs `libgomp1`, which `python:3.11-slim` lacks.

## GitHub repository and CI result (screenshots)

![The GitHub repository](3_github_repository.png)

![GitHub Actions: tests, Docker build and Pages deployment all passing](4_github_actions_results.png)

The CI run also uploads the Angular build as a downloadable artifact named `angular-build`.
