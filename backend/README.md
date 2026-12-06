# Annapurna Backend

FastAPI + SQLAlchemy + Alembic + PostgreSQL modular monolith backend for **Annapurna Farm Fresh & Organics**.

## Prerequisites

- Python `>= 3.12`
- PostgreSQL (local or isolated test instance)

## Setup

1. Create and activate a virtual environment from `backend/`:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -e ".[dev]"
   ```

2. Copy `.env.example` to `.env` and fill in your local PostgreSQL credentials:

   ```powershell
   Copy-Item .env.example .env
   ```

   Never commit `.env` or real credentials.

## Database Migrations (Alembic)

Run all Alembic commands from `backend/`:

```powershell
# Check migration heads (expected: single head)
alembic heads

# Apply migrations to the configured database
alembic upgrade head

# Check current applied revision
alembic current
```

## Running Tests

Run unit and migration tests from `backend/`:

```powershell
# Run database foundation and migration unit tests
pytest tests/db tests/test_migrations.py
```

To also run isolated PostgreSQL migration verification (`alembic upgrade head` against an empty test database), set `TEST_DATABASE_URL` to a dedicated, empty test database before running `pytest`.
