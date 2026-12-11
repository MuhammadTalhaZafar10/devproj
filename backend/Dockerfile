# Backend image. Build context is the repository root (see compose.yaml):
#   docker build -f backend/Dockerfile -t bdg2-backend .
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

# The browser reaches this API through the frontend's /api proxy, or directly from the GitHub Pages site
# when this container runs on the viewer's own computer.
ENV CORS_ORIGINS=http://localhost:4200,http://127.0.0.1:4200,https://muhammadtalhazafar10.github.io
# A hosting service sets PORT; WEB_CONCURRENCY lowers the worker count on small machines.
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers ${WEB_CONCURRENCY:-2} --access-logfile - backend.app:app"]
