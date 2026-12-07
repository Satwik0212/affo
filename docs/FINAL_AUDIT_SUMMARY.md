# Final Audit Summary — Annapurna (`Satwik0212/affo`)

- **Repository:** `D:\annapurna` (`https://github.com/Satwik0212/affo`) (**[CONFIRMED FACT]**)
- **Inspected `HEAD`:** `a02a5225321f31491c51da3c7a32a3dcd6160db1` on `main` (**[CONFIRMED FACT]**)
- **Audit Timestamp:** `2026-12-06T22:22Z` (`2026-12-07 03:52 IST`) (**[CONFIRMED FACT]**)
- **Audit Mode:** Strict read-only inspection (`backend/.env` and secrets never read or exposed) (**[CONFIRMED FACT]**)

---

## Evidence Classification Legend

- **[CONFIRMED FACT]**: Directly observed via git, GitHub REST API, CLI execution (`GATE_RESULT.md`), or direct file inspection.
- **[REPO EVIDENCE]**: Verified directly in `D:\annapurna` source, config, migration, or test files.
- **[PREVIOUS REPORT]**: Claims from prior audit/planning docs (`CURRENT_IMPLEMENTATION_AUDIT.md`, `FEATURE_STATUS_MATRIX.md`, `API_ALIGNMENT_AUDIT.md`, `PRODUCTION_READINESS_AUDIT.md`, `AUDIT_EXECUTIVE_SUMMARY.md`, `satwik_prompts.md`, `santosh_prompts.md`), explicitly contrasted with current code where stale.
- **[ASSUMPTION]**: Operational/scale/hosting assumptions documented in project specs (e.g., 2,000-user load target, single-VPS topology).
- **[PROPOSAL]**: Recommended next actions, architecture fixes, or `S-P6`/`S-P7`/`F-P5` plans.
- **[UNRESOLVED DECISION]**: Items awaiting Satwik / owner sign-off.
- **[BLOCKED WORK]**: Work blocked on external vendor onboarding, credentials, or owner decisions.
- **[MISSING WORK]**: Zero-byte (`0 B`) files or unimplemented endpoints, tables, workers, infra, or tests.

---

## 1. Current GitHub and Local Baseline

- **Branch & Commit Parity:** **[CONFIRMED FACT]** Local `HEAD` and `origin/main` / `origin/HEAD` match at `a02a5225321f31491c51da3c7a32a3dcd6160db1` (`Merge pull request #24 from Satwik0212/docs/update-satwik-prompts`), `66` commits on `main`, `0` tags, single branch `main` (`protected: false` via GitHub API).
- **Working Tree State:** **[CONFIRMED FACT]** Prior to audit report generation, `git status --short --branch` reported `## main...origin/main` (clean, `0` modified tracked files). Note: untracked `LOCAL_CONSOLIDATION_INVENTORY.md` (`14,208 B`) and gitignored local artifacts (`backend/.env` `559 B`, `.pytest_cache/`, `__pycache__/`, `frontend/dist/`, `frontend/node_modules/`) exist locally.
- **Pull Request History:** **[CONFIRMED FACT]** `gh` CLI is not installed (`Get-Command gh` not found), so GitHub state was verified via unauthenticated GitHub REST API (`HTTP 200`, `private: false`) and `git ls-remote origin`. All **24 PRs (`#1`–`#24`)** are `state=closed` with `merged_at` timestamps (`2026-12-05T05:51:49Z` to `2026-12-06T20:42:10Z`), `0` open PRs. PR `#2` (`feat/catalogue-ui`) and PR `#3` (`chore/storefront-a11y-polish`), plus `F-P1`–`F-P4` (`#12`–`#18`) and `S-P1`–`S-P5` (`#19`–`#23`) and docs PR `#24` (`a02a522`) are all merged. *(Contrast **[PREVIOUS REPORT]**: `satwik_prompts.md` falsely states `S-P1`–`S-P5` are still unmerged on PR branches, and prior audits pinned to `cd684d0` predate PRs `#11`–`#24`.)*
- **Alembic & PostgreSQL Status:** **[CONFIRMED FACT]** `python -m alembic heads` passed (`exit 0`, `2.33s`) returning single linear head `0005_checkout_orders_payments_schema (head)`. PostgreSQL is listening on `localhost:5432` (`TcpTestSucceeded: True`). However, `python -m alembic current` **failed** (`exit 1`, `2.64s`) with `psycopg.OperationalError: FATAL: password authentication failed for user "postgres"` against the runtime `DATABASE_URL` target.
- **CI Verification (GitHub REST API):** **[CONFIRMED FACT]** Raw log zip download returns `HTTP 403` without GitHub auth, but `/actions/runs` and `/jobs` returned `HTTP 200` (`total_count: 56`):
  - **Backend CI Run `#28`** (`id=47698477932`, `sha=f494948`, PR `#23`, `49s`): `conclusion=success` (`postgres:16-alpine`, Python `3.12`, `ruff check app tests migrations`, `python -m alembic heads`, `python -W error::SyntaxWarning -m pytest -v`).
  - **Frontend CI Run `#28`** (`id=47690600125`, `sha=0e83bec`, PR `#15`, `24s`): `conclusion=success` (Node `20`, `npm ci`, `npm run build`).
  - PR `#24` (`a02a522`) touched only `docs/satwik_prompts.md`, so path-filtered CI workflows did not trigger.
