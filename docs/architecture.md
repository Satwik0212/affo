# Annapurna Farm Fresh & Organics — Detailed System Architecture

**Purpose:** Define the complete target software architecture from customer browser through frontend, backend, database, integrations, deployment and operations. It is the technical companion to `concept_note_prd.md` and the phase roadmap.

**Repository:** `Satwik0212/affo`, monorepo with `frontend/` and `backend/`.

**Status:** React/Vite/Tailwind (`frontend/`) and Python/FastAPI/SQLAlchemy/Alembic/PostgreSQL (`backend/`) are implemented through **COD MVP code completion (`87.7%`)** as of `main` @ `2d4626e` (`19` mounted `/api/v1` routers, `10` linear Alembic migrations `0001`–`0010`, `32` tables). External hosting (`F41`), online payments (`F25`), refunds (`F27`), SMS/OTP (`F08`), external notifications (`F34`), loyalty (`F28`–`F30`), reviews (`F06`), contact endpoint (`F37`), and owner business/legal approvals remain unimplemented or blocked until approved. See Section 18 below for the verified runtime baseline vs. target architecture.

**Architecture recommendation:** Responsive web application + modular monolith backend + PostgreSQL system of record. Start with one application deployment and one DB. Add worker processes or independent services only when a real requirement and cost/operations plan justify them. See `microservices.md` for decision criteria.

---

## 1. Architecture objectives

1. Preserve the existing frontend design and user routes while replacing demo data feature by feature with real APIs.
2. Provide a clear boundary between browser UI, API contract, business logic, persistence and external providers.
3. Keep price, stock, authentication, authorization, payment and order status authoritative on the server.
4. Make critical workflows atomic, idempotent, auditable and safe under retries/concurrency.
5. Keep launch hosting and operations as small as possible while ensuring backups, security and recovery.
6. Support gradual delivery with fixtures/contracts so frontend and backend work can proceed independently.
7. Separate confirmed scope from proposals, placeholders and undecided business rules.

---

## 2. System context

```mermaid
flowchart LR
  Customer[Customer browser/mobile web] -->|HTTPS| Edge[DNS + TLS + reverse proxy/CDN as approved]
  Owner[Owner/admin browser] -->|HTTPS + admin authentication| Edge
  Edge -->|Static assets| Frontend[React + Vite frontend]
  Frontend -->|JSON REST /api/v1| API[FastAPI modular monolith]
  API -->|SQLAlchemy / private TLS| DB[(PostgreSQL)]
  API -->|HTTPS through adapters| Pay[Payment provider - undecided]
  API -->|HTTPS through adapters| OTP[OTP/SMS/email provider - undecided]
  API -->|HTTPS if selected| Media[Object/media storage - undecided]
  API -->|Outbox/worker when required| Notify[Messaging/notification provider - undecided]
  API -->|Directions/geocoding if approved| Maps[Maps provider - undecided]
  DB --> Backup[Encrypted off-host backups/PITR as available]
```

The CDN, static hosting, payment, OTP, media, maps and notification boxes are logical integration boundaries, not chosen vendors or confirmed purchases. A single-host deployment may combine reverse proxy, static frontend and backend process, but it must still protect PostgreSQL from public access and isolate backups off-host.

### 2.1 Actors

- **Customer:** browses public catalogue; after authentication manages own profile, addresses, cart, orders, payment/receipt, wallet/referral/reviews only if those features are enabled.
- **Owner/admin:** manages catalogue, stock, orders, approved promotions, customer support and reports within server-authorized scope.
- **System worker:** handles durable background jobs such as provider callbacks, outbox messages, expiry and reconciliation.
- **External provider:** payment/OTP/media/messaging/maps service; receives only data required for its integration.
- **Developer/operator:** deploys reviewed artifacts and migrations, monitors service and performs approved recovery. Production access is restricted and audited.

---

## 3. Deployment architecture

### 3.1 Environment separation

Use isolated **local**, **CI/test**, **staging**, and **production** environments. Each has its own database, credentials, provider sandbox/live keys, CORS origins, base URLs and log/backup policy. Production customer/payment data must not be copied to local or CI. Staging uses synthetic or irreversibly anonymized data and sandbox providers.

