# Current Implementation Audit — Annapurna (`Satwik0212/affo`)

- **Audit Date:** 2026-12-06
- **Branch / Commit:** `main` @ `cd684d054410743e10a78ce6372ffcb32cad79ab` (synced with `origin/main`)
- **Authoritative Docs Used:** `docs/backend_frontend_coordination_guide.md`, `docs/features_implementation.md`, `docs/concept_note_prd.md`, `docs/database.md`, `docs/microservices.md`, `docs/architecture.md`, `docs/satwik_rules.md`, `docs/santosh_rules.md`, `docs/Production Project.md`.
- **Legacy Docs Check:** No legacy handover/workflow docs exist in `docs/`. Note that `creative_development_phases.md`, `API contracts.md`, `securitypatches.md`, `operations_runbook.md`, and `FEATURES_SOURCE_OF_TRUTH.md` are referenced in older text within `docs/` but do not exist as files; their roles are covered by `satwik_rules.md`, `santosh_rules.md`, `backend_frontend_coordination_guide.md`, `Production Project.md`, and `features_implementation.md`.

---

## 1. Repository Structure

### Top-Level Layout (`D:\annapurna`)
- **Directories:** `.git/`, `.github/`, `backend/`, `docs/`, `frontend/`, `infra/`
- **Root files:** `.editorconfig` (0 B), `.gitignore` (371 B), `README.md` (0 B), `LOCAL_CONSOLIDATION_INVENTORY.md` (untracked working report, 14,208 B)
- **Ignored / Generated / Machine-Specific Paths (`git status --ignored -s`):**
  - `backend/.env` (559 B — local secrets/config; contents NOT read)
  - `backend/.pytest_cache/`
  - `backend/**/__pycache__/` (22 directories)
  - `frontend/dist/`
  - `frontend/node_modules/`
- **Boundary Check:** `frontend/` (145 tracked files) and `backend/` (152 tracked files) are cleanly separated. No application code crosses directory boundaries.

### Frontend Structure (`D:\annapurna\frontend`)
- Config: `package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.node.json`, `tailwind.config.js`, `postcss.config.js`, `index.html`, `.env.example`
- `src/App.tsx`: Lazy-loaded `Routes` wrapped in `AppStoreProvider` and `ToastProvider`
- `src/pages/store/` (13 pages): `HomePage.tsx`, `ShopPage.tsx`, `CategoryPage.tsx`, `ProductDetailPage.tsx`, `CartPage.tsx`, `CheckoutPage.tsx`, `OrderSuccessPage.tsx`, `AccountPage.tsx`, `OrdersPage.tsx`, `OrderDetailPage.tsx`, `WalletPage.tsx`, `ReferralsPage.tsx`, `ProfilePage.tsx` (+ `src/pages/NotFoundPage.tsx`)
- `src/pages/admin/` (12 pages): `AdminLoginPage.tsx`, `AdminDashboardPage.tsx`, `AdminProductsPage.tsx`, `AdminProductNewPage.tsx`, `AdminProductEditPage.tsx`, `AdminOrdersPage.tsx`, `AdminOrderDetailPage.tsx`, `AdminInventoryPage.tsx`, `AdminCustomersPage.tsx`, `AdminWalletPage.tsx`, `AdminReferralsPage.tsx`, `AdminAnalyticsPage.tsx`
- `src/components/`: `storefront/` (12 components), `admin/` (5 components), `common/` (3 components), `ui/` (17 components), `Preloader.tsx`
- `src/lib/api/` (10 files): `config.ts`, `client.ts`, `types.ts`, `demoAdapter.ts`, `index.ts`, `useCatalogueData.ts`, `catalogue.ts`, `auth.ts`, `orders.ts`, `admin.ts`
- `src/store/AppStoreContext.tsx`, `src/data/seedData.ts`, `src/config/{brandClaims,business,pricing}.ts`, `src/types/index.ts`, `src/lib/{images,utils}.ts`

