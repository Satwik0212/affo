# Annapurna (`Satwik0212/affo`) — Final Production-Readiness Audit & 24-Hour Completion Plan

> **Updated Status Notice (`main` @ `2d4626e`):** Since this `c0cb226` plan was written, **PRs `#75` (`F09`), `#61` (`F22`), `#83` (`F12`), `#87` (`F13`), `#89` (`F14`), `#90` (`F15`), `#91` (`F12`–`F15` checkout integration), `#84` (`F23`), `#86` (`F31`), `#85` (`F35`), and `#88` (`WS-FE-Storefront` demo-leakage cleanup)** have all been **merged into `main`**.
> Only **PR `#42` (`F32` WhatsApp & phone contact — blocked on owner details)** and remaining code/infra/legal gates (`F41` hosting/TLS, `workers/reservation_expiry.py` fix & cron, live PG verification, `image_url`/`.ilike()`/legal pages) remain open. See [COMPLETE_PROJECT_AUDIT_REPORT.md](COMPLETE_PROJECT_AUDIT_REPORT.md), [PROJECT_COMPLETION_TRACKER.md](PROJECT_COMPLETION_TRACKER.md), and [PRODUCTION_LAUNCH_CHECKLIST.md](PRODUCTION_LAUNCH_CHECKLIST.md).

**Verified Repository Baseline (at time of plan authoring):**
- **`origin/main` SHA:** `c0cb22666ffa588e69548c2cae8817e56b24317e` (includes PRs `#1`–`#74` + prior audit commit)
- **Alembic Head:** `0010_order_slot_snapshot` (single linear chain `0001` → `0010`)
- **F40 Note:** `infra/scripts/backup_restore.py` provides manual backup/restore/prune CLI tooling; automated off-host backup scheduling is not yet implemented and remains gated on `F41` hosting/infrastructure.
- **Feature Authority:** `docs/features_implementation.md` (`F01`–`F42`, exact 42 features)
- **Local PostgreSQL Tooling:** Docker Compose (`postgres:16-alpine`, `annapurna_local_pgdata`, non-privileged `annapurna_app`, fail-closed `db-reset`, LF-enforced `infra/init/01-init-app-user.sh`)

---

## 1. Maturity Separation & Executive Conclusion

We strictly distinguish five maturity states so no test-passing component is mislabeled as production-hosted:

1. **Code-complete:** Implemented across all required application layers (DB/API/FE/tests) with CI passing.
2. **Locally verified:** Verified end-to-end against local PostgreSQL (`db-up`, `db-migrate`, `db-smoke`, `pytest`, `npm run build`, `npm test`).
3. **Staging-ready:** All code, migrations, trusted-proxy hardening, backup scripts, and demo-data cleanup merged to `main`.
4. **Production-hosted:** Hosted infrastructure, DNS, TLS, managed PostgreSQL, rotated secrets outside Git, backup/restore drill, and `/health/ready` live on public HTTPS domain.
5. **Blocked by credentials/vendor/owner decisions:** Cannot ship without external accounts, credentials, legal copy, or policy sign-off.

