# Project Completion Tracker — Annapurna Farm Fresh & Organics (`Satwik0212/affo`)

> **Baseline Commit:** `2d4626ea2809f03c515add1c5ca7aa46e55819a1` (`main`)
> **Alembic Head:** `0010_order_slot_snapshot` (`32` PostgreSQL tables)
> **Master Audit:** [COMPLETE_PROJECT_AUDIT_REPORT.md](COMPLETE_PROJECT_AUDIT_REPORT.md)

---

## Overall Progress Snapshot

| Track | Current Score | Status |
|---|---:|---|
| **A. COD MVP Code Completion** | **87.7%** | Core code built (`28.05 / 32.00`); security/resilience fixes remain |
| **B. COD MVP Real-World Launch Readiness** | **48.5%** | Blocked on hosting (`F41`), contact/legal (`F32`), expiry cron & live PG/backup drill |
| **C. Full `F01`–`F42` Platform Code Completion** | **66.9%** | `20` Complete, `10` Partial, `11` Blocked/Deferred, `1` Not Started |
| **D. Full Platform Production Readiness** | **36.0%** | Blocked on COD gates + Gateway (`F25`), Refunds (`F27`), OTP (`F08`), Alerts (`F34`) |

---

## Milestone Checklist (`F01`–`F42`)

### Group A — Storefront & Catalogue (`F01`–`F06`)

- [ ] **F01** Home page, brand content & navigation *(Partial — `0.75`)*: Approve `brandClaims.ts` & `business.ts`; offload `92.71 MB` `public/videos/`; add `ErrorBoundary`, `ScrollToTop`, SEO meta & `robots.txt`.
- [x] **F02** Product catalogue list *(Code Complete — `1.00`; live PG test pending Docker/PG)* *(Debt: delete dead `ordersApi.checkServiceability`)*.
- [ ] **F03** Categories, subcategories & navigation *(Partial — `0.75`)*: Add nested subcategory tree UI & `GET /categories/{slug}` lookup if categories grow.
- [ ] **F04** Product search, filters, sorting & pagination *(Partial — `0.90`)*: Escape `%`/`_` in `backend/app/repositories/catalogue.py:106-107`.
- [x] **F05** Product details, pack/variant selection, images & video *(Code Complete — `1.00`)*.
- [ ] **F06** Product reviews & ratings *(Blocked/Deferred — `0.20`)*: Define moderation/eligibility rules; implement `schemas/review.py`, `services/reviews.py`, API routes & FE UI (`0006` `reviews` table exists).

### Group B — Customer Accounts, Profile & Cart (`F07`–`F11`)

- [x] **F07** Customer registration & login *(Code Complete — `1.00`; run `test_f07_auth_live.py` against PG; Redis rate-limit before multi-worker)*.
- [ ] **F08** OTP account recovery *(Blocked Vendor/DLT — `0.00`)*: Select SMS provider, complete India DLT onboarding, implement `integrations/otp/base.py`, OTP challenge table, endpoints & recovery UI.
- [x] **F09** Customer profile & deletion request *(Code Complete — `0.95`; post-approval PII purge automation pending retention policy)*.
- [x] **F10** Saved addresses & default address *(Code Complete — `0.95`; optional soft-archive for addresses referenced by `checkout_quotes`)*.
- [x] **F11** Persistent shopping cart *(Code Complete — `1.00`; live PG concurrency tests pending PG)*.

### Group C — Serviceability, Slots & Checkout Lifecycle (`F12`–`F17`)

- [x] **F12** PIN-code serviceability *(Code Complete — `0.95`; escape `%`/`_` in `repositories/serviceability.py:49-51`; delete `ordersApi.checkServiceability`)*.
- [x] **F13** Delivery slots *(Code Complete — `1.00`; live PG concurrency test pending PG)*.
- [ ] **F14** Cart totals, coupon & checkout quote *(Partial — `0.70` full / `0.95` COD MVP)*: Coupons (`F28`) rejected `422`; tax/GST calculation remains `0` pending GST rules.
- [x] **F15** Checkout & order creation *(Code Complete — `1.00` COD MVP)*.
- [x] **F16** Order confirmation & receipt *(Code Complete — `1.00`)*.
- [x] **F17** Customer order list, detail, timeline & cancellation *(Code Complete — `0.95`; add snake_case status styles in `StatusBadge.tsx`)*.

