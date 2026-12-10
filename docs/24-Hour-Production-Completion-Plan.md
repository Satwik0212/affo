# Annapurna (`Satwik0212/affo`) — 24-Hour Final Production-Readiness Audit & Completion Plan

**Audit Baseline:**
- **`origin/main` SHA:** `58014df1c45c5354432228473e55a0bfa58854c5` (PRs `#1`–`#74` merged)
- **Alembic Head:** `0006_engagement_ops_schema` (single linear head `0001` → `0006`)
- **Local PostgreSQL Tooling:** Docker Compose (`postgres:16-alpine`, `annapurna_local_pgdata`, non-privileged `annapurna_app`, fail-closed `db-reset`, LF-enforced `infra/init/01-init-app-user.sh`)
- **Open PRs at Audit Time:**
  - **PR #75** (`Santoshray-27`, `feat/F09-customer-profile-deletion` → `main`, `e256e0d`): `mergeable=True` (`clean`), `Frontend build: success`
  - **PR #61** (`Santoshray-27`, `feat/F22-customer-administration` → `main`, `f3ad1e2`): `mergeable=unknown` (verify/rebase against `58014df`), `Frontend build: success`
  - **PR #42** (`Santoshray-27`, `feat/F32-whatsapp-phone-contact` → `main`, `70eed91`): **BLOCKED** by owner approval of real production contact details + overlap with `StoreFooter.tsx` / `OrderDetailPage.tsx`

---

## 1. Executive Conclusion: What Can & Cannot Be Production-Ready in 24 Hours

- **Can Be Production-Ready in 24 Hours (COD-Only Single-Process MVP):**
  - Core storefront & customer flows (`F01`–`F05`, `F07`, `F09`–`F11`, `F14`–`F17`) and admin operations (`F18`–`F22`, `F24`, `F26`, `F38`, `F42`) once remaining frontend API-mode decoupling, `F39` trusted-proxy `X-Forwarded-For` hardening, `F12`/`F13`/`F23`/`F31` engineering-default implementations, `F35` backup/restore scripts & drill, and open PR #75/#61 merges are completed.
- **Cannot Be Production-Ready Without External Owner/Vendor Input:**
  - **F08** (SMS/OTP + DLT), **F25** (Razorpay/online payment gateway), **F27** (gateway refunds/reconciliation), **F32** (owner-approved phone/WhatsApp/legal entity/FSSAI in `business.ts`), **F34** (external email/SMS/Sentry), **F41** (hosting/domain/TLS/managed PostgreSQL), and **horizontal scaling** of `F39` (requires Redis/shared rate-limit store).
  - **Verdict:** Launchable in 24h **only** as a **COD-only, single-worker/single-process MVP** behind a trusted reverse proxy **if and only if** the owner provides hosting/domain/TLS (`F41`), managed PostgreSQL, and approved contact/legal details (`F32` / `business.ts`).

---

## 2. Current F01–F42 Status Matrix

Statuses used: `COMPLETE`, `IMPLEMENTABLE NOW`, `IMPLEMENTABLE WITH ENGINEERING DEFAULTS`, `BLOCKED BY CUSTOMER/OWNER DECISION`, `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL`, `DEFERRED`, `CONTRADICTED`, `NOT STARTED`.

