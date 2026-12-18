# ml-service

Inference service of the BDG2 capstone: a Flask app served by gunicorn that loads the trained LightGBM
performance-class classifier (Low / Medium / High) and answers prediction requests for one week
(168 hourly kWh readings). It is internal to the stack: the PHP API (`bdg2-php`) calls it at
`http://ml-service:5000`, and its port is not published on the host.

## Endpoints

| Method and path | Purpose |
|---|---|
| `GET /health` | status and whether the model artifact is loaded |
| `GET /model-info` | served model, feature list, classes |
| `GET /results` | reproduction results (paper vs ours) |
| `GET /novelty` | leakage-protocol results |
| `GET /examples` | real held-out building-weeks with ground truth |
| `POST /predict` | `{"hourly_kwh": [168 numbers], "week_start": "YYYY-MM-DD"?}` returns class, probabilities, explanation |

## Where the code is, and why the build context is the repository root

The Python package is `backend/` (`backend/app.py`, `backend/cls/`), together with the model files in
`backend/models/` and result files in `reports/`. The image needs files from both folders, and a Docker
build context cannot reach outside its own folder, so this Dockerfile is built with the repository root as
context:

    docker build -f ml-service/Dockerfile -t bdg2-ml-service .

The root `.dockerignore` is a whitelist, so only the files listed in it enter the build context.
If the Dockerfile needs another file, add it to both the Dockerfile and that whitelist.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `5000` | listening port inside the container |
| `WEB_CONCURRENCY` | `2` | gunicorn worker count (lower it on small machines) |
| `CORS_ORIGINS` | see Dockerfile | browser origins allowed to call the service directly |

The model path is fixed in the image (`/app/backend/models/cls_model.joblib`); the code reads it from a
constant, so it is not an environment variable. Replace the model by rebuilding the image.

The container runs as the non-root user `appuser`. Its health check calls `/health` with Python, because
the image has no curl.
