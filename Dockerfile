# Stage 1: Build static React SPA without source maps
FROM node:22-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build && ! find dist -name "*.map" | grep .

# Stage 2: Build Python virtual environment
FROM python:3.12-slim AS python-builder
WORKDIR /build/backend
RUN python -m venv /opt/venv
COPY backend/requirements.txt ./
RUN /opt/venv/bin/pip install --no-cache-dir --default-timeout=120 --retries=5 -r requirements.txt

# Stage 3: Minimal non-root runtime
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    FORGE_ENV="production" \
    FORGE_DB_PATH="/data/progress.db" \
    FORGE_FRONTEND_DIST="/app/frontend/dist" \
    FORGE_TRUST_PROXY="1" \
    PORT="8000"

RUN groupadd --gid 1001 forge \
    && useradd --uid 1001 --gid 1001 --create-home --shell /bin/sh forge \
    && mkdir -p /data /app/backend /app/frontend \
    && chown -R forge:forge /data /app

COPY --from=python-builder --chown=forge:forge /opt/venv /opt/venv
COPY --chown=forge:forge backend/app /app/backend/app
COPY --chown=forge:forge backend/curriculum /app/backend/curriculum
COPY --chown=forge:forge backend/sandbox_libs /app/backend/sandbox_libs
COPY --chown=forge:forge student_workspace /app/student_workspace
COPY --from=frontend-builder --chown=forge:forge /build/frontend/dist /app/frontend/dist

USER forge
WORKDIR /app/backend
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=4s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/api/health', timeout=3)" || exit 1

CMD ["sh", "-c", "exec /opt/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
