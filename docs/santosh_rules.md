# Santosh — Detailed Independent Work Rules

**Project:** Annapurna Farm Fresh & Organics  
**Repository:** `Satwik0212/affo`  
**Role lane:** Existing frontend design, frontend API adapters, UI integration and specifically assigned UI-facing backend routes/schemas/services.  
**GitHub authority:** Satwik owns the repository and controls merge. Santosh authors and opens/updates PRs for Santosh-owned work. Satwik reviews and decides whether to merge.

This guide specifies work order, ownership, file boundaries, branch/commit/PR titles, checks and independent-work rules. It does not authorize production deployment, provider purchases or repository administration.

---

## 1. Working agreement

Santosh can finish frontend and assigned endpoint work without waiting for Satwik's database migration: use the approved API fixtures, OpenAPI/DTOs and repository/service interfaces. He may test UI and endpoint behavior with deterministic fixtures or a test repository while persistence work is in progress.

Satwik can complete schema, migrations and persistence tests without waiting for Santosh's page integration. He uses the same approved fixtures and does not edit Santosh-owned frontend files.

Each may continue independent work when a decision is open. Record the exact question, current contract, options, recommended choice, affected files, and what can continue meanwhile. Only stop work directly dependent on an unsafe or unknown contract.

---

## 2. Santosh-owned paths

### Exclusive ownership — Satwik must not change these without agreement

```text
frontend/**
frontend/src/**
frontend/public/**
frontend/package.json
frontend/package-lock.json
frontend/vite.config.ts
frontend/tsconfig*.json
frontend/.env.example                 # variable names/placeholders only
```

Includes routes/pages, components, styles, existing image/assets, demo store, fixtures, public API client/adapters and frontend build configuration. Preserve the current design unless the task explicitly requests a design change.

### Santosh primary ownership — backend files only when explicitly assigned

```text
backend/app/api/v1/endpoints/<assigned_feature>.py
backend/app/schemas/<assigned_feature>.py
backend/app/services/<assigned_feature>.py
backend/tests/api/test_<assigned_feature>.py
```

Examples of likely UI-facing assignments are catalogue routes, customer profile/address/serviceability, cart endpoints, selected admin reads and presentation/report APIs. The phase/PR scope must state exactly which backend paths are assigned. Santosh does not assume ownership of every backend endpoint simply because he also works on backend.

### Shared files — coordinate before editing

```text
backend/app/main.py
backend/app/api/v1/router.py
backend/app/core/config.py
backend/app/core/security.py
backend/app/repositories/**
backend/app/services/checkout.py
backend/app/services/orders.py
backend/app/services/inventory.py
backend/app/services/payments.py
backend/app/schemas/common.py
backend/pyproject.toml
backend/README.md
docs/API contracts.md
docs/backend_frontend_coordination_guide.md
```

Before touching a shared path, send a one-paragraph note naming file/function, current interface, exact change and owning PR. If the file is actively edited in the other lane, write a fixture/interface proposal and continue other tasks.

### Files Santosh must not edit without explicit reassignment

```text
backend/app/db/**
backend/app/models/**
backend/migrations/**
backend/tests/db/**
backend/tests/test_migrations.py
backend/tests/test_*_persistence.py
backend/tests/test_*_concurrency.py
```

These are Satwik's exclusive database/persistence paths.

---

## 3. Task sequence with exact Git deliverables

### T0 — Baseline, scope and preserve existing frontend

**Do:** Confirm current branch/base SHA and working-tree state. Inspect existing routes, pages, API adapters, API mode, demo mode, placeholders and current backend/API contracts. List exact screen states and endpoints missing for the chosen task. Do not redesign or move frontend files.

**Deliverable:** task note listing routes/files inspected, live-vs-demo behavior, contract gaps and approved task scope.

**Commit/PR:** none for a read-only audit.

### T1 — Frontend/API boundary corrections (only if required for selected feature)

**Do:** Keep network calls in `frontend/src/lib/api/**`. Correct adapter behavior, types, base URL/error handling only where needed for the task and coordinated with backend fixture. API mode must not silently fall back to fake success; demo mode must not hit live business endpoints.

**Potential files:** `frontend/src/lib/api/client.ts`, `config.ts`, `types.ts`, feature adapter, hook, `.env.example`, README. Do not rewrite unrelated API modules.

**Commit title:** `fix(frontend): align API client with approved contracts`

**PR title:** `fix(frontend): align API client with approved contracts`

**PR when:** relevant build/typecheck passes; fixtures verify request URL, casing, response/error shape and mode behavior; no db/model/migration changes included.

### T2 — Catalogue storefront integration

**Do:** Wire existing home/shop/category/detail pages to catalogue adapters according to approved fixture. Preserve visual design. Handle loading, empty, unavailable, missing product, API error, retry and stale request. Keep demo fixtures for demo mode.

