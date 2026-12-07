# Full Repository Audit — Annapurna Farm Fresh & Organics (`Satwik0212/affo`)

- **Audit Baseline (`HEAD`):** `main` @ `a02a5225321f31491c51da3c7a32a3dcd6160db1` (`Merge pull request #24 from Satwik0212/docs/update-satwik-prompts`)
- **Repository:** `D:\annapurna` (`https://github.com/Satwik0212/affo`)
- **Audit Scope:** Read-only full inspection of Git/CI state, root/infra/`.github`/`docs` files, 100% of `frontend/` (88 `src/` files + config + 51 `public/` assets), 100% of `backend/` (153 files excl. `.env`/caches), and Alembic S1–S5 migrations (21 tables).
- **Secret Protection:** `backend/.env` (`559 B`, gitignored) was **not read**; no secret values appear in this report.

---

## Integrity Classification Legend

Every section and finding in this report explicitly separates and tags evidence using these labels:
- **[CONFIRMED FACT]**: Directly observed via git, GitHub REST API, CLI execution (`GATE_RESULT.md`), or direct file inspection.
- **[REPO EVIDENCE]**: Verified directly in `D:\annapurna` source, config, migration, or test files.
- **[PREVIOUS REPORT]**: Claims from prior audit documents (`CURRENT_IMPLEMENTATION_AUDIT.md`, `FEATURE_STATUS_MATRIX.md`, `API_ALIGNMENT_AUDIT.md`, `PRODUCTION_READINESS_AUDIT.md`, `AUDIT_EXECUTIVE_SUMMARY.md`, `LOCAL_CONSOLIDATION_INVENTORY.md`), explicitly contrasted with `a02a522` where stale.
- **[ASSUMPTION]**: Operational, scale, or provider assumptions documented in project specs (e.g., 2,000-user load target, single-VPS topology).
- **[PROPOSAL]**: Recommended next actions, architecture fixes, or planned `S-P6` / `S-P7` / `F-P5` work packages.
- **[UNRESOLVED DECISION]**: Business, provider, security, or legal/compliance decisions awaiting Satwik / project owner sign-off.
- **[BLOCKED WORK]**: Implementation blocked on external vendor onboarding, credentials, or owner decisions.
- **[MISSING WORK]**: Zero-byte placeholder files, unimplemented endpoints/tables/workers/infra/tests, or absent documentation.

---

## 1. Git, Remote & CI Baseline Verification

### 1.1 Local Git & Remote Parity

| Check | Status / Value | Evidence & Tag |
|---|---|---|
| **Current Branch** | `main` | **[CONFIRMED FACT]** `git rev-parse --abbrev-ref HEAD` -> `main` (`exit 0`). |
| **Current Commit SHA** | `a02a5225321f31491c51da3c7a32a3dcd6160db1` | **[CONFIRMED FACT]** `git rev-parse HEAD` -> `a02a5225321f31491c51da3c7a32a3dcd6160db1` (`exit 0`). |
| **Remote Parity (`origin/main`)** | **0 divergence** (exact match) | **[CONFIRMED FACT]** `git ls-remote origin` confirms `HEAD` and `refs/heads/main` both point to `a02a5225321f31491c51da3c7a32a3dcd6160db1`. |
| **Commit Count** | `66` commits on `main` | **[CONFIRMED FACT]** `git rev-list --count HEAD` -> `66`. |
| **Tags** | `0` tags | **[CONFIRMED FACT]** `git tag` -> empty; GitHub REST API `/tags` -> `[]`. |
| **Branches** | Single branch `main` (`protected: false`) | **[CONFIRMED FACT]** `git branch -a` -> `* main`, `remotes/origin/HEAD -> origin/main`, `remotes/origin/main`; GitHub REST API `/branches` -> `main` (`protected: false`). |
| **PRs #1–#24** | **24 merged, 0 open** | **[CONFIRMED FACT]** `git ls-remote origin` shows `refs/pull/1/head` through `refs/pull/24/head`; GitHub REST API `/pulls?state=all&per_page=30` (HTTP 200) confirms PRs `#1`–`#24` all `state=closed` with `merged_at` timestamps (`2026-12-05T05:51:49Z` to `2026-12-06T20:42:10Z`). |
| **Explicit PR #2 & PR #3 Check** | **Merged on `main`** | **[CONFIRMED FACT]** PR `#2` (`feat/catalogue-ui`, merge `169cde9`) and PR `#3` (`fix/storefront-ui-accessibility`, merge `cd684d0`) are both merged ancestors of `a02a522`. Recent merges: `#14` (`b5d42d0`), `#16` (`5d5339e`), `#17` (`77d8258`), `#18` (`dfe3e2d`), `#15` (`0e83bec`), `#19` (`260587b`), `#20` (`e4e449b`), `#21` (`b5daf13`), `#22` (`9760e78`), `#23` (`f494948`), `#24` (`a02a522`). |
| **Alembic Migration Head** | `0005_checkout_orders_payments_schema` | **[CONFIRMED FACT]** `python -m alembic heads` in `backend/` -> `0005_checkout_orders_payments_schema (head)` (`exit 0`, `2.33s`). Note: `python -m alembic current` failed (`exit 1`, `2.64s`) with `psycopg.OperationalError: FATAL: password authentication failed for user "postgres"` against local runtime `DATABASE_URL`. |
| **Working Tree Cleanliness** | Tracked clean; 1 untracked report; local ignored artifacts | **[CONFIRMED FACT]** `git status --short --branch` -> `## main...origin/main` (0 tracked diffs prior to audit report generation). Untracked file on disk: `LOCAL_CONSOLIDATION_INVENTORY.md` (`14,208 B`, PR `#3`-era working snapshot). Gitignored local files/dirs present: `backend/.env` (`559 B`, not read), `backend/.pytest_cache/`, `__pycache__/`, `frontend/dist/`, `frontend/node_modules/`. |

### 1.2 GitHub Actions & CI Verification

- **[CONFIRMED FACT]** `gh` CLI is **not installed** on this workstation (`Get-Command gh` not found). CI state was verified directly via unauthenticated GitHub REST API (`https://api.github.com/repos/Satwik0212/affo`, HTTP 200, `private: false`) and `/actions/runs` (HTTP 200, `total_count: 56` runs). Raw log zip download (`/actions/runs/47698477932/logs`) returned **HTTP 403 Forbidden** without GitHub authentication; step-level conclusions were retrieved from `/actions/runs/{id}/jobs` (HTTP 200).
- **[CONFIRMED FACT]** **Backend CI (`.github/workflows/backend-ci.yml`) Run `#28`** (`id=47698477932`, `sha=f494948`, PR `#23 feat/admin-api`, duration `49s`, `2026-12-06T20:34:29Z`–`20:35:18Z`): `status=completed`, `conclusion=success`. All job steps (`Initialize containers` `postgres:16-alpine`, `Set up Python 3.12`, `Install backend dependencies`, `Run Ruff lint` `ruff check app tests migrations`, `Verify single Alembic head` `python -m alembic heads`, `Run pytest suite` `python -W error::SyntaxWarning -m pytest -v`) concluded `success`.
- **[CONFIRMED FACT]** **Frontend CI (`.github/workflows/frontend-ci.yml`) Run `#28`** (`id=47690600125`, `sha=0e83bec`, PR `#15 feat/cart-checkout-ui`, duration `24s`, `2026-12-06T19:18:14Z`–`19:18:38Z`): `status=completed`, `conclusion=success`. Steps (`Set up Node.js` 20, `Install dependencies` `npm ci`, `Build frontend` `npm run build`) all concluded `success`.
- **[CONFIRMED FACT]** **PR `#24` (`a02a522`)**: Touched only `docs/satwik_prompts.md`, so neither `backend-ci.yml` (`paths: ['backend/**', '.github/workflows/backend-ci.yml']`) nor `frontend-ci.yml` (`paths: ['frontend/**', '.github/workflows/frontend-ci.yml']`) triggered.

---

## 2. Complete Repository Structure & Folder Inventory

### 2.1 Top-Level & Non-App Directory Inventory

