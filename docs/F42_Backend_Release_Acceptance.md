# F42 — Backend Release Readiness & Acceptance Criteria

## Release Smoke Checks
1. **Single Alembic head invariant:**
   ```bash
   cd backend
   python -m scripts.release_smoke_check
   ```
   With live database verification:
   ```bash
   python -m scripts.release_smoke_check --check-db
   ```
2. **Lint & formatting:**
   ```bash
   ruff check app tests migrations
   git diff --check
   ```
3. **Full PostgreSQL test suite:**
   ```bash
   python -W error::SyntaxWarning -m pytest -v
   ```

## Backend Acceptance Criteria
- `alembic heads` reports a single head (`0006_engagement_ops_schema`).
- `/api/v1/health` returns `200` with `{"status": "ok", "mode": "api"}`, `X-Request-Id`, and security response headers; `/api/v1/health/ready` verifies database connectivity.
- Live PostgreSQL HTTP tests pass end-to-end without monkeypatched service substitutes for:
  - Customer registration, login, `/me`, and logout revocation;
  - Public catalogue reads and `404` envelopes;
  - Saved addresses, cart mutations, checkout quote, COD order creation, order detail, and cancellation;
  - Admin RBAC (`401`/`403`), COD capture, cancelled-order capture refusal (`409`), audit events, and internal admin notifications;
  - Standardized `401`, `403`, `404`, `409`, `422`, and `429` JSON error envelopes without secret/SQL/stack-trace leakage.