### Group D — Owner / Admin Portal & Operations (`F18`–`F24`)

- [x] **F18** Owner/admin authentication & protected area *(Code Complete — `0.95`; add `/admin/*` `NotFoundPage` in `App.tsx`; update `AdminLayout.tsx:179` footer)*.
- [ ] **F19** Product CRUD, duplication & bulk editing *(Partial — `0.60`)*: Add `DELETE`/archive, `duplicate`, bulk-edit, multi-variant/video editing & strict `image_url` scheme validator in `schemas/admin.py`.
- [x] **F20** Inventory, stock adjustment, low-stock & availability *(Code Complete — `1.00`; live PG `test_inventory_concurrency.py` pending PG)*.
- [x] **F21** Admin dashboard & analytics *(Code Complete — `0.95`; optional recent-orders widget in API `AdminDashboardPage.tsx`)*.
- [x] **F22** Customer administration *(Code Complete — `1.00`)*.
- [ ] **F23** Delivery personnel / WhatsApp dispatch *(Partial MVP — `0.50` full / `0.90` MVP)*: WhatsApp share endpoint complete; full driver entity, assignment & reassignment deferred (`delivery_person`/`delivery_assignment`/`delivery_zone` remain `0` B).
- [x] **F24** Audit log & internal admin notifications *(Code Complete — `1.00`)*.

### Group E — Payments, Loyalty & Comms (`F25`–`F37`)

- [ ] **F25** Payment method & gateway payment *(Blocked Gateway KYC — `0.20`)*: Onboard Cashfree/gateway, implement initiation, `endpoints/payments.py`, webhook HMAC signature & FE gateway step.
- [x] **F26** COD order handling & collection *(Code Complete — `1.00`; tighten `ALLOWED_ORDER_TRANSITIONS["pending_payment"]` in `services/orders.py`)*.
- [ ] **F27** Refunds & payment reconciliation *(Blocked on F25 — `0.05`)*: Add `refunds` table, APIs, admin UI & `workers/payment_reconciliation.py`.
- [ ] **F28** Coupons, manual discounts & thresholds *(Blocked/Deferred — `0.15`)*: Owner discount/stacking policy + `admin_promotions.py`/`services/promotions.py`/`services/pricing.py`.
- [ ] **F29** Wallet balance & transactions *(Blocked/Deferred — `0.20`)*: Owner accounting/expiry policy + wallet API/UI (`0006` tables ready; UI safely gated).
- [ ] **F30** Referral program & rewards *(Blocked/Deferred — `0.20`)*: Owner reward policy + referral API/UI (`0006` tables ready; UI safely gated).
- [x] **F31** Website customer notifications *(Code Complete — `1.00`)*.
- [ ] **F32** WhatsApp & phone contact *(Blocked Owner Input — `0.35`)*: Owner provides approved FSSAI, helpline, WhatsApp, address; resolve & merge PR `#42`.
- [ ] **F33** Browser GPS, order coordinates & Maps *(Not Started — `0.00`)*: Optional post-MVP geo coordinates on addresses/orders + consent UI.
- [ ] **F34** External email/SMS/WhatsApp & downtime alerts *(Blocked Vendor — `0.05`)*: Onboard SMTP/WhatsApp/SMS/monitoring providers & implement `workers/notifications.py`.
- [x] **F35** Invoices & downloadable receipts *(Code Complete MVP — `0.95` full / `1.00` MVP)*: Non-tax HTML Order Receipt complete; GST tax invoice & PDF deferred pending GST rules.
- [ ] **F36** Admin reports, CSV/Excel & full data export *(Partial CSV MVP — `0.70` full / `1.00` MVP)*: Bounded IST CSV complete; Excel `.xlsx` & `workers/exports.py` (`0` B) remain.
- [ ] **F37** Contact form & customer support request *(Blocked Owner SLA — `0.20`)*: Confirm support inbox/SLA, add `POST /contact-requests` endpoint & re-enable `HelpDrawer` API form.

