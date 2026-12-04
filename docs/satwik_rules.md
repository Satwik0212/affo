# Satwik — Detailed Independent Work Rules

**Project:** Annapurna Farm Fresh & Organics  
**Repository:** `Satwik0212/affo`  
**Role lane:** Database, PostgreSQL, SQLAlchemy, Alembic, persistence and transaction integrity.  
**GitHub authority:** Satwik owns the repository. Santosh authors and opens PRs for Santosh-owned work; Satwik reviews and decides whether to merge. Satwik's own work is prepared on a branch and is submitted as its own PR for review/merge under the same repository-owner control.

This guide defines concrete phases, file boundaries, branch/commit/PR naming, independent work rules and delivery criteria. It does not authorize production data operations, spending, hosting changes or destructive Git/database commands.

---

## 1. Working agreement

Satwik may progress without waiting for Santosh's UI or endpoint implementation. Use approved API fixtures and typed service interfaces. Build/test persistence with a dedicated local/test PostgreSQL database and synthetic records. Do not work in Santosh-owned frontend files to unblock a feature.

Santosh may progress without waiting for Satwik's migration by using fixture-backed frontend/API work. If database behavior is missing, Satwik provides a schema/service contract and test fixture; he does not take over Santosh's pages. Each person can finish their lane and create a reviewable PR independently.

### Required collaboration points (not work blockers)

Only these changes require a brief contract agreement before dependent implementation:

1. Request/response DTO, money unit/currency, auth/session transport, state enum, inventory reservation behavior, deletion/retention, or provider webhook semantics changes.
2. A new field/table is required to satisfy an agreed endpoint fixture.
3. A shared file listed in both lanes needs editing.

When one is open, record the exact question, options, impact and recommendation. Continue unrelated database tasks, migration testing, fixtures, constraints and owned work while awaiting decision.

---

## 2. Satwik-owned paths

### Exclusive ownership — edit without Santosh changing these

```text
backend/app/db/**
backend/app/models/**
backend/migrations/**
backend/tests/db/**
backend/tests/test_migrations.py
backend/tests/test_*_persistence.py
backend/tests/test_*_concurrency.py
```

This includes SQLAlchemy Base/naming conventions, engine/session lifecycle, all ORM table definitions, Alembic environment/revisions, constraints/indexes and migration-focused tests.

### Satwik primary ownership — coordinate edits before touching

```text
backend/app/repositories/**
backend/app/services/inventory.py
backend/app/services/checkout.py
backend/app/services/orders.py
backend/app/services/payments.py
backend/app/services/wallet.py
backend/app/services/referrals.py
backend/app/core/config.py
backend/app/core/security.py
backend/pyproject.toml
backend/README.md
docs/database.md
```

Repositories/services may be shared with Santosh depending on the feature. Before editing a shared path, post a short note naming the exact file, function/interface and intended change. If the other lane is active in that file, create an interface/fixture proposal and keep working elsewhere.

### Files Satwik may not edit without explicit reassignment

```text
frontend/**
backend/app/api/v1/endpoints/**             # Santosh's assigned UI-facing routes
backend/app/schemas/**                     # shared API schema; coordinate first
backend/tests/api/**                       # endpoint tests owned with route feature
```

Do not edit, reformat or move these “just to make integration easier.” Request a precise contract change instead.

---

## 3. Task sequence with exact Git deliverables

The sequence follows architecture dependencies. Each task ends in its own commit and PR-sized change; multiple commits can be grouped only when they form one cohesive feature and do not combine unrelated migrations. The repository owner may adjust ordering based on actual branch state.

### S0 — Baseline audit (read-only)

**Do:** Confirm repo/branch/base SHA and working tree; inspect backend files, current Alembic heads, CI and PostgreSQL test availability; compare docs to code. Do not change code in this step.

**Deliverable:** paste/attach an audit note to the working issue/chat: current head, migration graph, missing pieces, local/test DB status (no credential values), and any blocking decision.

**Commit/PR:** none; this is a read-only checkpoint.

### S1 — Database foundation and clean migration path

**Do:** Configure Base metadata/naming, engine/session dependency, Alembic metadata loading and test DB setup. Verify baseline migration on an empty test database. Create DB runtime/migrator role documentation/grants only if hosting/permission plan is approved.

