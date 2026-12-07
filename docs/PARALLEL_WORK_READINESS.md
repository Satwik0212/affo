# Parallel Work Readiness Plan (Satwik & Santosh) — Annapurna (`Satwik0212/affo`)

- **Repository & Branch:** `D:\annapurna` (`https://github.com/Satwik0212/affo`), `main` @ `a02a5225321f31491c51da3c7a32a3dcd6160db1` (**[CONFIRMED FACT]**)
- **Audit Timestamp:** `2026-12-06T22:22Z` (`2026-12-07 03:52 IST`) (**[CONFIRMED FACT]**)

---

## Evidence Classification Legend

- **[CONFIRMED FACT]**: Directly observed via git, GitHub REST API, CLI execution (`GATE_RESULT.md`), or direct file inspection.
- **[REPO EVIDENCE]**: Verified directly in `D:\annapurna` source, config, migration, or test files.
- **[PREVIOUS REPORT]**: Claims from existing governance/playbook docs (`satwik_rules.md`, `santosh_rules.md`, `satwik_prompts.md`, `santosh_prompts.md`), explicitly reconciled with current reality.
- **[ASSUMPTION]**: Operational/hosting/scale assumptions documented in project specs.
- **[PROPOSAL]**: Recommended contract locks, parallel tracks, and hardening items.
- **[UNRESOLVED DECISION]**: Items awaiting Satwik / owner sign-off.
- **[BLOCKED WORK]**: Work blocked on external vendor onboarding, credentials, or owner decisions.
- **[MISSING WORK]**: Zero-byte (`0 B`) files or missing docs/endpoints/tables/tests/infra.

---

## 1. Authoritative vs Legacy Governance Analysis

### Missing Planning Documents
- **[MISSING WORK]** `docs/FEATURE_OWNERSHIP_AND_PARALLEL_IMPLEMENTATION_PLAN.md` does **not** exist in `D:\annapurna\docs\`.
- **[MISSING WORK]** `docs/creative_development_phases.md` does **not** exist in `D:\annapurna\docs\`.
- Because these documents are absent, parallel governance must be reconciled directly from the four existing governance/playbook files and actual Git merge history (PRs `#1`–`#24`).

### Legacy Rules (`satwik_rules.md` & `santosh_rules.md`) vs Active Playbooks (`satwik_prompts.md` & `santosh_prompts.md`)
- **[PREVIOUS REPORT]** `docs/satwik_rules.md` (§2) and `docs/santosh_rules.md` (§2) defined a **split-backend** ownership model:
  - Satwik owned `backend/app/{db,models,migrations}/**` and `backend/tests/{db,test_migrations,test_*_persistence,test_*_concurrency}.py`, and was **barred from editing** `backend/app/api/v1/endpoints/**` and `backend/app/schemas/**` without explicit reassignment.
  - Santosh owned `frontend/**` plus assigned UI-facing `backend/app/api/v1/endpoints/<feature>.py` and `backend/app/schemas/<feature>.py`, with shared files (`main.py`, `router.py`, `core/`, `repositories/`, `services/`) requiring per-edit coordination.
- **[CONFIRMED FACT]** Actual execution in PRs `#11`–`#24` and the active playbooks (`docs/satwik_prompts.md` & `docs/santosh_prompts.md`) **superseded** that split with a clean **100% directory-disjoint zero-conflict lane model**:
  - **Satwik owns 100% of `backend/**`** (and `infra/**`): FastAPI `main.py`, routers, schemas, endpoints, repositories, services, Alembic migrations, scripts, and `pytest` suites (landed via PRs `#19`–`#23` for `S-P1`–`S-P5`).
  - **Santosh owns 100% of `frontend/**`**: pages, components, styles, `lib/api/**`, `App.tsx`, `types/`, and frontend tests/linting (landed via PRs `#1`–`#18` for `T0`–`T2`, `T8`, `F-P1`–`F-P4`).
- **[PREVIOUS REPORT]** Discrepancies inside the active playbooks themselves:
  - `docs/satwik_prompts.md` (updated in PR `#24`, `a02a522`) still erroneously lists `S-P1`–`S-P5` as *"Pushed on PR Branches (Ready to Review & Merge in Order)"* even though all 5 PRs (`#19`–`#23`) are **already merged on `main`**, and lists `F24` under `S-P5` even though `models/audit_event.py` and `models/notification.py` remain `0 B`.
  - `docs/santosh_prompts.md` still frames `F-P1`–`F-P4` as unstarted future prompts despite PRs `#12`–`#18` already landing their core scaffolds (leaving concrete API-mode bugs to repair alongside `F-P5`).