### Group F — Security, Infra, Backups & Acceptance (`F38`–`F42`)

- [x] **F38** Secure application config & secrets *(Code Complete — `0.95`; update `frontend/src/lib/api/config.ts` to default `PROD` builds to `'api'`)*.
- [ ] **F39** Security controls, privacy & authorization *(Partial — `0.75`)*: Legal policy pages (`/privacy-policy`, `/terms`, `/refund-policy`), strict `image_url` validation, `.ilike()` escaping, Redis rate limiter (before multi-worker), upgrade High/Critical npm deps.
- [ ] **F40** Database backup, restore & retention *(Partial — `0.55`)*: Configure scheduled backups, off-server encrypted storage & execute live `pg_dump`/`pg_restore` drill (`infra/scripts/backup_restore.py` ready; `backup_postgres.sh` `0` B).
- [ ] **F41** Hosting, domain, DNS, TLS & deployment *(Blocked Owner Infra — `0.05`)*: Provision host/PaaS, Nginx TLS, systemd/Dockerfile, managed PG, DNS, secrets, plus fix & schedule `workers/reservation_expiry.py`.
- [ ] **F42** CI, tests, release & client acceptance *(Partial — `0.65`)*: Start PG / verify all `173` skipped DB tests; resolve `tests/db/__init__.py` `pytest-asyncio 0.23.3` collection bug; add `pip-audit`/`npm audit`/Playwright E2E.

---

## Prioritized Remaining Task Backlog (`P0`–`P3`)

*(Note: Effort uses `S` = Small, `M` = Medium, `L` = Large; no fabricated wall-clock schedules.)*

### P0 — Critical Blockers (Prevent Safe Staging or Production Launch)

| Task ID | Owner | Description | Affected Files | Dependencies | Risk | Acceptance Criteria | Size |
|---|---|---|---|---|---|---|---|
| **P0-01** | Satwik (BE) | Refactor `workers/reservation_expiry.py` to delegate to `app.services.orders.expire_stale_reservations` (writing `InventoryMovement`, failing stale `pending_payment` orders, releasing `delivery_slots`) | `backend/workers/reservation_expiry.py`, `backend/tests/unit/test_security_operations.py` | None | **Critical** (booked slots & stock stay leaked without full expiry) | `python -m workers.reservation_expiry --once` releases expired stock, releases slots, fails unpaid orders & records audit movements | **S** |
| **P0-02** | Satwik / DevOps | Verify all `173` live PostgreSQL tests + `release_smoke_check --check-db` against live Postgres 16 | `backend/tests/**`, `infra/docker-compose.yml` | Running Docker / PostgreSQL 16 (`TEST_DATABASE_URL`, `DATABASE_URL`) | **Critical** (live concurrency/migration suite unverified locally) | `pytest -v` passes with `0` skips and `0` failures; `alembic heads` == `0010_order_slot_snapshot` | **S** |
| **P0-03** | Owner + Santosh (FE) | Obtain approved FSSAI, helpline, WhatsApp number, email, registered address, and claim approvals; update `business.ts`, `brandClaims.ts` & merge rebased PR `#42` | `frontend/src/config/{business,brandClaims}.ts`, `StoreFooter.tsx`, `HelpDrawer.tsx`, `OrderDetailPage.tsx` | Business owner sign-off | **Critical** (fake contacts/claims prohibited) | `isBusinessInfoApproved() === true`; `getApprovedBrandClaims()` populated with approved entries; zero `.demo` / placeholder copy | **M** |
| **P0-04** | Owner + Santosh (FE) | Create owner-approved Privacy Policy, Terms & Conditions, and Cancellation/Refund Policy routes and footer links | `frontend/src/App.tsx`, `frontend/src/pages/store/LegalPage.tsx`, `StoreFooter.tsx` | Legal copy approval | **High** (regulatory/ecommerce baseline) | `/privacy-policy`, `/terms`, `/refund-policy` render in API & demo modes without console errors | **M** |
| **P0-05** | Owner + Ops / Satwik | Provision production hosting (`F41`), managed PG, Nginx TLS, systemd/containers, cron/systemd unit for `reservation_expiry`, secrets (`APP_SECRET_KEY`), DNS & off-server backup target (`F40`) + restore drill | `infra/`, `infra/scripts/{deploy.sh,backup_postgres.sh,backup_restore.py}`, `backend/.env` (host only) | Hosting vendor/DNS purchase | **Critical** (0% deployed) | HTTPS live on domain, `/api/v1/health/ready` `200`, expiry timer running every 1–5 min, restore drill documented | **L** |

