# Production Launch Checklist — Annapurna Farm Fresh & Organics (`Satwik0212/affo`)

> **Baseline:** `main` @ `2d4626ea2809f03c515add1c5ca7aa46e55819a1`
> **Current Status:** `Ready for Internal Testing` (with local PostgreSQL started) — **NOT READY for Staging or Production Launch**.

Use **Part I** to launch a **COD-Only Single-Process MVP** (`uvicorn --workers 1`). Complete **Part II** before switching on online payments, multi-worker scaling, or loyalty modules.

---

## Part I — COD MVP Production Launch Gates (Mandatory Before Going Live)

### 1. Critical Application Fixes (Code)

- [ ] **Fix & Schedule Reservation Expiry (`P0-01`):**
  - Refactor `backend/workers/reservation_expiry.py` to call `app.services.orders.expire_stale_reservations(..., fail_pending_orders=True)` so stale unpaid orders fail cleanly, booked delivery slots release capacity, and `InventoryMovement(movement_type="expire")` audit rows are written.
  - Configure cron or systemd timer to execute `python -m workers.reservation_expiry --once` every `1`–`5` minutes on the production host.
- [ ] **Admin Product `image_url` Validation (`P1-01`):** Reject non-`https://` and non-`/images/` image URLs in `backend/app/schemas/admin.py` (`422`).
- [ ] **SQL Wildcard Escaping (`P1-02`):** Add `_escape_like()` + `escape="\\"` to `backend/app/repositories/catalogue.py:106-107` and `backend/app/repositories/serviceability.py:49-51`.
- [ ] **Order Transition Integrity (`P1-03`):** Disallow admin `pending_payment -> confirmed` bypass in `backend/app/services/orders.py` and set `payment_status = "failed"` when `to_status == "failed"`.
- [ ] **Frontend Production Mode Safeguard & Resilience (`P1-04`):**
  - Ensure `frontend/src/lib/api/config.ts` never silently defaults production builds (`import.meta.env.PROD`) to `'demo'` if `VITE_DATA_MODE` is omitted.
  - Add React `ErrorBoundary`, `ScrollToTop`, `/admin/*` `NotFoundPage` route, snake_case `StatusBadge` styling, `AdminOrdersPage` API filter/empty state, remove `"In-Browser State Synchronizer"` API footer label, and remove dead `ordersApi.checkServiceability`.
- [ ] **Runtime Dependency Upgrades (`P1-06`):** Resolve High/Critical advisories reported by `npm audit` (specifically runtime dependencies `react-router-dom`, `zod`, and build/test packages) and verify `npm run build` + `npm test`.
- [ ] **Video Asset Offload / Prune (`P1-05`):** Remove or offload the `92.71 MB` of `.mp4` files under `frontend/public/videos/` (`13` of `15` unreferenced) so VPS/origin bandwidth is not saturated.

### 2. Business Legal, Contact & Brand Approvals (`Owner Required`)

- [ ] **Real Business & Contact Details (`F32`):** Replace placeholders in `frontend/src/config/business.ts` (`Demo Placeholder` FSSAI, `.demo` email, demo helpline, demo address), resolve & merge PR `#42`, and confirm `isBusinessInfoApproved() === true`.
- [ ] **Brand Claims Sign-Off (`F01`):** Review `frontend/src/config/brandClaims.ts`; keep unapproved claims `approved: false` or obtain lab/legal proof before flipping `approved: true`.
- [ ] **Legal Pages Live (`P0-04`):** Publish `/privacy-policy`, `/terms`, and `/refund-policy` routes linked from `StoreFooter` and `RegisterPage`/`CheckoutPage`.
- [ ] **SEO & Crawl Hygiene (`P3-01`):** Add `<meta name="description">` to `frontend/index.html` and `frontend/public/robots.txt` disallowing `/admin`.

### 3. Infrastructure, PostgreSQL, TLS & Secrets (`F38`, `F41`)