### Recommended Authoritative Governance Rule Going Forward
- **[PROPOSAL]** Formally adopt the `satwik_prompts.md` / `santosh_prompts.md` **strict directory boundary**:
  - Satwik edits **only** `backend/**` and `infra/**`.
  - Santosh edits **only** `frontend/**`.
  - Neither developer edits the other's application tree (`backend/**` vs `frontend/**`). Shared API contracts and docs updates are coordinated via small lock-point PRs or agreed TypeScript/Pydantic DTO specs before dependent coding.

---

## 2. File Ownership & Merge-Conflict Map

| Path / Boundary | Authoritative Owner | Touch Rules & Conflict Risk |
|---|---|---|
| `backend/**` (ORM, Alembic, FastAPI, schemas, endpoints, services, repos, scripts, `pytest`) | **Satwik** (100%) | **[PROPOSAL]** Zero conflict with Santosh; Santosh never edits `backend/**`. |
| `infra/**` (`scripts/`, `nginx/`, `systemd/`, deployment runbooks) | **Satwik** (100%) | **[PROPOSAL]** Zero conflict with Santosh. |
| `frontend/**` (`src/`, `public/`, `package.json`, `vite.config.ts`, FE tests/lint) | **Santosh** (100%) | **[PROPOSAL]** Zero conflict with Satwik; Satwik never edits `frontend/**`. |
| `docs/**` (`backend_frontend_coordination_guide.md`, `features_implementation.md`, `satwik_prompts.md`, `santosh_prompts.md`) | **Shared (Satwik merges)** | **[CONFIRMED FACT]** High merge-conflict risk if edited concurrently; Satwik coordinates & merges doc/contract updates in dedicated docs-only PRs. |
| `.github/workflows/{backend-ci,frontend-ci}.yml` | **Satwik** (`backend-ci.yml`) / **Santosh** (`frontend-ci.yml`, Satwik reviews) | **[REPO EVIDENCE]** Path-filtered (`backend/**` vs `frontend/**`), disjoint workflow files. |
| **API DTO Contract Boundary** (`frontend/src/lib/api/*.ts` <-> `backend/app/schemas/*.py` + `endpoints/*.py`) | **Joint Contract (locked by Satwik + Santosh)** | **[REPO EVIDENCE]** Logical coupling without file-level git conflict: schema/path drift causes runtime 404/422 errors (e.g., `engagementApi` 404s, `CreateOrderRequest.quote_id` drift, `AdminProductEditPage` draft 404). Must follow the 5 Contract Lock Points below. |

---

## 3. Contract Lock Points Required Before/During Parallel Work

**[PROPOSAL]** Lock these 5 contract points explicitly before (or at the start of) `S-P6` and `F-P5` so neither developer builds against shifting payloads:

### Lock Point 1: `S-P6` Engagement & Ops Endpoints (`engagement.ts` Alignment)
- **[REPO EVIDENCE]** `frontend/src/lib/api/engagement.ts` (already written, though omitted from `lib/api/index.ts`) calls exact paths that currently return `404`:
  - `GET /api/v1/wallet` -> `WalletSummaryDto { balance: Money }` *(note: `features_implementation.md` originally suggested `/me/wallet`; lock `/wallet` to match `engagement.ts`)*
  - `GET /api/v1/wallet/transactions` -> `WalletTransactionDto[]` *(or agree if paginated `PaginatedList` is needed)*
  - `GET /api/v1/referrals` -> `ReferralSummaryDto { referral_code, referrals: [...] }`
  - `GET /api/v1/products/{product_id}/reviews` -> `ProductReviewDto[]`
  - `POST /api/v1/products/{product_id}/reviews` body `{ rating: number (1..5), comment: string }` -> `ProductReviewDto` *(lock eligibility: verified delivered purchase vs any customer, auto-publish vs moderation)*
  - `POST /api/v1/contact-requests` body `{ name, contact, message }` -> `{ id, status }`