### P1 — MVP Launch Requirements (Safe COD Production Launch)

| Task ID | Owner | Description | Affected Files | Dependencies | Risk | Acceptance Criteria | Size |
|---|---|---|---|---|---|---|---|
| **P1-01** | Satwik (BE) | Validate `AdminProductPayload` & `AdminProductUpdatePayload` `image_url` scheme (`https://` or `/images/...`, rejecting `javascript:`/`blob:`/`data:`) | `backend/app/schemas/admin.py`, `backend/tests/integration/test_admin_api.py` | None | **High** (stored unsafe URL scheme) | `POST/PATCH /admin/products` rejects disallowed URL schemes with `422` | **S** |
| **P1-02** | Satwik (BE) | Escape `%` and `_` in `.ilike()` filters across catalogue and serviceability repositories | `backend/app/repositories/{catalogue,serviceability}.py`, tests | None | **Medium** (wildcard pattern match) | Searching `%` or `_` matches literal characters only (matching `customers.py`) | **S** |
| **P1-03** | Satwik (BE) | Tighten `ALLOWED_ORDER_TRANSITIONS["pending_payment"]` to reject direct admin `pending_payment -> confirmed` bypass, and sync `payment_status = "failed"` when `to_status == "failed"` | `backend/app/services/orders.py`, `backend/tests/unit/test_order_transitions.py` | None | **Medium** (unpaid confirmation guard) | Direct admin transition `pending_payment -> confirmed` returns `409`; `failed` updates `payment_status` | **S** |
| **P1-04** | Santosh (FE) | Frontend MVP resilience & cleanup: default `PROD` `VITE_DATA_MODE` to `'api'` unless demo explicitly opted in; add React `ErrorBoundary`, `ScrollToTop`, `/admin/*` `NotFoundPage`; update `StatusBadge.tsx` snake_case styles; fix `AdminLayout.tsx:179` footer; add API status filter tabs/empty state on `AdminOrdersPage.tsx`; remove dead `ordersApi.checkServiceability` | `frontend/src/lib/api/{config,orders}.ts`, `App.tsx`, `StatusBadge.tsx`, `AdminLayout.tsx`, `AdminOrdersPage.tsx`, tests | None | **High** (misconfigured prod bundle defaults to demo) | `npm test` & `npm run build` pass; unbuilt prod config cannot silently use demo mode | **M** |
| **P1-05** | Owner + Santosh (FE) | Prune unused `.mp4` videos or offload remaining `.mp4` assets (`92.71 MB` across 15 files; 13 unused) to object storage/CDN | `frontend/public/videos/`, `frontend/src/**` | Media CDN / owner sign-off | **Medium** (bandwidth saturation at origin) | Production static bundle omits unused videos | **M** |
| **P1-06** | Satwik / Santosh | Fix `tests/db/__init__.py` `pytest-asyncio 0.23.3` collection conflict + upgrade `react-router-dom`, `zod`, and dev toolchain (`npm audit` 9 advisories) | `backend/tests/db/__init__.py` or `pyproject.toml`, `frontend/package*.json` | None | **Medium** | `pytest -v` collects & runs cleanly without `-p no:asyncio`; `npm audit` High/Critical runtime advisories = `0` | **S** |

### P2 — Full Platform Requirements (Post-COD Milestones)

