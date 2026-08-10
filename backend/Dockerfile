# syntax=docker/dockerfile:1

# Build context is the repository root -- deploy with:
#   flyctl deploy . --config backend/fly.toml --dockerfile backend/Dockerfile
# (run from the repo root, not from backend/). This lets the image reach
# supabase/schema.sql, which migrations/versions/0001_*.py replays via a
# path computed relative to the repo root -- mirroring that same layout
# in the image (WORKDIR /app/backend, schema at /app/supabase/schema.sql)
# means that path resolves identically in dev and in the container.

# ---- Build stage: compile wheels, keep build tools out of the final image ----
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /build/wheels -r requirements.txt

# ---- Runtime stage ----
FROM python:3.11-slim AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 appuser

WORKDIR /app/backend

COPY --from=builder /build/wheels /wheels
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini .
COPY supabase/schema.sql /app/supabase/schema.sql

RUN chown -R appuser:appuser /app
USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

CMD ["gunicorn", "app.main:app", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "2", \
     "--timeout", "30", \
     "--graceful-timeout", "30", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
