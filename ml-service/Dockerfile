# ML inference service image (Flask + LightGBM behind gunicorn).
# The Python package lives in backend/, so the build context is the repository root
# (the root .dockerignore whitelists exactly the files this image needs):
#   docker build -f ml-service/Dockerfile -t bdg2-ml-service .
FROM python:3.11-slim

# LightGBM needs the OpenMP runtime, which the slim image does not include.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 appuser

WORKDIR /app
COPY backend/requirements-serve.txt backend/requirements-serve.txt
RUN pip install --no-cache-dir -r backend/requirements-serve.txt

# Only what the API needs (the root .dockerignore whitelists exactly these paths).
COPY backend/__init__.py backend/app.py backend/
COPY backend/cls backend/cls
COPY backend/models/cls_model.joblib backend/models/cls_schema.json backend/models/
COPY reports/classification_results.json reports/cls_examples.json reports/cls_novelty_results.json reports/

USER appuser
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.getenv('PORT','5000'), timeout=2)"

# This service is internal: the PHP API calls it over the Compose network, so CORS only matters for
# direct access from a browser (for example the GitHub Pages site talking to a local container).
ENV CORS_ORIGINS=http://localhost:4200,http://127.0.0.1:4200,https://muhammadtalhazafar10.github.io
# A hosting service sets PORT; WEB_CONCURRENCY lowers the worker count on small machines.
# The model path is fixed in the image (/app/backend/models/cls_model.joblib).
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers ${WEB_CONCURRENCY:-2} --access-logfile - backend.app:app"]
