# ── Base ──────────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# ── Development (con recarga) ─────────────────────────────────────────────────
FROM base AS development
COPY . .

# ── Production ────────────────────────────────────────────────────────────────
FROM base AS production
COPY . .

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && (python scripts/create_superadmin.py || true) && python scripts/seed_modulo1.py && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --proxy-headers --forwarded-allow-ips='*'"]