**Expected paths:** `frontend/src/pages/store/HomePage.tsx`, `ShopPage.tsx`, `CategoryPage.tsx`, `ProductDetailPage.tsx`, `frontend/src/components/storefront/**`, `frontend/src/lib/api/catalogue.ts`, `types.ts`, `useCatalogueData.ts` (only actual needed files); assigned catalogue endpoint/schema/service files if included in task.

**Commit title:** `feat(catalogue): integrate storefront with catalogue API`

**PR title:** `feat(catalogue): integrate storefront with catalogue API`

**PR body:** exact pages/routes; endpoints and fixture; category slug/ID mapping; variant mapping; checks/results; demo/API behavior; screenshots; missing media/search/backend persistence gaps.

**Independent of Satwik:** UI and endpoint contract tests run against fixtures. Persistence is listed as a dependency only if Satwik's branch is not yet merged; do not copy his model/migration files.

### T3 — Customer identity, profile and address UX

**Gate:** Auth transport and response/session behavior must be approved. Current client doesn't send cookie credentials and auth adapters do not define a complete login session; do not pretend authentication is complete before this is resolved.

**Do:** Implement account/login/register/profile/logout states against fixture; protect frontend navigation for UX only; implement saved address forms and ownership-safe error handling. OTP UI only after provider and flow are approved. Keep secrets out of browser storage and logs.

**Expected paths:** `frontend/src/pages/store/AccountPage.tsx`, `ProfilePage.tsx`, shared form/components, `frontend/src/lib/api/auth.ts`, `client.ts`, address adapter/types; assigned auth/profile/address route/schema/service files only if explicitly included.

**Commit title:** `feat(account): integrate profile and address flows`

**PR title:** `feat(account): integrate profile and address flows`

**Ready for PR when:** approved session behavior is implemented/tested or explicitly marked mocked; direct API authorization is covered in assigned endpoint tests; no database ownership paths changed.

### T4 — Cart and quote UX

**Do:** Wire cart quantity, remove, empty, stale price/unavailable item, serviceability and quote summary behavior to exact fixtures. Do not compute authoritative totals in React. Client sends user intent, backend returns totals.

**Expected paths:** `frontend/src/pages/store/CartPage.tsx`, `CheckoutPage.tsx`, cart/checkout components, `frontend/src/lib/api/orders.ts` (or agreed feature adapter), types; assigned cart/quote endpoints/schema/service only if included.

**Commit title:** `feat(cart): integrate persistent cart and checkout quote`

**PR title:** same as commit title.

**PR body:** fixture and API list; total display/rounding source; loading/conflict behavior; persistent vs mocked state; Satwik persistence dependency; checks/screenshots.

### T5 — Order and payment UI/API integration

**Gate:** Final order/payment statuses, provider, checkout idempotency behavior, cancellation/refund/COD rules and endpoint contracts approved. A payment provider redirect does not count as payment success.

**Do:** Implement checkout submission, order success, history/detail, cancel states and payment status against server-authoritative DTOs. Generate/retain idempotency key per submit attempt per contract. Do not add fake payment success.

**Expected paths:** `frontend/src/pages/store/CheckoutPage.tsx`, `OrderSuccessPage.tsx`, `OrdersPage.tsx`, `OrderDetailPage.tsx`, `frontend/src/lib/api/orders.ts`, payment adapter/types; assigned API route/schema/service and API tests only if scoped.

**Commit title:** `feat(orders): integrate checkout and order history`

**PR title:** `feat(orders): integrate checkout and order history`

If payment is separate, separate PR: `feat(payments): integrate approved payment flow`.

### T6 — Admin catalogue, inventory, orders and reports

**Do:** Integrate each existing admin page only to a declared endpoint. Add pagination/search/filters and precise loading/error/no-access states. Destructive/high-risk actions require confirmation, server permission and audit behavior. Bulk edit requires preview and validation results.

**Expected paths:** `frontend/src/pages/admin/**`, specific `frontend/src/lib/api/admin.ts`/feature adapters, shared table/forms; assigned admin endpoint/schema/service files. Never edit Satwik's models/migrations.

**Commit/PR titles by feature:**

```text
feat(admin): integrate product management
feat(admin): integrate inventory operations
feat(admin): integrate order management
feat(admin): integrate customer and reporting views
feat(admin): add validated bulk product editing
```

Open separate PRs by cohesive feature if review becomes too large. Do not claim unsupported dashboard/wallet/referral pages are live.

### T7 — Coupons, wallet, referrals, reviews and notifications

Implement only features explicitly approved for launch and only after corresponding policy/API fixture exists. Use distinct PRs:

```text
feat(coupons): integrate approved promotion flows
feat(wallet): integrate wallet balance and history
feat(referrals): integrate referral status and rewards
feat(reviews): integrate product review flow
feat(notifications): integrate approved customer messages
```

Never expose wallet balance edits, referral reward amounts, coupon eligibility or fake reviews to client authority.

### T8 — UI quality and release readiness