**Expected paths:** `backend/app/db/**`, `backend/app/models/__init__.py`, `backend/migrations/env.py`, `backend/tests/db/**`, migration test, backend setup docs/config.

**Do not:** Add speculative commerce tables or change health/API response behavior here.

**Commit title:** `feat(db): establish PostgreSQL and Alembic foundation`

**PR title:** `feat(db): establish PostgreSQL and Alembic foundation`

**PR description must include:** foundation scope; DB version used; migration head before/after; empty-database result; test DB setup; permissions/secret handling; files changed; exact commands/results; unresolved config decisions.

**Ready for PR when:** Fresh isolated PostgreSQL DB migrates to one intended head; app session lifecycle works; migration does not require Santosh's frontend/routes.

### S2 — Catalogue persistence

**Do:** Add approved category/product/variant/media-reference models, constraints, required indexes and migration. Map fields to already agreed catalogue fixtures. Add persistence tests for unique slug/SKU, publication status, variant price and FK/delete rules.

**Expected paths:** `backend/app/models/category.py`, `product.py`, `product_variant.py`, optional `product_media.py`; repository files in catalogue domain only if agreed; one `*_catalogue_*.py` Alembic revision; PostgreSQL persistence tests; `docs/database.md`.

**Do not:** Change frontend catalogue DTO or the existing admin form. If flat admin payload cannot map to variants, document that contract mismatch and continue model tests against the agreed normalized model.

**Commit title:** `feat(catalogue): add PostgreSQL catalogue schema`

**PR title:** `feat(catalogue): add PostgreSQL catalogue schema`

**Ready for PR when:** Migration works from empty and prior schema; tests exercise constraints; no API/frontend changes are needed for the schema PR to be reviewable.

### S3 — Identity, addresses and serviceability persistence

**Gate:** Confirm identity fields, auth transport, phone/email verification, deletion/retention and whether OTP is in scope. If unanswered, complete only independent tests/interfaces; do not freeze ambiguous columns.

**Do:** Add customer/admin persistence, addresses, delivery zones and related constraints only after decisions. Keep password hashes/session token hashes, never plaintext credentials.

**Expected paths:** identity/address/zone models; one scoped migration; DB tests; schema decision update. Auth routes remain in Santosh's lane unless reassigned.

**Commit title:** `feat(identity): add customer and address persistence`

**PR title:** `feat(identity): add customer and address persistence`

**Ready for PR when:** Principal uniqueness/ownership and FK behavior are tested; retention and nullable identifier policy are documented; no secrets included.

### S4 — Cart, inventory and quote persistence

**Gate:** Approve stock semantics (reserve/capture/release), reservation timeout, cart guest/auth policy, currency/price and delivery capacity rules.

**Do:** Add cart/item, inventory balance/reservation/movement and quote records in cohesive revisions. Implement persistence primitives for atomic adjustment/reservation; test concurrency with PostgreSQL. Publish typed interface and fixtures so Santosh can wire UI/API independently.

**Expected paths:** `backend/app/models/cart*.py`, `inventory*.py`, `checkout_quote*.py`; repository/service functions confined to these domains; migration revision(s); DB concurrency tests; `docs/database.md`.

**Commit title:** `feat(inventory): add transactional stock persistence`

**PR title:** `feat(inventory): add transactional stock persistence`

**Ready for PR when:** Parallel attempts cannot oversell in the test; movement/reservation effects are atomic and idempotent; quote fields match the shared fixture; no UI is required to validate persistence.

### S5 — Orders, idempotency and payment records

**Gate:** Approve order/payment state machines, provider, COD behavior, refunds, snapshot fields, tax/invoice requirements and retention. Do not add provider-specific columns based only on speculation.

**Do:** Add orders/items/status events/idempotency; later payment attempts/events/refunds if provider contracts are approved. Ensure snapshots remain immutable and provider event uniqueness is enforced. Provide transaction functions and tests to endpoint owner.

**Expected paths:** order/payment/idempotency models and repositories/services; migration revision(s); DB tests for rollback, duplicate keys, event dedup and allowed state transitions; `docs/database.md`.

**Commit titles:**

- `feat(orders): add order snapshots and state history`
- `feat(payments): add payment event persistence`

**PR titles:** match the corresponding commit title exactly.