- **[MISSING WORK]** Endpoints needed by existing UI/features but not yet in `engagement.ts` or `orders.ts` or `admin.ts`:
  - `POST /api/v1/coupons/validate` (coupon preview DTO)
  - `GET /api/v1/orders/{order_id}/invoice` (JSON invoice/receipt DTO or HTML/PDF content-type)
  - `GET /api/v1/notifications` + `POST /api/v1/notifications/{id}/read` (customer/admin notifications)
  - Admin wallet ledger read + adjustment routes (`GET /api/v1/admin/wallet/transactions`, `POST /api/v1/admin/wallet/adjustments`) for `AdminWalletPage.tsx`
  - Admin referral list route (`GET /api/v1/admin/referrals`) for `AdminReferralsPage.tsx`
  - `AddressDto` & `CreateAddressPayload` optional `latitude?: number | null`, `longitude?: number | null` (`F33`).

### Lock Point 2: `QuoteRequest` / `CreateOrderRequest` / `OrderDetail` Field & Status Alignment
- **[REPO EVIDENCE]** Current drift verified between `frontend/src/lib/api/orders.ts` and `backend/app/schemas/{checkout,order}.py` + `endpoints/{checkout,orders}.py`:
  1. `POST /api/v1/orders` currently returns HTTP **200** (`endpoints/orders.py:97`) while `IdempotencyRecord` stores `201`. **Lock:** change endpoint `status_code=status.HTTP_201_CREATED`.
  2. `QuoteRequest` (`schemas/checkout.py:14-16`) & `CreateOrderRequest` (`schemas/order.py:15-18`) accept `slot_id`, `coupon_code`, `wallet_amount_minor`, which `endpoints/{checkout,orders}.py` silently drop and `compute_request_hash` omits. **Lock:** either reject unsupported fields with `422` until implemented OR wire `coupon_code`/`wallet_amount_minor` cleanly in `S-P6` and include all request fields in `compute_request_hash`.
  3. `frontend/src/lib/api/orders.ts:55-61` `CreateOrderRequest` omits `quote_id?: string`, while `endpoints/orders.py:120` accepts `quote_id`. **Lock:** add `quote_id?: string` to `orders.ts` and send it from `CheckoutPage.tsx`.
  4. `OrderDetail` (`schemas/order.py:49-53` & `orders.ts:72-81`) omits `status_events[]` (for `F17` timeline) and itemized totals (`subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`) + `address_snapshot`. **Lock:** add these snapshot fields to `OrderDetail` on both sides.
  5. `OrderDetail.payment_action` is always `null`, and `payment_method` is unvalidated (`"upi"` creates stuck `pending_payment` order). **Lock:** reject non-`"cod"` `payment_method` with `422` until `F25` gateway is approved.

### Lock Point 3: Admin Product Visibility (`GET /admin/products*`) & Variant Policy (`F19`)
- **[REPO EVIDENCE]** `AdminProductEditPage.tsx:33` calls public `catalogueApi.getProductById`, which returns **404** for `draft`/`inactive` products, and `AdminProductsPage.tsx` calls public `useCatalogueData()` (`GET /products`), hiding all drafts from the admin table!
- **Lock:** Satwik adds `GET /api/v1/admin/products` (returning `active`, `draft`, `archived` products + primary variant stock/price/status) and `GET /api/v1/admin/products/{id}` (`require_admin`); Santosh adds `catalogueApi.getAdminProducts` / `getAdminProductById` and switches `AdminProductsPage` & `AdminProductEditPage` to them.
- **[UNRESOLVED DECISION]** Confirm whether `AdminProductPayload` stays 1-variant-per-product for launch (`F19`) or expands to multi-variant CRUD, and confirm bulk-edit/duplicate contracts.

### Lock Point 4: Cross-Origin Cookie, CSRF & CSV Download Policy (`F07`, `F18`, `F36`, `F39`)
- **[REPO EVIDENCE]** `auth.py:22` sets `SameSite=Lax` (`secure=settings.app_env == "production"`), and `client.ts:49,96` sends `credentials: 'include'`.
- **Risk:** If production frontend (`Cloudflare Pages`) and API (`VPS` domain) are on **different eTLD+1 sites** (e.g., `annapurna.pages.dev` vs `api.annapurna.in`), `SameSite=Lax` will **drop cookies on all XHR/fetch requests**. Even on same-site subdomains (`app.annapurna.in` vs `api.annapurna.in`), cookie-authenticated state-changing endpoints (`POST`/`PUT`/`PATCH`/`DELETE`) currently lack CSRF token or `Origin`/`Referer` verification, and `adminApi.exportOrdersCsvUrl()` (`admin.ts:109`) relies on browser navigation or `fetch(..., { credentials: 'include' })`.
- **Lock:** Decide exact production domain topology (same eTLD+1 subdomain with `Domain=.annapurna...` + `SameSite=Lax` vs cross-site `SameSite=None; Secure`), enforce `Origin`/`Referer` + CSRF defense on cookie mutations, fix `logout` `delete_cookie` attributes (`secure`, `httponly`, `samesite`), and switch CSV/invoice downloads in FE to `fetch(..., { credentials: 'include' })` -> Blob download.