### 3.2 Logical deployment units

**Initial deployment (cost-conscious target):**

1. Frontend static build served by an approved static host or Nginx/reverse proxy.
2. One FastAPI application, run by a process manager/container and bound to private loopback or private network.
3. PostgreSQL hosted on a managed database or on a private, separately protected server/VPS arrangement selected by the owner.
4. Optional worker process using the same backend codebase and DB when durable asynchronous work is needed.
5. External encrypted backups, monitoring/logs and provider endpoints selected and costed before launch.

Hosting target is undecided. Host IT Smart VPS SM 2 was previously assessed as a candidate, not a confirmed purchase or final architecture. A single VPS can lower monthly infrastructure spend but is one failure boundary, requires patching and may be unsuitable for managed backups/availability requirements. Compare real pricing, network, data region, backup, restore, support, resource sizing and renewal terms at decision time.

### 3.3 Network zones

- Public internet can reach HTTPS edge only.
- Reverse proxy serves static content and forwards only intended API paths to FastAPI.
- FastAPI reaches PostgreSQL on a private interface/TLS path and approved outbound provider APIs.
- PostgreSQL port is not publicly open. Administrative DB access uses a restricted private/VPN/allowlisted path with MFA and named access.
- SSH/host administration is restricted, key-based and logged. Do not expose debugging consoles or admin-only operational endpoints publicly.

### 3.4 Process model

- FastAPI uses bounded worker count and a dedicated unprivileged service account/container.
- SQLAlchemy creates one engine/pool per process and request-scoped sessions; pool total must fit DB connection limits.
- Long provider calls use explicit timeouts and are not made while holding stock/order row locks.
- Alembic migration is a controlled release job, run once; web workers do not migrate at startup.
- Background work uses a durable outbox/worker when losing a job on process crash would harm order/payment/customer communication. A lightweight worker can initially share the same codebase and database.

---

## 4. Repository architecture and code boundaries

Target root organization:

```text
affo/
  frontend/
    src/
      app/ or App.tsx
      components/
      pages/
      store/                    # demo context; keep demo boundary explicit
      data/                     # synthetic/demo-only fixtures
      lib/api/                  # typed API client/adapters/DTOs
      config/                   # brand/business claims; production facts require approval
    public/
    package.json
  backend/
    app/
      main.py
      core/                     # config, security, logging, request context
      api/v1/                   # routers and endpoint handlers
      schemas/                  # Pydantic API DTOs
      models/                   # SQLAlchemy persistence models
      repositories/             # persistence queries
      services/                 # domain rules/use cases/transactions
      integrations/             # payment, OTP, media, maps, messaging adapters
      db/                       # engine/session/base
      workers/                  # outbox, expiry, reconciliation if enabled
    migrations/                 # Alembic environment and immutable revisions
    tests/
    pyproject.toml
  docs/
    concept_note_prd.md
    creative development phases.md
    backend_frontend_coordination_guide.md
    API contracts.md
    database.md
    microservices.md
    architecture.md
    securitypatches.md
    operations_runbook.md       # target operational doc
  .github/workflows/
```

This is a target organization. Keep current paths if already established; do not reorganize the frontend simply to match an example tree. Confirm actual file placement from the active checkout before tasks. `sources/` synced references in the Codex project workspace are not the application's repository.

### 4.1 Frontend layers

- **Pages/routes:** preserve current browser paths for home/shop/category/product/cart/checkout/order/account/admin.
- **UI components:** design-system elements, product cards, dialogs, forms, state feedback.
- **Demo store:** local demo context and seed data for demo mode only; never a production source of truth.
- **API client:** base URL, JSON/error parsing, request IDs/auth transport when finalized, timeout/abort behavior if adopted.
- **Feature adapters:** catalogue, auth, cart/orders and admin DTO transformations; API mode must fail visibly rather than silently falling back to fake data.
- **Configuration:** Vite public variables only. Never place DB/provider secret values in `VITE_*` build variables.

### 4.2 Backend layers

```text
HTTP router → authentication/authorization dependencies → Pydantic validation
            → domain service/use case → repository/SQLAlchemy → PostgreSQL
                                      ↘ provider adapter / outbox
```