- **Local Verification (`GATE_RESULT.md`):** **[CONFIRMED FACT]**
  - Backend `python -W error::SyntaxWarning -m pytest -v`: **119 passed, 1 warning in 16.05s** (`19.50s` total, `exit 0`); concurrency repeat run `14/14` passed in `5.92s`.
  - Frontend `npx tsc --noEmit`: `exit 0` (`43.14s`, `0` errors).
  - Frontend `npm run build` (`tsc && vite build`): `exit 0` (`55.59s`, `2632 modules transformed`, `dist/` produced).
  - Unable to run locally / not configured: `ruff` (missing locally; passed in CI Run `#28`), `mypy` (not configured), frontend `lint`/unit/E2E/a11y tests (not configured), live-DB E2E HTTP tests (mocked in `tests/integration/`), security SAST, and load tests.

---

## 2. Frontend Completion by Feature Area

- **Storefront (`HomePage`, `ShopPage`, `CategoryPage`, `ProductDetailPage`, `StoreHeader`, `StoreFooter`, `MobileBottomTabBar`):** **[REPO EVIDENCE]** Core UI screens and API catalogue read integration (`useCatalogueData`) exist and build cleanly. Gaps: `ShopPage` & `CategoryPage` still filter/sort client-side instead of passing `q`/`category_id`/`available_only`/`sort`/`cursor` to `GET /products` (`F04`); `CategoryPage.tsx:202` checks `!category` before `catalogueLoading` (`line 419`); `ProductDetailPage.tsx` duplicates 1 image 3x, ignores `media_video_url`, and hardcodes a fake 5-star review (`F06`); `images.ts:36-56` overrides `/images/...` local paths with Unsplash URLs; `StoreHeader`, `MobileBottomTabBar`, `HarvestBeltSection`, and `SeasonalRecipesSection` still leak demo `AppStoreContext` state in API mode.
- **Auth, Profile & Addresses (`LoginPage`, `RegisterPage`, `AccountPage`, `ProfilePage`):** **[REPO EVIDENCE]** `/login`, `/register`, `credentials: 'include'`, `authApi`, and `addressesApi` are implemented and wired in `ProfilePage`. Gaps: `AccountPage.tsx` still displays demo `cust-demo` data; `ProfilePage.tsx:176-179` populates "Add Address" defaults from demo `currentCustomer` + `'Gurugram'`/`'122002'` and lacks a deletion request button (`F09`); OTP recovery (`F08`) and browser GPS (`F33`) are absent.
- **Cart, Checkout & Orders (`CartPage`, `CartDrawer`, `CheckoutPage`, `OrderSuccessPage`, `OrdersPage`, `OrderDetailPage`):** **[REPO EVIDENCE]** All 6 screens have API-mode branches wired to `ordersApi`. Gaps: `CartPage` & `CartDrawer` display raw `variant_id` UUIDs instead of product names/images/units; `CheckoutPage.tsx:250` rotates `idempotencyKey` inside `catch` (breaking retry idempotency), hardcodes `payment_method: 'cod'`, and omits `quote_id`; `OrderDetailPage` lacks live `status_events` timeline and invoice download (`F35`); serviceability/slots (`F12`/`F13`) and online gateway (`F25`) remain blocked.
- **Admin Ops (`AdminLoginPage`, `AdminLayout`, `AdminProductsPage`, `AdminProductNewPage`, `AdminProductEditPage`, `AdminInventoryPage`, `AdminOrdersPage`, `AdminOrderDetailPage`, `AdminCustomersPage`, `AdminDashboardPage`, `AdminAnalyticsPage`):** **[REPO EVIDENCE]** API-mode branches exist across admin pages, but **5 pages violate React Rules of Hooks** by returning early in `if (!demoMode)` before `useState`/`useMemo` (`AdminProductsPage:39`, `AdminOrdersPage:51`, `AdminInventoryPage:78`, `AdminCustomersPage:43`, `AdminAnalyticsPage:59`). `ProductForm.tsx` submits demo string category IDs (`422`) and `blob:` URLs; `AdminProductEditPage.tsx` calls public `getProductById` (drafts `404`); `AdminTopbar.tsx:82` skips `authApi.logout()` and dispatches wrong demo guide event; `AdminSidebar`/`AdminTopbar` read demo counts; `AdminDeliveryPage` (`F23`) does not exist.
- **Engagement & Demo-Only (`WalletPage`, `ReferralsPage`, `AdminWalletPage`, `AdminReferralsPage`, `HelpDrawer`):** **[REPO EVIDENCE]** `WalletPage`, `ReferralsPage`, and `HelpDrawer` call `engagementApi` (`/wallet`, `/wallet/transactions`, `/referrals`, `/contact-requests`) which return **404** (and `engagementApi` is omitted from `lib/api/index.ts`), while `AdminWalletPage` & `AdminReferralsPage` remain unconditionally bound to `AppStoreContext`.
- **Media, Tests & Quality:** **[CONFIRMED FACT]** `frontend/public/videos/` holds 15 `.mp4` files (`92.71 MB`; total `public/` = `117.96 MB`). `Modal.tsx` & `Drawer.tsx` lack `role="dialog"` / `aria-modal` / focus trap; `Select.tsx` omits `<option>` elements. `package.json` has **zero** `lint`, `test`, `e2e`, or `a11y` scripts and `0` test files.

---

## 3. Backend Completion by Feature Area

