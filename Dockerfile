# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Cache dependencies separately from application code
COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000
ENTRYPOINT ["/bin/bash", "scripts/entrypoint.sh"]
