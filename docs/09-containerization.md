# Step 9 — Containerisation

## Goal

Run the entire stack (Django app + PostgreSQL) in isolated Docker containers with a single `docker compose up` command.

## Key Files

```
hotel-booking-system/
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── scripts/
    └── entrypoint.sh
```

## Dockerfile

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install system dependencies required by psycopg
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# ---- dependency layer (cached unless pyproject.toml changes) ----
COPY pyproject.toml ./
RUN pip install -e ".[dev]"

# ---- application code ----
COPY . .

RUN chmod +x scripts/entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["scripts/entrypoint.sh"]
```

### Why Split the COPY?

Docker caches each layer. Copying `pyproject.toml` and running `pip install` before copying the rest of the source code means dependencies are not reinstalled on every code change — only when `pyproject.toml` changes.

## docker-compose.yml

```yaml
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB:       ${DB_NAME}
      POSTGRES_USER:     ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER} -d ${DB_NAME}"]
      interval: 5s
      timeout: 5s
      retries: 5

  web:
    build: .
    restart: unless-stopped
    ports:
      - "8000:8000"
    volumes:
      - .:/app                      # live reload in development
    environment:
      DJANGO_SETTINGS_MODULE: hotel.settings.development
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy  # wait for PG to be ready

volumes:
  postgres_data:
```

### Why `service_healthy`?

Without a health check, Compose starts `web` as soon as the `db` container exists — but PostgreSQL needs several seconds to initialise. The `service_healthy` condition ensures the app only starts once the database is actually accepting connections.

## entrypoint.sh

```bash
#!/usr/bin/env bash
set -e

echo "Applying migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting Django..."
exec python manage.py runserver 0.0.0.0:8000
```

`exec` replaces the shell process with Django, so `SIGTERM` from Docker reaches the application cleanly.

## .env.example

```
SECRET_KEY=change-me-in-production-use-50-random-chars
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0

DB_NAME=hotel_db
DB_USER=hotel_user
DB_PASSWORD=hotel_pass
DB_HOST=db
DB_PORT=5432
```

Copy this to `.env` and customise values. **Never commit `.env` to version control.**

## Settings — Database Config

```python
# hotel/settings/base.py
import os
from decouple import config

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME":     config("DB_NAME"),
        "USER":     config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST":     config("DB_HOST", default="localhost"),
        "PORT":     config("DB_PORT", default="5432"),
    }
}
```

`python-decouple` reads values from `.env` at startup. When the app runs in Docker, `DB_HOST=db` resolves to the `db` service via Docker's internal DNS.

## Common Commands

```bash
# Start everything
docker compose up --build

# Run in background
docker compose up -d

# View logs
docker compose logs -f web

# Apply migrations
docker compose exec web python manage.py migrate

# Open Django shell
docker compose exec web python manage.py shell

# Run tests
docker compose exec web python manage.py test apps

# Stop and remove volumes (wipe DB)
docker compose down -v
```

## Production Considerations

For production replace `runserver` in the entrypoint with `gunicorn`:

```bash
exec gunicorn hotel.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --timeout 60
```

And set `DJANGO_SETTINGS_MODULE=hotel.settings.production` in the environment.