| ID | Feature | Current Status | Layers Present | Production Gap / Blocker | 24h Window? |
|---|---|---|---|---|---|
| **F01** | Home page, brand content & navigation | `IMPLEMENTABLE NOW` | FE (`HomePage.tsx`, `StoreHeader.tsx`, `StoreFooter.tsx`) | Decouple `StoreHeader`/`HarvestBeltSection`/`CategorySpotlightSection` from demo `AppStoreContext`; gate unapproved `brandClaims`/`business.ts` | Yes (FE + owner copy) |
| **F02** | Product catalogue list | `COMPLETE` | BE (`categories.py`, `products.py`, PR #43) + FE | Live API active-variant visibility enforced | Yes |
| **F03** | Categories & navigation | `IMPLEMENTABLE NOW` | BE + FE (`CategoryPage.tsx`, PR #39) | Fix `/category/juices` → `/category/juices-beverages` link in `CategorySpotlightSection.tsx` | Yes |
| **F04** | Search, filters, sorting & pagination | `COMPLETE` | BE + FE (`ShopPage.tsx`, PR #40) | Live API cursor pagination & filtering | Yes |
| **F05** | Product details, variants & media | `COMPLETE` | BE + FE (`ProductDetailPage.tsx`, PR #41) | Live API variant/media rendering | Yes |
| **F06** | Reviews & ratings | `CONTRADICTED` / `DEFERRED` | DB (`0006` `reviews` table) | Storefront/harvest UI shows fake ratings; no review API routes; eligibility/moderation deferred | Remove fake UI (Yes); full F06 (No) |
| **F07** | Customer registration & login hardening | `COMPLETE` | BE (`auth.py`, PR #69) + FE | E.164 phone normalization, `409` race safety, `429` rate limit | Yes |
| **F08** | OTP / phone verification | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | None | Requires SMS provider + DLT registration | No |
| **F09** | Customer profile & deletion request | `IMPLEMENTABLE NOW` | BE (`profile.py`, PR #71) + FE PR #75 open | Merge PR #75 (`e256e0d`) | Yes |
| **F10** | Saved addresses & default address | `COMPLETE` | BE (PR #46) + FE (PR #51) | Live CRUD, serialized default switch, quoted-address safe delete | Yes |
| **F11** | Persistent shopping cart | `COMPLETE` | BE (PR #48) + FE (PR #54) | PostgreSQL persistence, set-qty, server-derived availability | Yes |
| **F12** | PIN serviceability | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | DB/BE `serviceability.py` (`0 B`) | Needs admin-managed PIN/zone table + `/api/v1/serviceability/check` (default: unconfigured PINs = unserviceable) | Yes |
| **F13** | Delivery slots & capacity | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | BE `admin_delivery.py` (`0 B`) | Needs admin-configurable slots/capacity/cutoff + quote/order validation | Yes |
| **F14** | Cart totals & checkout quote | `COMPLETE` | BE (PR #55) + FE (PR #59) | `Idempotency-Key`, `FOR UPDATE`, `422` on unsupported fields | Yes |
| **F15** | Checkout & order creation | `COMPLETE` | BE (PR #57) + FE (PR #60) | Atomic COD order, inventory lock, cart clear, `201`/`409` | Yes |
| **F16** | Order confirmation & receipt | `COMPLETE` | BE (PR #45) + FE (PR #50) | Full `OrderDetail` totals, address snapshot, item `unit`/`sku` | Yes |
| **F17** | Customer order list, detail & cancel | `COMPLETE` | BE (PR #63) + FE (PR #66) | Keyset pagination, sorted `status_events`, atomic cancel/restock | Yes |
| **F18** | Owner/admin authentication | `COMPLETE` | BE (PR #44) + FE (PR #49) | `create_owner.py`, `require_admin`, `401`/`403` | Yes |
| **F19** | Admin product CRUD | `COMPLETE` | BE (PR #29) + FE (PR #36) | Draft/active/archived CRUD + inventory summary | Yes |
| **F20** | Inventory operations & availability | `COMPLETE` | BE (PR #47) + FE (PR #52) | `FOR UPDATE`, server-side low-stock, movement history | Yes |
| **F21** | Admin dashboard & analytics | `COMPLETE` | BE (PR #53) + FE (PR #56) | IST buckets, gross/collected/net, bounded 5,000-row CSV | Yes |
| **F22** | Customer administration | `IMPLEMENTABLE NOW` | BE (PR #58) + FE PR #61 open | Rebase/merge PR #61 (`f3ad1e2`) | Yes |
| **F23** | Delivery dispatch (MVP WhatsApp) | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | BE `admin_delivery.py` (`0 B`) | Reduced MVP: WhatsApp dispatch summary generation + audit log (no driver fleet) | Yes |
| **F24** | Audit log & internal admin notifications | `COMPLETE` | BE (PR #62) + FE (PR #67) | Redacted audit log, active-admin notifications, read/read-all | Yes |
| **F25** | Online payment gateway | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | BE `payments.py` (`0 B`) | Requires Razorpay/gateway merchant keys & webhook secret | No |
| **F26** | COD order handling & collection | `COMPLETE` | BE (PR #65) + FE (PR #70) | Capture/refuse endpoints, `delivered` blocked until `captured` | Yes |
| **F27** | Refunds & gateway reconciliation | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | None | Depends on F25 gateway | No |
| **F28** | Coupons & promotions | `DEFERRED` | DB (`0006` `coupons`), BE `admin_promotions.py` (`0 B`) | Explicitly gated (`422`) until owner discount/stacking rules | No |
| **F29** | Customer wallet | `DEFERRED` / `CONTRADICTED` | DB (`0006` `wallets`) | Gated (`422`) in checkout; remove demo wallet UI in API mode | Remove demo UI (Yes) |
| **F30** | Referrals | `DEFERRED` / `CONTRADICTED` | DB (`0006` `referrals`) | Remove demo referral UI in API mode | Remove demo UI (Yes) |
| **F31** | Internal website notifications | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | DB (`0006` `notifications`), BE `notifications.py` (`0 B`) | Customer order-status in-app notifications + retention policy | Yes |
| **F32** | WhatsApp & phone contact | `BLOCKED BY CUSTOMER/OWNER DECISION` | FE PR #42 open; `business.ts` | Owner must approve real phone/WhatsApp/email/FSSAI/address | Yes (once owner provides data) |
| **F33** | Legal pages & policies | `BLOCKED BY CUSTOMER/OWNER DECISION` | Placeholder `business.ts` | Owner must approve legal entity, FSSAI, refund/privacy copy | Yes (once owner provides copy) |
| **F34** | External email/SMS/monitoring | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | None | Requires SMTP/Resend/SES, SMS, Sentry DSN | No |
| **F35** | Backup & restore | `IMPLEMENTABLE NOW` | None | Add `pg_dump`/`pg_restore` scripts + tested restore drill | Yes |
| **F36** | Frontend API-mode decoupling | `IMPLEMENTABLE NOW` | Partial across FE | Remove remaining demo `AppStoreContext` calls in API mode (`StoreHeader`, `HarvestBeltSection`, `SeasonalRecipesSection`, `Wallet`/`Referrals`) | Yes |
| **F37** | Unapproved claims & fake social proof | `CONTRADICTED` | `brandClaims.ts`, `HomePage.tsx` | Remove/gate unapproved claims (`approved: false`), fake testimonials, fake dish ratings | Yes |
| **F38** | Secure config & secrets | `COMPLETE` | BE (`config.py`, PR #64) | Production fail-closed validation & redaction | Yes |
| **F39** | Security controls, privacy & auth | `IMPLEMENTABLE NOW` | BE (`csrf.py`, `rate_limit.py`, PR #68) | **Gap:** `extract_client_ip` blindly trusts `X-Forwarded-For` without trusted proxy list; in-memory limiter is single-process only | Yes (fix `X-Forwarded-For` + document single-process MVP) |
| **F40** | CI/CD deployment pipeline | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | CI (`backend-ci.yml`, `frontend-ci.yml`) | Add build/deploy/migrate workflow once hosting target (`F41`) is chosen | Depends on F41 |
| **F41** | Hosting, domain, TLS & managed DB | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | None | Owner must provision VPS/PaaS, domain, TLS, managed PostgreSQL | Owner action |
| **F42** | Release readiness & smoke checks | `COMPLETE` | BE (`release_smoke_check.py`, PR #72) + `infra/` (PR #73/#74) | Alembic single-head, DB readiness, live smoke suite | Yes |

---

## 3. Production Shortcuts Audit (Zero-Shortcut Policy)

1. **`F39` Rate Limiter (`backend/app/core/rate_limit.py`)**:
   - **Current state:** `SlidingWindowRateLimiter` uses an in-memory `OrderedDict` (`max_buckets=10_000`) per Python process.
   - **Required architecture:** Safe **only** for a **single-process MVP** (`uvicorn --workers 1`). **Redis / shared rate-limit storage** is mandatory before running multiple workers or horizontal scaling.
   - **Trusted Proxy / `X-Forwarded-For` (`rate_limit.py:86-95`):** Currently trusts the first IP in `X-Forwarded-For` unconditionally, allowing trivial IP spoofing to bypass rate limits. Must be hardened with `TRUSTED_PROXY_IPS` (only honor `X-Forwarded-For` when `request.client.host` is in trusted proxies).
2. **Local vs. Hosted PostgreSQL & Backups (`F35`, `F41`)**:
   - Local Docker PostgreSQL (`infra/docker-compose.yml`) is for development only. Hosted production requires managed PostgreSQL (SSL/TLS) + `pg_dump` / `pg_restore` backup/restore scripts and a verified restore drill (`F35`).
3. **Fake/Demo Data Leakage (`F01`, `F36`, `F37`)**:
   - `frontend/src/config/business.ts` (`10023000000000 (Demo Placeholder)`, `.demo` email/phone/socials) and `brandClaims.ts` (`approved: false`) + `HarvestBeltSection` fake ratings/prices must be gated/replaced before public launch.

---

## 4. Engineering-Default Contracts (Unblocked for Immediate Implementation)

- **F12 — Configurable PIN Serviceability**:
  - Add `serviceable_pincodes` (PIN, zone label, `is_active`, `min_order_minor`, `created_at`/`updated_at`).
  - Default: **fail closed** (any PIN not explicitly enabled returns `serviceable: false`).
  - Admin endpoints (`require_admin`): `GET/POST/PATCH/DELETE /api/v1/admin/serviceability/pincodes` + audit logging.
  - Public endpoint: `GET /api/v1/serviceability/check?pincode=XXXXXX` (no fabricated ETA/charges).
- **F13 — Configurable Delivery Slots & Capacity**:
  - Add `delivery_slots` (label, start/end IST time, `max_orders`, `cutoff_minutes`, `is_active`).
  - Quote/Order validation (`FOR UPDATE` capacity check + IST cutoff check); default `is_active=false` until admin creates slots.
- **F23 — Reduced MVP: WhatsApp Dispatch Sharing**:
  - Admin endpoint `POST /api/v1/admin/orders/{order_id}/dispatch-message` (`require_admin`) returning a formatted WhatsApp dispatch summary (order number, items, address snapshot, COD amount due) + `AuditEvent` log. No driver-management platform.
- **F31 — Internal Website Notifications**:
  - Customer endpoint `GET /api/v1/notifications` + `POST /api/v1/notifications/{id}/read` (ownership-scoped to `current_user.id`, keyset paginated, `90`-day retention default).

---

## 5. Parallel Workstreams & Exact File Ownership (Zero Overlap)

| Workstream | Owner | Scope | Exact Owned Files |
|---|---|---|---|
| **WS-A: Security & Infra Hardening** | **Luffy** | `F39` trusted-proxy `X-Forwarded-For`, `F35` backup/restore scripts & drill | `backend/app/core/rate_limit.py`, `backend/app/core/config.py`, `backend/tests/unit/test_f39_security_controls.py`, `infra/scripts/backup_restore.py`, `infra/README.md` |
| **WS-B: F12/F13/F23/F31 Backend** | **Zoro** | Alembic `0007` + models + endpoints + live PG tests for F12, F13, F23, F31 | `backend/migrations/versions/20261210_0007_*`, `backend/app/models/serviceability.py`, `backend/app/models/delivery_slot.py`, `backend/app/api/v1/endpoints/{serviceability,admin_delivery,notifications}.py`, `backend/app/api/v1/endpoints/admin_orders.py` (dispatch only), `backend/tests/integration/test_f12_f13_f23_f31_live.py` |
| **WS-C: PR Review, Merge & Release Gate** | **Nami** | Merge PR #75, review/merge PR #61 after rebase, review WS-A/WS-B/WS-D, maintain `Santosh Frontend Handoff.md` | `docs/Santosh Frontend Handoff.md`, `docs/24-Hour-Production-Completion-Plan.md` |
| **WS-D: Frontend API-Mode Cleanup & Integration** | **Santosh** | Rebase PR #61, fix `F01`/`F03`/`F36`/`F37` demo leakage, wire F09/F12/F13/F23/F31 | `frontend/src/lib/api/*`, `frontend/src/components/storefront/{StoreHeader,StoreFooter,CategorySpotlightSection,HarvestBeltSection,SeasonalRecipesSection}.tsx`, `frontend/src/pages/store/{HomePage,OrdersPage,ProfilePage}.tsx`, `frontend/src/pages/admin/{AdminCustomersPage,AdminOrderDetailPage}.tsx` |

---

## 6. 24-Hour Execution Plan

- **Hours 0–2:** Nami merges PR #75 (F09 FE); Santosh rebases PR #61 (F22 FE) onto `main` (`58014df`) and Nami merges it.
- **Hours 2–8:** Luffy completes WS-A (`F39` trusted proxy + `F35` backup/restore); Zoro completes WS-B (`0007` migration + F12/F13/F23/F31 live PG tests); Santosh completes WS-D (`F01`/`F03`/`F36`/`F37` demo cleanup).
- **Hours 8–14:** Nami reviews & merges WS-A, WS-B, and WS-D sequentially, verifying CI after every merge and updating `Santosh Frontend Handoff.md`.
- **Hours 14–18:** Owner supplies production hosting/domain/TLS (`F41`), managed PostgreSQL, and approved `business.ts` / `F32` contact/legal values; Santosh updates `business.ts` & rebases PR #42.
- **Hours 18–22:** Deploy to staging/production, run `alembic upgrade head`, `create_owner.py`, `release_smoke_check.py --check-db --require-production`, and live `/health/ready` + E2E COD order smoke check.
- **Hours 22–24:** Execute backup/restore verification drill (`F35`), verify rollback procedure, and sign off on Release Gate.

---

## 7. Checklists & Release Gate

- **Local PostgreSQL Verification**: `db-up` → `db-migrate` → `db-health` → `db-smoke` → `pytest -q` (all pass, single Alembic head, `db-reset` refuses `production`/`staging`/remote hosts).
- **Hosted Deployment Prerequisites**: Managed PostgreSQL (TLS), `APP_ENV=production`, `APP_SECRET_KEY` (>=32 chars), `CORS_ORIGINS` (HTTPS only), `ALLOW_API_DOCS_IN_PRODUCTION=false`, `COOKIE_SECURE=true`, single-worker `uvicorn` (or Redis if multi-worker), `TRUSTED_PROXY_IPS` set.
- **Rollback & Emergency-Stop**: Tag release SHA prior to deploy; on failure, roll back container/service to previous tag, run `alembic downgrade <prev_rev>` only if schema-breaking, and disable traffic via reverse proxy.
- **Final Release Gate (ALL required)**:
  1. Single Alembic head & clean migration on local + hosted DB.
  2. `release_smoke_check.py --check-db --require-production` & `/health/ready` pass.
  3. Full backend PostgreSQL pytest + Ruff + `git diff --check` pass.
  4. Frontend `npm run build` + `npm test` pass.
  5. Zero unapproved placeholder legal/contact/FSSAI data (`business.ts`, `brandClaims.ts`).
  6. Backup & restore drill verified; secrets configured outside Git.
  7. All open PRs resolved/classified; remaining deferred features (`F08`, `F25`, `F27`, `F28`, `F34`) explicitly accepted by owner.

---

## 8. Copy-Paste Prompts for Remaining Workstreams

### For Luffy (WS-A: F39 Trusted Proxy + F35 Backup/Restore)
> On a new branch from `origin/main` (`58014df`), implement WS-A only: (1) add `TRUSTED_PROXY_IPS` to `backend/app/core/config.py` and update `extract_client_ip` in `backend/app/core/rate_limit.py` so `X-Forwarded-For` is only honored when `request.client.host` is in `TRUSTED_PROXY_IPS` (default empty), plus document single-process MVP vs Redis scaling; (2) add `infra/scripts/backup_restore.py` (`pg_dump` / `pg_restore` with non-production restore guard) and update `infra/README.md` with backup/restore verification steps; (3) add unit tests in `backend/tests/unit/test_f39_security_controls.py`. Run `ruff check`, `pytest`, and `git diff --check`, then open a PR targeting `main`.

### For Zoro (WS-B: F12, F13, F23, F31 Backend)
> On a new branch from `origin/main` (`58014df`), implement WS-B with Alembic migration `0007`: (1) F12 `serviceable_pincodes` model, admin CRUD (`/api/v1/admin/serviceability/pincodes`), and `GET /api/v1/serviceability/check` (fail-closed if PIN not enabled); (2) F13 `delivery_slots` model, admin CRUD (`/api/v1/admin/delivery/slots`), and `FOR UPDATE` capacity/cutoff validation; (3) F23 `POST /api/v1/admin/orders/{order_id}/dispatch-message` returning WhatsApp dispatch summary + `AuditEvent`; (4) F31 `GET /api/v1/notifications` and `POST /api/v1/notifications/{id}/read` scoped to `current_user.id`. Add live PostgreSQL tests, run `ruff check`, `alembic heads`, and `pytest`, and open a PR targeting `main`.

### For Santosh (WS-D: PR #61 Rebase + F01/F03/F36/F37 Cleanup)
> (1) Rebase `feat/F22-customer-administration` (PR #61) onto `origin/main` (`58014df`), resolve `frontend/src/lib/api/admin.ts` keeping F21/F24/F26 APIs intact, run `npm run build` and `npm test`, and push. (2) On a clean branch from `main`, remove demo `AppStoreContext` usage in `StoreHeader.tsx`, `HarvestBeltSection.tsx`, `SeasonalRecipesSection.tsx`, and `Wallet`/`Referrals` when `VITE_DATA_MODE=api`; fix `/category/juices` → `/category/juices-beverages` in `CategorySpotlightSection.tsx`; and gate unapproved `brandClaims.ts` / fake testimonials / placeholder `business.ts` values. Keep PR #42 on hold until owner-approved contact details are provided.

### For Nami (WS-C: PR Review & Release Gate)
> Review and merge PR #75 (F09 FE) and rebased PR #61 (F22 FE) sequentially, then review and merge WS-A, WS-B, and WS-D PRs one at a time, verifying CI on every merge commit and updating `docs/Santosh Frontend Handoff.md` after backend merges. Do not merge PR #42 until owner-approved contact details are confirmed.