**Ready for PR when:** Order create transaction can be exercised from a service test with synthetic data; duplicate provider event has one effect; amount/currency linkage is checked; endpoint/page work can land independently afterward.

### S6 — Wallet, coupon, referral and audit persistence (only approved scope)

**Gate:** Approve rules/amounts, eligibility, limits, expiry, reversal/refund and admin permissions. Optional tables remain uncreated until approved.

**Commit/PR titles:**

- `feat(promotions): add coupon redemption persistence`
- `feat(wallet): add append-only wallet ledger`
- `feat(referrals): add referral reward persistence`
- `feat(audit): record privileged admin changes`

Keep each PR independently reviewable; do not combine all optional domains into a “database complete” mega-PR.

### S7 — Staging schema verification and hosting readiness

**Do:** Test the release migration against a staging-equivalent PostgreSQL version, review lock/data risk, backup before staging migration, verify restore in isolated DB, check runtime/migrator grants and document production commands. This is not permission to run production migrations.

**Commit title:** `docs(db): document staging migration and recovery readiness`

**PR title:** `docs(db): document staging migration and recovery readiness`

**Ready when:** Empty install and upgrade path are reproducible, restore test recorded, RPO/RTO and host decisions listed (not invented), and production secrets are not present.

---

## 4. Commit and PR rules

### Branch naming

Use one branch per cohesive unit:

```text
feat/db-foundation
feat/catalogue-schema
feat/identity-schema
feat/cart-inventory-schema
feat/order-schema
feat/payment-schema
feat/wallet-ledger-schema
docs/db-hosting-runbook
```

If a name already exists, do not overwrite or force-push it. Ask repository owner or use a unique suffix such as `-satwik-<short-topic>`.

### Commit rules

- Commit only after reviewing staged paths and full staged diff.
- Commit title should exactly follow the task title above; append a narrow suffix only when splitting a task (e.g. `feat(catalogue): add product constraints`).
- No unrelated docs, frontend edits, generated caches, `.env`, DB dumps, node modules, `.venv`, passwords, real PII or provider payloads.
- Each commit must leave code/migration history understandable; do not amend/rewrite commits already pushed unless the repository owner requests it.

### PR rules

- Target the owner's explicitly agreed base branch, normally `main` only after it is confirmed current.
- PR title equals the task's prescribed title.
- Open PR after the task's acceptance checklist passes; do not wait for Santosh's separate feature if contracts/fixtures are stable.
- Keep PR open for owner review. Do not self-merge, close another developer's PR, or change repo settings.
- If repository owner asks Santosh to create the PR for a combined integration, give him the branch/commit SHA and a complete review note; do not copy migrations into his branch without explicit agreement.
- Include migration SQL/risk, exact head, tests/results, fixture mapping, rollback/forward-fix, open decisions and data safety notes.

## 5. Checks before every Satwik PR

- Confirm branch/base and clean working tree; no accidental unrelated changes.
- Check staged file list matches Satwik-owned paths; inspect full diff.
- Run `git diff --check` and scan for conflict markers.
- Run relevant backend formatting/lint/type checks configured by repo.
- Run PostgreSQL tests for constraints/concurrency; test clean `alembic upgrade head` and upgrade from predecessor.
- Inspect `alembic heads` and migration SQL; one expected head, no unreviewed destructive operation.
- Check `.gitignore` excludes `.env`, dumps, caches, virtualenv and generated files; do not reveal secret contents while checking.
- Report commands actually run, failures and skipped checks.

## 6. Work that must never be done without owner authorization

- Production database reset/drop/truncate/restore/migration or manual pgAdmin edits.
- Force-push, delete branch, merge PR, change default branch/protection, deploy, rotate production credentials, purchase hosting/provider plan.
- Add/remove paid service, introduce microservice/cache/queue or expose DB publicly.
- Change a shared API contract or business rule unilaterally.

## 7. Handoff template

```text
Task / phase:
Branch and base SHA:
Commit(s):
PR URL and exact title:
Files changed:
Migration revision / current head:
Tables, constraints and indexes:
Fixture/API compatibility:
Commands run and actual results:
Security/data risks:
Open decisions / blocked work:
What Santosh can continue independently:
Merge/deploy status (owner-controlled):
```

