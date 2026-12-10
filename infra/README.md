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

## 4. PostgreSQL Backup, Verification, Retention, and Restore Drill

Use `infra/scripts/backup_restore.py` for custom-format (`pg_dump -Fc`) PostgreSQL backups, SHA-256 checksum verification, retention pruning, and fail-closed `pg_restore` operations. Requires `pg_dump` and `pg_restore` on `PATH`.

### Creating a Backup
Creates a `.dump` archive in `infra/backups/` (or `--output-dir`) along with a `<backup>.dump.sha256` sidecar file:
```bash
python infra/scripts/backup_restore.py backup --output-dir infra/backups
```
You may also pass `--database-url` explicitly (otherwise `DATABASE_URL` from the environment or `backend/.env` is used). Passwords are passed via `PGPASSWORD` and redacted from logs and error output.

### Verifying Backup Integrity (SHA-256)
Verify a backup archive against its `.sha256` sidecar before storing or restoring:
```bash
python infra/scripts/backup_restore.py verify infra/backups/annapurna_dev_20261210T120000Z.dump
```
The `.sha256` file uses standard `sha256sum` format (`<digest>  <filename>`), so `sha256sum -c` also works on Linux/macOS.

### Retention Policy & Pruning
Prune old `.dump` files (and their matching `.sha256` sidecars) by count (`--keep-latest`) and/or age (`--max-age-days`). Always preview with `--dry-run` first:
```bash
# Preview pruning keeping the 7 newest backups and removing anything older than 30 days
python infra/scripts/backup_restore.py prune --backup-dir infra/backups --keep-latest 7 --max-age-days 30 --dry-run

# Apply pruning
python infra/scripts/backup_restore.py prune --backup-dir infra/backups --keep-latest 7 --max-age-days 30
```

### Restore Safety Guards & Restore Drill Steps
`restore` verifies the `.sha256` checksum by default and **fails closed** if:
- `APP_ENV=production` (unless `--confirm-production` is explicitly passed), or
- the target database host is non-local (anything other than `localhost`, `127.0.0.1`, or `::1`, unless `--confirm-non-local` is explicitly passed).

Recommended local restore drill:
```bash
# 1. Create a fresh backup and verify its checksum
python infra/scripts/backup_restore.py backup --output-dir infra/backups
python infra/scripts/backup_restore.py verify infra/backups/<backup_file>.dump

# 2. Restore into an isolated local test/drill database (never production)
APP_ENV=development python infra/scripts/backup_restore.py restore \
  infra/backups/<backup_file>.dump \
  --database-url postgresql+psycopg://postgres:<secret>@localhost:5432/annapurna_restore_drill

# 3. Verify schema revision and application health after restore
python infra/scripts/local_db.py db-health
```