### What Can & Cannot Be Production-Ready in 24 Hours
- **Achievable in 24 hours (Staging-Ready COD-Only Single-Process MVP):**
  - Merge open clean frontend PRs (**#75**, **#61**), remove remaining frontend storefront/demo leakage (`F01`, `F03`, `F06` fake ratings, `F29`/`F30` demo UI), harden `F39` trusted-proxy `X-Forwarded-For`, implement `F40` backup/restore scripts, and ship engineering-default PRs for `F12`, `F13`, `F23` (WhatsApp dispatch summary), `F31` (website notifications), and `F35` (non-tax order receipt/invoice download).
- **Explicit "Cannot Ship in 24 Hours" Blockers:**
  - **F08** (OTP account recovery — requires SMS vendor + DLT onboarding).
  - **F25** (Online payment gateway — requires Cashfree/gateway KYC, merchant keys, webhook secret).
  - **F27** (Refunds & gateway reconciliation — depends on `F25`).
  - **F28** (Coupons & promotions — deferred pending discount/stacking policy; `422` enforced).
  - **F29 / F30** (Wallet & referral rewards — deferred pending accounting/return-period policy; `422` enforced).
  - **F34** (External email/SMS/downtime alerts — requires SMTP/SMS/monitoring vendor credentials).
  - **F41** (Production hosting — **production hosting cannot be declared possible until the owner confirms/provisions hosting, DNS, TLS, managed PostgreSQL, secret store, off-server backup target, and deployment access**).
  - **Multi-worker / horizontal scaling of `F39`:** Current rate limiter is in-memory per process; **single-process MVP only** (`uvicorn --workers 1`) unless explicitly approved, and **Redis/shared storage is required before multi-worker or horizontal deployment**.

---

## 2. Exact Current Open PR Table

| PR | Title | Author | Branch → Base | Head SHA | Changed Files | CI Status | Mergeability vs `origin/main` | Classification & Next Action |
|---|---|---|---|---|---|---|---|---|
| **#75** | `feat(F09): complete customer profile and deletion requests` | `Santoshray-27` | `feat/F09-customer-profile-deletion` → `main` | `e256e0d8c097acb172d3143d5422b6ea1fe38525` | `auth.ts`, `profile.ts`, `ProfilePage.tsx`, `ProfileAndDeletion.test.tsx` | `Frontend build`: **success** (`CodeRabbit`: skipped) | `NO_CONFLICT` (`git merge-tree` exit `0`) | **1. Safe to review and merge now** |
| **#61** | `feat(F22): complete customer administration` | `Santoshray-27` | `feat/F22-customer-administration` → `main` | `f3ad1e2329ec9982b7e955125b19521eeb8819c8` | `admin.ts`, `AdminCustomersPage.tsx`, `AdminCustomersPage.test.tsx` | `Frontend build`: **success** (`CodeRabbit`: skipped) | `NO_CONFLICT` (`git merge-tree` exit `0`, rebased!) | **2. Safe after PR #75** (review & merge next) |
| **#42** | `feat(F32): complete WhatsApp and phone contact` | `Santoshray-27` | `feat/F32-whatsapp-phone-contact` → `main` | `70eed91004941dd84d9772dc40f60dc3e1e9513a` | `HelpDrawer*`, `StoreFooter.tsx`, `contact*`, `OrderDetailPage.tsx` | `Frontend build`: **success** (`CodeRabbit`: skipped) | Overlaps `StoreFooter.tsx` (F01) & `OrderDetailPage.tsx` (F17) | **6. Blocked by owner contact approval + rebase required** |

---

## 3. Corrected F01–F42 Status Matrix (`docs/features_implementation.md`)

Statuses: `COMPLETE`, `IMPLEMENTABLE NOW`, `IMPLEMENTABLE WITH ENGINEERING DEFAULTS`, `BLOCKED BY CUSTOMER/OWNER DECISION`, `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL`, `DEFERRED`, `CONTRADICTED`, `NOT STARTED`.

| ID | Feature | Status | Maturity Tier | Gaps / Missing Files / Blockers | 24h? |
|---|---|---|---|---|---|
| **F01** | Home page, brand content & navigation | `CONTRADICTED` / `IMPLEMENTABLE NOW` | Partial (FE) | Unapproved `brandClaims.ts` (`approved:false`), fake testimonials, placeholder `business.ts`, `StoreHeader` demo `AppStoreContext` search/cart | Yes (FE cleanup + owner copy) |
| **F02** | Product catalogue list | `COMPLETE` | Locally verified | BE (`products.py` PR #43) + FE (`ShopPage.tsx`) live API parity | Yes |
| **F03** | Categories, subcategories & navigation | `IMPLEMENTABLE NOW` | Partial | `CategoryPage.tsx` (PR #39) done; fix `/category/juices` → `/category/juices-beverages` in `CategorySpotlightSection.tsx` | Yes |
| **F04** | Product search, filters, sorting & pagination | `COMPLETE` | Locally verified | BE + FE (`ShopPage.tsx` PR #40) live API parity | Yes |
| **F05** | Product details, variants, images & video | `COMPLETE` | Locally verified | BE + FE (`ProductDetailPage.tsx` PR #41) live API parity | Yes |
| **F06** | Product reviews & ratings | `CONTRADICTED` / `DEFERRED` | DB `0006` only | `HarvestBeltSection.tsx` renders fake dish ratings (`4.8`–`5.0`); no review routes; eligibility/moderation deferred | Remove fake UI (Yes); Full F06 (No) |
| **F07** | Customer registration & login | `COMPLETE` | Locally verified | BE (`auth.py` PR #69) + FE live cookie auth, E.164 normalization, `429` rate limit | Yes |
| **F08** | OTP account recovery | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | Not started | Requires SMS/OTP vendor selection + India DLT onboarding | No |
| **F09** | Customer profile & deletion request | `IMPLEMENTABLE NOW` | BE verified; FE PR #75 open | Merge PR #75 (`e256e0d`) | Yes |
| **F10** | Saved addresses & default address | `COMPLETE` | Locally verified | BE (PR #46) + FE (PR #51) | Yes |
| **F11** | Persistent shopping cart | `COMPLETE` | Locally verified | BE (PR #48) + FE (PR #54) | Yes |
| **F12** | PIN-code serviceability | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | `serviceability.py` (`0 B`) | Add `serviceable_pincodes` table + `/api/v1/serviceability/check` + admin CRUD. **Default:** all unconfigured PINs = unserviceable until admin enables a PIN | Yes |
| **F13** | Delivery slots | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | `admin_delivery.py` (`0 B`) | Add `delivery_slots` table + admin CRUD + `FOR UPDATE` capacity/cutoff check. **Default:** no active slots until admin configures them | Yes |
| **F14** | Cart totals, coupon & checkout quote | `COMPLETE` | Locally verified | BE (PR #55) + FE (PR #59); `coupon_code` / `wallet_amount_minor` / `slot_id` gated `422` | Yes |
| **F15** | Checkout & order creation | `COMPLETE` | Locally verified | BE (PR #57) + FE (PR #60) | Yes |
| **F16** | Order confirmation & receipt | `COMPLETE` | Locally verified | BE (PR #45) + FE (PR #50) | Yes |
| **F17** | Customer order list, detail, timeline & cancel | `COMPLETE` | Locally verified | BE (PR #63) + FE (PR #66) | Yes |
| **F18** | Owner/admin authentication & protected area | `COMPLETE` | Locally verified | BE (PR #44) + FE (PR #49) | Yes |
| **F19** | Product CRUD, duplication & bulk editing | `IMPLEMENTABLE NOW` | Partial (CRUD complete) | `admin_products.py` (PR #29) + FE (PR #36) cover list/detail/create/edit; `/duplicate` & `/bulk` not yet implemented | CRUD done; Dup/Bulk optional |
| **F20** | Inventory, adjustment, low-stock & availability | `COMPLETE` | Locally verified | BE (PR #47) + FE (PR #52) | Yes |
| **F21** | Admin dashboard & analytics | `COMPLETE` | Locally verified | BE (PR #53) + FE (PR #56) | Yes |
| **F22** | Customer administration | `IMPLEMENTABLE NOW` | BE verified; FE PR #61 open | Merge PR #61 (`f3ad1e2`) | Yes |
| **F23** | Delivery personnel / MVP WhatsApp dispatch | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | `admin_delivery.py` (`0 B`) | Reduced MVP: WhatsApp dispatch message endpoint under `admin_delivery.py` (no driver app/fleet); writes `AuditEvent` | Yes |
| **F24** | Audit log & internal admin notifications | `COMPLETE` | Locally verified | BE (PR #62) + FE (PR #67) | Yes |
| **F25** | Payment method & gateway payment | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | `payments.py` (`0 B`) | Requires Cashfree/gateway merchant KYC & credentials | No |
| **F26** | COD order handling & collection | `COMPLETE` | Locally verified | BE (PR #65) + FE (PR #70) | Yes |
| **F27** | Refunds & payment reconciliation | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | Not started | Depends on `F25` gateway | No |
| **F28** | Coupons, manual discounts & thresholds | `DEFERRED` | DB `0006` (`coupons`), `admin_promotions.py` (`0 B`) | Gated `422`; deferred pending owner discount/stacking rules | No |
| **F29** | Wallet balance & transactions | `CONTRADICTED` / `DEFERRED` | DB `0006` (`wallets`) | Gated `422`; remove demo `WalletPage` / `AppStoreContext` leakage in API mode | Remove demo UI (Yes) |
| **F30** | Referral program & rewards | `CONTRADICTED` / `DEFERRED` | DB `0006` (`referrals`) | Remove demo `ReferralsPage` / `AppStoreContext` leakage in API mode | Remove demo UI (Yes) |
| **F31** | Website customer notifications | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | DB `0006` (`notifications`), `notifications.py` (`0 B`) | Canonical routes: `GET /api/v1/me/notifications` & `POST /api/v1/me/notifications/{notification_id}/read` (90-day retention default) | Yes |
| **F32** | WhatsApp & phone contact | `BLOCKED BY CUSTOMER/OWNER DECISION` | FE PR #42 open; `business.ts` | Placeholder `+91 98765 43210` / `.demo` email in `business.ts`; PR #42 held until owner approves real contact info & rebases | Owner input required |
| **F33** | Browser GPS, order coordinates & Maps | `NOT STARTED` (Optional MVP) | None | Optional lat/lng fields on address/order snapshot + Google Maps URL; exclude live driver tracking | Post-MVP / Optional |
| **F34** | External email/SMS/WhatsApp & downtime alerts | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | None | Requires SMTP/SMS/monitoring vendor selection & credentials | No |
| **F35** | Invoices & downloadable receipts | `IMPLEMENTABLE WITH ENGINEERING DEFAULTS` | `invoices.py` (`0 B`) | Non-tax order receipt download (`GET /api/v1/orders/{order_id}/invoice` JSON/HTML/PDF from immutable order snapshot; not labeled GST tax invoice until tax rules confirmed) | Yes |
| **F36** | Admin reports, CSV/Excel & full data export | `COMPLETE` (CSV MVP) | BE `admin_reports.py` (PR #53) + FE (PR #56) | Bounded 5,000-row IST-filtered formula-escaped `/orders.csv` complete; async multi-table export job optional | CSV MVP Complete |
| **F37** | Contact form & customer support request | `BLOCKED BY CUSTOMER/OWNER DECISION` | DB `0006` (`contact_requests`) | No HTTP endpoint (`contact.py` absent); requires owner recipient/SLA decision before enabling | Owner input required |
| **F38** | Secure application config & secrets | `COMPLETE` | Locally verified (`config.py`, PR #64) | Production fail-closed checks + `.env.example` | Yes |
| **F39** | Security controls, privacy & authorization | `IMPLEMENTABLE NOW` (Single-Process MVP Gap) | `csrf.py`, `rate_limit.py`, `main.py` (PR #68) | **Gap:** `extract_client_ip` (`rate_limit.py:86-95`) blindly trusts `X-Forwarded-For` without `TRUSTED_PROXY_IPS`. In-memory limiter is **single-process MVP only**; Redis required before horizontal scaling | Yes (`TRUSTED_PROXY_IPS` fix) |
| **F40** | Database backup, restore & retention | `IMPLEMENTABLE NOW` | Not started | Add `infra/scripts/backup_restore.py` (`pg_dump`/`pg_restore` + non-prod guard) & rehearse restore drill; off-server storage vendor still open | Local/VPS scripts (Yes); Off-server vendor (Owner) |
| **F41** | Hosting, domain, DNS, TLS & deployment | `BLOCKED BY EXTERNAL VENDOR/CREDENTIAL` | None | Owner must confirm/provision VPS/PaaS, domain, DNS, Let's Encrypt TLS, managed PostgreSQL, and deployment access | Owner action required |
| **F42** | CI, tests, release & client acceptance | `COMPLETE` (Local/CI) | `release_smoke_check.py`, `backend-ci.yml`, `infra/` (PRs #72–#74) | Local & CI smoke checks verified; live hosted production smoke check pending `F41` | Local/CI Complete |

---

## 4. Canonical Contracts, Shared-File Prevention & One Feature = One PR

- **Canonical F31 Route:** `GET /api/v1/me/notifications` (`is_read`, `cursor`, `limit`) and `POST /api/v1/me/notifications/{notification_id}/read`, mounted in `backend/app/api/v1/endpoints/notifications.py` (scoped to `current_user.id`, distinct from `F24` `/api/v1/admin/notifications`).
- **F23 Non-Overlapping Route:** Do **NOT** modify `backend/app/api/v1/endpoints/admin_orders.py` (owned by `F26`). Mount `POST /api/v1/admin/delivery/orders/{order_id}/dispatch-message` inside `backend/app/api/v1/endpoints/admin_delivery.py`.
- **Shared Files Requiring Sequential Merge Coordination:**
  - `backend/app/api/v1/router.py` (touched by F12, F13/F23, F31, F35 — merge sequentially!)
  - `backend/app/models/__init__.py` (touched by F12, F13 — merge sequentially!)
  - `backend/migrations/versions/*` (`0007_serviceability_pincodes` → `0008_delivery_slots` — strict linear chain!)
  - `frontend/src/lib/api/admin.ts` and `frontend/src/lib/api/orders.ts`
- **One Feature = One PR:** Every feature (`F12`, `F13`, `F23`, `F31`, `F35`, `F39`, `F40`, plus FE `F01/F03/F36`) gets its own isolated branch and PR.

---

## 5. Non-Overlapping Workstream Assignments

| Workstream | Owner | PRs (1 Feature = 1 PR) | Exact Owned Files (Zero Overlap) |
|---|---|---|---|
| **WS-PR-Merges** | **Nami** | Review & merge **PR #75** (F09), **PR #61** (F22), then all PRs below sequentially | `docs/Santosh Frontend Handoff.md`, `docs/24-Hour-Production-Completion-Plan.md` |
| **WS-F39-Proxy** | **Luffy** | 1 PR: `fix(F39): add trusted proxy IP validation for rate limiter` | `backend/app/core/config.py` (`trusted_proxy_ips`), `backend/app/core/rate_limit.py` (`extract_client_ip`), `backend/tests/unit/test_f39_security_controls.py` |
| **WS-F40-Backup** | **Luffy** | 1 PR: `feat(F40): add PostgreSQL backup and restore tooling` | `infra/scripts/backup_restore.py`, `infra/README.md`, `backend/tests/unit/test_f40_backup_tooling.py` |
| **WS-F12** | **Zoro** | 1 PR: `feat(F12): complete configurable PIN serviceability` (`0007`) | `backend/migrations/versions/*_0007_serviceability.py`, `backend/app/models/serviceability.py`, `backend/app/schemas/serviceability.py`, `backend/app/repositories/serviceability.py`, `backend/app/services/serviceability.py`, `backend/app/api/v1/endpoints/serviceability.py`, `backend/tests/test_f12_serviceability_live.py` |
| **WS-F13** | **Zoro** | 1 PR (after F12): `feat(F13): complete configurable delivery slots` (`0008`) | `backend/migrations/versions/*_0008_delivery_slots.py`, `backend/app/models/delivery_slot.py`, `backend/app/schemas/delivery.py`, `backend/app/repositories/delivery.py`, `backend/app/services/delivery.py`, `backend/app/api/v1/endpoints/admin_delivery.py`, `backend/tests/test_f13_delivery_slots_live.py` |
| **WS-F23** | **Zoro** | 1 PR (after F13): `feat(F23): add MVP WhatsApp dispatch summary` | `backend/app/api/v1/endpoints/admin_delivery.py` (dispatch route only), `backend/app/services/delivery.py`, `backend/tests/test_f23_dispatch_live.py` |
| **WS-F31** | **Zoro** | 1 PR: `feat(F31): complete website customer notifications` | `backend/app/api/v1/endpoints/notifications.py`, `backend/app/schemas/notifications.py` (or `audit_notifications.py`), `backend/app/services/notifications.py`, `backend/tests/test_f31_customer_notifications_live.py` |
| **WS-F35** | **Zoro** | 1 PR: `feat(F35): add downloadable order receipt/invoice` | `backend/app/api/v1/endpoints/orders.py` (`GET /orders/{id}/invoice` only), `backend/app/services/invoices.py`, `backend/tests/test_f35_invoice_live.py` |
| **WS-FE-Storefront** | **Santosh** | 1 PR: `fix(F01): remove storefront demo leakage and gate unapproved claims` | `frontend/src/components/storefront/{StoreHeader,CategorySpotlightSection,HarvestBeltSection,SeasonalRecipesSection}.tsx`, `frontend/src/pages/store/{HomePage,WalletPage,ReferralsPage}.tsx` |

*(Note: `router.py` and `models/__init__.py` additions are merged sequentially by Nami as each backend PR lands.)*

---

## 6. Realistic 24-Hour Execution Schedule

- **Hours 0–2 (Immediate):** Nami reviews & merges **PR #75** (`e256e0d`), verifies `Frontend build` CI, then reviews & merges **PR #61** (`f3ad1e2`), verifying `Frontend build` CI.
- **Hours 2–8 (Parallel Implementation):**
  - **Luffy:** `WS-F39-Proxy` PR + `WS-F40-Backup` PR.
  - **Zoro:** `WS-F12` PR (`0007`) + `WS-F31` PR + `WS-F35` PR (non-overlapping!).
  - **Santosh:** `WS-FE-Storefront` PR (remove demo leakage & gate unapproved `brandClaims.ts` / fake dish ratings / `/category/juices` bug).
- **Hours 8–12 (Sequential Backend Merges & Handoffs):** Nami merges `WS-F39-Proxy`, `WS-F40-Backup`, `WS-F12`, `WS-F31`, `WS-F35`, and `WS-FE-Storefront` one by one, updating `docs/Santosh Frontend Handoff.md`.
- **Hours 12–16 (Dependent Backend PRs):** Zoro opens `WS-F13` (`0008` on updated `main`), then `WS-F23`; Nami merges both sequentially.
- **Hours 16–20 (Owner Gate & Hosting Setup):** Owner provides `F41` hosting/DNS/TLS/managed PostgreSQL + `F32`/`F33` approved contact/legal values; Santosh updates `business.ts` & rebases PR #42.
- **Hours 20–24 (Staging/Production Verification & Release Gate):** Run `alembic upgrade head`, `create_owner.py`, `release_smoke_check.py --check-db --require-production`, `/health/ready`, `F40` backup/restore drill, and E2E COD checkout smoke check.

---

## 7. Final Release / No-Release Gate

Production deployment is **BLOCKED** until ALL items pass:
1. Single Alembic head verified on local & hosted PostgreSQL (`alembic upgrade head` from empty DB).
2. `release_smoke_check.py --check-db --require-production` and `GET /health/ready` return healthy.
3. Full backend PostgreSQL pytest suite, `ruff check`, and `git diff --check` pass on `main`.
4. Frontend `npm run build` and `npm test` pass on `main`.
5. `TRUSTED_PROXY_IPS` enforced for `X-Forwarded-For`; deployment confirmed single-worker (`--workers 1`) or Redis configured for `F39`.
6. Zero demo/placeholder legal, FSSAI, or `.demo` contact strings in `business.ts`, and zero `approved: false` claims rendered.
7. `F40` backup & restore rehearsal succeeds on an isolated database; secrets configured strictly outside Git.
8. All open PRs resolved; deferred features (`F08`, `F25`, `F27`, `F28`, `F29`, `F30`, `F33`, `F34`) explicitly accepted by the owner.

---

## 8. Copy-Paste Prompts for Each Workstream

### Luffy — `WS-F39-Proxy` (PR 1)
> Create a clean branch from `origin/main` (`c0cb226`). Implement F39 trusted-proxy hardening only: add `trusted_proxy_ips: list[str] = []` to `backend/app/core/config.py`, update `extract_client_ip` in `backend/app/core/rate_limit.py` to honor `X-Forwarded-For` ONLY when `request.client.host` is in `trusted_proxy_ips` (otherwise use `request.client.host`), and add unit tests in `backend/tests/unit/test_f39_security_controls.py` proving spoofed `X-Forwarded-For` headers from untrusted peers are ignored. Document single-process MVP vs Redis scaling. Run `ruff check`, `pytest`, and `git diff --check`, then open PR targeting `main`.

### Luffy — `WS-F40-Backup` (PR 2)
> Create a clean branch from `origin/main`. Implement F40 PostgreSQL backup/restore tooling only: add `infra/scripts/backup_restore.py` supporting `pg_dump` custom format, checksum verification, and `pg_restore` with strict fail-closed refusal against `APP_ENV=production` or non-local targets unless explicitly confirmed; document backup, retention, and restore drill steps in `infra/README.md`; add unit tests in `backend/tests/unit/test_f40_backup_tooling.py`. Run `ruff check`, `pytest`, and `git diff --check`, then open PR targeting `main`.

### Zoro — `WS-F12` (PR 1, Alembic `0007`)
> Create a clean branch from `origin/main`. Implement F12 configurable PIN serviceability only: add Alembic `0007_serviceability_pincodes` (`serviceable_pincodes` table), ORM model, admin CRUD endpoints (`/api/v1/admin/serviceability/pincodes` protected by `require_admin` + `AuditEvent`), and `POST /api/v1/serviceability/check` (fail-closed: unconfigured/inactive PINs return `serviceable: false`). Do not touch `admin_delivery.py` or `admin_orders.py`. Add live PostgreSQL tests, run `ruff check`, `alembic heads`, and `pytest`, and open PR targeting `main`.

### Zoro — `WS-F13` (PR 2, after F12 merges, Alembic `0008`)
> Create a clean branch from updated `main`. Implement F13 configurable delivery slots only: add Alembic `0008_delivery_slots` (`delivery_slots` table), ORM model, admin CRUD endpoints in `backend/app/api/v1/endpoints/admin_delivery.py` (`require_admin`), and `FOR UPDATE` capacity + IST cutoff checks (no active slots until admin creates them). Add live PostgreSQL concurrency tests, run `ruff check`, `alembic heads`, and `pytest`, and open PR targeting `main`.

### Zoro — `WS-F23` (PR 3, after F13 merges)
> Create a clean branch from updated `main`. Implement reduced-scope F23 WhatsApp dispatch summary only inside `backend/app/api/v1/endpoints/admin_delivery.py` (`POST /api/v1/admin/delivery/orders/{order_id}/dispatch-message`, protected by `require_admin`, returning formatted WhatsApp dispatch summary + `AuditEvent`). Do NOT modify `admin_orders.py` and do not add driver accounts or live tracking. Add live PostgreSQL tests and open PR targeting `main`.

### Zoro — `WS-F31` (PR 4)
> Create a clean branch from `origin/main`. Implement F31 internal website customer notifications using the canonical routes `GET /api/v1/me/notifications` (`is_read`, `cursor`, `limit`) and `POST /api/v1/me/notifications/{notification_id}/read` in `backend/app/api/v1/endpoints/notifications.py` (ownership-scoped to `current_user.id`, 90-day retention default). Add live PostgreSQL tests and open PR targeting `main`.

### Zoro — `WS-F35` (PR 5)
> Create a clean branch from `origin/main`. Implement F35 downloadable non-tax order receipt in `backend/app/services/invoices.py` and `GET /api/v1/orders/{order_id}/invoice` in `backend/app/api/v1/endpoints/orders.py` (ownership-enforced, rendered strictly from immutable order/address/item snapshots, clearly labeled Receipt rather than GST Tax Invoice). Add live PostgreSQL tests and open PR targeting `main`.

### Santosh — `WS-FE-Storefront` (1 PR)
> Create a clean branch from updated `main`. Fix storefront API-mode leakage (`F01`/`F03`/`F06`/`F29`/`F30`): fix `/category/juices` → `/category/juices-beverages` in `CategorySpotlightSection.tsx`; remove demo `AppStoreContext` calls in `StoreHeader.tsx`, `HarvestBeltSection.tsx`, `SeasonalRecipesSection.tsx` in API mode; remove fake dish ratings/testimonials and gate `approved: false` claims in `brandClaims.ts`; hide/disable demo Wallet/Referrals in API mode. Run `npm run build` and `npm test` in `frontend/`, and open PR targeting `main`. Keep PR #42 on hold until owner-approved contact details are supplied.