- **Core, Auth & Security (`app/main.py`, `app/core/*`, `app/api/dependencies.py`, `endpoints/{health,auth,profile,addresses}.py`):** **[REPO EVIDENCE]** FastAPI app, `X-Request-Id` middleware, `CORSMiddleware`, `DomainError`/`RequestValidationError` handlers, PBKDF2-SHA256 (`600_000` iter), HttpOnly `affo_session` cookie, `get_current_user`, `require_admin`, and auth/profile/address endpoints are implemented. Gaps: missing global `Exception`/`StarletteHTTPException`/`IntegrityError` handlers, rate limiting, CSRF/Origin checks, security headers, prod fail-closed `Settings` validator, DB-aware `/health`, and `delete_cookie` security attributes; `models/admin_session.py` is `0 B`.
- **Catalogue (`endpoints/{categories,products}.py`, `services/catalogue.py`, `repositories/catalogue.py`, `schemas/catalogue.py`):** **[REPO EVIDENCE]** Active category/product listing, search `q`, `category_id`, `available_only`, `sort`, cursor pagination, and `GET /products/{id}` are implemented (`q` lacks `max_length` bound).
- **Cart & Inventory (`endpoints/cart.py`, `services/{cart,inventory}.py`, `repositories/carts.py`, `schemas/{cart,inventory}.py`):** **[REPO EVIDENCE]** Persistent cart + atomic `FOR UPDATE` stock reservation/adjustment/movement ledger implemented. Gaps: `carts_repo.get_or_create_cart` has `SELECT`-then-`INSERT` race; `CartItemUpsertRequest` has `le=100` vs `<=99` spec and no 50-item cart cap; `repositories/inventory.py` is `0 B`.
- **Checkout, Orders & Payments (`endpoints/{checkout,orders}.py`, `services/{checkout,orders,payments}.py`):** **[REPO EVIDENCE]** Transactional order creation, deterministic ascending `variant_id` row locks, `Idempotency-Key`, advisory quotes, cancellation + restock, COD capture, and webhook dedup logic exist. Gaps: `POST /orders` returns `200` instead of `201`; `QuoteRequest`/`CreateOrderRequest` silently drop `slot_id`, `coupon_code`, `wallet_amount_minor` (`compute_request_hash` omits them); `payment_method` allows non-`cod` strings into stuck `pending_payment` state; `ALLOWED_ORDER_TRANSITIONS` allows `pending_payment -> confirmed` without payment; `endpoints/payments.py` & `integrations/payments/base.py` are `0 B`.
- **Admin (`endpoints/admin_{products,inventory,orders,customers,reports}.py`):** **[REPO EVIDENCE]** 11 admin handlers protected by `require_admin`. Gaps: no `GET /admin/products` or `GET /admin/products/{id}` (blocks draft editing); `PATCH /admin/products/{id}` can 500 on duplicate `unit` or whitespace; `total_revenue` counts unpaid `pending_payment`/`cod_pending` orders; `orders.csv` lacks formula-injection escaping and unbounded `StringIO` memory guard; `admin_delivery.py` & `admin_promotions.py` are `0 B`.
- **Engagement, Delivery, Workers & Scripts:** **[MISSING WORK]** `models/{coupon,wallet,referral,review,notification,audit_event,delivery_*,customer,admin_session}.py`, `endpoints/{serviceability,notifications,payments,admin_delivery,admin_promotions}.py`, all `workers/*.py` (`expire_stale_reservations` has no worker caller), all `integrations/*.py`, and `scripts/{create_owner,seed_demo_data}.py` are **0 B** (`54` of `153` non-cache backend files are `0 B`).
- **Tests:** **[CONFIRMED FACT]** `119` tests pass (`62` live-DB persistence, `14` live-DB concurrency, `5` migration lifecycle, `19` unit, `3` contract, `6` db foundation, `10` mocked-DB HTTP `TestClient`), while `4` test files are `0 B` (`tests/conftest.py`, `tests/integration/test_payment_webhooks.py`, `tests/unit/test_inventory_rules.py`, `tests/unit/test_pricing.py`) and **0 live-DB E2E HTTP integration tests** exist.

---

## 4. Database Completion by Migration/Domain

- **Migrated Domains (S1–S5 — Linear Head `0005_checkout_orders_payments_schema`):** **[CONFIRMED FACT]** 5 linear Alembic revisions (`0001`–`0005`) create **21 PostgreSQL tables** matching 19 non-zero model files with 1:1 parity:
  - `0001_baseline` (`0` tables — foundation)
  - `0002_catalogue_schema` (`4` tables): `categories`, `products`, `product_variants`, `product_media`
  - `0003_identity_schema` (`4` tables): `users`, `addresses`, `user_sessions`, `deletion_requests`
  - `0004_cart_inventory_schema` (`4` tables): `carts`, `cart_items`, `inventory_balances`, `inventory_movements`
  - `0005_checkout_orders_payments_schema` (`9` tables): `checkout_quotes`, `checkout_quote_items`, `inventory_reservations`, `orders`, `order_items`, `order_status_events`, `payment_attempts`, `payment_events`, `idempotency_records`
- **Unmigrated Domains (`0 B` / Absent):** **[MISSING WORK]** `delivery_zones`, `delivery_slots`, `delivery_people`, `delivery_assignments`, `coupons`/`coupon_redemptions`, `wallets`/`wallet_transactions`, `referrals`, `reviews`, `notifications`, `audit_events`, `admin_sessions`, `otp_challenges`, `refunds`, `contact_requests`, plus `addresses.latitude`/`longitude`.

---

## 5. API Completion

