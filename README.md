# Corporate Event Management API

REST API for Acme Corp's internal events, built with FastAPI, PostgreSQL and async SQLAlchemy 2.0.

## Features
Event CRUD, registrations (no duplicates, capacity safe under concurrent requests),
validation, pagination, title/date filters, JWT login and pytest tests.

## Structure
| File | Purpose |
|---|---|
| `db.py` | Database connection |
| `models.py` | Tables |
| `schemas.py` | Validation and responses |
| `services.py` | Business logic |
| `auth.py` | Password hashing and JWT |
| `main.py` | Endpoints |
| `tests/` | pytest tests |

## Installation
    python -m venv venv
    venv\Scripts\activate          # Windows
    source venv/bin/activate       # macOS / Linux
    pip install -r requirements.txt

## Database configuration
1. In PostgreSQL (psql or pgAdmin) run:

       CREATE DATABASE event_db;
       CREATE DATABASE event_db_test;

2. Copy `.env.example` to `.env`, then set your password and a random `JWT_SECRET`
   (`python -c "import secrets; print(secrets.token_hex(32))"`).

## Run
    uvicorn main:app --reload

Open http://127.0.0.1:8000/docs. Tables are created automatically.
To log in: call `POST /auth/register`, then click **Authorize**.

## Tests
    pytest -v

Tests delete all tables in the test database, so never store real data there.

## Limitations
- Any logged-in user can manage any event.
- Registration endpoints are public.
- Tables are created with `create_all`; there are no migrations.
