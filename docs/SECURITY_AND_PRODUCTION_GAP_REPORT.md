# Security, External Services & Production Gap Report — Annapurna (`Satwik0212/affo`)

> **SUPERSEDED HISTORICAL SNAPSHOT (`a02a522`):** Subsequent PRs through `main` @ `2d4626e` resolved many application security and operational gaps listed below (`APP_ENV=production` fail-closed validation in `config.py`, `SecurityHeadersMiddleware`, global CSRF Origin middleware, `TRUSTED_PROXY_IPS` right-to-left XFF parsing, `SlidingWindowRateLimiter`, PII/secret log redaction, global `IntegrityError`/`StarletteHTTPException`/`Exception` envelopes, CSV formula sanitization, `/health/ready`, `scripts/create_owner.py`, `infra/docker-compose.yml`, `infra/scripts/backup_restore.py`, real `AdminTopbar` logout, and PR `#88` storefront demo gating).
>
> **For current verified security findings at `2d4626e`** (in-memory single-process rate limiter, duplicate/incomplete `workers/reservation_expiry.py`, unvalidated `image_url` schemes in `schemas/admin.py`, unescaped `.ilike()` filters, `pending_payment -> confirmed` guard, missing legal routes, `9` npm audit advisories, and absent `F41` hosting/TLS/deploy infra), see [COMPLETE_PROJECT_AUDIT_REPORT.md](COMPLETE_PROJECT_AUDIT_REPORT.md) and [PRODUCTION_LAUNCH_CHECKLIST.md](PRODUCTION_LAUNCH_CHECKLIST.md).

- **Audit Baseline (`HEAD`):** `main` @ `a02a5225321f31491c51da3c7a32a3dcd6160db1`
- **Target Workload (`docs/Production Project.md`):** `2,000` concurrent users (**[ASSUMPTION]** — target capacity model, unverified by load testing)
- **Overall Security & Production Verdict:** **NOT READY FOR PRODUCTION DEPLOYMENT** **[CONFIRMED FACT]** — Core database integrity, password hashing, HttpOnly cookie auth, RBAC dependencies, and transactional row locking are solid for an initial monolith, **but** critical production security controls (rate limiting, CSRF, webhook verification, prod fail-closed settings, security headers, admin logout cookie revocation), operational scripts (`create_owner.py`, `infra/**`, backups, reservation expiry worker), and live-DB HTTP E2E / load / security tests are missing or broken.

---

## Integrity & Protection Classification Legend

Every finding in this report explicitly separates protection state and evidence provenance:
- **Protection Categories:**
  - **(a) Implemented Protections** — Verified active in `a02a522` source/config/migrations.
  - **(b) Documented Intentions** — Specified in `docs/` (`Production Project.md`, `coordination_guide.md`, `architecture.md`) without runtime enforcement.
  - **(c) Missing Protections** — Absent or broken in current code/infra.
  - **(d) Provider-Dependent Protections** — Blocked on vendor selection, onboarding, or credentials (e.g., payment gateway HMAC, SMS/OTP DLT, CDN/WAF).
- **Evidence Tags:** **[CONFIRMED FACT]**, **[REPO EVIDENCE]**, **[PREVIOUS REPORT]**, **[ASSUMPTION]**, **[PROPOSAL]**, **[UNRESOLVED DECISION]**, **[BLOCKED WORK]**, **[MISSING WORK]**.

---

## 1. Comprehensive Security Audit

### 1.1 Secrets Handling, `.gitignore` & `.env` Hygiene
- **(a) Implemented Protections** **[REPO EVIDENCE]**: `.gitignore` excludes `.env` and `.env.*` while preserving `!.env.example`. `backend/.env.example` (`573 B`) and `frontend/.env.example` (`250 B`) contain only `CHANGE_ME` / `demo` placeholders. `backend/.env` (`559 B`) is ignored (`git check-ignore -v` verified) and was **not read** during this audit. Frontend `vite.config.ts` / `.env.example` expose no backend secrets (`VITE_*` contains only mode and public API URL).
- **(b) Documented Intentions** **[REPO EVIDENCE]**: `Production Project.md` §4 & `coordination_guide.md` §12 require secret rotation, protected runtime storage, and redaction from logs.
- **(c) Missing Protections** **[MISSING WORK]**: No automated secret-scanning CI gate (`gitleaks` / `trufflehog`), no key-rotation runbook, and no runtime `SECRET_KEY` / HMAC webhook secret configuration in `backend/app/core/config.py`.

