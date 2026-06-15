# syntax=docker/dockerfile:1

# ─────────────────────────────────────────────────────────────
# Stage 1 — build the React + Vite frontend into static files
# ─────────────────────────────────────────────────────────────
FROM node:22-alpine AS frontend
WORKDIR /app/frontend

# Install deps first (cached unless package*.json changes).
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# Build the SPA → /app/frontend/dist
COPY frontend/ ./
RUN npm run build

# ─────────────────────────────────────────────────────────────
# Stage 2 — Python runtime: FastAPI serves the API *and* the SPA
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    LOG_LEVEL=INFO

# Python dependencies.
COPY requirements.txt ./
RUN pip install -r requirements.txt

# Application code.
COPY app/ ./app/

# Built frontend from stage 1 (app/main.py serves /app/frontend/dist at "/").
COPY --from=frontend /app/frontend/dist ./frontend/dist

# Writable data dir for the SQLite db + uploads (mount a volume for persistence).
RUN mkdir -p data/uploads

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