### Backend Structure (`D:\annapurna\backend`)
- Config: `pyproject.toml`, `alembic.ini`, `.env.example`, `README.md`
- `app/core/`: `config.py` (implemented), `errors.py` (implemented), `logging.py` (0 B), `request_context.py` (0 B), `security.py` (0 B)
- `app/db/`: `base.py` (implemented), `session.py` (implemented), `types.py` (0 B)
- `app/main.py`: **0 bytes**
- `app/api/`: `dependencies.py` (0 B), `router.py` (0 B), `v1/router.py` (0 B), and 19 files under `app/api/v1/endpoints/` (all **0 bytes**)
- `app/schemas/`: 16 files (all **0 bytes**)
- `app/repositories/`: 11 files (all **0 bytes**)
- `app/services/`: 3 implemented (`checkout.py`, `orders.py`, `payments.py`), 15 empty (**0 bytes**)
- `app/models/`: 19 implemented files (21 ORM classes exported in `app/models/__init__.py`), 12 empty (**0 bytes**)
- `app/integrations/`: `media/base.py`, `otp/base.py`, `payments/base.py` (all **0 bytes**)
- `app/workers/`: `exports.py`, `notifications.py`, `payment_reconciliation.py` (all **0 bytes**)
- `scripts/`: `create_owner.py`, `seed_demo_data.py` (both **0 bytes**)
- `migrations/`: `env.py`, `versions/20261205_0001` through `20261205_0005` (5 migrations)
- `tests/`: 9 implemented test suites + `tests/db/conftest.py`; 8 empty placeholder test files (`tests/conftest.py`, `tests/contract/test_api_fixtures.py`, `tests/integration/test_*.py`, `tests/unit/test_{inventory_rules,pricing}.py`)

### Workflows & Infra
- `.github/workflows/frontend-ci.yml`, `.github/workflows/backend-ci.yml` (both valid and passing in CI), `.github/pull_request_template.md` (0 B)
- `infra/`: `nginx/` (empty), `systemd/` (empty), `README.md` (0 B), `scripts/backup_postgres.sh` (0 B), `scripts/deploy.sh` (0 B)

---

## 2. Frontend Implementation Audit

- **Routing & Code Splitting:** `src/App.tsx` defines 14 storefront routes (including `*` -> `NotFoundPage`), `/admin/login`, and 11 `/admin/*` routes. No customer `/login` or `/register` routes exist.
- **State Management & Demo Mode:** `AppStoreContext.tsx` (`localStorage` key `ANNAPURNA_STORE_V1`) is always mounted at root and seeds demo products, categories, customers, orders, wallet, referrals, and a pre-populated cart (`isAdminLoggedIn: true` by default). `src/lib/api/config.ts` controls `VITE_DATA_MODE` (`demo` default vs `api`).
- **API-Connected Storefront (4 pages):**
  - `HomePage.tsx`, `ShopPage.tsx`, `CategoryPage.tsx` use `useCatalogueData()` -> `catalogueApi.getCategories()` and `catalogueApi.getProducts()`.
  - `ProductDetailPage.tsx` uses `catalogueApi.getProductById(productId)`, renders variant selection buttons, binds price/SKU/availability to `selectedVariant`, and disables cart/buy actions in API mode (`!isDemoMode()`).
  - `ProductCard.tsx` routes multi-variant products to `/product/:id` and replaces quick-add with `"Cart unavailable"` in API mode.
- **Demo-Only Pages & API-Mode Gaps:**
  - `CartPage.tsx`, `CartDrawer.tsx`, `CheckoutPage.tsx`, `OrderSuccessPage.tsx`, `OrdersPage.tsx`, `OrderDetailPage.tsx`, `AccountPage.tsx`, `ProfilePage.tsx`, `WalletPage.tsx`, `ReferralsPage.tsx`, `StoreHeader.tsx`, `MobileBottomTabBar.tsx`, and all 12 `Admin*Page.tsx` files read/write `AppStoreContext` exclusively.
  - `authApi`, `ordersApi`, and `adminApi` are defined in `src/lib/api/` but **never imported or called anywhere** in `src/`.
  - `client.ts` omits `credentials: 'include'` and `Authorization` headers.
- **Loading / Error / Empty States & Accessibility:**
  - `GridSkeleton` (`role="status"`, `aria-busy="true"`), `ErrorState` (`role="alert"`, retry button), and `EmptyState` are wired in the 4 catalogue pages (`HomePage`, `ShopPage`, `CategoryPage`, `ProductDetailPage`).
  - `LoadingSkeleton.tsx` duplicates symbols from `Skeleton.tsx`.
  - Responsive Tailwind grids and mobile drawers (`StoreHeader`, `MobileBottomTabBar`, `AdminLayout`) are implemented. Minor a11y gaps: `MobileBottomTabBar` `<nav>` lacks `aria-label`, `ProductCard` uses clickable `div` with `tabIndex={0}`, and list filter pages lack `aria-live` announcements.

---

## 3. Backend Implementation Audit