### Lock Point 5: External Vendor & Business Decisions (`F08`, `F12`, `F13`, `F23`, `F25`, `F27`, `F34`, `F40`, `F41`)
- **[BLOCKED WORK]** None of these domains may be fabricated in code before Satwik / business owner confirms:
  1. Payment gateway: Cashfree vs Razorpay (and whether v1 launches COD-only).
  2. OTP/SMS provider + India DLT sender ID (`F08`).
  3. Served PIN codes, zones, delivery slots, capacities, cutoffs, and delivery fees (`F12`, `F13`).
  4. Delivery personnel auto-assignment rules (`F23`).
  5. Production hosting, domain, DNS, TLS, Cloudflare R2 media/video offloading, off-server backups, and uptime monitoring (`F34`, `F40`, `F41`).

---

## 4. Satwik's Independent Track (`backend/**`, `infra/**` Only)

**[PROPOSAL]** Satwik can execute all of the following immediately without touching `frontend/**`:

### A. Harden `S-P1`–`S-P5` Defects & Security Gaps (Pre-Launch Critical)
1. **HTTP & Contract Fixes (`backend/app/api/v1/endpoints/`, `schemas/`, `main.py`):**
   - Change `POST /api/v1/orders` to `status_code=status.HTTP_201_CREATED` (`endpoints/orders.py:97`).
   - Add `GET /api/v1/admin/products` and `GET /api/v1/admin/products/{id}` returning draft/inactive products for admin editing.
   - Restrict `CreateOrderRequest.payment_method` to `Literal["cod"]` until gateway `F25` is approved; include all request fields in `compute_request_hash`.
   - Fix `CartItemUpsertRequest` `le=99` (`schemas/cart.py:11`) and enforce max 50 cart lines in `services/cart.py`.
   - Fix `carts_repo.get_or_create_cart` (`repositories/carts.py:23-31`) race condition using PostgreSQL `INSERT ... ON CONFLICT (user_id) DO NOTHING`.
   - Fix unhandled 500 `IntegrityError` paths: strip & reject whitespace-only strings on `Address`, `User`, `Product`/`unit`; handle duplicate `unit` on `PATCH /admin/products/{id}` as `409`; lock `User` row during `is_default=true` swap; handle `DELETE /addresses/{id}` on quoted address cleanly (`409` or nullable FK).
   - Register global `Exception`, `StarletteHTTPException` (404/405), and `IntegrityError` handlers in `app/main.py` so every error uses the `ApiErrorResponse` envelope without leaking tracebacks.
   - Guard `ALLOWED_ORDER_TRANSITIONS["pending_payment"]` in `services/orders.py:43` so admin cannot jump to `confirmed` without payment/capture, and reconcile `payment_status` on `pending_payment -> failed`.
   - Fix `admin_reports.py`: escape CSV formula characters (`=`, `+`, `-`, `@`, `\t`, `\r`), bound/stream CSV queries, and filter `total_revenue` to collected/confirmed revenue (or expose `collected_revenue` vs `pending_cod_revenue` cleanly).
   - Fix `auth.py:63-67` `delete_cookie` to include `httponly=True` and `secure=(settings.app_env == "production")`.
