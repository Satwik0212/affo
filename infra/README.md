# Annapurna Infrastructure & Local PostgreSQL Operations

## 1. Persistent Local PostgreSQL Setup (Docker Compose)

Keep local, test, staging, and production database names and credentials strictly distinct:
- Local development DB: `annapurna_dev` (non-privileged app user `annapurna_app`)
- Local isolated test DB: `annapurna_test` (never shared with `DATABASE_URL`)
- Staging / Production: distinct managed databases and rotated credentials outside Git

### Initial Setup
1. Copy `infra/.env.example` to `infra/.env` and set non-empty local passwords (never commit `infra/.env`).
2. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` (using `annapurna_app` and `annapurna_dev`) and a separate `TEST_DATABASE_URL` (e.g., `annapurna_test`).

### Lifecycle Commands
Run from the repository root:

```bash
# Start persistent local PostgreSQL container and wait for readiness
python infra/scripts/local_db.py db-up

# Apply all Alembic migrations to head (0006_engagement_ops_schema)
python infra/scripts/local_db.py db-migrate

# Verify single Alembic head, PostgreSQL connectivity, and applied revision
python infra/scripts/local_db.py db-health

# Run release smoke check and live PostgreSQL API smoke tests
python infra/scripts/local_db.py db-smoke

# Clean-reset local schema (downgrade to base and re-upgrade to head)
python infra/scripts/local_db.py db-reset
```

### Running the Backend Locally
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### Developer-Only Catalogue Seeding (Non-Production)
Seeds only sample catalogue categories/products/variants/inventory (never customers, orders, payments, reviews, wallets, or referrals; blocked when `APP_ENV=production`):
```bash
cd backend
python -m scripts.seed_demo_data
```

## 2. Reservation Expiry Worker

Run a single pass (suitable for cron or scheduled jobs):
```bash
cd backend
python -m workers.reservation_expiry --once
```

Run continuously as a worker process:
```bash
cd backend
python -m workers.reservation_expiry --interval 60
```

## 3. Owner Account Provisioning

Idempotently create or verify an owner/admin account using environment variables (never hardcode credentials):
```bash
cd backend
OWNER_NAME="Store Owner" OWNER_PHONE="+919999999999" OWNER_EMAIL="owner@example.com" OWNER_PASSWORD="<secret>" python -m scripts.create_owner
```