### 1.2 CORS, CSRF & Cookie / Session Security
- **(a) Implemented Protections** **[REPO EVIDENCE]**:
  - `app/main.py:57-63` configures `CORSMiddleware` with explicit `allow_origins=settings.cors_origins` (no wildcard `*` when credentials are allowed) and `allow_credentials=True`.
  - `app/api/v1/endpoints/auth.py:16-26` issues opaque session cookie `affo_session` with `httponly=True`, `samesite="lax"`, `secure=(settings.app_env == "production")`, `max_age=14 days`, `path="/"`.
  - `app/core/security.py:45-52` generates 32-byte URL-safe tokens (`secrets.token_urlsafe(32)`) and stores only SHA-256 `token_hash` in `user_sessions` (`expires_at`, `revoked_at`).
  - `frontend/src/lib/api/client.ts:49,96` sends `credentials: 'include'`.
- **(c) Missing Protections** **[REPO EVIDENCE]** **[MISSING WORK]**:
  - **No CSRF protection:** `main.py` has no CSRF token (`Double Submit` / synchronizer token) and no `Origin`/`Referer` check on state-changing routes (`POST`/`PUT`/`PATCH`/`DELETE`), relying solely on `SameSite=Lax` (which does not protect against same-site subdomain attacks or top-level GET-like misuses, and fails if `SameSite=None` is ever needed for cross-site hosting). Also `CORSMiddleware` sets `allow_methods=["*"]` and `allow_headers=["*"]`.
  - **Admin Logout Cookie Leak (`AdminTopbar.tsx:82-86`):** Clicking Logout in the admin topbar only resets demo state (`SET_ADMIN_AUTH: false`) and **never calls `POST /api/v1/auth/logout`**, leaving the server-side `affo_session` cookie and `UserSession` row active!
  - **`delete_cookie` Flag Mismatch (`auth.py:63-67`):** `logout` calls `response.delete_cookie(key=..., path="/", samesite="lax")` without passing `secure=(settings.app_env == "production")` or `httponly=True`. Some browsers/clients require matching `Secure` attributes to clear cookies cleanly.
  - **Prod CORS Fail-Open Default (`config.py:25`):** `Settings.cors_origins` defaults to `["http://localhost:5173", "http://127.0.0.1:5173"]` even when `APP_ENV=production`.
  - **Always-Mounted Demo Store (`App.tsx:63`, `AppStoreContext.tsx:122,145`):** `ANNAPURNA_STORE_V1` in `localStorage` defaults `isAdminLoggedIn: true` in demo mode; while backend `require_admin` ignores `localStorage`, demo state still leaks into `AdminSidebar`, `AdminTopbar`, `StoreHeader`, `AccountPage`, and `ProfilePage` in API mode.
  - **No Session Cleanup / Rotation:** `user_sessions` expired rows are never purged; `models/admin_session.py` is `0 B` (admin uses `user_sessions`).

### 1.3 Password Hashing, Authentication & Authorization (RBAC)
- **(a) Implemented Protections** **[REPO EVIDENCE]**:
  - `app/core/security.py:7-42`: `PBKDF2-HMAC-SHA256` with `600,000` iterations, 16-byte `secrets.token_bytes(16)` salt, and constant-time `hmac.compare_digest`.
  - `app/api/dependencies.py:15-30`: `get_current_user` validates `affo_session` against non-revoked, unexpired `UserSession` and `User.status == "active"`; `require_admin` enforces `current_user.role == "admin"` (verified by 403 tests across all 11 `/admin/*` endpoints in `tests/integration/test_admin_api.py`).
  - Customer reads/writes (`/addresses/*`, `/orders/*`, `/cart/*`, `/me`) scope queries to `user_id == current_user.id` and return `404` on foreign/invalid UUIDs without disclosing existence.
