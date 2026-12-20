# Annapurna Farm Fresh & Organics (`affo`)

Direct-to-consumer (D2C) organic grocery and farm-produce storefront, customer portal, and owner operations platform built with **React + TypeScript + Vite** (`frontend/`) and **FastAPI + SQLAlchemy 2 + PostgreSQL + Alembic** (`backend/`).

---

## Verified Repository Status (`main` @ `2d4626e`)

> Latest audit baseline: `2d4626ea2809f03c515add1c5ca7aa46e55819a1` (`docs/COMPLETE_PROJECT_AUDIT_REPORT.md`)

- **Current Maturity:** **COD MVP Code-Substantial (`87.7%` COD MVP code score) — `Ready for Internal Testing` once PostgreSQL is started (`NOT READY` for Staging or Production deployment).**
- **Full `F01`–`F42` Code Completion:** **`66.9%`** (`20` Complete, `10` Partial, `11` Blocked/Deferred, `1` Not Started).
- **Alembic Head:** `0010_order_slot_snapshot` (single linear chain `0001`–`0010`, **`32` PostgreSQL tables**).
- **Implemented API Surface:** `19` mounted routers under `/api/v1` (public catalogue, cookie auth, profile/deletion, addresses, persistent cart, PIN serviceability, `Asia/Kolkata` delivery slots, server-authoritative checkout quotes & idempotent COD orders, receipts, customer notifications, and admin management/reporting/audit).
- **Unimplemented / Blocked Scopes:** Online payment gateway & webhooks (`F25`), refunds/reconciliation (`F27`), SMS OTP recovery (`F08`), coupons/wallet/referrals (`F28`–`F30`), product reviews (`F06`), contact form endpoint (`F37`), external email/SMS/alerting (`F34`), GPS/Maps (`F33`), and production hosting/DNS/TLS/cron (`F41`).

---

## Monorepo Architecture

```text
affo/
  frontend/        React 18 + TypeScript + Tailwind + Vite storefront & admin SPA
  backend/         FastAPI modular monolith, SQLAlchemy ORM, Alembic migrations, CLI workers
  infra/           Local PostgreSQL Docker Compose setup & backup/restore CLI tooling
  docs/            Specs, coordination rules, audits, tracker, and launch checklist
  .github/         GitHub Actions workflows (frontend-ci.yml, backend-ci.yml)
```

---

## Quick Local Setup

### 1. Local PostgreSQL (Docker)

From the repository root:

```bash
cp infra/.env.example infra/.env
cp backend/.env.example backend/.env
# Set strong local passwords and distinct annapurna_dev / annapurna_test URLs

python infra/scripts/local_db.py db-up
python infra/scripts/local_db.py db-migrate
python infra/scripts/local_db.py db-health
```

### 2. Backend (FastAPI)

```bash
cd backend
python -m pip install -e ".[dev]"
python -m alembic upgrade head

# Optional non-production sample catalogue seed:
python -m scripts.seed_demo_data

# Provision or verify an owner/admin user (role='admin'):
OWNER_NAME="Store Owner" OWNER_PHONE="+919999999999" OWNER_EMAIL="owner@example.com" OWNER_PASSWORD="<secret>" python -m scripts.create_owner

uvicorn app.main:app --reload --port 8000
```

### 3. Frontend (React / Vite)

```bash
cd frontend
cp .env.example .env
# Set VITE_DATA_MODE=api for live backend integration, or keep VITE_DATA_MODE=demo for browser sandbox
npm ci
npm run dev
```

---

## Verification Commands

### Frontend (`frontend/`)

```bash
npx tsc --noEmit
npm run lint
npm run build
npm test
```

### Backend (`backend/`)

```bash
python -W error::SyntaxWarning -m compileall -q app migrations scripts workers
python -m ruff check app tests migrations
python -m alembic heads
python -m scripts.release_smoke_check
python -m scripts.release_smoke_check --check-db   # Requires running PostgreSQL & DATABASE_URL
python -W error::SyntaxWarning -m pytest -v       # Full PostgreSQL suite requires TEST_DATABASE_URL
```

*(Note: If `pytest-asyncio 0.23.x` is installed globally alongside `pytest 9.x`, run with `-p no:asyncio` or inside a clean `.[dev]` virtualenv so `tests/db/__init__.py` collection does not raise `AttributeError: 'Package' object has no attribute 'obj'`.)*

---

## Authoritative Documentation Index

- **Master Audit Report (`2d4626e`):** [docs/COMPLETE_PROJECT_AUDIT_REPORT.md](docs/COMPLETE_PROJECT_AUDIT_REPORT.md)
- **Maintained Feature & Task Tracker:** [docs/PROJECT_COMPLETION_TRACKER.md](docs/PROJECT_COMPLETION_TRACKER.md)
- **Production Launch Gate Checklist:** [docs/PRODUCTION_LAUNCH_CHECKLIST.md](docs/PRODUCTION_LAUNCH_CHECKLIST.md)
- **Feature Specification (`F01`–`F42`):** [docs/features_implementation.md](docs/features_implementation.md)
- **System Architecture:** [docs/architecture.md](docs/architecture.md)
- **Database Reference:** [docs/database.md](docs/database.md)
- **Infrastructure & Backup CLI Guide:** [infra/README.md](infra/README.md)
- **Frontend Handoff Contracts:** [docs/Santosh Frontend Handoff.md](docs/Santosh%20Frontend%20Handoff.md)