- **Mounted Routes:** **[CONFIRMED FACT]** `backend/app/api/router.py` + `v1/router.py` mount **34 route handlers across 33 endpoint definitions** (`GET /health` mounted at both `/health` and `/api/v1/health`, plus 32 versioned endpoints across `categories`, `products`, `auth`, `profile`, `addresses`, `cart`, `checkout`, `orders`, `admin_products`, `admin_inventory`, `admin_orders`, `admin_customers`, `admin_reports`).
- **Empty Endpoint Modules (`0 B`):** **[MISSING WORK]** `5` endpoint files are `0 B`: `serviceability.py`, `payments.py`, `notifications.py`, `admin_delivery.py`, `admin_promotions.py`.
- **Frontend Calls Returning `404` in API Mode:** **[REPO EVIDENCE]** `engagement.ts` + `orders.ts` declare **7 routes** with no backend handler (`404`): `GET /wallet`, `GET /wallet/transactions`, `GET /referrals`, `GET /products/{id}/reviews`, `POST /products/{id}/reviews`, `POST /contact-requests`, `POST /serviceability/check`.
- **Contract Mismatches on Mounted Routes:** **[REPO EVIDENCE]** `POST /orders` returns `200` instead of `201`; `CreateOrderRequest` omits `quote_id` in FE `orders.ts`; `QuoteRequest`/`CreateOrderRequest` silently drop `slot_id`/`coupon_code`/`wallet_amount_minor`; `OrderDetail` lacks `status_events` & itemized totals; `GET /admin/products*` missing for draft edits; `POST /admin/products` fails with `422` when `ProductForm.tsx` sends demo `'cat-fruits'` / `blob:` URLs.

---

## 6. External-Service Completion

Strictly verified from repository evidence (**[REPO EVIDENCE]** / **[CONFIRMED FACT]**):
- **Confirmed in Use (Dev/CI):** PostgreSQL 16 (`postgres:16-alpine` in CI; local port `5432`), Google Fonts + Unsplash image URLs fetched by frontend (`images.ts`).
- **Provider-Neutral Code Ready (Unused):** `PaymentAttempt` / `PaymentEvent` tables + `services/payments.py` webhook deduplication (`provider` string, no vendor SDK).
- **Empty Adapter Placeholders (`0 B`):** `backend/app/integrations/payments/base.py`, `otp/base.py`, `media/base.py`.
- **Undecided Candidates (Not Selected / Not Onboarded / No SDKs):** Cashfree (vs Razorpay) payment gateway (`F25`/`F27`), SMS/OTP provider + DLT (`F08`), Cloudflare Pages/DNS/R2 (`F41`), Host IT Smart VPS SM 2 (`F41`), Let's Encrypt TLS (`F41`), off-server backup storage (`F40`), downtime alerting/email (`F34`), Google Maps directions/API (`F33`), Sentry/monitoring.

---

## 7. Security Readiness

- **Implemented Controls:** **[REPO EVIDENCE]** PBKDF2-SHA256 (`600_000` iter) password hashing; SHA-256 hashed opaque `affo_session` HttpOnly cookie (`SameSite=Lax`, `Secure` in prod); `require_admin` RBAC on all 11 `/admin/*` endpoints; owner-scoped customer queries; parameterized SQLAlchemy ORM queries; `Idempotency-Key` + deterministic ascending `variant_id` `FOR UPDATE` locking; webhook dedup (`PaymentEvent` unique `(provider, provider_event_id)`); `X-Request-Id` propagation; `deletion_requests` persistence; `.gitignore` excluding `.env`.
- **Critical Security Gaps:** **[MISSING WORK]**
  1. **Zero rate limiting** on `/auth/*`, `/checkout/quote`, `/orders`, `/contact-requests`.
  2. **Zero CSRF token or `Origin`/`Referer` check** for cookie-authenticated mutations (plus cross-site cookie risk with `SameSite=Lax`).
  3. **Zero webhook HTTP endpoint or HMAC signature verification** (`endpoints/payments.py` `0 B`).
  4. **Unhandled 500 `IntegrityError` / `Exception` paths** in `app/main.py` (raw tracebacks possible on malformed/concurrent inputs).
  5. **No production fail-closed `Settings` check** (`config.py` permits localhost `cors_origins` & `/docs` in `production`).
  6. **`logout` `delete_cookie` omits `secure`/`httponly`** (`auth.py:63-67`); `AdminTopbar.tsx:82` fails to call `authApi.logout()`.
  7. **No security headers** (`HSTS`, `CSP`, `X-Frame-Options`, `X-Content-Type-Options`).
  8. **CSV formula injection** in `admin_reports.py:35-58` (`orders.csv` unescaped).
  9. **No `audit_events` table** (`0 B`), no PII-redacting structured JSON logs, and no SAST/dependency audit in CI.

---

## 8. Production Readiness

- **Verdict: NOT PRODUCTION READY.** **[CONFIRMED FACT]**
- **Evidence:**
  - `infra/` is **100% empty/0 B** (`infra/README.md`, `backup_postgres.sh`, `deploy.sh` are `0 B`; no `nginx/`, `systemd/`, `Dockerfile`, or `docker-compose.yml`).
  - `backend/pyproject.toml` lacks an ASGI server (`uvicorn`/`gunicorn`); `GET /health` does not test database connectivity (`check_database_readiness()`).
  - No automated backups, restore drills, uptime alerts, or background workers (`expire_stale_reservations`, reconciliation, exports).
  - **[ASSUMPTION]** Target 2,000 concurrent users has zero load tests (`k6`/`Locust`), zero caching/PgBouncer sizing (sync pool `5+10=15` conns/worker), and `92.71 MB` of local `.mp4` videos inside `frontend/public/videos/`.
  - Live-DB HTTP integration tests and frontend unit/E2E/lint suites do not exist yet, and `main` branch protection is `false`.