- [ ] **Hosting & Domain Provisioned:** Confirm production VPS/PaaS, domain registrar, DNS A/AAAA/CNAME records, and HTTPS TLS certificates (e.g., Let's Encrypt via Nginx/Caddy).
- [ ] **Reverse Proxy Configuration:**
  - Serve static Vite `frontend/dist/` over HTTPS with HTTP -> HTTPS redirect.
  - Proxy `/api/*` and `/health*` to FastAPI loopback (`127.0.0.1:8000`) forwarding `X-Forwarded-For` and setting `TRUSTED_PROXY_IPS` in backend env to match the exact proxy IP(s).
  - Enforce request body size limits (`client_max_body_size`) and upstream timeouts.
- [ ] **Single-Worker MVP Enforcement (`F39`):** Run FastAPI with **exactly 1 worker (`uvicorn app.main:app --workers 1`)** until `SlidingWindowRateLimiter` is migrated to Redis (`P2-08`).
- [ ] **Dedicated Managed PostgreSQL (Not Publicly Exposed):**
  - Restrict Postgres port `5432` to private network / loopback / allowlist only.
  - Use a non-superuser runtime role (`annapurna_app`) distinct from staging/test DBs.
  - Ensure `DATABASE_URL` contains no localhost hosts or placeholder markers.
- [ ] **Production Backend Environment Validation (`config.py`):**
  - `APP_ENV=production`
  - `APP_SECRET_KEY` set outside Git (`>= 32` chars, high entropy)
  - `CORS_ORIGINS` set strictly to exact `https://` storefront origin(s) (no `*`, no HTTP, no localhost)
  - `ALLOW_API_DOCS_IN_PRODUCTION=false` (`/docs`, `/redoc`, `/openapi.json` disabled)
  - `DB_ECHO=false`
  - `COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax` (or configured domain if split API subdomain)
- [ ] **Production Frontend Build Env:** Build `frontend/` strictly with `VITE_DATA_MODE=api` and live `https://.../api/v1` `VITE_API_BASE_URL`.
- [ ] **Owner Bootstrap:** Run `python -m scripts.create_owner` once with production owner credentials (never via hardcoded scripts or migrations).
- [ ] **Initial Production Operational Seed:** Using `/admin/delivery`, configure real serviceable 6-digit PIN codes (`F12`), active `Asia/Kolkata` delivery slots (`F13`), and active store products/stock (`F19`/`F20`) before opening traffic. *(Never run `scripts/seed_demo_data.py` in production; it is blocked when `APP_ENV=production`.)*

### 4. Backups, Verification & Operations Sign-Off (`F40`, `F42`)

- [ ] **Live PostgreSQL Full Test Gate (`P0-02`):** Run full `pytest -v` (zero skips, zero failures across unit, concurrency, migration, and live HTTP tests) in CI/staging against PostgreSQL 16.
- [ ] **Database Backup & Verified Restore Drill (`F40`):**
  - Schedule daily automated custom-format backups (`infra/scripts/backup_restore.py backup` + `.sha256` verification) copied to off-server encrypted storage.
  - Execute and record at least **one full restore drill** onto a separate staging/scratch database (`verify` -> `pg_restore` -> `alembic current` == `0010_order_slot_snapshot` -> row-count & smoke query check).
- [ ] **Production Smoke Verification (`F42`):**
  - Verify `python -m scripts.release_smoke_check --check-db --require-production` exits `0`.
  - Verify `GET /api/v1/health/ready` returns `200` (`{"status": "ok"}`) with `SecurityHeadersMiddleware` headers (`Strict-Transport-Security`, `X-Frame-Options: DENY`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff`).
  - Complete one end-to-end staging/prod dry-run order (`register` -> `address` -> `serviceability` -> `slot` -> `quote` -> `COD order` -> `admin COD capture` -> `delivered` -> `Order Receipt` download -> `CSV export`).

---

## Part II — Full Platform Post-MVP Gates (`P2` & `P3`)

- [ ] **Online Payment Gateway (`F25`) & Refunds (`F27`):** Gateway merchant KYC & API keys stored securely; signed webhook HMAC-SHA256 + replay verification active; `refunds` schema, endpoints, and reconciliation worker tested in sandbox before live cutover.
- [ ] **External Notifications & Monitoring (`F34`):** SMTP/SMS/WhatsApp providers onboarded; `workers/notifications.py` active; uptime check & error tracking alerting owner on 5xx / `/health/ready` failure.
- [ ] **OTP Recovery (`F08`):** SMS vendor + India DLT approved and end-to-end password/account recovery tested.
- [ ] **Horizontal Scaling Readiness (`F39`):** Shared Redis store backing rate limiting (`SlidingWindowRateLimiter`), PgBouncer connection pooling configured, and load test completed against staging.
- [ ] **GST / Tax Invoices & Loyalty (`F35`, `F28`–`F30`, `F06`, `F37`):** Tax slabs / GSTIN confirmed with accountant before switching non-tax Order Receipts to Tax Invoices; coupons/wallet/referrals/reviews/contact SLA approved by owner.