- **(b) Documented Intentions vs Code (`[PREVIOUS REPORT]` / `[REPO EVIDENCE]`):** `docs/database.md` and `docs/satwik_prompts.md` cite `Argon2id` / `Argon2`; actual implementation uses stdlib `PBKDF2-HMAC-SHA256` (`600,000` iter, OWASP-aligned).
- **(c) Missing Protections** **[REPO EVIDENCE]** **[MISSING WORK]**:
  - **`UpdateProfileRequest` (`schemas/profile.py:8`) omits `extra="forbid"`:** Silently ignores unexpected keys (`role`, `status`) instead of rejecting with `422` per `coordination_guide.md §6.4`.
  - **Admin Status Transition Bypasses Payment (`services/orders.py:43`):** `ALLOWED_ORDER_TRANSITIONS["pending_payment"]` permits admin `PATCH /admin/orders/{id}/status` to move `pending_payment -> confirmed` without payment capture, and `pending_payment -> failed` leaves `payment_status="pending"`.
  - **Admin Bootstrap Missing:** `scripts/create_owner.py` is `0 B` — no secure CLI exists to provision the initial admin account.
  - **Unvalidated Password/Phone Content:** `RegisterRequest` allows whitespace-only 8-char passwords (`"        "`) and arbitrary 6–20 char phone strings (`"abc123"`).
- **(d) Provider-Dependent Protections** **[BLOCKED WORK]**: Phone OTP verification (`phone_verified_at` in `users`, `integrations/otp/base.py` `0 B`) awaits SMS/OTP vendor + India DLT onboarding (`F08`).

### 1.4 Input Validation, SQL Injection, XSS & CSV Injection
- **(a) Implemented Protections** **[REPO EVIDENCE]**:
  - 100% of queries use SQLAlchemy 2.0 parameterized ORM statements (only raw SQL is `text("SELECT 1")` in `db/session.py:68`), eliminating classical SQL injection.
  - Pydantic v2 schemas validate lengths, integer bounds (`price_minor >= 0`, `quantity >= 1`), and 6-digit `pincode` (`^[0-9]{6}$`). PostgreSQL `CHECK` constraints enforce `~ '\S'` non-empty strings, currency ISO format, and `reserved <= on_hand`.
- **(c) Missing Protections** **[REPO EVIDENCE]**:
  - **SQL `LIKE` Wildcard Injection (`repositories/catalogue.py:99`):** `Product.name.ilike(f"%{q.strip()}%")` does not escape `%` or `_` characters (allows wildcard DoS / broad match).
  - **Unvalidated `image_url` Scheme (`schemas/admin.py:19,31`):** Accepts any non-empty string up to 500 chars (`javascript:`, `data:`, `blob:` from `ProductForm.tsx:84`). Must restrict to `https://` or relative `/images/...` paths.
  - **CSV Formula Injection (`endpoints/admin_reports.py:37-52`):** `orders.csv` writes `order_number`, `status`, etc. raw via `csv.writer` without neutralizing leading `=`, `+`, `-`, `@`, `\t`, `\r` (and loads all rows into `StringIO`).
  - **Unhandled `IntegrityError` -> 500 Crashes:** Whitespace-only strings on `CreateAddressPayload`/`UpdateAddressPayload`/`AdminProductPayload`/`AdminProductUpdatePayload`, duplicate `unit` on `PATCH /admin/products/{id}`, concurrent `is_default=True`, and `DELETE /addresses/{id}` on quoted addresses (`ON DELETE RESTRICT`) trigger unhandled 500 `IntegrityError`s.
  - **Unhandled 404/405/500 Envelopes (`app/main.py`):** Missing handlers for `StarletteHTTPException`, `IntegrityError`, and `Exception` expose FastAPI default `{"detail": ...}` or raw 500s.

### 1.5 Rate Limiting, Webhook Verification, Idempotency & Audit Logging
- **(c) Missing Protections** **[MISSING WORK]**:
  - **Rate Limiting:** Zero rate limiting exists in FastAPI middleware or `infra/nginx/` on `/auth/login`, `/auth/register`, `/checkout/quote`, `/orders`, or future `/webhooks`.
  - **Webhook Signature Verification:** `endpoints/payments.py` and `integrations/payments/base.py` are `0 B`. `services/payments.py:process_payment_webhook` implements atomic `PaymentEvent` `(provider, provider_event_id)` deduplication and amount/currency verification, **but has no HTTP route and no HMAC-SHA256 / timestamp-replay check**.
  - **Audit Logging (`models/audit_event.py` `0 B`):** While `OrderStatusEvent` and `InventoryMovement` provide domain ledgers, general admin/security audit logging (`audit_events` for login failures, admin product/price edits, customer deletion requests, CSV exports) is `0 B`.
  - **Structured Logging & PII Redaction (`core/logging.py`):** Uses plain-text formatter (not JSON) and has no automated redaction filter for `password`, `Cookie`, `Authorization`, or PII fields.