- **Implemented Foundation:**
  - `app/core/config.py`: `Settings` (`BaseSettings`) with `database_url`, `test_database_url`, pool settings (`db_pool_size=5`, `db_max_overflow=10`, `db_pool_timeout=30`), and TTLs (`reservation_ttl=15m`, `quote_ttl=10m`, `idempotency_ttl=24h`).
  - `app/core/errors.py`: `DomainError` hierarchy (`ValidationDomainError` 422, `AuthorizationError` 403, `NotFoundError` 404, `ConflictError` 409, `InvalidStateTransitionError` 409, `IdempotencyConflictError` 409, `InsufficientStockError` 409, `ReservationExpiredError` 409).
  - `app/db/base.py` & `app/db/session.py`: Naming convention `MetaData`, sync SQLAlchemy `create_engine` with `pool_pre_ping=True`, `get_db()`, `check_database_readiness()`.
- **Implemented Domain Services (3 of 18):**
  - `app/services/checkout.py`: `compute_request_hash`, `execute_idempotent`, `create_checkout_quote`, `create_order_from_cart` (with ascending `variant_id` `FOR UPDATE` locking and `IdempotencyRecord` replay/conflict handling).
  - `app/services/orders.py`: `ORDER_STATUSES`, `ALLOWED_ORDER_TRANSITIONS`, `capture_order_reservations`, `release_order_reservations`, `transition_order_status`, `cancel_order`, `expire_stale_reservations` (`skip_locked=True`).
  - `app/services/payments.py`: `PAYMENT_STATUSES`, `ALLOWED_PAYMENT_TRANSITIONS`, `capture_cod_payment`, `process_payment_webhook` (`PaymentEvent` deduplication via `begin_nested()` + `IntegrityError`, amount/currency checks).
- **Missing HTTP / Runtime Layer:**
  - `app/main.py`, `app/api/**` (all 19 endpoint files + routers + dependencies), `app/schemas/**` (all 16 schema files), `app/repositories/**` (all 11 files), `app/core/{security,logging,request_context}.py`, `app/integrations/**`, `app/workers/**`, and 15 service files (`auth`, `cart`, `catalogue`, `delivery`, `inventory`, `invoices`, `notifications`, `pricing`, `profile`, `promotions`, `referrals`, `reports`, `reviews`, `serviceability`, `wallet`) are **0-byte placeholders**.

---

## 4. Database & Migrations Audit (S1–S5)

- **Current Migration Head:** `0005_checkout_orders_payments_schema` (single linear head, verified via `python -m alembic heads`).
- **API Connection Status:** **Schema-ready only** — zero tables are currently exposed via HTTP endpoints.

| Phase | Revision | Tables | Key Constraints / Indexes / FKs / Delete Behavior | Tests |
|---|---|---|---|---|
| **S1** | `0001_baseline` | *(none)* | Baseline Alembic & DB foundation | `tests/db/test_db_foundation.py`, `tests/test_migrations.py` |
| **S2** | `0002_catalogue_schema` | `categories`, `products`, `product_variants`, `product_media` | Self-parent check on `categories`; `RESTRICT` on category/product/variant deletes; `CASCADE` on `product_media`; partial unique `is_primary=true` per product; `price_minor >= 0`, ISO currency check | `tests/test_catalogue_persistence.py` (21 tests) |
| **S3** | `0003_identity_schema` | `users`, `addresses`, `user_sessions`, `deletion_requests` | Unique `phone`, partial unique `lower(email)`, `role`/`status` checks; 6-digit `pincode` check, partial unique `is_default=true` per user; `CASCADE` on `addresses`/`user_sessions`, `RESTRICT` on `deletion_requests` (partial unique `status='pending'`) | `tests/test_identity_persistence.py` |
| **S4** | `0004_cart_inventory_schema` | `carts`, `cart_items`, `inventory_balances`, `inventory_movements` | Unique `carts.user_id` (`CASCADE`), unique `(cart_id, variant_id)` (`quantity >= 1`, `RESTRICT` on variant); `reserved <= on_hand` & `>= 0` checks (`RESTRICT`); append-only `inventory_movements` (`RESTRICT`) | `tests/test_cart_inventory_persistence.py`, `tests/test_inventory_concurrency.py` |
| **S5** | `0005_checkout_orders_payments_schema` | `checkout_quotes`, `checkout_quote_items`, `orders`, `order_items`, `order_status_events`, `inventory_reservations`, `payment_attempts`, `payment_events`, `idempotency_records` | Alters `alembic_version.version_num` to `VARCHAR(64)`; partial unique active reservation `(order_id, variant_id)`; unique `(provider, provider_event_id)` on `payment_events`; unique `(user_id, scope, idempotency_key)` on `idempotency_records`; `RESTRICT` on `orders`/`inventory_reservations`/`payment_attempts`, `SET NULL` on `orders.quote_id` & `payment_events.payment_attempt_id`, `CASCADE` on `order_items`/`order_status_events`/`checkout_quote_items`/`idempotency_records` | `tests/test_orders_payments_persistence.py`, `tests/test_orders_payments_concurrency.py`, `tests/unit/test_order_transitions.py` |