---

## 9. Exact Count of Complete, Partial, Not-Started, Blocked, Deferred, and Contradicted Features

**[CONFIRMED FACT]** Prompt referenced 40 features, while `docs/features_implementation.md` defines **42 features (`F01`–`F42`)**. Exact verified breakdown (see `docs/COMPLETE_FEATURE_STATUS.md` for full evidence per feature):

| Status | Count | Feature IDs |
|---|---:|---|
| `COMPLETE` | **0** | *(none)* |
| `PARTIAL` | **24** | `F01, F02, F03, F04, F05, F07, F09, F10, F11, F14, F15, F16, F17, F18, F19, F20, F21, F22, F26, F32, F36, F38, F39, F42` |
| `NOT_STARTED` | **5** | `F24, F33, F35, F40, F41` |
| `BLOCKED` | **7** | `F08, F12, F13, F23, F25, F27, F34` |
| `DEFERRED` | **2** | `F28, F31` |
| `CONTRADICTED` | **4** | `F06, F29, F30, F37` |
| **Total** | **42** | **`F01`–`F42`** |

---

## 10. Top 15 Blockers

1. **Production Infra, Hosting & Backups Absent (`F40`, `F41`):** `infra/` is 100% `0 B`/empty; no VPS, domain, DNS, TLS, ASGI server, PgBouncer, or backup/restore drill exists.
2. **Payment Gateway & Webhook Endpoint Missing (`F25`, `F27`):** `endpoints/payments.py` & `integrations/payments/base.py` are `0 B`; Cashfree/Razorpay unselected; non-`cod` `payment_method` strings leave orders stuck in `pending_payment` forever.
3. **PIN Serviceability & Delivery Slots Undecided/Missing (`F12`, `F13`):** `delivery_zones`/`delivery_slots` models & `endpoints/serviceability.py` are `0 B`; served PINs, capacities, and delivery fees undefined.
4. **4 `CONTRADICTED` Engagement Features Calling `404` Routes (`F06`, `F29`, `F30`, `F37`):** `WalletPage`, `ReferralsPage`, `HelpDrawer` hit unimplemented `engagementApi` routes (`404`), `AdminWalletPage`/`AdminReferralsPage` mutate demo state, and `ProductDetailPage` displays a hardcoded fake 5-star review.
5. **5 Admin Pages Violate React Rules of Hooks (`F19`–`F22`, `F26`, `F36`):** Early `if (!demoMode) return` before `useState`/`useMemo` in `AdminProductsPage`, `AdminOrdersPage`, `AdminInventoryPage`, `AdminCustomersPage`, and `AdminAnalyticsPage` causes runtime hook-order crashes.
6. **Live Admin Product Creation/Editing Broken (`F19`):** `ProductForm.tsx` sends demo `'cat-fruits'` (`422`) and `blob:` URLs; `AdminProductEditPage` calls public `getProductById` (drafts `404`).
7. **Checkout Idempotency & Contract Drift (`F14`, `F15`):** `CheckoutPage` rotates `idempotencyKey` on error and omits `quote_id`; `POST /orders` returns `200` instead of `201`; `endpoints/{checkout,orders}.py` drop `slot_id`/`coupon_code`/`wallet_amount_minor`.
8. **Missing Auth Hardening (`F07`, `F18`, `F39`):** Zero rate limiting, zero CSRF/Origin checks, cross-site `SameSite=Lax` cookie risk, missing `delete_cookie` flags, and `AdminTopbar` logout cookie leak.
9. **Unhandled Backend 500s & Missing Global Handlers (`F10`, `F11`, `F39`):** `get_or_create_cart` concurrency race, whitespace/duplicate `unit`/quoted-address `IntegrityError` 500s, and missing `Exception`/`IntegrityError` handlers in `main.py`.
10. **Split-Brain `AppStoreContext` Leaks in API Mode (`F01`, `F07`, `F09`, `F11`):** `StoreHeader`, `MobileBottomTabBar`, `AccountPage`, `ProfilePage:176`, `HarvestBeltSection`, `SeasonalRecipesSection`, and admin chrome still read/mutate demo state; `CartPage`/`CartDrawer` show raw UUIDs.
11. **Missing Owner Bootstrap & Stale-Reservation Worker (`F18`, `F15`):** `scripts/create_owner.py` is `0 B`; `expire_stale_reservations` has no scheduled caller.
12. **Fail-Closed Config, Monitoring & Health Readiness Missing (`F34`, `F38`, `F41`):** `Settings` allows dev defaults in prod; `/health` doesn't check DB; zero downtime alerting or PII-redacted JSON logs.
13. **Zero Live-DB HTTP E2E Tests & Zero Frontend Tests (`F42`):** All 4 `tests/integration/test_*_api.py` monkeypatch services/repos; frontend has `0` lint/unit/E2E/a11y tests.
14. **92.71 MB Local `.mp4` Videos & Unfixed `images.ts` (`F01`, `F02`):** Origin bandwidth hazard under 2,000 users; `images.ts` overrides `/images/...` paths with Unsplash URLs.
15. **OTP Recovery, Delivery Personnel & Revenue/CSV Bugs (`F08`, `F21`, `F23`, `F36`):** OTP/SMS and delivery assignment blocked; `total_revenue` counts unpaid orders; `orders.csv` lacks formula escaping.

---