**Do:** Check responsive behavior of touched views; accessibility labels/keyboard/focus; safe display of errors; loading skeleton/empty states; no debug/demo credentials; no secret in built JS. Confirm production placeholder content has owner-approved replacements.

**Commit title:** `chore(frontend): prepare approved flows for production`

**PR title:** same. This is only used for a cohesive final UI cleanup; avoid a giant late PR by finishing quality in feature PRs.

---

## 4. API fixture and independent implementation method

For every feature, fixture includes:

- Exact method and path (including whether base `/api/v1` is implicit).
- Query/body fields, required/optional/null behavior, bounds and example.
- Success response, empty response, validation error, unauthenticated, forbidden, conflict, not found and server unavailable examples as relevant.
- Money units/currency, timestamps, pagination and status vocabulary.
- Auth actor, resource ownership, idempotency and side effects.
- Whether response is mock-only or backed by PostgreSQL/provider.

Santosh can deliver the full UI against fixture while Satwik implements database persistence. For endpoint development, use the agreed repository interface/test double until persistence is ready. Mark this clearly; do not merge temporary fake storage into production API code unless explicitly designed as a supported adapter.

---

## 5. Branch, commit and PR rules

### Branch naming

Use one task branch from the agreed base:

```text
feat/catalogue-ui
feat/account-address-ui
feat/cart-checkout-ui
feat/orders-ui
feat/admin-inventory-ui
feat/admin-orders-ui
feat/coupons-ui
feat/wallet-referrals-ui
fix/api-client-contract
```

If branch exists, do not overwrite or force-push. Ask Satwik or add unique suffix `-santosh-<short-topic>`.

### Required commit point

After one feature reaches its checklist—before beginning another unrelated feature—review the changed-file list and full diff, run relevant checks, then commit. Never wait to collect several unrelated features into one enormous commit. Suggested commit titles are the exact titles listed in Section 3.

### PR creation and ownership

1. Santosh pushes his task branch and opens a PR to the base branch Satwik has confirmed (normally `main`, but verify first).
2. PR title exactly matches the prescribed title for the task. If the task is split, use the listed feature-specific title.
3. PR body includes goal, routes/screens, APIs/fixture, exact changed files, demo/API behavior, backend/database dependency, checks actually run, screenshot/notes, known gaps and follow-up.
4. Santosh updates the same PR for review feedback and reports each addressed comment.
5. Satwik/repository owner reviews the full diff and controls merge. Santosh must not merge his own PR, change base branch without approval or close another PR.
6. Once merged, both sync the approved base before starting the next branch. If not merged yet, continue only in disjoint paths/branches and avoid depending on unavailable merged behavior.

Do not put Satwik's database models or Alembic revisions into Santosh's PR. Mention the dependency and link/branch SHA in the PR. The repository owner may request a combined integration PR, but that is an explicit exception.

### PR checklist

- [ ] PR title exactly matches its task title and base branch is verified.
- [ ] Only Santosh-owned or explicitly coordinated paths are changed.
- [ ] Complete diff reviewed; no `.env`, secret, dump, dependency/build output or unrelated formatting.
- [ ] `git diff --check`, conflict-marker scan and relevant frontend build/typecheck completed.
- [ ] Assigned backend endpoint tests/checks run; omitted checks disclosed.
- [ ] UI handles success/loading/empty/validation/auth/conflict/server error.
- [ ] Exact fixture/OpenAPI contract matches adapters.
- [ ] Demo mode and API mode behavior is explicit and no fake success exists.
- [ ] Design/routes preserved; visual changes have screenshot/manual evidence.
- [ ] DB/provider dependency and remaining gaps stated honestly.
- [ ] PR remains open for Satwik's review; not self-merged.

---

## 6. Do not do these things

- Do not edit Satwik-owned `backend/app/db/**`, `backend/app/models/**`, `backend/migrations/**`, or database tests.
- Do not change API payloads/status/money/auth behavior unilaterally.
- Do not make the frontend speak SQL or trust client totals, stock, role, payment success or wallet balance.
- Do not treat demo localStorage, seed data or admin flag as live/persistent/secure behavior.
- Do not commit credentials, real customer data, payment payloads, local `.env`, `node_modules`, `dist` or `.venv`.
- Do not invent legal details, claims, provider choice, business metrics or delivery promises.
- Do not introduce a paid service, microservice, queue, cache or redesign without approved need/cost.
- Do not push to `main`, force-push, merge/delete branches, change repo settings or deploy; repository owner controls those actions.

## 7. Santosh handoff template

```text
Task/phase:
Branch and base SHA:
Commit(s):
PR URL and exact title:
Screens/routes completed:
Exact files changed:
API endpoints and fixture version:
Demo vs API behavior:
Backend persistence/provider: real, test double, or pending
Checks run and actual results:
Screenshots/manual behavior notes:
Satwik-owned dependency (if any):
Open decisions and remaining gaps:
Ready for Satwik review: yes/no
Merge status (owner-controlled):
```