2. **Security & Config Hardening (`backend/app/core/`, `health.py`):**
   - Add fail-closed `Settings` validator in `core/config.py` for `app_env == "production"` (reject localhost `cors_origins`, require `DATABASE_URL`, disable `/docs`/`/redoc`).
   - Add app-level rate limiting on `/auth/*`, `/checkout/quote`, `/orders`, `/contact-requests` and `Origin`/CSRF protection for cookie auth.
   - Add security headers middleware (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`) and structured JSON logging with PII/secret redaction in `core/logging.py`.
   - Wire `check_database_readiness()` into `GET /health` (or `/ready` + `/health`) so monitoring detects DB outages.
3. **Wire `expire_stale_reservations` Worker:**
   - Schedule/expose durable background execution for `services/orders.py:expire_stale_reservations` so abandoned reservations release stock.

### B. `S-P6` (`feat/engagement-ops-api`) — Pure-Software Engagement & Ops
- Add ORM models (`coupon.py`, `wallet.py`, `referral.py`, `review.py`, `notification.py`, `audit_event.py`, contact request model, plus optional `latitude`/`longitude` on `address.py`) and linear Alembic migration `0006_engagement_ops_schema.py` (`revises = 0005_checkout_orders_payments_schema`).
- Update S1–S5 metadata assertions in `tests/test_migrations.py` & `tests/test_*_persistence.py` for `0006`.
- Implement schemas, services, and endpoints matching Lock Point 1 (`/wallet`, `/wallet/transactions`, `/referrals`, `/products/{id}/reviews`, `/contact-requests`, `/coupons/validate`, `/orders/{id}/invoice`, `/notifications`, `/admin/audit-events`, `/admin/wallet*`, `/admin/referrals`).
- Emit `audit_events` from all admin mutations (`F24`).
- Add `tests/integration/test_engagement_api.py` and S6 persistence/concurrency tests.

### C. `S-P7` (`feat/dev-scripts-e2e`) & Infrastructure (`infra/**`)
- Implement `backend/scripts/create_owner.py` (idempotent CLI promoting/creating `role="admin"` from CLI/env, zero hardcoded secrets).
- Implement `backend/scripts/seed_demo_data.py` (idempotent local dev seeding for `VITE_DATA_MODE=api` smoke testing).
- Add **live-DB end-to-end FastAPI HTTP integration tests** (without monkeypatching services/repos) in `tests/integration/` and populate `0 B` test files (`tests/conftest.py`, `tests/unit/test_inventory_rules.py`, `tests/unit/test_pricing.py`).
- Author `backend/pyproject.toml` ASGI server dependency (`uvicorn`/`gunicorn`), `infra/nginx/`, `infra/systemd/`, `infra/scripts/deploy.sh`, and `infra/scripts/backup_postgres.sh` once hosting (`F40`/`F41`) is selected.

---

## 5. Santosh's Independent Track (`frontend/**` Only)

**[PROPOSAL]** Santosh can execute all of the following immediately without touching `backend/**`:

### A. Immediate API-Mode Bug Fixes & `AppStoreContext` Decoupling (No Backend Changes Required)
1. **Fix `ProductForm.tsx` (`F19`):** Replace `useAppStore().categories` with `catalogueApi.getCategories()` in API mode so UUID category IDs are submitted instead of `'cat-fruits'`; reject `blob:` `URL.createObjectURL` values in API mode (require valid URL/asset path until media upload exists); hide or clearly label `stockQuantity`/`compareAtPrice` as read-only/redirect to Inventory in API mode.
2. **Fix `CheckoutPage.tsx` (`F15`):** Preserve `idempotencyKey` across network/5xx errors in `catch` (only rotate on successful creation or 4xx cart/validation rejection); send `quote_id: apiQuote.quote_id` in `createOrder` once Lock Point 2 is confirmed.
3. **Fix `CategoryPage.tsx` (`F03`):** Check `if (catalogueLoading)` and `if (catalogueError)` BEFORE `if (!category)` (`lines 202-213` vs `419`) so `/category/:slug` never flashes "Category not found" while loading.
4. **Fix 5 Admin Rules of Hooks Violations (`F19`–`F22`, `F26`, `F36`):** Move all `useState` and `useMemo` hooks ABOVE `if (!demoMode) return ...` in:
   - `AdminProductsPage.tsx` (line 39)
   - `AdminOrdersPage.tsx` (line 51)
   - `AdminInventoryPage.tsx` (line 78)
   - `AdminCustomersPage.tsx` (line 43)
   - `AdminAnalyticsPage.tsx` (line 59)
5. **Fix `AdminTopbar.tsx` (`F18`):** Call `await authApi.logout()` before navigating to `/admin/login` in API mode; fix event name `'open-demo-guide'` -> `'annapurna:open-demo-guide'`.
6. **Fix `src/lib/images.ts` (`F01`, `F02`):** Recognize leading `/` (`localPath.startsWith('/')`) so local `/images/...` product/category assets are not overridden by Unsplash fallback URLs.
7. **Decouple Storefront/Admin Chrome from `AppStoreContext` in API Mode (`F01`, `F07`, `F09`, `F11`, `F18`):**
   - `StoreHeader.tsx` & `MobileBottomTabBar.tsx`: read live session (`/me`) & live cart (`/cart`) counts in API mode instead of `AppStoreContext`.
   - `HarvestBeltSection.tsx` & `SeasonalRecipesSection.tsx`: guard/wire API mode cart actions via `ordersApi` instead of demo `dispatch({ type: 'ADD_TO_CART' })`.
   - `AccountPage.tsx`: fetch `authApi.getMe()` in API mode instead of displaying demo `cust-demo` wallet/referral/profile data.
   - `ProfilePage.tsx:176-179`: populate "Add Address" modal defaults from live `apiProfile` (not `currentCustomer.name`/`mobile`) and remove hardcoded `'Gurugram'`/`'122002'`.
   - `AdminSidebar.tsx` & `AdminTopbar.tsx`: read live counts/admin profile in API mode instead of demo store.
8. **Cart Display & A11y Fixes (`F05`, `F11`, `F42`):**
   - Enrich `CartPage.tsx` & `CartDrawer.tsx` API-mode item display (join against catalogue or consume enriched `CartLine` DTO so users don't see raw UUIDs).
   - Add `role="dialog"`, `aria-modal="true"`, Escape/focus-trap to `Modal.tsx` & `Drawer.tsx`; fix `Select.tsx` to render `<option>` elements; add `aria-live="polite"` to `ShopPage`/`CategoryPage` filter counts.

### B. Storefront & `F-P5` Feature Completion (Against Locked Contracts)
1. **Server Search, Filter, Sort & Cursor Pagination (`F04`):** Pass `q`, `category_id`, `available_only`, `sort`, `cursor` from `ShopPage.tsx` / `CategoryPage.tsx` URL params to `catalogueApi.getProducts()`.
2. **Product Gallery, Video & Fake Review Removal (`F05`, `F06`):** Render real `product.images[]` gallery and allowlisted YouTube embed from `media_video_url` in `ProductDetailPage.tsx`; immediately remove the hardcoded fake 5-star review (`lines 526-545`).
3. **Profile Deletion & Admin Draft Editing (`F09`, `F19`):** Wire `authApi.requestDeletion()` confirmation UI in `ProfilePage.tsx`; switch `AdminProductsPage` & `AdminProductEditPage` to `GET /admin/products*` once Satwik ships them.
4. **Engagement & Ops Wiring (`F-P5` once `S-P6` locks/merges):**
   - Export `engagementApi` in `frontend/src/lib/api/index.ts`.
   - Wire `ProductDetailPage` reviews tab (`F06`), `CheckoutPage` coupon input (`F28`), `OrderDetailPage` invoice download (`F35`), `AdminWalletPage` & `AdminReferralsPage` API-mode branches (`F29`, `F30`), customer notifications bell (`F31`), optional browser geolocation (`F33`), and `AdminAnalyticsPage` authenticated CSV download (`F36`).
5. **Media & Frontend Quality Tooling (`F01`, `F42`):**
   - Add ESLint + Vitest (+ Testing Library) + Playwright smoke tests (`package.json` `lint` and `test` scripts) and update `.github/workflows/frontend-ci.yml` (`F42`).
   - Compress or relocate the 15 `.mp4` videos (`92.71 MB`) out of `frontend/public/videos/` once media hosting (`F41`) is decided.

---

## 6. Simultaneous Parallel Work Matrix

| Workstream | Satwik (`backend/**`, `infra/**`) | Santosh (`frontend/**`) | Can Run Simultaneously? | Sync / Merge Gate |
|---|---|---|---|---|
| **Track 1: Bug & Security Hardening** | `POST /orders` 201, `GET /admin/products*`, `get_or_create_cart` conflict fix, `IntegrityError` 409/422 fixes, global error handlers, `Settings` prod validator, CSV escaping, `delete_cookie` flags | Fix 5 admin Rules of Hooks, `ProductForm.tsx` UUID/`blob:`, `CheckoutPage.tsx` `idempotencyKey`, `CategoryPage.tsx` loading race, `AdminTopbar` logout, `images.ts`, remove fake review (`F06`), decouple `AppStoreContext` chrome | **YES — 100% Independent** | Lock `GET /admin/products*` & `OrderDetail` additions before FE wiring of drafts/timeline |
| **Track 2: Catalogue & Cart UX** | Add `max_length` on `q`, enrich `CartLine` DTO (or confirm lookup), enforce `le=99` & 50-item cart cap | Wire server search/sort/cursor (`F04`), gallery/YouTube (`F05`), `ProfilePage` deletion (`F09`), `CartPage`/`CartDrawer` product names, `Modal`/`Drawer`/`Select` a11y | **YES — 100% Independent** | Confirm whether `CartLine` includes display metadata or FE hydrates via `catalogueApi` |
| **Track 3: Engagement & Ops (`S-P6` / `F-P5`)** | `0006_engagement_ops_schema.py`, models/services/endpoints for `wallet`, `referrals`, `reviews`, `coupons`, `notifications`, `contact-requests`, `invoice`, `audit_events`, `address` lat/lng | Add `AdminWalletPage`/`AdminReferralsPage` API-mode views, checkout coupon UI, invoice button, geolocation hook, notification bell, review submission UI (against locked DTOs) | **YES — After Lock Point 1** | Live E2E test runs after `S-P6` merges to `main` |
| **Track 4: Dev Scripts, Testing & CI (`S-P7` / `F42`)** | `create_owner.py`, `seed_demo_data.py`, live-DB E2E HTTP integration tests, populate `0 B` unit tests | Add ESLint, Vitest unit/component tests, Playwright smoke tests, update `frontend-ci.yml` | **YES — 100% Independent** | Run full-stack smoke test (`uvicorn` + `vite`) after both merge |
| **Track 5: Blocked External Integrations** | `F08` OTP, `F12`/`F13` PINs/slots, `F23` delivery, `F25`/`F27` gateway/refunds, `F34`/`F40`/`F41` infra | Matching FE screens for OTP, PIN/slots, delivery assignment, online gateway checkout/refunds | **NO — Blocked** | Requires Satwik/owner decisions below |

---

## 7. Decisions Required From Satwik (Owner Sign-Off)

1. **MVP Launch Scope (`COD-only` vs `Online Payment`):** Launch v1 with COD only (`F26`) while blocking non-`cod` strings, or confirm payment gateway provider (Cashfree vs Razorpay) and complete KYC/sandbox (`F25`, `F27`)?
2. **Production Domain & Cookie Topology:** Will frontend and backend share an eTLD+1 site (e.g., `annapurna.in` + `api.annapurna.in` with `SameSite=Lax; Domain=...`) or be cross-site (`*.pages.dev` + separate domain requiring `SameSite=None; Secure` + mandatory CSRF tokens) (`F07`, `F18`, `F39`)?
3. **Admin Product Variant & Bulk Policy:** Confirm 1-variant-per-product (`AdminProductPayload`) vs multi-variant admin UI, plus duplicate/bulk-edit semantics (`F19`).
4. **PIN Serviceability, Delivery Slots & Assignment Rules:** Provide served PIN codes, zones, slot windows/capacities/cutoffs, delivery fee/free-delivery threshold, and delivery-person assignment rules (`F12`, `F13`, `F23`, `F28`).
5. **SMS/OTP & Support Contact Triage:** Select OTP/SMS provider + DLT sender ID (`F08`), approve support phone/WhatsApp numbers (`F32`), and confirm contact-form destination (`F37`).
6. **Engagement Business Rules (`S-P6`):** Confirm review eligibility/moderation (`F06`), wallet expiry/partial-payment rules (`F29`), referral reward/return-window rules (`F30`), and GST/tax-invoice vs receipt wording (`F14`, `F35`).
7. **Hosting, Media/Video & DR Stack:** Confirm VPS/managed DB (`F41`), Cloudflare R2 offloading for product images and the `92.71 MB` `.mp4` videos, off-server backup provider/RPO/RTO (`F40`), and downtime alert channel (`F34`).
8. **Legal/Brand Claims & Account Governance:** Approve `brandClaims.ts` / `business.ts` copy (`F01`), `deletion_requests` retention/anonymization SLA (`F09`), and whether `admin_sessions` single-device locking is required for launch (`F18`).
