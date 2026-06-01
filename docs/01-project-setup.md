# Step 1 — Project Setup

## Goal

Bootstrap a Django project with a clean split-settings pattern, PostgreSQL as the database, and Django REST Framework wired in.

## Directory Layout Created in This Step

```
hotel-booking-system/
├── manage.py
├── pyproject.toml
├── requirements.txt
├── .env.example
├── hotel/
│   ├── __init__.py
│   ├── wsgi.py
│   ├── asgi.py
│   ├── urls.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py          ← shared settings
│       ├── development.py   ← DEBUG=True, local DB
│       └── production.py    ← hardened settings
└── apps/
    ├── accounts/
    ├── rooms/
    └── bookings/
```

## Why Split Settings?

A single `settings.py` forces you to guard every environment-specific line with `if DEBUG`. Split settings make the difference explicit: `base.py` holds constants that never change, `development.py` overrides for local work, and `production.py` locks down secrets and enforces HTTPS.

## Key Dependencies (pyproject.toml)

```toml
[project]
dependencies = [
    "django>=5.0",
    "djangorestframework>=3.15",
    "djangorestframework-simplejwt>=5.3",
    "django-filter>=24.0",
    "psycopg[binary]>=3.1",
    "python-decouple>=3.8",    # reads .env without os.environ juggling
    "django-cors-headers>=4.3",
]
```

## Environment Variables (.env.example)

```
SECRET_KEY=change-me-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=hotel_db
DB_USER=hotel_user
DB_PASSWORD=hotel_pass
DB_HOST=db
DB_PORT=5432
```

`python-decouple` reads these at startup so the same image runs in every environment without rebuilding.

## How INSTALLED_APPS Is Organised

```python
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    ...
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "django_filters",
    "corsheaders",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.rooms",
    "apps.bookings",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS
```

Grouping makes it instantly obvious which apps are ours vs. upstream.

## Custom User Model — Why Early?

Django's `AUTH_USER_MODEL` **must** be set before the first migration. If you switch it later you have to delete all migrations and your database. We declare it now in `base.py`:

```python
AUTH_USER_MODEL = "accounts.User"
```

## Next Step

[Step 2 — User Authentication](02-authentication.md)