- **Router:** parses/validates requests, resolves actor, calls service, maps result to DTO. No direct broad SQL or hidden business logic.
- **Schema:** explicit request/response allowlists aligned to frontend contract; no ORM leakage.
- **Service:** owns business rule, state transitions, authorization-sensitive workflow and transaction boundary.
- **Repository:** parameterized query/persistence helpers; no duplicate business policy.
- **Model:** database columns/relationships/constraints mirrored in Alembic.
- **Integration adapter:** provider-specific protocol isolated behind domain interface.
- **Worker:** claims durable outbox jobs, performs bounded work, retries idempotently, emits metrics.

### 4.3 Domain ownership and data authority

| Domain | Authoritative data | Main invariants |
|---|---|---|
| Identity | Customer/admin/session records | Secure auth, actor identity, revocation and ownership. |
| Catalogue | Categories/products/variants/media/claims | Only approved active products public; unique SKU/slug; no false claims. |
| Cart/checkout | Cart intent and quote snapshot | Client totals are untrusted; quote expires and is revalidated. |
| Inventory | Balance, reservation and movement ledger | No oversell; every change has one durable reason/event. |
| Orders | Header/item/address snapshots and state events | Immutable purchase facts; legal transitions only. |
| Payments | Attempts/provider events/refunds | Verified event, idempotent handling, reconciliation, no redirect trust. |
| Delivery | Zones/slots/assignments | Availability and capacity checked server-side. |
| Promotions/ledger | Coupon use/wallet/referral events | Atomic limits and immutable financial entries. |
| Admin/audit | Privileged actions/change history | Server-side permission; sensitive change is attributable. |

---

## 5. Frontend-to-backend contract architecture

### 5.1 API base and versioning

Normal API requests use the configured base (currently `http://localhost:8000/api/v1` in development). Routers mount business endpoints under `/api/v1` exactly once. The existing frontend health adapter calls root `/health`, which remains outside `/api/v1`. Do not change paths or casing without updating the adapter, API fixture, OpenAPI and docs together.

### 5.2 Contract requirements

- JSON fields remain snake_case where current API types specify snake_case.
- Money DTO is `{ amount_minor, currency }`; DB/API calculations use exact integer minor units, not float.
- Pagination is bounded and deterministic, with `items` and `next_cursor` where current type requires it.
- Time values are timezone-aware ISO-8601 strings.
- `204` endpoints return no body; client must not attempt JSON parse for 204.
- Errors use the frontend-understood envelope, e.g. `error.code`, `error.message`, optional `fields[{field,message}]`, and `request_id`.
- Success response schemas explicitly map fields; never expose password hashes, private stock/cost, session secrets, provider credentials, internal audit data or another customer's PII.
- API fixture examples are checked into the repository and used for both frontend mock behavior and backend contract tests.

### 5.3 Declared API groups

Existing adapters declare:

- Health: `GET /health`.
- Catalogue: `GET /api/v1/categories`, `GET /api/v1/products`, `GET /api/v1/products/{id}`, admin create/update product.
- Auth/profile: register, login, logout, `/me`, profile patch, deletion request (auth transport still needs decision).
- Cart/checkout/orders: serviceability check, cart read/upsert/remove, quote, create/list/detail/cancel order.
- Admin: order status change and inventory adjustment.

The visible UI has additional screens without complete declared adapters: admin dashboard metrics, admin order listing/detail, customer lookup, wallet/referrals, analytics, coupons, delivery personnel, reviews, payment intent/status/webhook, OTP, invoices, notification preferences and exports. Add these to the approved contract before backend implementation. A browser route is not an API spec.

---

## 6. Core data architecture

PostgreSQL is the durable system of record. Browser localStorage is not shared state. FastAPI uses SQLAlchemy sessions and Alembic-controlled migrations. Detailed table fields, constraints, delete policies and migration procedures are in `database.md`.

### 6.1 Persistence principles