- **[REPO EVIDENCE]** Root files (`D:\annapurna\`):
  - `.gitignore` (`371 B`) — excludes `.env`, `.env.*` (except `!.env.example`), Python caches/venvs, `node_modules/`, `dist/`, `build/`, `.vite/`, `*.tsbuildinfo`, `*.log`, `*.sqlite`, `*.db`, OS/editor files.
  - `.editorconfig` (`0 B`) — **[MISSING WORK]** empty placeholder.
  - `README.md` (`0 B`) — **[MISSING WORK]** empty placeholder.
  - `LOCAL_CONSOLIDATION_INVENTORY.md` (`14,208 B`, untracked) — **[PREVIOUS REPORT]** local consolidation snapshot from `cd684d0` (PR `#3`).
- **[REPO EVIDENCE]** `.github/` (`3` files):
  - `.github/pull_request_template.md` (`0 B`) — **[MISSING WORK]** empty placeholder.
  - `.github/workflows/backend-ci.yml` (`1,733 B`) — real CI workflow (Postgres 16 service container, Ruff, Alembic single-head check, Pytest).
  - `.github/workflows/frontend-ci.yml` (`924 B`) — real CI workflow (Node 20, `npm ci`, `npm run build` only — no lint/test steps).
- **[REPO EVIDENCE]** `infra/` (`3` empty files, `2` empty subdirectories):
  - `infra/README.md` (`0 B`), `infra/scripts/backup_postgres.sh` (`0 B`), `infra/scripts/deploy.sh` (`0 B`), `infra/nginx/` (empty dir), `infra/systemd/` (empty dir) — **[MISSING WORK]** 100% placeholder/empty. No `Dockerfile` or `docker-compose.yml` exists anywhere in the repository.

### 2.2 Documentation Inventory (`D:\annapurna\docs\`, 16 Existing Files + Missing Specs)

| File | Size | Classification & Currency vs `a02a522` | Tag |
|---|---:|---|---|
| `docs/concept_note_prd.md` | `26,593 B` | Authoritative PRD & product scope baseline. | **[REPO EVIDENCE]** |
| `docs/features_implementation.md` | `63,438 B` | Authoritative 42-feature (`F01`–`F42`) implementation map; header baseline (`ef10e74`) lags S-P1..S-P5/F-P1..F-P5 merges. | **[REPO EVIDENCE]** |
| `docs/backend_frontend_coordination_guide.md` | `32,773 B` | Authoritative FE–BE integration rules & DTO baseline; lags `credentials: 'include'`, `addresses.ts`, `engagement.ts`, `admin.ts` additions, and merged `S-P1`–`S-P5` endpoints. | **[REPO EVIDENCE]** |
| `docs/database.md` | `79,251 B` | Authoritative S1–S5 PostgreSQL schema reference (21 tables); header/auth-transport notes lag `S-P1`–`S-P5`. | **[REPO EVIDENCE]** |
| `docs/architecture.md` | `30,960 B` | Target modular monolith & deployment architecture; §7.2 status notes lag current code. | **[REPO EVIDENCE]** |
| `docs/microservices.md` | `18,138 B` | Monolith-first & microservice extraction criteria. | **[REPO EVIDENCE]** |
| `docs/Production Project.md` | `33,576 B` | Authoritative production engineering standard & 2,000-user load model. | **[REPO EVIDENCE]** / **[ASSUMPTION]** |
| `docs/satwik_rules.md` | `14,338 B` | Legacy lane rule banning Satwik from `endpoints/` & `schemas/`; superseded in practice by `satwik_prompts.md` & PRs `#19`–`#23`. | **[PREVIOUS REPORT]** |
| `docs/santosh_rules.md` | `16,299 B` | Legacy lane rule; `T3`–`T6` backend work moved to Satwik via `satwik_prompts.md`, while Santosh executed `F-P1`–`F-P5` in `frontend/**`. | **[PREVIOUS REPORT]** |
| `docs/satwik_prompts.md` | `17,356 B` | Active backend playbook (`100% backend/**`); stale status text still marks `S-P1`–`S-P5` as "Pushed on PR Branches" (already merged in PRs `#19`–`#23`) and lists `F24` under `S-P5` despite 0 B `audit_event.py`/`notification.py`. | **[REPO EVIDENCE]** |
| `docs/santosh_prompts.md` | `8,932 B` | Active frontend playbook (`100% frontend/**`, `F-P1`–`F-P5`). | **[REPO EVIDENCE]** |
| `docs/CURRENT_IMPLEMENTATION_AUDIT.md` | `15,681 B` | Stale prior audit pinned to `cd684d0` (pre-PRs `#11`–`#24`). | **[PREVIOUS REPORT]** |
| `docs/FEATURE_STATUS_MATRIX.md` | `13,239 B` | Stale prior 42-feature matrix pinned to `cd684d0`. | **[PREVIOUS REPORT]** |
| `docs/API_ALIGNMENT_AUDIT.md` | `10,403 B` | Stale prior alignment audit pinned to `cd684d0`. | **[PREVIOUS REPORT]** |
| `docs/PRODUCTION_READINESS_AUDIT.md` | `6,441 B` | Stale prior prod-readiness audit pinned to `cd684d0`. | **[PREVIOUS REPORT]** |
| `docs/AUDIT_EXECUTIVE_SUMMARY.md` | `9,160 B` | Stale prior executive summary pinned to `cd684d0`. | **[PREVIOUS REPORT]** |
| `docs/creative_development_phases.md` | **ABSENT** | Referenced in `ORIGINAL_REQUEST.md` & `docs/database.md` / `architecture.md`, does not exist in repo. | **[MISSING WORK]** |
| `docs/FEATURE_OWNERSHIP_AND_PARALLEL_IMPLEMENTATION_PLAN.md` | **ABSENT** | Referenced in `ORIGINAL_REQUEST.md`, does not exist in repo. | **[MISSING WORK]** |
| `docs/API contracts.md`, `securitypatches.md`, `operations_runbook.md`, `FEATURES_SOURCE_OF_TRUTH.md` | **ABSENT** | Referenced in `architecture.md` / `database.md`, absent from repo. | **[MISSING WORK]** |

### 2.3 Complete Folder Inventory Table (Purpose, Real vs Placeholder, Owner, Prod Relevance)

| Folder / Area | File Counts | Purpose | Real vs Placeholder | Owner | Production Relevance |
|---|---:|---|---|---|---|
| `.github/workflows/` | `2` real, `1` 0 B (`pull_request_template.md`) | CI pipelines for backend & frontend | **Real** (workflows); **Placeholder** (PR template) | Shared (Satwik BE CI / Santosh FE CI) | **High** — CI gate for PRs to `main` |
| `infra/` (`nginx/`, `systemd/`, `scripts/`) | `3` 0 B, `2` empty dirs | Production reverse proxy, systemd service, deploy & PG backup scripts | **100% Placeholder / Empty** | Satwik / Ops | **Critical** — blocks first production deploy |
| `docs/` | `16` files | PRDs, schema specs, coordination guide, playbooks, stale audits | **Real** (specs/playbooks; 5 prior audits stale at `cd684d0`) | Shared | **High** — governance & contract alignment |
| `frontend/public/` | `51` files (`117.96 MB`; `15` `.mp4` = `92.71 MB`) | Static brand logos, product/category/hero images, 15 videos | **Real** static assets (oversized `.mp4` assets) | Santosh | **High** — bandwidth/CDN hazard if served from origin |
| `frontend/src/store/`, `config/`, `data/`, `types/`, `lib/` | `20` real (`0` 0 B) | Demo store (`AppStoreContext`), config, seed data, TS types, API client/adapters | **Real** (split between demo store & API adapters; `engagement.ts` calls missing BE routes) | Santosh | **Critical** — `AppStoreContext` leaks demo state into API mode |
| `frontend/src/components/` | `37` real (`0` 0 B) | `Preloader`, `common/*`, `admin/*`, `storefront/*`, `ui/*` | **Real** UI components (several demo-only or missing a11y attributes) | Santosh | **Critical** — customer & admin UI |
| `frontend/src/pages/` | `28` real (`0` 0 B) | `NotFoundPage`, `15` store pages, `12` admin pages | **Real** pages (5 admin pages have Rules of Hooks violations; `AdminWallet`/`AdminReferrals` demo-only) | Santosh | **Critical** — primary application views |
| `backend/app/core/` | `6` real (`0` 0 B) | Settings, domain errors, logging, `request_id` context, PBKDF2/session security | **Real** (missing prod fail-closed checks, CSRF, rate limit) | Satwik | **Critical** |
| `backend/app/db/` | `3` real, `1` 0 B (`types.py`) | SQLAlchemy Base, naming convention, sync engine/session (`get_db`), readiness helper | **Real** (`types.py` placeholder; `check_database_readiness()` unused) | Satwik | **Critical** |
| `backend/app/api/` | `17` real, `5` 0 B endpoints | FastAPI dependencies, root/`v1` routers, 14 implemented endpoint modules | **Partial** (`14` real, `5` 0 B: `payments`, `serviceability`, `notifications`, `admin_delivery`, `admin_promotions`) | Satwik | **Critical** |
| `backend/app/schemas/` | `10` real, `6` 0 B | Pydantic v2 request/response DTOs | **Partial** (`6` 0 B: `delivery`, `notification`, `payment`, `promotion`, `review`, `wallet`) | Satwik | **Critical** |
| `backend/app/models/` | `20` real (incl. `__init__`), `12` 0 B | SQLAlchemy ORM models (21 tables migrated in S1–S5) | **Partial** (`12` 0 B unmigrated domain models) | Satwik | **Critical** |
| `backend/app/repositories/` | `6` real, `5` 0 B | Data-access queries (`addresses`, `carts`, `catalogue`, `customers`, `orders`, `reports`) | **Partial** (`5` 0 B: `delivery`, `inventory`, `payments`, `promotions`, `wallet`) | Satwik | **Critical** |
| `backend/app/services/` | `8` real, `10` 0 B | Business logic (`auth`, `cart`, `catalogue`, `checkout`, `inventory`, `orders`, `payments`, `profile`) | **Partial** (`10` 0 B: `delivery`, `invoices`, `notifications`, `pricing`, `promotions`, `referrals`, `reports`, `reviews`, `serviceability`, `wallet`) | Satwik | **Critical** |
| `backend/app/integrations/` | `3` 0 B (`media`, `otp`, `payments`) | External vendor adapter interfaces | **100% Placeholder (0 B)** | Satwik | **High** — blocks online payments, OTP, R2 media |
| `backend/app/utils/` | `3` 0 B (`money`, `pagination`, `time`) | Shared backend utilities | **100% Placeholder (0 B)** | Satwik | **Low/Medium** |
| `backend/app/workers/` | `3` 0 B (`exports`, `notifications`, `payment_reconciliation`) | Background jobs & scheduled sweeps | **100% Placeholder (0 B)** | Satwik | **High** — `expire_stale_reservations` has no caller |
| `backend/scripts/` | `2` 0 B (`create_owner.py`, `seed_demo_data.py`) | Owner bootstrap & dev seeding | **100% Placeholder (0 B)** | Satwik | **Critical** — no CLI/script exists to create initial admin user |
| `backend/migrations/` | `7` real (`0` 0 B) | Alembic env, template, and revisions `0001`–`0005` | **Real** | Satwik | **Critical** |
| `backend/tests/` | `15` real, `4` 0 B | Unit, contract, DB foundation, mocked integration, PG persistence & concurrency, migrations | **Partial** (`4` 0 B; `integration/test_*_api.py` monkeypatch services/repos) | Satwik | **Critical** |

---

## 3. Complete Frontend Audit (`D:\annapurna\frontend`)

### 3.1 Build, Tooling & App Entrypoint

- **[REPO EVIDENCE]** `frontend/package.json`: React `18.3.1`, React Router `6.28.0`, Vite `5.4.11`, TypeScript `5.6.3`, Tailwind CSS `3.4.15`, `@base-ui/react`, `framer-motion`, `gsap`, `recharts`, `react-hook-form`, `zod`, `lucide-react`, `canvas-confetti`, `embla-carousel-react`. Scripts: `dev`, `build` (`tsc && vite build`), `preview`. **[MISSING WORK]** Zero lint (`eslint`), format (`prettier`), unit test (`vitest`/`jest`), E2E (`playwright`/`cypress`), or accessibility (`axe-core`) scripts or dependencies.
- **[REPO EVIDENCE]** `frontend/vite.config.ts`: `@` -> `./src`, `cn` -> `./src/lib/utils`, manual rollup chunks (`vendor-react`, `vendor-charts`, `vendor-motion`), dev server port `5173`. `tsconfig.json` has `strict: true`, `noUnusedLocals: false`, `noUnusedParameters: false`.
- **[REPO EVIDENCE]** `frontend/index.html`: Loads external Google Fonts (`DM Sans`, `Fraunces`, `Noto Sans Devanagari`, `Tiro Devanagari Hindi`) over HTTPS (`fonts.googleapis.com` / `fonts.gstatic.com`), inline `#0B3D1A` body background style. `frontend/.env.example`: `VITE_DATA_MODE=demo`, `VITE_API_BASE_URL=http://localhost:8000/api/v1`.
- **[REPO EVIDENCE]** `frontend/src/App.tsx`: Mounts `Preloader` (2,000–3,500 ms splash on every load), wraps all routes in `<AppStoreProvider>` + `<ToastProvider>` + `<Suspense>` with lazy-loaded pages: `15` storefront routes under `<StorefrontLayout />` (`/`, `/shop`, `/category/:slug`, `/product/:productId`, `/cart`, `/checkout`, `/order-success/:orderId`, `/account`, `/login`, `/register`, `/orders`, `/orders/:orderId`, `/wallet`, `/referrals`, `/profile`, plus `*` -> `<NotFoundPage />`), `/admin/login`, and `11` admin routes under `<AdminLayout />` (`/admin`, `/admin/products`, `/admin/products/new`, `/admin/products/:productId/edit`, `/admin/orders`, `/admin/orders/:orderId`, `/admin/inventory`, `/admin/customers`, `/admin/wallet`, `/admin/referrals`, `/admin/analytics`).
- **[REPO EVIDENCE]** `frontend/public/`: `51` files totaling **`117.96 MB`**, including `15` `.mp4` files under `public/videos/` totaling **`92.71 MB`**.

### 3.2 Store, Config, Seed Data, Types & Utilities

- **[REPO EVIDENCE]** `frontend/src/store/AppStoreContext.tsx` (`918` lines): Persists entire state to `localStorage` key `'ANNAPURNA_STORE_V1'`. **`getInitialState()` sets `isAdminLoggedIn: true` by default** (line `122` & `145`) and pre-seeds 2 cart items (`prod-apple`, `prod-tomato`), `'ANNA10'` coupon, `'cust-demo'`, orders, wallet transactions, and referrals. Because `<AppStoreProvider>` is unconditionally mounted in `App.tsx:63`, demo state exists in memory/localStorage even when `VITE_DATA_MODE=api`.
- **[REPO EVIDENCE]** `frontend/src/config/brandClaims.ts`: All 4 claims (`ozone-wash`, `nitrate-tested`, `direct-farm`, `eco-packaging`) have `approved: false` and explicit `"Placeholder copy"` / `TODO` notes, yet storefront copy (`HeroSection`, `CategorySpotlightSection`, `ProcessTimelineSection`, `ProductDetailPage`) displays these claims directly as live marketing copy. **[UNRESOLVED DECISION]**
- **[REPO EVIDENCE]** `frontend/src/config/business.ts`: Contains placeholder `fssaiNumber: '10023000000000 (Demo Placeholder)'`, `supportEmail: 'care@annapurnafarmfresh.demo'`, `supportPhone: '+91 98765 43210 (Demo Helpline)'`, demo social URLs, and unverified metrics (`15,400+` households, `420+ Acres`, `99.4%`). **[UNRESOLVED DECISION]**
- **[REPO EVIDENCE]** `frontend/src/config/pricing.ts`: Demo-only client pricing (`deliveryFee: 40`, `freeDeliveryThreshold: 499`, `sampleCoupons: [ANNA10, ORGANIC20]`, `referralRewardAmount: 100`, `referredRewardAmount: 50`, `defaultPincodeList`).
- **[REPO EVIDENCE]** `frontend/src/lib/images.ts`: **Bug in `getProductImageUrl` & `getCategoryImageUrl` (lines `36`–`56`)**: checks only `data:`, `http`, `blob:` prefixes before falling back to `defaultProductImages[productId]` / `defaultCategoryImages[slug]`. Consequently, relative local paths like `'/images/products/apple.jpg'` stored in PostgreSQL or `seedData.ts` are **overridden by hardcoded Unsplash URLs** whenever `productId` or `slug` matches the map (or falls back to a generic Unsplash photo).
- **[REPO EVIDENCE]** `frontend/src/types/index.ts` & `frontend/src/data/seedData.ts`: Demo types use camelCase and integer/float rupees (`price: number`), demo Title Case `OrderStatus` (`'Pending' | 'Confirmed' | 'Processing' | 'Out for Delivery' | 'Delivered' | 'Cancelled'`), and demo `PaymentStatus` (`'Paid (simulated)' | 'Pending (COD)' | 'Failed' | 'Refunded'`).

### 3.3 Complete Audit of All 12 `src/lib/api/` Modules

| File | Responsibility | Verified State & Defects (`[REPO EVIDENCE]`) |
|---|---|---|
| `config.ts` | `DATA_MODE` (`'api'` or `'demo'`), `API_BASE_URL`, `isDemoMode()` | Defaults safely to `'demo'` unless `VITE_DATA_MODE === 'api'`. |
| `client.ts` | `apiRequest`, `apiClient` (`get`, `post`, `put`, `patch`, `delete`, `getHealth`), `ApiClientError`, `assertApiMode` | Sets `credentials: 'include'` (lines `49`, `96`), `Content-Type: application/json`, parses `{ error: { code, message, fields, request_id } }`. **Gaps:** No request timeout (`AbortController`), no `X-Request-Id` header generation, `exportOrdersCsvUrl()` bypasses `apiClient`. |
| `types.ts` | Shared DTOs (`Money`, `PaginatedList<T>`, `ApiError*`, `HealthResponse`, `Catalogue*`) | `PaginatedList<T>` omits optional `total_count?: number \| null`; `CatalogueProductVariant.sku` is `sku?: string` (missing `\| null`); `CatalogueProduct.media_video_url` is optional nullable. |
| `demoAdapter.ts` | Demo-mode catalogue & health adapter reading `ANNAPURNA_STORE_V1` | Maps `p.id` to both `product.id` and `variants[0].id`, multiplies `p.price * 100` for `amount_minor`. |
| `index.ts` | Barrel re-exports + legacy `dataClient` | **Defect:** Re-exports `adminApi`, `addressesApi`, `authApi`, `catalogueApi`, `ordersApi`, `useCatalogueData`, **but omits `engagementApi`**. Also retains duplicate `dataClient` overlapping `catalogueApi`. |
| `useCatalogueData.ts` | React hook fetching `getCategories()` + `getProducts(params)` | Works in both modes; lacks `refetch` on focus and has no category-by-slug resolution. |
| `catalogue.ts` | `getCategories`, `getProducts`, `getProductById`, `createAdminProduct`, `updateAdminProduct` | In demo mode `getProducts` ignores `params.sort` and `params.cursor`. `AdminProductPayload` is single-variant flat schema without `stock` or `compare_at_price`. |
| `auth.ts` | `register`, `login`, `logout`, `getMe`, `updateMe`, `requestDeletion` | Aligned with BE routes. **Gap:** `requestDeletion()` is **never called anywhere in UI** (`AccountPage`/`ProfilePage` have no delete-account button). |
| `addresses.ts` | `list`, `create`, `update`, `remove` | Aligned with `/api/v1/addresses`. |
| `orders.ts` | `checkServiceability`, `getCart`, `upsertCartItem`, `removeCartItem`, `getCheckoutQuote`, `createOrder`, `getOrders`, `getOrderById`, `cancelOrder` | **Gaps:** (1) `checkServiceability` calls `POST /serviceability/check` (0 B on BE, uncalled by FE UI); (2) `QuoteRequest` / `CreateOrderRequest` declare `slot_id`, `coupon_code`, `wallet_amount_minor` ignored by BE; (3) `CreateOrderRequest` omits `quote_id`; (4) `CartResponse` lacks product name/unit/image; (5) `OrderDetail.payment_action` typed `Record<string, unknown>` without `\| null`. |
| `admin.ts` | `getOrders`, `getOrderById`, `updateOrderStatus`, `captureCodPayment`, `getInventory`, `adjustInventory`, `getCustomers`, `getSummary`, `exportOrdersCsvUrl` | **Gaps:** `captureCodPayment` sends no `{ reason }` body; `getCustomers` takes no `cursor`/`limit` params; `AdminCustomerSummary.email` & `AdminInventoryItem.sku` omit `\| null`. |
| `engagement.ts` | `getWallet`, `getWalletTransactions`, `getReferrals`, `getProductReviews`, `createProductReview`, `submitContactRequest` | **[MISSING WORK]** Calls **6 backend endpoints that do not exist** (`/wallet`, `/wallet/transactions`, `/referrals`, `/products/{id}/reviews` GET & POST, `/contact-requests` — all 404 in API mode). Omitted from `api/index.ts`. |

### 3.4 Complete Audit of All 37 `src/components/` Files

- **Splash & Common (`4` files):**
  - `Preloader.tsx`: Animated SVG splash (`MIN_MS = 2000`, `MAX_MS = 3500`), respects `prefers-reduced-motion`. Locks `body.overflow = "hidden"` for >= 2s on initial mount.
  - `common/DemoGuideModal.tsx`: Listens on `window` for `'annapurna:open-demo-guide'` (line `26`).
  - `common/PageTransition.tsx`: Framer-motion route wrapper.
  - `common/TopProgressBar.tsx`: Visual route-change bar.
- **Admin Components (`5` files):**
  - `admin/AdminLayout.tsx`: In demo mode gates on `isAdminLoggedIn` (default `true`!). In API mode verifies `authApi.getMe()` (`me.role === 'admin'`). Footer still hardcodes `"In-Browser State Synchronizer"` (line `173`) even in API mode.
  - `admin/AdminSidebar.tsx`: **Split-brain defect (line `23`)** — reads `lowStockProducts` & `pendingOrdersCount` from `useAppStore()` (demo data) in **both** demo and API modes, showing wrong sidebar badges in API mode.
  - `admin/AdminTopbar.tsx`: **3 defects:** (1) **`handleLogout` (lines `82`–`86`) only dispatches demo `SET_ADMIN_AUTH: false` and never calls `authApi.logout()` in API mode**, leaving the `affo_session` HttpOnly cookie alive; (2) **`handleOpenDemoGuide` (line `73`) dispatches `'open-demo-guide'` instead of `'annapurna:open-demo-guide'`** (broken button in DemoGuideModal integration); (3) Quick search (`products`/`orders`), notifications (`lowStockProducts`/`pendingOrdersCount`), and profile email (`owner@annapurna.demo`) all read demo `AppStoreContext` in API mode.
  - `admin/BulkActionToolbar.tsx`: Demo-only client bulk price/stock/category/delete/undo modal; never wired to any API endpoint.
  - `admin/ProductForm.tsx`: **4 defects in API mode:** (1) `categories` comes from `useAppStore()` (line `52`) with demo string IDs like `'cat-fruits'`, causing **HTTP 422 `Must be a valid UUID.`** on `POST /admin/products` / `PATCH /admin/products/{id}`; (2) `handleImageFileChange` (line `84`) assigns `URL.createObjectURL(file)` (`blob:...`) and submits it as `image_url` to backend; (3) Form edits `stockQuantity` and `compareAtPrice`, which are silently dropped in API submission (`lines 92–100`); (4) `initialProduct?.image || '/images/products/apple.jpg'` sends fallback local path even if image unchanged.
- **Storefront Components (`12` files):**
  - `storefront/StorefrontLayout.tsx`: Shell with `TopProgressBar`, `StoreHeader`, `<Outlet />`, `StoreFooter`, `HelpDrawer`, `DemoGuideModal`, `MobileBottomTabBar`.
  - `storefront/StoreHeader.tsx`: **Split-brain defects:** Reads `cartCount`, `cartTotal`, `currentCustomer`, `products` exclusively from `useAppStore()` (line `26`), so in API mode the header cart badge, dropdown customer name/wallet, and quick search reflect demo seed data! Pincode modal (lines `86`–`92`) updates local React state only and **never calls `ordersApi.checkServiceability()`**.
  - `storefront/MobileBottomTabBar.tsx`: Reads `cartCount` from `useAppStore()` (demo only). Has `aria-label="Mobile navigation"` (line `20`, fixed in PR `#3`/`#11`).
  - `storefront/CartDrawer.tsx`: Dual-mode (`demo` vs `api`). **API mode defect (lines `133`–`142`):** Renders raw `item.variant_id` UUID string and unit price only — **no product name, unit label, image, or line total**. Also catches 401 silently on qty change without showing error toast for non-401 failures (lines `84`–`89`).
  - `storefront/ProductCard.tsx`: Dual-mode (`demo` vs `api`). Single-variant API quick-add calls `ordersApi.upsertCartItem(singleVariantId, 1)`, multi-variant routes to `/product/:id`. Uses clickable `<div onClick={handleCardClick}>` without button semantics (`a11y` keyboard issue).
  - `storefront/HelpDrawer.tsx`: Contact form in API mode calls `engagementApi.submitContactRequest` (`POST /contact-requests`, **404 on backend**). Displays placeholder phone/email from `businessInfo`.
  - `storefront/HeroSection.tsx`: Autoplays `/videos/hero-farm-bg.mp4` + `/videos/mixkit-crops-watering.mp4` (and poster `/images/hero/farm-sunrise-hero.jpg`). Video modal uses local video assets.
  - `storefront/CategorySpotlightSection.tsx`: Hardcoded `CATEGORIES_DATA` with hardcoded `brandClaims`-style highlights and `/category/...` links.
  - `storefront/HarvestBeltSection.tsx`: Hardcoded `HARVEST_DISHES` with demo `prod-*` IDs and Unsplash URLs; **in API mode `handleOrder` calls `useAppStore().addToCart` (demo store!) instead of `ordersApi.upsertCartItem`**.
  - `storefront/SeasonalRecipesSection.tsx`: Hardcoded `SEASONAL_RECIPES` with demo `prod-*` IDs; **in API mode `handleAddRecipeBundle` calls `useAppStore().addToCart` (demo store!)**.
  - `storefront/ProcessTimelineSection.tsx`: Hardcoded 4-step process referencing unapproved claims (`"Batch Quality & Ozone Wash"`).
  - `storefront/StoreFooter.tsx`: Renders placeholder `businessInfo` (demo FSSAI, demo helpline, demo hubs).
- **UI Primitives (`16` files in `src/components/ui/`):**
  - `Button.tsx`, `ConfirmDialog.tsx`, `EmptyState.tsx`, `ErrorState.tsx`, `Input.tsx`, `Marquee.tsx`, `QuantityStepper.tsx`, `Skeleton.tsx`, `StatusBadge.tsx`, `Toast.tsx`, `dish-orbit-carousel.tsx`, `shadcn-studio-hero-section-41.tsx`, `sushi-conveyor-menu.tsx`. (Note: `LoadingSkeleton.tsx` reported in prior audit does **not** exist in `a02a522`.)
  - **`Modal.tsx` (`95` lines) & `Drawer.tsx` (`113` lines):** Neither renders `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, nor implements keyboard focus trapping / focus restoration on close.
  - **`Select.tsx` (`58` lines):** Declares `options: SelectOption[]` in `SelectProps` (line `14`) and destructures `options` (line `18`), **but never renders `<option>` elements inside `<select {...props} />` (lines `33`–`43`)**! (Unusable as-written if `options` prop is passed.)
  - **`StatusBadge.tsx`:** Maps Title Case demo statuses (`'Pending'`, `'Out for Delivery'`, etc.) rather than backend snake_case statuses (`pending_payment`, `out_for_delivery`, `cod_pending`).

### 3.5 Complete Audit of All 28 `src/pages/` Files & Cross-Cutting UI Defects

| Page File (`src/pages/`) | Data Source (Demo vs API) | API Methods Called | Critical Bugs / Gaps (`[REPO EVIDENCE]`) |
|---|---|---|---|
| `NotFoundPage.tsx` | Static | None | Functional 404 screen. |
| `store/HomePage.tsx` | `useCatalogueData()` + static sections | `getCategories`, `getProducts` | `HarvestBeltSection` & `SeasonalRecipesSection` bypass API cart; `"Offers"` tab filter checks `compareAtPrice` which is always `undefined` in API DTO. |
| `store/ShopPage.tsx` | `useCatalogueData()` | `getCategories`, `getProducts` | Client-side filtering/sorting over first page only (`limit` default 20); ignores `nextCursor` pagination; `onOffer`/`maxPrice` filters fail or drop multi-variant products (`price === undefined`). |
| `store/CategoryPage.tsx` | `useCatalogueData()` | `getCategories`, `getProducts` | **Loading Race Bug:** Checks `if (!category)` (lines `202`–`213`) **before** `if (catalogueLoading)` (line `419`), flashing `"Category not found"` while `/categories` is still loading in API mode! Also lacks pagination (`nextCursor`). |
| `store/ProductDetailPage.tsx` | `catalogueApi.getProductById` | `getProductById`, `upsertCartItem` | **3 defects:** (1) `galleryImages` (lines `152`–`156`) duplicates `images[0]` 3 times and ignores `apiProduct.images[1..]` and `media_video_url`; (2) Reviews tab (lines `528`–`538`) hardcodes a fake 5-star review instead of calling `engagementApi`; (3) Related products empty in API mode (`relatedProducts = []`). |
| `store/CartPage.tsx` | Dual (`AppStoreContext` vs `ordersApi`) | `getCart`, `upsertCartItem`, `removeCartItem` | In API mode renders raw `item.variant_id` UUID without product name/image/unit/line-total, no clear-cart, no coupon/shipping summary. |
| `store/CheckoutPage.tsx` | Dual (`AppStoreContext` vs `addresses` + `ordersApi`) | `GET /addresses`, `getCheckoutQuote`, `createOrder` | **4 defects:** (1) Hardcodes `payment_method: 'cod'` (line `239`) — no UPI/Card/Wallet UI in API mode; (2) Drops `apiQuote.quote_id`, `slot_id`, `coupon_code`, `wallet_amount_minor` when calling `createOrder`; (3) **Rotates `idempotencyKey` inside `catch` block (lines `250`–`254`)**, defeating retry idempotency on transient network/5xx errors; (4) No inline add-address flow in API mode (redirects to `/profile`). |
| `store/OrderSuccessPage.tsx` | Dual | `getOrderById` | Works for COD in API mode; omits address snapshot & delivery slot. |
| `store/LoginPage.tsx` | `authApi.login` | `POST /auth/login` | Functional in API mode. |
| `store/RegisterPage.tsx` | `authApi.register` | `POST /auth/register` | Client validates `^[0-9]{10}$` phone; BE allows 6–20 chars. |
| `store/OrdersPage.tsx` | Dual | `getOrders(cursor)` | API mode omits status filter tabs & search present in demo mode; renders raw snake_case `ord.status` instead of `StatusBadge`. |
| `store/OrderDetailPage.tsx` | Dual | `getOrderById`, `cancelOrder` | API mode omits `address_snapshot`, delivery slot, invoice/reorder actions, and uses raw badges. |
| `store/AccountPage.tsx` | Dual (`authApi.getMe` + **demo leak**) | `getMe`, `logout` | **Split-brain leak (lines `103`–`128`, `209`–`211`):** In API mode still renders `currentCustomer.walletBalance`, `currentCustomer.referralCode`, `currentCustomer.addresses.length`, and `customerOrders.length` (`0`) from `AppStoreContext`! Never calls `authApi.requestDeletion()`. |
| `store/ProfilePage.tsx` | Dual | `getMe`, `updateMe`, `addressesApi.*` | **Demo leak (lines `175`–`177`):** `handleOpenAddAddress` prefills new address form with `currentCustomer.name`/`mobile` from demo store in API mode. Also no UI trigger for `authApi.requestDeletion()`. |
| `store/WalletPage.tsx` | Dual | `engagementApi.getWallet`, `getWalletTransactions` | **Broken in API mode:** Both `/wallet` and `/wallet/transactions` return **404** (unimplemented on BE). |
| `store/ReferralsPage.tsx` | Dual | `engagementApi.getReferrals` | **Broken in API mode:** `GET /referrals` returns **404** (unimplemented on BE). |
| `admin/AdminLoginPage.tsx` | Dual | `authApi.login`, `logout` | Verifies `user.role === 'admin'`; forces logout if non-admin logs in. |
| `admin/AdminDashboardPage.tsx` | Dual | `adminApi.getSummary` | API mode shows 4 KPI cards only; charts/recent orders/low-stock list omitted in API branch. |
| `admin/AdminProductsPage.tsx` | Dual (`useCatalogueData`) | `getCategories`, `getProducts` | **React Rules of Hooks violation:** Early `return` in `if (!demoMode)` (lines `39`–`68`) BEFORE `useState`/`useMemo` (lines `70`–`119`). Also omits search/filters/bulk edit/pagination in API mode and cannot see `draft`/`archived` products! |
| `admin/AdminProductNewPage.tsx` | Wrapper | `ProductForm` | Inherits all `ProductForm` API-mode bugs (demo category IDs, `blob:` URL, dropped stock/compareAtPrice). |
| `admin/AdminProductEditPage.tsx` | Dual | `catalogueApi.getProductById`, `updateAdminProduct` | **2 defects:** Calls public `getProductById` (draft/inactive products return 404); hardcodes `stockQuantity: 0, isActive: true` (lines `43`–`44`) instead of actual status/stock! |
| `admin/AdminOrdersPage.tsx` | Dual | `adminApi.getOrders` | **React Rules of Hooks violation:** Early `return` in `if (!demoMode)` (lines `51`–`91`) BEFORE `useState`/`useMemo` (lines `93`–`121`). Also omits status filter tabs & search in API mode. |
| `admin/AdminOrderDetailPage.tsx` | Dual | `adminApi.getOrderById`, `updateOrderStatus`, `captureCodPayment` | **Bugs:** `API_NEXT_STATUS` advances `pending_payment -> confirmed` directly via admin status transition (bypassing payment); lacks cancel button & reason input in API mode; omits address/customer metadata. |
| `admin/AdminInventoryPage.tsx` | Dual | `adminApi.getInventory`, `adjustInventory` | **React Rules of Hooks violation:** Early `return` in `if (!demoMode)` (lines `78`–`119`) BEFORE `useState`/`useMemo` (lines `121`–`151`). No search/filter in API mode. |
| `admin/AdminCustomersPage.tsx` | Dual | `adminApi.getCustomers` | **React Rules of Hooks violation:** Early `return` in `if (!demoMode)` (lines `43`–`62`) BEFORE `useState`/`useMemo` (lines `64`–`89`). No pagination (`next_cursor` ignored) or detail drawer in API mode. |
| `admin/AdminWalletPage.tsx` | **Demo-only** | None | Reads/mutates `AppStoreContext` exclusively; non-functional in API mode. |
| `admin/AdminReferralsPage.tsx` | **Demo-only** | None | Reads `AppStoreContext` exclusively; non-functional in API mode. |
| `admin/AdminAnalyticsPage.tsx` | Dual | `adminApi.getSummary`, `exportOrdersCsvUrl` | **React Rules of Hooks violation:** Early `return` in `if (!demoMode)` (lines `59`–`90`) BEFORE `useState`/`useMemo` (lines `92`–`150`). Charts/date-range omitted in API mode. |

- **Cross-Cutting Frontend Coverage Check:**
  - **Bulk Upload:** **[MISSING WORK]** No CSV/bulk product upload UI or API exists anywhere in `frontend/`.
  - **Bulk Edit:** `BulkActionToolbar.tsx` exists in demo mode only (`AdminProductsPage` API branch omits it entirely; no backend bulk endpoint).
  - **Payment UI:** Demo mode simulates UPI/Card/Wallet/COD; API mode (`CheckoutPage.tsx:239`) hardcodes `payment_method: 'cod'` with no gateway UI.
  - **Notifications:** `AdminTopbar` shows demo-store alerts only; no customer notification bell, inbox, or preferences UI exists.
  - **Tests:** **[MISSING WORK]** `0` unit, component, E2E, or automated accessibility test files exist in `frontend/`.

---

## 4. Complete Backend Audit (`D:\annapurna\backend`)

- **[CONFIRMED FACT]** `D:\annapurna\backend` contains **`153` files** (excluding `backend/.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`): **`99` non-zero files** and **`54` zero-byte (0 B) placeholder files**.

### 4.1 Config, Entrypoint, Core, DB & Scripts

- **[REPO EVIDENCE]** `backend/pyproject.toml`: `requires-python >= 3.12`; runtime deps: `alembic>=1.19.0`, `fastapi>=0.141.0`, `psycopg[binary]>=3.3.0`, `pydantic-settings>=2.0.0`, `sqlalchemy>=2.0.0`, `uvicorn>=0.30.0`; dev deps: `httpx>=0.27.0`, `pytest>=9.0.0`, `ruff>=0.8.0`. Missing production ASGI process manager (`gunicorn`) and `mypy`/`bandit`/`pip-audit`.
- **[REPO EVIDENCE]** `backend/scripts/create_owner.py` (`0 B`) & `backend/scripts/seed_demo_data.py` (`0 B`): **[MISSING WORK]** No script or CLI exists to bootstrap the first `role="admin"` user or seed initial categories/products!
- **[REPO EVIDENCE]** `backend/app/core/config.py`: `Settings` (`BaseSettings`) loads `.env` with defaults `app_env="development"`, `log_level="INFO"`, `cors_origins=["http://localhost:5173", "http://127.0.0.1:5173"]`, `session_cookie_name="affo_session"`, `session_ttl_days=14`, `db_pool_size=5`, `db_max_overflow=10`, `db_pool_timeout=30`, `inventory_reservation_ttl_minutes=15`, `checkout_quote_ttl_minutes=10`, `idempotency_ttl_hours=24`. **No fail-closed startup checks** for `app_env == "production"` (localhost CORS defaults remain active if unconfigured; `/docs` & `/openapi.json` remain exposed).
- **[REPO EVIDENCE]** `backend/app/core/security.py`: Implements `PBKDF2-HMAC-SHA256` with `600_000` iterations + 16-byte random salt (`hash_password`, `verify_password` using `hmac.compare_digest`), and `secrets.token_urlsafe(32)` + SHA-256 `hash_session_token` for opaque session tokens. *(Note: `database.md` & `satwik_prompts.md` cite Argon2id/Argon2 as preferred; code uses PBKDF2-SHA256).*
- **[REPO EVIDENCE]** `backend/app/core/logging.py` & `request_context.py`: `ContextVar` `request_id` + `RequestIdFilter` injecting `[request_id=%(request_id)s]` into plain-text `StreamHandler`. No structured JSON formatter, no automated PII/token redaction filter.
- **[REPO EVIDENCE]** `backend/app/db/base.py` & `session.py`: Sync `create_engine` (`pool_pre_ping=True`), `get_db()` yields `Session` with `rollback()` on exception and `close()` in `finally`. **`check_database_readiness()` exists in `session.py:64-69` but is NEVER called by `/health` or any runtime route.** `backend/app/db/types.py` is **`0 B`**.
- **[REPO EVIDENCE]** `backend/app/main.py` (`109` lines):
  - Configures `CORSMiddleware` with `allow_origins=settings.cors_origins`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`.
  - Attaches `X-Request-Id` middleware (`attach_request_id`).
  - Registers exception handlers ONLY for `DomainError` and `RequestValidationError`.
  - **Missing handlers & middleware:** No handler for `StarletteHTTPException` (so `404` on unknown routes and `405` return FastAPI's raw `{"detail": ...}` instead of `{error: ...}`), no handler for `sqlalchemy.exc.IntegrityError` or generic `Exception` (so unhandled DB/server exceptions leak raw 500s without the `{error: ...}` JSON envelope), no CSRF protection, no rate limiting, no security headers, no request body size limits.

### 4.2 Complete Backend Router & Endpoint Inventory (14 Implemented / 5 Zero-Byte)

`app/api/router.py` mounts `health.router` at `/` and `api_v1_router` at `/api/v1`. `app/api/v1/router.py` mounts 14 endpoint modules (`33` unique handler functions across `34` registered HTTP route paths because `health.router` is included both at `/` and `/api/v1`):

| Module (`app/api/v1/endpoints/`) | Status | Registered Routes (Method & Path) | Auth Dependency | Notable Findings (`[REPO EVIDENCE]`) |
|---|---|---|---|---|
| `health.py` | **Real** | `GET /health`, `GET /api/v1/health` | None | Static `{"status": "ok", "mode": "api"}`; does **not** call `check_database_readiness()`. |
| `categories.py` | **Real** | `GET /api/v1/categories` | None | Returns active categories in `PaginatedList` (`next_cursor=None`). |
| `products.py` | **Real** | `GET /api/v1/products`, `GET /api/v1/products/{product_id}` | None | Search `q` uses unescaped `ilike(f"%{q}%")`; `available_only`, `sort`, offset-encoded `cursor`, `limit (1..100)`. |
| `auth.py` | **Real** | `POST /api/v1/auth/register` (201), `POST /api/v1/auth/login` (200), `POST /api/v1/auth/logout` (204) | Cookie on logout | Sets `affo_session` `HttpOnly`, `samesite="lax"`, `secure=(app_env=="production")`. **`logout` calls `delete_cookie(key, path="/", samesite="lax")` without `secure`/`httponly`**, and **`register` strips whitespace then checks blank, but allows whitespace-only password or unvalidated phone format**. |
| `profile.py` | **Real** | `GET /api/v1/me`, `PATCH /api/v1/me`, `POST /api/v1/me/deletion-requests` | `get_current_user` | `UpdateProfileRequest` lacks `extra="forbid"` (extra fields like `role` silently ignored, not rejected per coordination guide §6.4). |
| `addresses.py` | **Real** | `GET /api/v1/addresses`, `POST /api/v1/addresses` (201), `PATCH /api/v1/addresses/{address_id}`, `DELETE /api/v1/addresses/{address_id}` (204) | `get_current_user` | **Unhandled 500 `IntegrityError` bugs:** (1) Whitespace-only `recipient_name`/`phone`/`line1`/`locality`/`city` passes `min_length=1`, fails PG `~ '\S'` check -> 500; (2) Concurrent `is_default=True` violates partial unique index -> 500; (3) Deleting an address referenced by `checkout_quotes` (`ON DELETE RESTRICT`) -> unhandled 500 `IntegrityError`! |
| `cart.py` | **Real** | `GET /api/v1/cart`, `PUT /api/v1/cart/items/{variant_id}`, `DELETE /api/v1/cart/items/{variant_id}` (204) | `get_current_user` | `CartItemUpsertRequest.quantity` allows `le=100` (doc says `<=99`); 50-item cart limit unenforced; `carts_repo.get_or_create_cart` has SELECT-then-INSERT race condition -> 500 `UniqueViolation`. |
| `checkout.py` | **Real** | `POST /api/v1/checkout/quote` | `get_current_user` | Drops `payload.slot_id`, `payload.coupon_code`, `payload.wallet_amount_minor` before calling `create_checkout_quote`. |
| `orders.py` | **Real** | `POST /api/v1/orders` (**200**), `GET /api/v1/orders`, `GET /api/v1/orders/{order_id}`, `POST /api/v1/orders/{order_id}/cancel` | `get_current_user` | **`POST /orders` returns HTTP 200 instead of 201** (even though `checkout.py:600` records `response_status=201` in `IdempotencyRecord`!). Drops `slot_id`, `coupon_code`, `wallet_amount_minor`; `compute_request_hash` omits them too. |
| `admin_products.py` | **Real** | `POST /api/v1/admin/products` (201), `PATCH /api/v1/admin/products/{product_id}` | `require_admin` | **Unhandled 500 `IntegrityError` bugs:** Whitespace-only `unit` or duplicate `unit` on `PATCH` hits DB constraint (`ck_product_variants_unit_non_empty` / `uq_product_variants_product_id_unit`) -> 500; `PATCH` with whitespace-only `name` fails `ck_products_name_non_empty` -> 500. |
| `admin_inventory.py` | **Real** | `GET /api/v1/admin/inventory`, `POST /api/v1/admin/inventory/adjustments` | `require_admin` | `GET /admin/inventory` is **unpaginated** (returns full `list[AdminInventoryItem]`). |
| `admin_orders.py` | **Real** | `GET /api/v1/admin/orders`, `GET /api/v1/admin/orders/{order_id}`, `PATCH /api/v1/admin/orders/{order_id}/status`, `POST /api/v1/admin/orders/{order_id}/cod-capture` | `require_admin` | Calls `services/orders.py` & `services/payments.py`. `pending_payment -> confirmed` allowed by admin without payment capture! |
| `admin_customers.py` | **Real** | `GET /api/v1/admin/customers` | `require_admin` | Cursor-paginated (`limit` 1..100, default 50). |
| `admin_reports.py` | **Real** | `GET /api/v1/admin/reports/summary`, `GET /api/v1/admin/reports/orders.csv` | `require_admin` | `total_revenue` includes `pending_payment` & `cod_pending` orders (`Order.status.notin_(("cancelled", "failed"))`); `orders.csv` loads all rows into `StringIO` (unbounded memory) with no CSV formula-injection escaping (`=`, `+`, `-`, `@`). |
| `payments.py` | **0 B** | *(not mounted)* | — | **[MISSING WORK]** `services/payments.py:process_payment_webhook` has no HTTP route! |
| `serviceability.py` | **0 B** | *(not mounted)* | — | **[MISSING WORK]** FE `ordersApi.checkServiceability` gets 404. |
| `notifications.py` | **0 B** | *(not mounted)* | — | **[MISSING WORK]** |
| `admin_delivery.py` | **0 B** | *(not mounted)* | — | **[MISSING WORK]** |
| `admin_promotions.py` | **0 B** | *(not mounted)* | — | **[MISSING WORK]** |

### 4.3 Schemas, Repositories, Services, Integrations, Workers & Tests

- **Schemas (`backend/app/schemas/`, `10` real / `6` zero-byte):**
  - Real: `common.py`, `auth.py`, `profile.py`, `address.py`, `catalogue.py`, `cart.py`, `checkout.py`, `order.py`, `inventory.py`, `admin.py`.
  - Zero-byte (`0 B`): `delivery.py`, `notification.py`, `payment.py`, `promotion.py`, `review.py`, `wallet.py`.
- **Repositories (`backend/app/repositories/`, `6` real / `5` zero-byte):**
  - Real: `addresses.py`, `carts.py` (`get_or_create_cart` SELECT-then-INSERT race), `catalogue.py` (unescaped `ilike`), `customers.py`, `orders.py`, `reports.py` (revenue includes unpaid orders; CSV unbuffered).
  - Zero-byte (`0 B`): `delivery.py`, `inventory.py`, `payments.py`, `promotions.py`, `wallet.py`.
- **Services (`backend/app/services/`, `8` real / `10` zero-byte):**
  - Real: `auth.py`, `profile.py`, `catalogue.py`, `cart.py`, `inventory.py`, `checkout.py`, `orders.py`, `payments.py`.
  - Key Service Flaws Verified:
    1. `checkout.py`: `create_order_from_cart` accepts any non-empty `payment_method` up to 32 chars (line `333`); non-`"cod"` orders stay in `pending_payment` forever with locked `reserved` stock because no gateway/webhook endpoint exists. Discount, delivery fee, tax, and wallet applied are hardcoded `0`. `quote_id` is checked for ownership/expiry only — quote items/totals are not reconciled against cart drift!
    2. `orders.py`: `ALLOWED_ORDER_TRANSITIONS["pending_payment"]` permits direct transition to `"confirmed"` without verifying payment capture; transitioning `"pending_payment" -> "failed"` releases reservations **but leaves `order.payment_status == "pending"`** (whereas `expire_stale_reservations` sets `payment_status = "failed"`). `expire_stale_reservations` has **zero production callers** (no worker/cron).
    3. `payments.py`: `process_payment_webhook` implements atomic `PaymentEvent` deduplication, amount/currency matching, and reservation capture, but is **unwired** (no HTTP endpoint or signature verifier).
  - Zero-byte (`0 B`): `delivery.py`, `invoices.py`, `notifications.py`, `pricing.py`, `promotions.py`, `referrals.py`, `reports.py`, `reviews.py`, `serviceability.py`, `wallet.py`.
- **Integrations, Utils & Workers (`9` files, 100% zero-byte `0 B`):**
  - `integrations/{media,otp,payments}/base.py` (`0 B`), `utils/{money,pagination,time}.py` (`0 B`), `workers/{exports,notifications,payment_reconciliation}.py` (`0 B`).
- **Backend Tests (`15` non-zero files, `4` zero-byte files; `119` passed in `GATE_RESULT.md`):**
  - Unit: `tests/unit/test_order_transitions.py` (**19 passed**); `test_inventory_rules.py` (**0 B**), `test_pricing.py` (**0 B**).
  - Contract & DB Foundation: `tests/contract/test_api_fixtures.py` (**3 passed**), `tests/db/test_db_foundation.py` (**6 passed**).
  - API Integration (`tests/integration/`): `test_auth_api.py` (**3 passed**), `test_catalogue_api.py` (**3 passed**), `test_checkout_api.py` (**2 passed**), `test_admin_api.py` (**2 passed**). **Critical Caveat:** All 4 non-empty integration files monkeypatch repository/service functions with dummy/fake sessions — **zero live-DB HTTP E2E tests exist**. `test_payment_webhooks.py` (**0 B**) and `tests/conftest.py` (**0 B**) are empty.
  - PostgreSQL Persistence (live isolated PG DB): `test_catalogue_persistence.py` (**23**), `test_identity_persistence.py` (**24**), `test_cart_inventory_persistence.py` (**9**), `test_orders_payments_persistence.py` (**6**) = **62 passed**.
  - PostgreSQL Concurrency (live isolated PG DB): `test_inventory_concurrency.py` (**4**), `test_orders_payments_concurrency.py` (**10**) = **14 passed** (twice consecutively).
  - Migrations: `test_migrations.py` (**5 passed**, full `upgrade`/`downgrade` + schema parity check against isolated PG DB).

---

## 5. Exhaustive Database & Migrations Audit (S1–S5)

- **[CONFIRMED FACT]** Linear Alembic chain: `0001_baseline` -> `0002_catalogue_schema` -> `0003_identity_schema` -> `0004_cart_inventory_schema` -> `0005_checkout_orders_payments_schema` (single head; widens `alembic_version.version_num` from `VARCHAR(32)` to `VARCHAR(64)`).
- **[REPO EVIDENCE]** Exact **1:1 ORM parity** between the 21 migrated PostgreSQL tables and the 19 non-zero model files exported in `backend/app/models/__init__.py` (verified by `test_migrations.py`).

### 5.1 Per-Table Breakdown of All 21 Migrated Tables (S1–S5)

| Stage / Rev | Table (`Model`) | Key Columns | Constraints & Indexes | Foreign Keys & `ON DELETE` | Tests | Service / API / FE Usage | Production Readiness |
|---|---|---|---|---|---|---|---|
| **S2** `0002` | `categories` (`Category`) | `id` UUID PK, `name` (120), `slug` (120), `parent_id` UUID?, `sort_order`, `is_active`, `created_at`, `updated_at` | `uq_categories_slug`; `ck_categories_name_non_empty` (`~'\S'`), `slug_non_empty`, `parent_not_self`, `sort_order >= 0`; `ix_categories_parent_id`, `ix_categories_is_active_sort_order_id` | `parent_id -> categories.id` (`RESTRICT`) | `test_catalogue_persistence.py` | Repo `catalogue.py`; `GET /categories`; FE `HomePage`, `ShopPage`, `CategoryPage` (FE admin `ProductForm` uses demo IDs!) | **Partial** (public read ready; no admin category CRUD) |
| **S2** `0002` | `products` (`Product`) | `id` UUID PK, `category_id` UUID, `name` (200), `slug` (200), `description` Text, `status` (32), `is_featured` bool, `media_video_url` (500)?, timestamps | `uq_products_slug`; `ck_products_name_non_empty`, `slug_non_empty`, `status IN ('draft','active','archived')`, `media_video_url_non_empty`; `ix_products_category_id_status`, `ix_products_status_is_featured_created_at_id` | `category_id -> categories.id` (`RESTRICT`) | `test_catalogue_persistence.py` | Repo `catalogue.py`, `admin_products.py`; `GET /products`, `POST/PATCH /admin/products`; FE catalogue & admin | **Partial** (draft/archived invisible to admin edit; `media_video_url` unused in FE; `PATCH` blank name -> 500) |
| **S2** `0002` | `product_variants` (`ProductVariant`) | `id` UUID PK, `product_id` UUID, `sku` (64), `label` (120), `unit` (120), `price_minor` int, `currency` (3), `is_active`, `sort_order`, timestamps | `uq_product_variants_sku`, `uq_product_variants_product_id_unit`; `ck_sku/label/unit_non_empty`, `price_minor >= 0`, ISO uppercase `currency`, `sort_order >= 0`; `ix_product_variants_product_id_is_active_sort_order`, `ix_product_variants_price_minor` | `product_id -> products.id` (`RESTRICT`) | `test_catalogue_persistence.py` | Repo `catalogue.py`, `carts.py`, `admin_products.py`, `services/checkout.py` | **Partial** (admin API only creates/edits primary variant; duplicate `unit` -> unhandled 500) |
| **S2** `0002` | `product_media` (`ProductMedia`) | `id` UUID PK, `product_id` UUID, `url` (500), `alt_text` (255), `media_type` (16), `is_primary`, `sort_order`, `created_at` | `ck_url_non_empty`, `media_type IN ('image','video')`, `sort_order >= 0`; partial unique `uq_product_media_primary_per_product` (`is_primary=true`); `ix_product_media_product_id_sort_order` | `product_id -> products.id` (`CASCADE`) | `test_catalogue_persistence.py` | `catalogue.py`, `admin_products.py`; FE `ProductDetailPage` (duplicates 1st image; ignores others) | **Partial** (no real media upload/R2 storage; FE accepts `blob:` URLs) |
| **S3** `0003` | `users` (`User`) | `id` UUID PK, `name` (120), `phone` (20), `email` (255)?, `password_hash` (255), `role` (32), `status` (32), `phone_verified_at`?, `email_verified_at`?, timestamps | `uq_users_phone`; partial unique `uq_users_email_lower` (`email IS NOT NULL`); `ck_name/phone/password_hash_non_empty`, `role IN ('customer','admin')`, `status IN ('active','suspended','pending_deletion','deleted')`; `ix_users_role_status` | None | `test_identity_persistence.py` | `services/{auth,profile}.py`, `admin_customers.py`; `POST /auth/*`, `/me`, `/admin/customers`; FE Login/Register/Account/Profile | **Partial** (no `create_owner.py` script; no OTP verification; `phone_verified_at` unused) |
| **S3** `0003` | `addresses` (`Address`) | `id` UUID PK, `user_id` UUID, `recipient_name`, `phone`, `line1`, `locality`, `city`, `pincode` (10), `delivery_note`?, `is_default`, timestamps | `ck_recipient_name/phone/line1/locality/city_non_empty`, `pincode ~ '^[0-9]{6}$'`; `ix_addresses_user_id`; partial unique `uq_addresses_default_per_user` (`is_default=true`) | `user_id -> users.id` (`CASCADE`) | `test_identity_persistence.py` | `repositories/addresses.py`, `services/profile.py`; `/addresses/*`; FE `ProfilePage`, `CheckoutPage` | **Partial** (blank string -> 500; concurrent `is_default` -> 500; delete after quote -> 500 `RESTRICT`) |
| **S3** `0003` | `user_sessions` (`UserSession`) | `id` UUID PK, `user_id` UUID, `token_hash` (128), `expires_at`, `revoked_at`?, `created_at` | `uq_user_sessions_token_hash`; `ck_token_hash_non_empty`; `ix_user_sessions_user_id_expires_at` | `user_id -> users.id` (`CASCADE`) | `test_identity_persistence.py` | `services/auth.py`, `dependencies.py`; `affo_session` cookie | **Partial** (no expired-session cleanup worker; `AdminTopbar` logout skips `/auth/logout`) |
| **S3** `0003` | `deletion_requests` (`DeletionRequest`) | `id` UUID PK, `user_id` UUID, `status` (32), `submitted_at`, `resolved_at`? | `ck_status IN ('pending','approved','completed','rejected')`; partial unique `uq_deletion_requests_pending_per_user` (`status='pending'`) | `user_id -> users.id` (`RESTRICT`) | `test_identity_persistence.py` | `services/profile.py`; `POST /me/deletion-requests` | **Partial** (`authApi.requestDeletion()` uncalled by UI; no admin approval/anonymization workflow) |
| **S4** `0004` | `carts` (`Cart`) | `id` UUID PK, `user_id` UUID, timestamps | `uq_carts_user_id` | `user_id -> users.id` (`CASCADE`) | `test_cart_inventory_persistence.py` | `repositories/carts.py`, `services/{cart,checkout}.py`; `/cart/*` | **Partial** (`get_or_create_cart` has SELECT-then-INSERT race condition) |
| **S4** `0004` | `cart_items` (`CartItem`) | `id` UUID PK, `cart_id` UUID, `variant_id` UUID, `quantity` int, timestamps | `uq_cart_items_cart_id_variant_id`; `ck_quantity >= 1`; `ix_cart_items_variant_id` | `cart_id -> carts.id` (`CASCADE`), `variant_id -> product_variants.id` (`RESTRICT`) | `test_cart_inventory_persistence.py` | `repositories/carts.py`, `services/{cart,checkout}.py`; FE `CartPage`, `CartDrawer` | **Partial** (`le=100` vs doc `<=99`; 50-line cap unenforced; FE cart shows raw UUIDs) |
| **S4** `0004` | `inventory_balances` (`InventoryBalance`) | `variant_id` UUID PK, `on_hand` int, `reserved` int, `updated_at` | `ck_on_hand >= 0`, `reserved >= 0`, `reserved <= on_hand` | `variant_id -> product_variants.id` (`RESTRICT`) | `test_cart_inventory_persistence.py`, `test_inventory_concurrency.py` | `services/{inventory,checkout,orders}.py`, `repositories/catalogue.py`; `/admin/inventory` | **High (DB/Service)** / **Partial (UI/Pagination)** (`GET /admin/inventory` unpaginated) |
| **S4** `0004` | `inventory_movements` (`InventoryMovement`) | `id` UUID PK, `variant_id`, `movement_type` (32), `delta_on_hand`, `delta_reserved`, `resulting_on_hand`, `resulting_reserved`, `reason` (255), `actor_user_id`?, `reference_type`?, `reference_id`?, `created_at` | `ck_movement_type IN ('admin_adjustment','reserve','release','capture','restock','expire')`, `resulting_* >= 0`, `resulting_reserved <= resulting_on_hand`, `reason_non_empty`, `reference_type_non_empty`; `ix_variant_id_created_at_id`, `ix_reference_type_reference_id` | `variant_id -> product_variants.id` (`RESTRICT`), `actor_user_id -> users.id` (`RESTRICT`) | `test_cart_inventory_persistence.py`, `test_inventory_concurrency.py` | Append-only ledger written by `inventory.py`, `checkout.py`, `orders.py` | **High (DB/Service)** — no movement history read API exposed yet |
| **S5** `0005` | `checkout_quotes` (`CheckoutQuote`) | `id` UUID PK, `user_id` UUID, `address_id` UUID, `currency`, `subtotal_minor`, `discount_minor`, `delivery_fee_minor`, `tax_minor`, `total_minor`, `wallet_applied_minor`, `amount_due_minor`, `issues` JSONB, `expires_at`, `created_at` | `ck_currency_iso_upper`, all `*_minor >= 0`, `jsonb_typeof(issues)='array'`; `ix_user_id_created_at`, `ix_expires_at`, `ix_address_id` | `user_id -> users.id` (`CASCADE`), `address_id -> addresses.id` (`RESTRICT`) | `test_orders_payments_persistence.py` | `services/checkout.py`; `POST /checkout/quote`; FE `CheckoutPage` | **Partial** (fees/discounts/tax/wallet hardcoded `0`; blocks `DELETE /addresses/{id}` via `RESTRICT` -> 500) |
| **S5** `0005` | `checkout_quote_items` (`CheckoutQuoteItem`) | `id` UUID PK, `quote_id`, `variant_id`, `name_snapshot`, `quantity`, `unit_price_minor`, `line_total_minor`, `currency` | `uq_checkout_quote_items_quote_id_variant_id`; `ck_name_snapshot_non_empty`, `quantity >= 1`, `*_minor >= 0`, `currency_iso_upper`; `ix_variant_id` | `quote_id -> checkout_quotes.id` (`CASCADE`), `variant_id -> product_variants.id` (`RESTRICT`) | `test_orders_payments_persistence.py` | `services/checkout.py`; `POST /checkout/quote` | **Partial** (quote not reconciled against cart on order create) |
| **S5** `0005` | `orders` (`Order`) | `id` UUID PK, `order_number` (64), `user_id`, `quote_id`?, `status`, `payment_status`, `payment_method`, `currency`, `*_minor` (7 cols), `address_snapshot` JSONB, `cancellation_reason`?, timestamps | `uq_orders_order_number`; `ck_order_number_non_empty`, `status` (8 values), `payment_status` (7 values), `payment_method_non_empty`, `currency_iso_upper`, `*_minor >= 0`, `jsonb_typeof(address_snapshot)='object'`, `cancellation_reason_non_empty`; `ix_user_id_created_at_id`, `ix_status_created_at_id`, `ix_quote_id` | `user_id -> users.id` (`RESTRICT`), `quote_id -> checkout_quotes.id` (`SET NULL`) | `test_orders_payments_persistence.py`, `test_orders_payments_concurrency.py`, `test_order_transitions.py` | `services/{checkout,orders,payments}.py`, `repositories/{orders,reports}.py`; `/orders/*`, `/admin/orders/*`, `/admin/reports/*` | **Partial** (`POST /orders` returns 200; admin can bypass payment on `pending_payment -> confirmed`; revenue includes unpaid orders) |
| **S5** `0005` | `order_items` (`OrderItem`) | `id` UUID PK, `order_id`, `variant_id`, `name_snapshot`, `sku_snapshot`, `unit_snapshot`, `quantity`, `unit_price_minor`, `line_total_minor`, `currency` | `ck_name/sku/unit_snapshot_non_empty`, `quantity >= 1`, `*_minor >= 0`, `currency_iso_upper`; `ix_order_id`, `ix_variant_id` | `order_id -> orders.id` (`CASCADE`), `variant_id -> product_variants.id` (`RESTRICT`) | `test_orders_payments_persistence.py` | `services/checkout.py`, `endpoints/{orders,admin_orders}.py` | **Real (for COD)** |
| **S5** `0005` | `order_status_events` (`OrderStatusEvent`) | `id` UUID PK, `order_id`, `from_status`?, `to_status`, `reason`?, `actor_user_id`?, `created_at` | `ck_from_status_valid`, `to_status_valid`, `reason_non_empty`; `ix_order_id_created_at_id`, `ix_actor_user_id` | `order_id -> orders.id` (`CASCADE`), `actor_user_id -> users.id` (`RESTRICT`) | `test_orders_payments_persistence.py`, `test_order_transitions.py` | Written by `checkout.py`, `orders.py`, `payments.py` | **Partial** (no order timeline read DTO exposed to FE) |
| **S5** `0005` | `inventory_reservations` (`InventoryReservation`) | `id` UUID PK, `order_id`, `variant_id`, `quantity`, `status` (16), `expires_at`, `resolved_at`?, timestamps | `ck_quantity >= 1`, `status IN ('active','captured','released','expired')`; partial unique `uq_inventory_reservations_order_variant` (`status='active'`); `ix_status_expires_at`, `ix_variant_id` | `order_id -> orders.id` (`RESTRICT`), `variant_id -> product_variants.id` (`RESTRICT`) | `test_orders_payments_persistence.py`, `test_orders_payments_concurrency.py` | `services/{checkout,orders,payments}.py` | **Partial** (`expire_stale_reservations` implemented & tested, **but has zero worker/scheduler callers**) |
| **S5** `0005` | `payment_attempts` (`PaymentAttempt`) | `id` UUID PK, `order_id`, `provider`?, `provider_order_id`?, `payment_method`, `amount_minor`, `currency`, `status`, `payment_action` JSONB?, timestamps | Partial unique `uq_payment_attempts_provider_provider_order_id`; `ck_provider/provider_order_id/payment_method_non_empty`, `amount_minor >= 0`, `currency_iso_upper`, `status_valid`; `ix_order_id_created_at`, `ix_status_created_at` | `order_id -> orders.id` (`RESTRICT`) | `test_orders_payments_persistence.py`, `test_orders_payments_concurrency.py` | `services/{checkout,orders,payments}.py` | **Partial** (COD capture works; online `payment_action` always `null`) |
| **S5** `0005` | `payment_events` (`PaymentEvent`) | `id` UUID PK, `payment_attempt_id`?, `provider`, `provider_event_id`, `event_type`, `payload` JSONB, `processed_at`?, `created_at` | `uq_payment_events_provider_provider_event_id`; `ck_provider/provider_event_id/event_type_non_empty`; `ix_payment_attempt_id`, `ix_processed_at` | `payment_attempt_id -> payment_attempts.id` (`SET NULL`) | `test_orders_payments_persistence.py`, `test_orders_payments_concurrency.py` | `services/payments.py:process_payment_webhook` | **Unwired** (`endpoints/payments.py` is 0 B; no signature verification) |
| **S5** `0005` | `idempotency_records` (`IdempotencyRecord`) | `id` UUID PK, `user_id`, `scope`, `idempotency_key`, `request_hash`, `response_status`, `response_body` JSONB, `expires_at`, `created_at` | `uq_idempotency_records_user_id_scope_idempotency_key`; `ck_scope/key/hash_non_empty`, `response_status BETWEEN 100 AND 599`; `ix_expires_at` | `user_id -> users.id` (`CASCADE`) | `test_orders_payments_persistence.py`, `test_orders_payments_concurrency.py` | `services/checkout.py:execute_idempotent` (`orders:create`) | **Partial** (`compute_request_hash` omits `slot_id`/`coupon_code`/`wallet_amount_minor`; FE rotates key on error) |

### 5.2 Unmigrated / Zero-Byte Planned & Frontend-Referenced Domains

**[MISSING WORK]** The following 15 planned or frontend-referenced entities/tables have **no Alembic migration** and **zero-byte (`0 B`) or absent model files**:
- **Zero-byte model files (`12` files in `backend/app/models/`):** `admin_session.py`, `audit_event.py`, `coupon.py`, `customer.py`, `delivery_assignment.py`, `delivery_person.py`, `delivery_slot.py`, `delivery_zone.py`, `notification.py`, `referral.py`, `review.py`, `wallet.py` (plus `wallet_transactions` ledger table planned in `database.md`).
- **Absent model files referenced in `docs/` or `frontend/`:** `otp_challenges` (`database.md`, `F08`), `refunds` (`database.md`, `F27`), `contact_requests` (`engagement.ts`, `HelpDrawer.tsx`, `F33`).

---

## 6. Contradictions With Prior Audits & Documentation (`[PREVIOUS REPORT]` vs `[REPO EVIDENCE]`)

1. **`CURRENT_IMPLEMENTATION_AUDIT.md`, `API_ALIGNMENT_AUDIT.md`, `FEATURE_STATUS_MATRIX.md`, `PRODUCTION_READINESS_AUDIT.md`, `AUDIT_EXECUTIVE_SUMMARY.md` (all pinned to `cd684d0`):**
   - **[PREVIOUS REPORT]** Claimed `backend/app/main.py`, all 19 `endpoints/`, all 16 `schemas/`, all 11 `repositories/`, `security.py`, `dependencies.py`, and 15 `services/` were `0 B`, and `authApi`/`ordersApi`/`adminApi` were unused in FE.
   - **[CONFIRMED FACT]** Since `cd684d0`, PRs `#11`–`#24` merged: `backend/app/main.py`, `14` endpoint modules (`34` routes), `10` schemas, `6` repositories, `8` services, `core/{security,logging,request_context}.py`, and `api/dependencies.py` are now implemented; `119` backend tests pass; FE added `/login`, `/register`, `credentials: 'include'`, `addresses.ts`, `engagement.ts`, and wired Cart/Checkout/Orders/Account/Profile/Admin pages to API mode.
   - **[PREVIOUS REPORT]** `CURRENT_IMPLEMENTATION_AUDIT.md:68` reported duplicate `LoadingSkeleton.tsx` in `frontend/src/components/ui/` (`17` UI files).
   - **[REPO EVIDENCE]** `LoadingSkeleton.tsx` no longer exists in `a02a522` (`frontend/src/components/ui/` has `16` files).
2. **`LOCAL_CONSOLIDATION_INVENTORY.md` (untracked working file):**
   - **[PREVIOUS REPORT]** Reports `HEAD` as `cd684d0` with `315` tracked files and `10` local branches.
   - **[CONFIRMED FACT]** `HEAD` is now `a02a522` (`66` commits), single local branch `main`, and `LOCAL_CONSOLIDATION_INVENTORY.md` remains untracked.
3. **`docs/satwik_rules.md` & `docs/santosh_rules.md` vs `docs/satwik_prompts.md` & `docs/santosh_prompts.md`:**
   - **[PREVIOUS REPORT]** `satwik_rules.md` banned Satwik from `endpoints/` and `schemas/` and assigned `T3`–`T6` backend work to Santosh.
   - **[CONFIRMED FACT]** PRs `#19`–`#23` implemented the entire backend HTTP layer under `satwik_prompts.md` (`100% backend/**`), while Santosh executed `F-P1`–`F-P5` in `frontend/**`. Furthermore, `satwik_prompts.md` itself lags `HEAD`: it still lists `S-P1`–`S-P5` as "Pushed on PR Branches" (they are merged) and lists `F24` (Notifications/Audit) under `S-P5` though `audit_event.py` and `notification.py` remain `0 B`.
4. **`docs/backend_frontend_coordination_guide.md` & `docs/database.md`:**
   - **[PREVIOUS REPORT]** Both state `client.ts` lacks `credentials: 'include'`, no customer `/login`/`/register` routes exist, and `addresses.ts`/`engagement.ts` do not exist. `database.md` also cites Argon2id for password hashing.
   - **[REPO EVIDENCE]** `client.ts` now sends `credentials: 'include'`; `/login`, `/register`, `addresses.ts`, `engagement.ts`, and `admin.ts` extensions exist; `core/security.py` uses `PBKDF2-HMAC-SHA256` (`600,000` iterations), not Argon2id.