## 11. Top 15 Next Actions

1. **[Owner Decision — Satwik]:** Confirm Lock Points 1–5 (COD-only vs gateway, cookie domain topology, `S-P6` DTOs, `GET /admin/products*`, PINs/slots/hosting).
2. **[Santosh — FE Bugfix PR]:** Fix the 5 admin Rules of Hooks early returns (`AdminProducts/Orders/Inventory/Customers/AnalyticsPage.tsx`) and `AdminTopbar.tsx` logout (`authApi.logout()`).
3. **[Santosh — FE Bugfix PR]:** Fix `ProductForm.tsx` (UUID categories + no `blob:` URLs), `CheckoutPage.tsx` (preserve `idempotencyKey` on error), `CategoryPage.tsx` (loading check before `!category`), `images.ts` (`/` prefix), and remove hardcoded fake review (`F06`).
4. **[Satwik — BE Hardening PR]:** Change `POST /orders` to `201`, restrict `payment_method` to `"cod"` until `F25`, add `GET /admin/products` & `GET /admin/products/{id}`, fix `get_or_create_cart` `ON CONFLICT DO NOTHING`, and add `le=99` + 50-item cart cap.
5. **[Satwik — BE Hardening PR]:** Add global `Exception`/`IntegrityError`/`StarletteHTTPException` envelope handlers in `main.py`, strip/validate non-blank strings, handle quoted-address `DELETE` cleanly, guard `pending_payment -> confirmed`, escape CSV formulas, fix `total_revenue` filter, and add prod fail-closed `Settings` + DB-aware `/health`.
6. **[Satwik — Security PR]:** Add rate limiting (`/auth/*`, `/checkout/quote`, `/orders`, `/contact-requests`), CSRF/Origin defense, `delete_cookie` security flags, security headers, and PII-redacted JSON logging.
7. **[Santosh — FE Decoupling PR]:** Decouple `StoreHeader`, `MobileBottomTabBar`, `AccountPage`, `ProfilePage:176`, `HarvestBeltSection`, `SeasonalRecipesSection`, and admin chrome from `AppStoreContext` in API mode; enrich `CartPage`/`CartDrawer` product display; wire `ProfilePage` deletion request (`F09`) & `Modal`/`Drawer`/`Select` a11y fixes.
8. **[Santosh — Catalogue & Storefront PR]:** Wire server search/filter/sort/cursor pagination (`F04`) and real `images[]` gallery + allowlisted YouTube embed (`F05`).
9. **[Satwik — `S-P6` PR (`feat/engagement-ops-api`)]:** Add `0006_engagement_ops_schema.py`, `audit_events` + `notifications` (`F24`/`F31`), `coupons` (`F28`), `wallets` (`F29`), `referrals` (`F30`), `reviews` (`F06`), `contact_requests` (`F37`), `address` lat/lng (`F33`), and `GET /orders/{id}/invoice` (`F35`).
10. **[Santosh — `F-P5` PR]:** Export `engagementApi`, wire `AdminWalletPage`, `AdminReferralsPage`, `CheckoutPage` coupons, `OrderDetailPage` invoice + live timeline, `ProductDetailPage` reviews, geolocation, and `AdminAnalyticsPage` CSV Blob download.
11. **[Satwik — `S-P7` PR (`feat/dev-scripts-e2e`)]:** Implement `create_owner.py`, `seed_demo_data.py`, `expire_stale_reservations` job, and **live-DB E2E HTTP integration tests** (no monkeypatching).
12. **[Santosh — FE Testing & CI PR]:** Add ESLint, Vitest, and Playwright smoke tests (`F42`) and update `frontend-ci.yml`.
13. **[Satwik — Hosting & Media PR (`F41`)]:** Provision VPS/Cloudflare Pages/R2, offload `92.71 MB` videos, add `uvicorn`/`gunicorn` + `infra/{nginx,systemd,scripts/deploy.sh}`, configure PgBouncer/workers.
14. **[Satwik — DR & Monitoring PR (`F34`, `F40`)]:** Implement `infra/scripts/backup_postgres.sh` off-server encrypted backups, complete a restore drill, and configure uptime/downtime alerts.
15. **[Joint — Pre-Launch Gate]:** Enable GitHub branch protection on `main`, run `pip-audit`/`npm audit` + 2,000-user `k6`/Locust load test, and complete staging UAT sign-off.

---

## 12. First Five Features to Implement (to Reach First Real End-to-End Flow)

**[PROPOSAL]** Prioritize finishing these 5 partially built features first to achieve an unbroken, verified customer-to-owner COD commerce loop (`register -> browse -> cart -> quote -> COD order -> admin fulfill -> capture`):
1. **`F19` (Product CRUD, duplication and bulk editing — Core CRUD & Drafts):** Fix `ProductForm.tsx` UUID/blob bugs + `AdminProductsPage` hooks + add `GET /admin/products*` so the owner can actually create/edit real products in Postgres.
2. **`F07` & `F18` (Customer & Owner Authentication):** Add `scripts/create_owner.py`, fix `AdminTopbar` logout, decouple `StoreHeader`/`AccountPage` from demo store, and add auth rate limiting + CSRF/Origin defense.
3. **`F11` (Persistent Shopping Cart):** Fix `get_or_create_cart` concurrency race, enforce `le=99` + 50-item cap, render product names/units/images in `CartPage`/`CartDrawer`, and sync live cart badge in `StoreHeader`.
4. **`F14` & `F15` (Checkout Quote & COD Order Creation):** Return `201` on `POST /orders`, preserve `idempotencyKey` on error in `CheckoutPage.tsx`, lock `payment_method="cod"` until gateway `F25` is approved, and pass `quote_id`.
5. **`F17` & `F26` (Order History, Status Timeline & COD Collection):** Fix `AdminOrdersPage` Rules of Hooks, expose `status_events` in `OrderDetail`, guard `pending_payment -> confirmed`, and verify full COD lifecycle with live-DB HTTP integration tests (`F42`).