- **(a) Implemented Protections + Gaps on Idempotency** **[REPO EVIDENCE]**:
  - `services/checkout.py` implements `IdempotencyRecord` with `begin_nested()` savepoints and ascending `variant_id` `FOR UPDATE` locking (verified by 14 concurrency tests).
  - **Gaps:** `compute_request_hash` omits `slot_id`, `coupon_code`, `wallet_amount_minor`; `POST /orders` returns HTTP `200` instead of `201`; `CheckoutPage.tsx:250-254` rotates `idempotencyKey` on error in `catch`.

### 1.6 Data Retention, Fail-Closed Prod Config, Security Headers & Body Limits
- **(a) Implemented Protections** **[REPO EVIDENCE]**: `deletion_requests` table and `POST /api/v1/me/deletion-requests` exist (`F18`).
- **(c) Missing Protections** **[MISSING WORK]**:
  - No UI trigger for account deletion; no admin approval/anonymization job (`users.status = 'deleted'`).
  - **No fail-closed prod validation:** `APP_ENV=production` still boots with default localhost `cors_origins`, allows HTTP-only assumptions if misconfigured, and leaves Swagger `/docs`, `/redoc`, `/openapi.json` publicly exposed.
  - **No security headers or body size limits:** Neither FastAPI nor `infra/nginx/` sets `Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, or `client_max_body_size` / request timeouts.

---

## 2. Production-Readiness, CI, Deployment, Scalability & Disaster Recovery

| Dimension | Current State (`[REPO EVIDENCE]`) | Gaps & Risks | Required Before Launch (`[PROPOSAL]`) |
|---|---|---|---|
| **Infra & Deployment (`infra/`)** | `infra/README.md`, `deploy.sh`, `backup_postgres.sh` are `0 B`; `nginx/`, `systemd/` are empty; no `Dockerfile` or `docker-compose.yml`; `gunicorn` absent from `pyproject.toml`. | **[MISSING WORK]** Cannot deploy, proxy TLS, supervise ASGI workers, or restart cleanly from repo artifacts. | Add Nginx TLS reverse proxy, Gunicorn+Uvicorn systemd/container config, `deploy.sh` running `alembic upgrade head`. |
| **Health & Readiness (`endpoints/health.py`)** | `GET /health` and `GET /api/v1/health` return static `{"status": "ok", "mode": "api"}`. `db/session.py:check_database_readiness()` exists but is unused. | **[REPO EVIDENCE]** Load balancer/systemd cannot detect DB outages or pool exhaustion via `/health`. | Wire `check_database_readiness()` into `/health` (or `/health/ready` returning 503 on DB failure). |
| **Migrations & Rollback** | Linear chain `0001`–`0005` (`test_migrations.py` passes upgrade/downgrade on isolated PG). | **[MISSING WORK]** `alembic current` failed locally against runtime `DATABASE_URL` (auth mismatch); no zero-downtime migration or rollback runbook exists. | Write migration/rollback runbook in `infra/README.md` and gate deploys on `alembic upgrade head`. |
| **Backups & Disaster Recovery** | `infra/scripts/backup_postgres.sh` is `0 B`; no off-server storage, retention, or RPO/RTO defined. | **[MISSING WORK]** **[UNRESOLVED DECISION]** Risk of permanent data loss on VPS disk/DB failure. | Implement encrypted daily `pg_dump` + WAL/PITR (if managed DB) + off-server upload + tested restore drill. |
| **Workers & Reservation Expiry** | `app/workers/{exports,notifications,payment_reconciliation}.py` are `0 B`. `services/orders.py:expire_stale_reservations` exists and is concurrency-tested, **but has zero runtime callers**. | **[REPO EVIDENCE]** **[MISSING WORK]** Unpaid `pending_payment` orders (or abandoned non-COD orders) hold `reserved` stock **indefinitely**, starving real buyers. | Schedule periodic `expire_stale_reservations` worker/cron (every 1–5 min) + stale session purge. |
| **Monitoring, Alerting & Error Reporting** | `F34` (alerting/monitoring) not started; plain-text `request_id` logging only; no Prometheus/OpenTelemetry/Sentry. | **[MISSING WORK]** **[UNRESOLVED DECISION]** Zero visibility into 5xx spikes, webhook failures, or disk/DB saturation. | Configure structured JSON logs (PII-redacted), Sentry/error tracking, and external uptime/alert hooks. |
| **CI/CD & Test Coverage** | `backend-ci.yml` runs Ruff + Alembic heads + Pytest (PG 16); `frontend-ci.yml` runs `npm ci && npm run build`. `.github/pull_request_template.md` is `0 B`. | **[CONFIRMED FACT]** All 4 `tests/integration/test_*_api.py` files **monkeypatch** services/repos; `conftest.py` & `test_payment_webhooks.py` are `0 B`; `0` FE lint/unit/E2E/a11y/SAST/load tests. | Add live-DB HTTP E2E tests (no monkeypatching), FE ESLint + Vitest + Playwright smoke tests, and `pip-audit`/`npm audit`/Bandit in CI. |
| **2,000-User Scalability** | **[ASSUMPTION]** Target `2,000` concurrent users (`Production Project.md`). Current DB pool: `db_pool_size=5, db_max_overflow=10` (15 conns/worker) sync SQLAlchemy. No PgBouncer, no Redis/HTTP `Cache-Control`, unpaginated `/admin/inventory` & `orders.csv`. **`frontend/public/videos/` contains 15 `.mp4` files totaling `92.71 MB` (`public/` total `117.96 MB`)**. | **[REPO EVIDENCE]** **[ASSUMPTION]** Serving `92.71 MB` of autoplay/modal `.mp4` video from a small VPS origin under 2,000 users will saturate origin bandwidth immediately; sync worker threads + 15 DB conns/worker will exhaust PG connections without PgBouncer and caching; zero load tests exist. | Offload static assets & videos to CDN/object storage (e.g., Cloudflare Pages/R2), add `Cache-Control` on public catalogue/assets, size Gunicorn workers + PgBouncer, paginate `/admin/inventory`, and execute `k6`/`Locust` staging load tests. |

---

## 3. External Services Inventory (Strictly From Repository Evidence)

| Category | Item / Service | Repository Evidence (`[REPO EVIDENCE]`) | Current Status & Blockers |
|---|---|---|---|
| **1. Confirmed Integrated** | PostgreSQL 16 (via SQLAlchemy 2 + `psycopg` 3 + Alembic) | `backend/pyproject.toml`, `backend-ci.yml` (`postgres:16-alpine`), `migrations/versions/0001`–`0005` | **Active** — 21 tables migrated; 81 live-PG tests pass against `TEST_DATABASE_URL`. |
| **1. Confirmed Integrated** | Google Fonts CDN & Unsplash Image URLs (FE runtime external fetches) | `frontend/index.html:10-14` (`fonts.googleapis.com`), `frontend/src/lib/images.ts`, `seedData.ts`, `HarvestBeltSection.tsx`, `SeasonalRecipesSection.tsx` | **Active in FE** — browser fetches external third-party URLs directly (`images.unsplash.com`, `fonts.googleapis.com`). |
| **1. Confirmed Integrated** | GitHub Actions (`backend-ci.yml`, `frontend-ci.yml`) | `.github/workflows/*.yml`, GitHub REST API Run `#28` | **Active** — CI runs on PR/push to `backend/**` and `frontend/**`. |
| **2. Configured But Unused** | Provider-Neutral Payment Ledger (`PaymentAttempt`, `PaymentEvent`, `process_payment_webhook`) | `models/payment*.py`, `services/payments.py`, `OrderDetail.payment_action` | **Unused at HTTP boundary** — `endpoints/payments.py` is `0 B`; FE hardcodes `'cod'`. |
| **2. Configured But Unused** | Demo `business.ts` Contact / Social Placeholders | `frontend/src/config/business.ts` (`tel:`, `mailto:`, demo Instagram/FB/Twitter/YT URLs) | **Placeholder data** — `HelpDrawer.tsx` links to demo phone/email; social links are unused demo URLs. |
| **3. Placeholder Adapters (`0 B`)** | Payment Gateway Adapter (`backend/app/integrations/payments/base.py`) | `0 B` file | **[MISSING WORK]** No provider client, intent creation, or webhook signature verifier. |
| **3. Placeholder Adapters (`0 B`)** | OTP / SMS Adapter (`backend/app/integrations/otp/base.py`) | `0 B` file | **[MISSING WORK]** No SMS/OTP dispatch or verification logic. |
| **3. Placeholder Adapters (`0 B`)** | Media / Object Storage Adapter (`backend/app/integrations/media/base.py`) | `0 B` file | **[MISSING WORK]** `ProductForm` currently sends `blob:` URLs because no media upload endpoint/adapter exists. |
| **4. Undecided Providers (`docs/` Candidates Only)** | Payment Gateway (Cashfree vs Razorpay/other), Hosting/VPS (Host IT Smart VPS SM 2 vs alternative), Frontend CDN/Object Storage (Cloudflare Pages + R2), TLS (Let's Encrypt), SMS/OTP (India DLT), WhatsApp, Email, Maps/Geocoding, Monitoring/Error Tracking (Sentry) | `docs/architecture.md`, `docs/features_implementation.md`, `docs/Production Project.md` | **[UNRESOLVED DECISION]** Mentioned strictly as candidates/proposals in `docs/`; **none are confirmed, purchased, or configured in code**. |
| **5. Missing Credentials / Config** | Gateway API Key/Webhook Secret, OTP/DLT Keys, R2/S3 Keys, SMTP/Email Keys, Sentry DSN, Production `DATABASE_URL` / `CORS_ORIGINS` | `backend/.env.example`, `backend/app/core/config.py` | **[BLOCKED WORK]** None of these fields exist in `Settings` or `.env.example` yet. |
| **6. Provider-Dependent Features** | `F08` (OTP/Phone Auth), `F25` (Online UPI/Card/Netbanking Payments), `F27` (Online Refunds), `F34` (External Alerts/Monitoring), `F40` (Off-Server Encrypted Backups), `F41` (Prod Hosting/DNS/TLS), plus `F04` real media uploads (`R2`/object storage) | `features_implementation.md`, `satwik_prompts.md`, `santosh_prompts.md` | **[BLOCKED WORK]** Cannot be marked production-complete without vendor selection, credentials, and sandbox/live verification. |

---

## 4. Local & CI Testing Verification Matrix

All local commands and GitHub REST API checks below are reproduced verbatim from `GATE_RESULT.md` (`2026-12-06T22:22Z`, strict read-only execution):

| Check Category | Exact Command / Source | Duration | Exit / Result | Scope, Coverage & Explicit Limitations (`[CONFIRMED FACT]`) |
|---|---|---:|---:|---|
| **Alembic Single Head** | `python -m alembic heads` (`backend/`) | `2.33s` | `0` (**PASSED**) | Verified single linear head `0005_checkout_orders_payments_schema (head)`. |
| **Alembic Current Revision** | `python -m alembic current` (`backend/`) | `2.64s` | `1` (**FAILED — Auth**) | Failed with `psycopg.OperationalError: FATAL: password authentication failed for user "postgres"` against runtime `DATABASE_URL` on `127.0.0.1:5432`. |
| **Backend Pytest Full Suite** | `python -W error::SyntaxWarning -m pytest -v` (`backend/`) | `19.50s` (`16.05s` pytest) | `0` (**PASSED**: `119 passed, 1 warning`) | `19` unit (`test_order_transitions.py`), `3` contract (`test_api_fixtures.py`), `6` db foundation (`test_db_foundation.py`), `10` mocked HTTP integration (`auth`: 3, `catalogue`: 3, `checkout`: 2, `admin`: 2), `62` live PG persistence (`catalogue`: 23, `identity`: 24, `cart_inventory`: 9, `orders_payments`: 6), `14` live PG concurrency (`inventory`: 4, `orders_payments`: 10), `5` migration (`test_migrations.py`). **Limitation:** 4 test files are `0 B` (`conftest.py`, `test_payment_webhooks.py`, `test_inventory_rules.py`, `test_pricing.py`), and all 4 `tests/integration/test_*_api.py` files monkeypatch services/repos. |
| **Backend Concurrency Repeat** | `python -W error::SyntaxWarning -m pytest tests/test_inventory_concurrency.py tests/test_orders_payments_concurrency.py -v` | `9.14s` (`5.92s` pytest) | `0` (**PASSED**: `14 passed`) | Repeated cleanly with zero deadlocks or flakiness against live isolated PG test DB. |
| **Backend Live-DB HTTP E2E** | *(none)* | — | **NOT CONFIGURED** | No tests hit real FastAPI routes backed by live PostgreSQL without monkeypatching (`backend/tests/conftest.py` is `0 B`). |
| **Backend Lint (`ruff`)** | `ruff check app tests migrations` | — | **UNABLE TO RUN locally** | `ruff` binary not installed in local Python 3.12 (`NOT FOUND`). **PASSED in CI** (Backend CI Run `#28`, `49s`, step 6 `conclusion=success`). |
| **Backend Typecheck (`mypy`)** | — | — | **NOT CONFIGURED** | `mypy` is absent from `pyproject.toml`, CI workflows, and local PATH. |
| **Frontend Typecheck** | `npx tsc --noEmit` (`frontend/`) | `43.14s` | `0` (**PASSED**) | `0` TypeScript compilation errors across all 88 `src/` files. |
| **Frontend Production Build** | `npm run build` (`tsc && vite build`, `frontend/`) | `55.59s` (`22.72s` Vite) | `0` (**PASSED**) | `2632 modules transformed`; `dist/` built cleanly (`index.html`, CSS, JS chunks). **Also PASSED in CI** (Frontend CI Run `#28`, `24s`, `0e83bec`). |
| **Frontend Lint / Unit / E2E / A11y** | *(none)* | — | **NOT CONFIGURED** | No `lint`, `test`, `e2e`, or `axe` scripts or dependencies in `frontend/package.json` (`0` FE test files). |
| **Security / SAST / Dependency Audit** | *(none)* | — | **NOT CONFIGURED** | No `bandit`, `semgrep`, `pip-audit`, `npm audit`, or secret-scanning gates configured in repo or CI. |
| **Load / Performance Tests** | *(none)* | — | **NOT CONFIGURED** | No `k6`, `Locust`, or `Artillery` suites exist to verify the 2,000-user target. |
| **GitHub CI Metadata Check** | GitHub REST API `/actions/runs` (`Satwik0212/affo`) | — | **HTTP 200 (PASSED)** | `gh` CLI absent; Backend CI Run `#28` (`f494948`, 49s) & Frontend CI Run `#28` (`0e83bec`, 24s) both `conclusion=success`. Raw log zip returned `HTTP 403 Forbidden` without auth. PR `#24` (`a02a522`) skipped path filters (docs-only). |

---

## 5. Exact Definition of "Ready for First Production Deployment"

Annapurna (`Satwik0212/affo`) can be declared **Ready for First Production Deployment** (initial COD + verified storefront launch, or COD + online gateway if onboarded) **only when ALL 8 gates below are demonstrably satisfied with recorded evidence on `main`**:

1. **Contract & Code Integrity Fixed (`[PROPOSAL]`):**
   - All 5 React Rules of Hooks violations on Admin pages (`AdminProductsPage`, `AdminOrdersPage`, `AdminInventoryPage`, `AdminCustomersPage`, `AdminAnalyticsPage`), `CategoryPage` loading race, `CheckoutPage` idempotency-key rotation, `AdminTopbar` real `authApi.logout()`, `ProductForm` UUID categories + valid image URLs (no `blob:`), `images.ts` local-path override, and `Select.tsx`/`Modal.tsx`/`Drawer.tsx` defects are fixed.
   - `AppStoreContext` demo data/badges/wallet/referral leaks are completely isolated from `VITE_DATA_MODE=api`; unbacked `engagementApi` routes (`WalletPage`, `ReferralsPage`, `HelpDrawer` contact form) and `checkServiceability` are either implemented (`S-P6`) or honestly feature-flagged off in API mode.
   - Backend fixes landed: `POST /orders` returns `201` (with replay status parity), `main.py` wraps `404`/`405`/`IntegrityError`/unhandled `500`s in `ApiErrorResponse`, whitespace/FK/duplicate-`unit`/cart-creation `500` crashes are eliminated, `UpdateProfileRequest` enforces `extra="forbid"`, `pending_payment -> confirmed` admin bypass is closed, `reports.py` separates captured revenue from unpaid orders and sanitizes CSV formula prefixes, and `expire_stale_reservations` runs on a verified schedule.
2. **Security & Compliance Baseline Enforced:**
   - Fail-closed `Settings` validation when `APP_ENV=production` (non-localhost `CORS_ORIGINS`, `/docs` & `/openapi.json` disabled, matching `delete_cookie` flags, `image_url` scheme allowlist, `ilike` wildcard escaping).
   - CSRF / `Origin` enforcement on cookie-authenticated mutations, rate limiting on `/auth/*`, `/checkout/quote`, `/orders`, and security headers (`HSTS`, `X-Content-Type-Options`, `X-Frame-Options`, `CSP`) configured at reverse proxy / app layer.
   - Placeholder `brandClaims.ts` (`approved: false`) and `business.ts` (demo FSSAI, helpline, metrics, address) replaced with owner-verified legal copy.
   - If online payments are enabled at launch: payment provider onboarded, `integrations/payments/base.py` + `endpoints/payments.py` implemented with raw-body HMAC signature verification & timestamp checks, and gateway sandbox + live test verified.
3. **Owner & Catalogue Bootstrap Ready:**
   - `backend/scripts/create_owner.py` implemented and tested to provision an admin user securely without hardcoded passwords.
   - Served PIN codes / serviceability rules (`F12`), delivery slots (`F13`), and pricing/delivery-fee/tax rules (`F28`, `F29`, `F30`) finalized or explicitly scoped for initial launch.
4. **Live-DB E2E & Automated Quality Gates Passing:**
   - Unmocked live-DB FastAPI HTTP E2E tests pass for customer register/login/logout, profile/address CRUD, cart, quote, idempotent COD order creation, cancellation, and admin order/inventory/product flows.
   - Frontend ESLint, unit/component tests, and Playwright E2E + accessibility (`axe`) smoke suite added and passing in CI (`frontend-ci.yml`).
   - Backend `ruff`, `mypy`, `pip-audit`, and `npm audit` pass with no critical/high unmitigated vulnerabilities.
5. **Infrastructure, TLS & Static Media Hosting Operational:**
   - Reproducible deployment config in `infra/` (Nginx TLS reverse proxy, Gunicorn+Uvicorn systemd/container setup, `deploy.sh` executing `alembic upgrade head` once before worker start).
   - `92.71 MB` of `.mp4` videos and static assets offloaded to CDN/object storage (e.g., Cloudflare Pages/R2) or optimized with cache headers so origin VPS bandwidth is not saturated.
   - `GET /health` (or `/health/ready`) actively probes PostgreSQL via `check_database_readiness()`.
6. **Backups, Monitoring & Rollback Verified:**
   - `infra/scripts/backup_postgres.sh` (or managed PG automated snapshots) running daily with encrypted off-server storage and **one executed restore drill** against a fresh DB proving RPO/RTO.
   - Structured JSON logging (secrets/PII redacted), error reporting (e.g., Sentry), and external downtime alerting active with tested notification delivery.
   - Documented app + migration rollback/forward-fix runbook in `infra/README.md`.
7. **2,000-User Capacity Validated:**
   - Agreed workload mix documented, DB connection pooling (PgBouncer + Gunicorn worker count) sized, `/admin/inventory` paginated, and staging load test (`k6`/`Locust`) executed passing agreed SLOs (public read `p95 <= 500 ms`, transactional `p95 <= 1,000 ms`, error rate `< 1%`, zero oversell/duplicate orders).
8. **Branch Protection & Release Tagging:**
   - `main` branch protection enabled on GitHub (`protected: true`, required passing CI checks) and initial release git tag created upon deployment.