*(Deferred domains with 0-byte models and no migrations: `delivery_zones`, `delivery_slots`, `delivery_persons`, `delivery_assignments`, `coupons`, `wallets`, `referrals`, `reviews`, `notifications`, `audit_events`, `admin_sessions`.)*

---

## 5. External Services Audit

1. **Confirmed & Integrated:**
   - PostgreSQL 16 (via SQLAlchemy 2 + `psycopg` 3 + Alembic)
   - React / Vite / Tailwind CSS frontend + FastAPI backend framework
   - GitHub Actions (`frontend-ci.yml`, `backend-ci.yml`)
   - Manual `wa.me` / `tel` click-to-chat links & browser Geolocation API (in-scope browser primitives, no external API keys required)
2. **Represented Only by Config / 0-Byte Placeholders:**
   - `backend/app/integrations/payments/base.py` (0 B) — Cashfree is a *candidate* in docs, **not confirmed**
   - `backend/app/integrations/otp/base.py` (0 B) — OTP/SMS provider **not selected**
   - `backend/app/integrations/media/base.py` (0 B) — Cloudflare R2 is a *candidate*, **not confirmed**
3. **Not Selected / Undecided (Decisions Required):**
   - Payment gateway (Cashfree vs Razorpay/other, KYC, webhook secret)
   - OTP/SMS provider (India DLT registration, sender ID)
   - Email / support helpdesk provider
   - Media storage / CDN (Cloudflare R2 vs bundled assets)
   - Hosting / DNS / TLS / managed vs VPS PostgreSQL (Cloudflare Pages + Host IT Smart VPS SM 2 proposed, not purchased)
   - Off-server encrypted backup storage & uptime monitoring/alerting vendor

---

## 6. Ownership & Parallel Work (`satwik_rules.md` & `santosh_rules.md`)

- **Satwik Exclusive:** `backend/app/db/**`, `backend/app/models/**`, `backend/migrations/**`, `backend/tests/db/**`, `backend/tests/test_migrations.py`, `backend/tests/test_*_persistence.py`, `backend/tests/test_*_concurrency.py`.
- **Santosh Exclusive:** `frontend/**`.
- **Shared / Coordinated:** `backend/app/main.py`, `backend/app/api/v1/router.py`, `backend/app/core/{config,security}.py`, `backend/app/repositories/**`, `backend/app/services/{inventory,checkout,orders,payments,wallet,referrals}.py`, `backend/app/schemas/common.py`, `docs/backend_frontend_coordination_guide.md`.
- **Santosh Primary (when assigned):** `backend/app/api/v1/endpoints/<feature>.py`, `backend/app/schemas/<feature>.py`, `backend/app/services/<feature>.py`, `backend/tests/api/test_<feature>.py`.
- **Ownership Violations Observed:** **None** on `main`.
- **Parallelizable Independent Work:**
  - *Satwik:* Implement `app/main.py`, `app/core/{security,logging,request_context}.py`, `app/api/dependencies.py`, `app/schemas/common.py`, and catalogue/auth/cart/order HTTP routers & integration tests.
  - *Santosh:* Build customer `/login` and `/register` UI screens, wire `client.ts` `credentials: 'include'` (once auth transport is confirmed), and clean up duplicate `LoadingSkeleton.tsx` / minor a11y items.

---

## 7. Testing Status (Directly Executed on `main` @ `cd684d0`)

| Check | Command | Result | Scope / Notes |
|---|---|---|---|
| **Frontend Build** | `cd frontend; npm run build` | **PASS** (exit `0`, `9.87s`) | `tsc && vite build`, `2625 modules transformed` |
| **Alembic Head** | `cd backend; python -m alembic heads` | **PASS** (exit `0`) | `0005_checkout_orders_payments_schema (head)` |
| **Backend Test Suite** | `cd backend; python -W error::SyntaxWarning -m pytest -v` | **PASS** (exit `0`, `12.04s`) | `106 passed` (DB foundation, migrations, S2–S5 persistence, concurrency, order/payment unit tests) |
| **Backend Lint (Ruff)** | `ruff --version` | **UNAVAILABLE** (exit `1`) | `ruff` not installed in local Python environment (runs in GitHub Actions `backend-ci.yml`) |
| **API / Integration Tests** | `tests/integration/test_*.py`, `tests/contract/test_api_fixtures.py` | **NOT RUN (0-byte files)** | No HTTP routes exist yet |
| **Frontend Unit / E2E / A11y / Security / Load Tests** | — | **UNAVAILABLE / NOT CONFIGURED** | No Vitest, Playwright, axe-core, or k6/Locust suite exists |