| Task ID | Owner | Description | Affected Files | Dependencies | Risk | Acceptance Criteria | Size |
|---|---|---|---|---|---|---|---|
| **P2-01** | Satwik + Santosh | Implement online payment gateway (`F25`: Cashfree adapter, initiation, signed HMAC webhook endpoint) | `backend/app/api/v1/endpoints/payments.py`, `schemas/payment.py`, `integrations/payments/*`, `CheckoutPage.tsx` | Gateway merchant KYC & credentials | High | Signed webhooks capture payment idempotently; unsigned webhooks rejected `401/403` | **L** |
| **P2-02** | Satwik + Santosh | Implement refunds table, refund initiation APIs, webhook refund handling & reconciliation worker (`F27`) | `backend/migrations/`, `services/payments.py`, `workers/payment_reconciliation.py`, `AdminOrderDetailPage.tsx` | `P2-01` | High | Refunds recorded immutably; `AdminReportSummary.refunds_represented = True` | **L** |
| **P2-03** | Satwik | Implement external notifications (`F34` Email/SMS/WhatsApp outbox worker) & uptime monitoring hooks | `backend/app/workers/notifications.py`, `integrations/` | SMTP/WhatsApp/SMS vendor keys | Medium | Durable outbox delivery with retries and downtime alerts live | **M** |
| **P2-04** | Satwik + Santosh | Implement SMS OTP verification & account recovery (`F08`) | `integrations/otp/`, `otp_challenges` migration, `auth.py`, `LoginPage.tsx` | SMS + India DLT registration | Medium | Verified OTP reset flow updates password & revokes sessions | **M** |
| **P2-05** | Satwik + Santosh | Implement public support request endpoint (`F37`) & re-enable `HelpDrawer.tsx` API form | `endpoints/contact.py`, `HelpDrawer.tsx` | Owner support SLA & destination | Low | `POST /contact-requests` validates, rate-limits (`contact`), stores DB row & notifies admin | **S** |
| **P2-06** | Satwik + Santosh | Complete `F19` product archive/`DELETE`, duplication, bulk edits & multi-variant/video editing | `endpoints/admin_products.py`, `AdminProductsPage.tsx`, `ProductForm.tsx` | None | Medium | Admin can archive, duplicate, bulk update, and manage multiple variants/videos | **L** |
| **P2-07** | Satwik + Santosh | Implement `F28` coupons, `F29` wallet, `F30` referrals & `F06` product reviews using existing `0006` tables | `admin_promotions.py`, `services/{promotions,pricing,wallet,referrals,reviews}.py`, FE pages | Owner business policies | Low | Server-validated discounts, ledgered wallet credits, referral awards & verified-buyer reviews | **L** |
| **P2-08** | Satwik / DevOps | Migrate `SlidingWindowRateLimiter` to Redis before running multiple backend workers (`F39`) | `backend/app/core/rate_limit.py`, Redis infra | Redis service (`F41`) | High (if multi-worker) | Shared rate limits enforced across all workers | **M** |

### P3 — Improvements (SEO, Polish, Observability & Scaling)

| Task ID | Owner | Description | Affected Files | Dependencies | Risk | Acceptance Criteria | Size |
|---|---|---|---|---|---|---|---|
| **P3-01** | Santosh | Add SEO `<meta name="description">`, OpenGraph tags & `frontend/public/robots.txt` | `frontend/index.html`, `frontend/public/robots.txt` | None | Low | Disallows `/admin`; renders valid metadata | **S** |
| **P3-02** | Santosh / Satwik | Clean remaining `50` ESLint warnings & prune unused `0`-byte legacy Python stubs | `frontend/src/**`, `backend/app/**` | Team cleanup review | Low | `npm run lint` emits `0` warnings; zero dead `0`-byte legacy placeholders remain | **S** |
| **P3-03** | QA / DevOps | Add CI dependency vulnerability checks (`pip-audit`, `npm audit`), Playwright E2E checkout test & k6/Locust load test (`2,000` users target) | `.github/workflows/*.yml`, E2E/load test suites | Staging (`P0-05`) | Medium | CI runs audits & E2E; load bottlenecks measured | **M** |
| **P3-04** | Satwik + Santosh | Add optional GST tax invoice PDF (`F35`), `.xlsx`/async exports (`F36` `workers/exports.py`) & GPS/Maps (`F33`) | `services/invoices.py`, `workers/exports.py`, `addresses.py`, checkout UI | Accounting/GST & privacy approvals | Low | Optional enhancements live without regressing COD MVP | **L** |