- UUID/opaque IDs; FK constraints; unique/check constraints for non-negotiable invariants.
- UTC `TIMESTAMPTZ`; money as integer minor units with currency; no floating point totals.
- Purchase-time order item and address snapshots; catalogue edits never rewrite old orders.
- Inventory, payment and wallet ledgers are append-only histories; corrections are compensating events.
- Runtime DB role is least privilege, not schema owner or superuser; migration role is isolated.
- Customer deletion is a governed anonymization/retention workflow, not cascade deletion of financial history.
- One DB initially; avoid separate writable sources of truth for orders, inventory, payments or wallet.

### 6.2 Transaction ownership

Checkout orchestrates authoritative price, eligibility, stock/slot reservation, order snapshot, idempotency and initial event in a short DB transaction. Provider network calls happen outside long-held locks. Payment webhook processing verifies signature then persists unique event and state transition atomically. Inventory adjustment updates balance and movement/audit together. Wallet changes insert ledger and update cached balance under lock in one transaction.

---

## 7. Authentication and authorization architecture

### 7.1 Principal types

Customer and admin principals are distinct. Owner-only admin is the starting scope; roles may be expanded only after action-level permissions are designed. Customer UI state, route guards and `isAdminLoggedIn` demo flags do not secure backend endpoints.

### 7.2 Authentication transport decision

The current API client does not send `credentials: 'include'`, and login/register DTOs do not define a token/session response. Therefore auth integration is incomplete until the following are agreed and implemented together:

- Cookie session versus bearer token; session/token lifetime and revocation.
- CSRF strategy for cookies; CORS allowed origins; secure cookie attributes.
- Refresh rotation/token storage design if bearer tokens chosen.
- Customer and admin login policy, password hashing, OTP/account recovery, MFA requirements.
- Rate limits, lockout, generic auth errors and audit/log redaction.

Do not improvise persistence or browser secret storage while wiring UI.

### 7.3 Authorization flow

1. Middleware assigns request/correlation ID and applies security/config checks.
2. Auth dependency resolves principal from approved session/token or signed provider event.
3. Router applies endpoint scope (`public`, authenticated customer, owner/admin, provider webhook).
4. Service performs resource ownership and operation-specific permission checks.
5. Database query is constrained to principal/authorized resource; response schema exposes only allowed fields.
6. Sensitive admin command and resulting event/audit record commit transactionally.

Use safe 404/403 behavior to avoid resource enumeration where appropriate. Optional database RLS is not a substitute for tested application authorization.

---

## 8. End-to-end data flows

### 8.1 Product browsing

1. Browser requests `/api/v1/products` through API client.
2. FastAPI validates query, bounds page size and applies public status filters.
3. Catalogue service fetches product/variant/media projection with indexed query.
4. API serializes only public DTO fields and stable cursor.
5. Browser renders existing UI design; cache headers may be used only for public content and invalidated on catalogue change.

### 8.2 Account and address

1. Browser submits registration/login over HTTPS.
2. Auth validates/normalizes identity and throttles abuse.
3. Service stores password hash or verifies approved OTP; creates/revokes session per chosen transport.
4. Address operations resolve customer from principal, not request body; every query scopes to that customer.
5. Serviceability checks normalize postal code and consult active zone; GPS is optional and consent-controlled.

### 8.3 Cart and quote

1. Customer changes variant quantity; API validates principal, status and quantity bounds.
2. Cart persists selected variant and quantity, but no authoritative price/stock reservation.
3. Quote endpoint reloads active variants, current prices, delivery zone/slot, coupon/wallet intent and approved calculations.
4. Server returns line snapshots, totals, issues, quote ID and expiry.
5. Before order creation, every mutable fact is revalidated; stale quote or unavailable stock produces a safe conflict.

### 8.4 Order and payment

1. Client posts address/slot/payment intent and idempotency key, not trusted totals.
2. Service verifies actor/address, quote/cart, eligibility, inventory and slot capacity.
3. One transaction inserts idempotency record, reserves stock, writes order/address/item snapshots and initial event.
4. After commit, online payment initiation calls provider via adapter with unique provider idempotency reference; COD follows separately approved rules.
5. Browser return/redirect displays pending state until server-verified payment state is read.
6. Provider webhook signature is checked over raw body; unique provider event prevents repeat effect.
7. Reconciliation compares unresolved local payment/order state with provider truth and raises discrepancies.