---

## 13. Satwik's Next Independent Task (`backend/**` + `infra/**`)

**[PROPOSAL]** Proceed immediately on **`S-P1`–`S-P5` Hardening + `S-P6` (`feat/engagement-ops-api`) + `S-P7` (`feat/dev-scripts-e2e`)**:
1. Harden `S-P1`–`S-P5` HTTP endpoints (`POST /orders` 201, `GET /admin/products*`, `get_or_create_cart` conflict fix, whitespace/FK `IntegrityError` handling, global error handlers, `le=99` + 50-item cart cap, CSV escaping, `total_revenue` fix, prod fail-closed `Settings`, DB-aware `/health`, rate limiting, CSRF/Origin check, `delete_cookie` flags).
2. Implement `S-P6` (`0006_engagement_ops_schema.py`, matching `engagement.ts` + `audit_events` + `notifications` + `coupons` + `invoice` + `address` lat/lng, updating `tests/test_migrations.py` & persistence assertions).
3. Implement `S-P7` (`scripts/create_owner.py`, `scripts/seed_demo_data.py`, `expire_stale_reservations` scheduling, and live-DB E2E HTTP tests).

---

## 14. Santosh's Next Independent Task (`frontend/**`)

**[PROPOSAL]** Proceed immediately on **API-Mode Regression Repair + `AppStoreContext` Decoupling + `F-P5`**:
1. Fix all 5 admin Rules of Hooks violations (`AdminProducts/Orders/Inventory/Customers/AnalyticsPage.tsx`) and `AdminTopbar.tsx` logout/event bugs.
2. Fix `ProductForm.tsx` (UUID categories, no `blob:` URLs), `CheckoutPage.tsx` (`idempotencyKey` retry bug), `CategoryPage.tsx` (loading race), `images.ts` (`/` prefix), and remove the hardcoded fake review in `ProductDetailPage.tsx` (`F06`).
3. Decouple `StoreHeader`, `MobileBottomTabBar`, `AccountPage`, `ProfilePage:176`, `HarvestBeltSection`, `SeasonalRecipesSection`, and admin chrome from `AppStoreContext` in API mode; enrich `CartPage`/`CartDrawer` display; wire server search/pagination (`F04`), gallery/YouTube (`F05`), deletion button (`F09`), and `Modal`/`Drawer`/`Select` a11y.
4. Prepare `F-P5` UI wiring (`engagementApi` export, `AdminWalletPage`, `AdminReferralsPage`, coupons, invoice view, geolocation, notifications) against locked DTOs, and add ESLint + Vitest + Playwright (`F42`).

---

## 15. Tasks Both Can Perform Simultaneously

**[PROPOSAL]** Under the strict `100% backend/**` (Satwik) vs `100% frontend/**` (Santosh) directory boundary, **zero Git merge conflicts** occur while both run in parallel on:
- **Backend hardening vs FE bugfixes:** Satwik fixes `POST /orders` `201`, `get_or_create_cart`, `IntegrityError` handlers, security/rate-limiting, and `GET /admin/products*` while Santosh fixes the 5 admin Rules of Hooks crashes, `ProductForm.tsx`, `CheckoutPage.tsx`, `CategoryPage.tsx`, `AdminTopbar.tsx`, `images.ts`, fake review removal, and `AppStoreContext` decoupling.
- **Catalogue & Cart completion:** Satwik enriches `CartLine` (or confirms lookup) and bounds `q`/`cart` while Santosh wires `F04` server search/pagination, `F05` gallery/YouTube, `F09` deletion UI, and `Modal`/`Drawer`/`Select` a11y.
- **`S-P6` vs `F-P5` UI preparation (post-Lock Point 1):** Satwik builds `0006` + engagement/ops endpoints while Santosh wires `AdminWalletPage`, `AdminReferralsPage`, coupons, invoice download, and geolocation against the locked DTOs.
- **Testing & CI (`S-P7` vs `F42`):** Satwik builds live-DB E2E HTTP tests + `create_owner.py` + `seed_demo_data.py` while Santosh adds ESLint + Vitest + Playwright smoke tests to `frontend-ci.yml`.

---

## 16. Decisions Required From Satwik (Numbered List)