### 8.5 Admin operation

Admin authenticates independently, then server verifies owner scope. Command-specific services validate changes and record actor/request/reason. Examples: product edit does not change stock; stock adjustment uses inventory movement; order transition follows state machine; refund/wallet changes create financial events. Admin frontend page visibility is not permission.

### 8.6 Notifications

When a committed event requires a message, transaction writes outbox record. Worker claims it, uses approved provider adapter, observes consent/templates, retries transient failure with bounded backoff and records result. Provider failure does not undo committed order. WhatsApp manual click-to-chat is distinct from automated business messaging.

---

## 9. API and backend module architecture

Suggested backend domains (files may evolve, but responsibilities stay separated):

```text
backend/app/
  api/v1/router.py
  api/v1/endpoints/{health,auth,catalogue,addresses,serviceability,cart,checkout,orders,payments,admin_*}.py
  core/{config,security,logging,request_context,errors}.py
  schemas/{common,auth,catalogue,cart,checkout,order,payment,admin}.py
  models/{customer,admin_user,category,product,variant,address,inventory,cart,order,payment,...}.py
  repositories/{catalogue,customer,inventory,orders,payments}.py
  services/{auth,catalogue,cart,checkout,inventory,orders,payments,promotions,wallet}.py
  integrations/{payments,otp,messaging,storage,maps}/
  db/{base,session}.py
  workers/{outbox,reconciliation,expiry}.py
```

Do not create placeholder endpoints that return success without state change. Only include modules/tables once feature scope and decision are approved. Keep provider SDK specifics inside adapters. Service interfaces should use typed input/output objects and avoid importing FastAPI request types into domain logic.

---

## 10. Failure handling and resilience

| Failure | Required behavior |
|---|---|
| Database unavailable | Fail write requests safely; readiness fails; no API-mode demo fallback or fake success. |
| Stale price/stock | Requote/revalidate; return stable conflict/issue and preserve cart intent. |
| Duplicate order request | Same key/body returns same order result; changed body with same key conflicts. |
| Payment timeout | Store pending attempt; show pending; reconcile with provider; never assume paid. |
| Duplicate/out-of-order webhook | Verify, deduplicate and apply only valid transition; preserve event for investigation. |
| Notification provider down | Keep order committed; durable retry and operator visibility. |
| Worker crash | Unprocessed outbox lease expires and is retried idempotently. |
| Bad admin mutation | Reject with safe validation/conflict; do not partially change state. |
| App deploy/schema mismatch | Use expand/contract migration; deploy compatible version or roll back app without destructive DB rollback. |
| Backup recovery | Restore isolated copy, verify data and reconcile external payments/messages before redirecting production traffic. |

All outbound network calls have timeouts. Retry only transient idempotent work with bounded attempts, backoff and jitter. Avoid cascading failure by isolating noncritical provider work from catalogue and core read flows.

---

## 11. Security architecture

- HTTPS only at public edge; secure headers, HSTS after TLS confirmed, request/body size limits and trusted proxy configuration.
- PostgreSQL private network, TLS where supported, separate app/migrator roles, no public port and no superuser runtime.
- Secrets held in protected deployment configuration; `.env.example` contains dummy values only; Vite variables are public.
- Strong password hashing; secure auth/session transport; CSRF protection if cookies; rate limits for auth and sensitive routes.
- Server-side owner checks, customer ownership checks, webhook signature verification and command-specific authorization.
- Pydantic and DB validation, parameterized SQL, safe URL/media validation and explicit response serialization.
- Money/stock/order/payment/wallet invariants enforced transactionally with constraints and append-only events.
- Logs redact credentials, OTP, cookies, tokens, provider payload secrets and unnecessary PII; errors hide stack traces/SQL.
- Data minimization, retention, deletion/anonymization and backup expiry documented.
- Dependency/security updates, secret rotation, access review and incident response are operational processes, not only code features.

Detailed controls and production checklist belong in `securitypatches.md`; table constraints and database roles belong in `database.md`.

---

## 12. Performance architecture

Start with bounded requests and a correctly sized single service/database:

- Paginate all large lists, set max limits, use DTO projections and avoid N+1 queries.
- Index measured query patterns and foreign keys; profile before/after with realistic staging data.
- Optimize/static-cache hashed frontend assets and resize/lazy-load product imagery.
- Use connection pools sized to `app workers × pool capacity`, below DB provider connection limits.
- Keep transaction duration short; lock rows in deterministic order; avoid provider calls within transactions.
- Cache only public catalogue/config with TTL and invalidation; never cache authority for stock, payment, wallet or authorization.
- Use outbox worker for durable asynchronous messages/reconciliation only when needed.
- Add CDN, Redis, separate search, read replica or independent services only after telemetry demonstrates need and monthly/operating cost is approved.

Define latency/error/availability goals from real expected demand; do not invent targets or claim a VPS spec guarantees performance. Track p50/p95 latency, DB time/pool wait, memory/CPU, disk, provider latency/errors and backlog.

---

## 13. Deployment and release architecture

### 13.1 CI

Pull request workflows should install reproducible dependencies, type-check/build frontend, lint/type-check/test backend as configured, run PostgreSQL-backed migration/contract tests, and validate migration heads. CI secrets are restricted; no live production DB or payment credentials in standard PR workflows.

### 13.2 Release steps

1. Review code and API/OpenAPI/fixture diff.
2. Build immutable frontend/backend artifacts and record version/commit.
3. Verify staging config, backup restore point and migration SQL.
4. Run Alembic migration once with migrator credentials.
5. Deploy compatible backend/frontend artifact.
6. Smoke test health, public catalogue, auth, cart/quote/order/payment sandbox, admin authorization and webhook.
7. Check logs/metrics/backups and reconcile test order.
8. Promote to production only after owner/client approval and production readiness gates.

### 13.3 Rollback

Rollback the app only when compatible with applied schema. Prefer forward-fix for production schema/data mistakes. Use expand → deploy compatible app → backfill → switch reads/writes → contract later for breaking schema changes. A DB restore can lose later valid orders/payments; recovery requires owner decision and external provider reconciliation.

---

## 14. Observability and operations

Minimum operational signals:

- API uptime/readiness, request count, latency percentiles, 4xx/5xx by route.
- DB connection utilization, pool wait, slow query count, deadlocks, disk and backup age.
- Payment initiation/webhook/reconciliation status, amount mismatches and pending age.
- Inventory reservation drift, negative/invalid attempts and low-stock thresholds.
- Worker/outbox pending age, retry attempts and dead-letter count.
- TLS/domain expiry, deployment version and Alembic head.

Use request IDs to connect proxy, API, DB operation logs and provider callbacks. Avoid logging full request/response bodies by default. Define alert threshold, response owner and runbook for each alert. A dashboard without an action path is not an operations plan.

Before production, document RPO/RTO, backup retention, restore test, incident steps, credential rotation, provider outages, payment reconciliation and support contacts. Provider snapshots alone are not considered a tested backup until restore is verified.

---

## 15. Architecture decisions and unresolved items

| Decision | Current position | Must be decided by |
|---|---|---|
| Backend shape | Modular monolith recommended | Keep unless measured extraction need. |
| Database | PostgreSQL selected; exact hosting not chosen | Owner/technical lead. |
| Auth transport | Not finalized; frontend adapter has integration gap | Owner + frontend/backend contract review. |
| Currency/tax/invoices | Currency example INR, but policy not finalized | Client/accounting/legal review. |
| Payment/OTP/messaging provider | Candidate/requirement only; no provider approved here | Owner after cost, terms and account review. |
| VPS/static/database hosting | Host IT Smart VPS SM 2 considered, not confirmed purchased | Owner after current cost/capacity/security review. |
| Queue/cache/search/CDN | Not needed by default; add based on measurement | Technical decision with cost approval. |
| Delivery zones/slots/driver flow | Scope direction exists, exact business rules open | Client/operations owner. |
| PII retention/GPS consent | Must be defined before production collection | Client/privacy/legal review. |
| RPO/RTO and monitoring | Required launch decisions, values open | Owner/operations owner. |