1. **Launch Payment Scope (`F25`/`F26`/`F27`):** Approve COD-only initial launch (rejecting non-`"cod"` `payment_method` until gateway KYC completes) vs select Cashfree or Razorpay now.
2. **Production Domain & Cookie Auth Topology (`F07`/`F18`/`F39`):** Confirm same eTLD+1 subdomain (`Domain=.annapurna...` + `SameSite=Lax`) vs cross-site (`SameSite=None; Secure`) + CSRF token strategy.
3. **PIN Serviceability, Delivery Slots & Assignment (`F12`/`F13`/`F23`):** Supply served PIN codes, zones, slot windows/capacities/cutoffs, delivery fee/free-delivery threshold, and driver assignment rules (or confirm manual launch).
4. **SMS/OTP & Support Contact (`F08`/`F32`/`F37`):** Select OTP/SMS provider + DLT sender ID, approve real support phone/WhatsApp numbers in `business.ts`, and confirm `/contact-requests` triage workflow.
5. **Admin Product Variant & Bulk Semantics (`F19`):** Confirm 1-variant-per-product vs multi-variant admin UI, plus duplicate/bulk-edit rules.
6. **Engagement & Accounting Rules (`F06`/`F14`/`F21`/`F28`–`F30`/`F35`):** Confirm review eligibility/moderation, GST/tax rate & receipt-vs-tax-invoice wording, collected vs pending revenue definition, coupon stacking/limits, wallet expiry/partial-pay rules, and referral reward/return-window rules.
7. **Hosting, Media/Videos, Backups & Monitoring (`F34`/`F40`/`F41`):** Confirm VPS/managed DB (`Host IT Smart VPS SM 2` vs alternative), Cloudflare Pages/DNS/R2 (and offloading the `92.71 MB` `.mp4` videos), off-server backup provider/RPO/RTO, and downtime alert destination.
8. **Compliance & Governance (`F01`/`F09`/`F18`/`F42`):** Approve `brandClaims.ts` copy, `deletion_requests` SLA, single-device `admin_sessions` requirement, and enabling GitHub branch protection on `main`.

---

## 17. Exact Definition of "Ready for First Production Deployment"

**[PROPOSAL]** Annapurna (`Satwik0212/affo`) is **"Ready for First Production Deployment"** ONLY when **ALL** of the following objective, testable exit criteria pass:

### A. Commerce & Payment Integrity (COD MVP or Gateway)
1. Customer can register, log in, stay authenticated across reload, manage addresses, browse/search/paginate catalogue (`F04`), add/update persistent cart (`F11`), obtain server quote (`F14`), place idempotent COD order returning HTTP `201` (`F15`), view receipt/invoice (`F16`/`F35`), and cancel pre-packed orders with single atomic restock (`F17`).
2. Owner can log in via `create_owner.py`-provisioned admin account (`F18`), create/edit active & draft products (`F19`), adjust stock (`F20`), progress orders & capture COD (`F26`), and export formula-safe CSV reports (`F36`) with **zero** Rules of Hooks crashes or `AppStoreContext` leaks.
3. Unsupported features (e.g., online payment if COD-only launch, OTP, PIN serviceability if unconfigured, or unlaunched engagement pages) are cleanly disabled/gated server-side (`422`) and hidden in UI — **zero `404` calls or fake data** (`0` `CONTRADICTED` features).
4. `expire_stale_reservations` runs reliably on schedule so abandoned `pending_payment` orders never permanently lock inventory.

### B. Security & Configuration
5. `Settings` fails closed in `production` (explicit non-localhost `cors_origins`, `DATABASE_URL` required, `/docs`/`/redoc` disabled, `0` secrets in git/JS/logs).
6. Cookie auth transport (`SameSite` + `Secure` + `HttpOnly` on set and delete) matches production domain topology, paired with `Origin`/CSRF protection on state-changing routes.
7. Rate limiting active on `/auth/*`, `/checkout/quote`, `/orders`, and `/contact-requests`; global exception handlers return consistent `ApiErrorResponse` envelopes with zero raw 500 tracebacks; security headers (`HSTS`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) enabled at proxy/app.
8. Every `/admin/*` mutation requires `require_admin` (`403` for customers) and records an `audit_events` row (`F24`). If online gateway `F25` is enabled, raw-body HMAC webhook signature verification is active and sandbox-tested.

### C. Operations, Database & Disaster Recovery
9. Production PostgreSQL is **not** publicly exposed (`5432` bound private/localhost), runs single-head `alembic upgrade head` via controlled deploy script (`infra/scripts/deploy.sh`), and `GET /health` verifies live DB readiness (`SELECT 1`).
10. Automated daily encrypted off-server PostgreSQL backup (`infra/scripts/backup_postgres.sh`) is scheduled, failure alerts (`F34`) are wired to the owner, and **at least one isolated restore drill** has succeeded and been documented (`F40`).
11. HTTPS TLS (Let's Encrypt / Cloudflare) terminates cleanly on the live production domain with reverse proxy (`infra/nginx/`), process supervisor (`infra/systemd/`), and structured PII-redacted logs (`F41`).

### D. 2,000-User Scale & Media Hygiene
12. The `92.71 MB` `.mp4` videos in `frontend/public/videos/` are compressed or offloaded to object storage/CDN (not served from the app origin), and `images.ts` resolves valid assets cleanly.
13. Multi-worker ASGI (`uvicorn`/`gunicorn`) + PostgreSQL connection pooling (sized / PgBouncer) passes a staging `k6`/Locust load test simulating ~2,000 users meeting `Production Project.md` SLOs: public reads p95 <= `500 ms`, checkout/order writes p95 <= `1,000 ms`, server error rate `< 1%`, and `0` oversells or duplicate orders.

### E. CI, Testing & Business Sign-Off
14. Backend CI (`ruff`, `alembic heads`, unit + live-DB persistence/concurrency + **live-DB E2E HTTP integration tests**) and Frontend CI (`tsc`, ESLint, Vitest, Playwright smoke build) pass, dependency audits (`pip-audit`/`npm audit`) report no critical/high unmitigated CVEs, and GitHub branch protection is enabled on `main` (`F42`).
15. Owner (Satwik) has formally signed off on `brandClaims.ts` / `business.ts` copy (`F01`/`F32`), legal receipt/invoice wording (`F35`), deletion retention policy (`F09`), and final staging UAT walkthrough.