Record each final answer, approver/date, affected API/schema, cost and migration plan in a decision log. Do not convert a recommendation in this document into a purchased service or legal/business decision.

---

## 16. Architecture quality gates

### Before coding a feature

- Locate current frontend page, adapter and DTO.
- Confirm API fixture and database proposal.
- Confirm business rules, authorization, error/loading states and external provider requirements.
- Identify exact files and migrations; avoid overlapping edits to Alembic history.

### Before merging a feature

- Frontend/API contract matches fixture and OpenAPI.
- Backend authorization is tested beyond UI route guard.
- Database constraints and transaction/retry behavior are validated.
- Demo mode remains separate; API mode does not fake success.
- Provider callbacks/timeouts are tested where applicable.
- Migrations work on empty DB and prior schema; no secrets or demo business claims enter production data.
- Documentation accurately distinguishes implemented, proposed, deferred and decision-blocked work.

### Before hosting/launch

- Hosting/vendor/cost selected and paid/activated as required.
- Domain/TLS/private DB/secrets/least privilege configured.
- Backup restore and migration procedure rehearsed.
- Real legal/business/product content approved.
- End-to-end order/payment/COD/refund/reconciliation policy tested in sandbox and live readiness approved.
- Monitoring, alerts, support, incident response and recovery ownership confirmed.
- Owner/client accepts remaining limitations in writing.

---

## 17. Related documentation responsibilities

- `concept_note_prd.md`: product purpose, audience, brand feeling and scope boundaries.
- `creative development phases.md`: delivery sequence, phase goals, features, APIs, file groups and exit criteria.
- `backend_frontend_coordination_guide.md` and `API contracts.md`: exact frontend routes, API paths, DTOs and compatibility gaps.
- `database.md`: table fields, constraints, roles, migrations, backup and production database state.
- `microservices.md`: modular monolith choice, optimization guidance and extraction criteria.
- `securitypatches.md`: detailed threat controls and release security checklist.
- `operations_runbook.md` (to create): actual hosting-specific deployment, backup/restore, incident and provider reconciliation instructions.

When these docs disagree, verify current source code and approved client decisions, reconcile the API/data contract, then update all affected documents together. Do not let a roadmap or AI-generated proposal silently override working code or an approved business decision.

---

## 18. Verified Implementation Baseline (`main` @ `2d4626e`)

- **Implemented (`backend/app/api/v1/router.py`):** `19` mounted v1 router modules (`health`, `categories`, `products`, `auth`, `profile`, `addresses`, `cart`, `checkout`, `orders`, `admin_products`, `admin_inventory`, `admin_orders`, `admin_customers`, `admin_reports`, `admin_audit`, `admin_notifications`, `notifications`, `serviceability`, `admin_delivery`) backed by `32` PostgreSQL tables (`0001`–`0010`).
- **Unimplemented Stubs (`0` B):** `endpoints/{admin_promotions,payments}.py`, `integrations/{media,otp,payments}/base.py`, `workers/{exports,notifications,payment_reconciliation}.py`, and unused domain stubs for `wallet`, `referrals`, `reviews`, `promotions`, `pricing`, `refunds`.
- **Single-Process MVP Constraint (`F39`):** `backend/app/core/rate_limit.py` uses an in-memory `SlidingWindowRateLimiter`, limiting safe MVP deployment to `1` uvicorn worker unless backed by Redis.
- **Worker & Deployment Gaps (`F40`/`F41`):** `infra/scripts/deploy.sh` and `backup_postgres.sh` are `0` B; `infra/scripts/backup_restore.py` provides manual backup/restore CLI; `backend/workers/reservation_expiry.py` needs delegation to `app.services.orders.expire_stale_reservations` plus runtime cron/systemd scheduling before production launch.
- **Authoritative Current Reports:** [COMPLETE_PROJECT_AUDIT_REPORT.md](COMPLETE_PROJECT_AUDIT_REPORT.md), [PROJECT_COMPLETION_TRACKER.md](PROJECT_COMPLETION_TRACKER.md), and [PRODUCTION_LAUNCH_CHECKLIST.md](PRODUCTION_LAUNCH_CHECKLIST.md).

