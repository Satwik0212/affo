# Annapurna Farm Fresh & Organics — Microservices, Modularity and Efficiency Guide

**Purpose:** Explain which architecture concepts can make the backend faster, smoother and more reliable while avoiding needless infrastructure cost and complexity. This is a decision guide, not an instruction to split the application into separately deployed microservices.

**Current recommendation:** Start with a **modular monolith**: one FastAPI application, one PostgreSQL database, explicit domain boundaries, and provider adapters. Add only low-cost techniques that solve observed problems. Extract a service only when there is a measurable reason and an approved budget/operations plan.

**Status:** PostgreSQL + SQLAlchemy + Alembic and the FastAPI backend are selected/planned. Hosting provider, VPS purchase, external payment/OTP/messaging vendors, traffic volume and performance targets remain unconfirmed. “Free” tiers are not assumed to be free, permanent, sufficient, or approved.

---

## 1. What “microservices” means

A microservice is an independently deployed and operated application boundary, usually with its own API, data ownership, scaling/release lifecycle and failure modes. It is not merely a Python module, folder, router or class. Splitting one small backend into services adds network calls, deployment units, monitoring, secret management, inter-service authentication, retries, distributed tracing, data consistency concerns and operational work.

**Microservice architecture is not automatically faster or cheaper.** A network call to another service is usually more complex than an in-process function call. For Annapurna’s early stage, the most important performance and reliability gains are likely to come from correct queries, bounded workloads, safe transactions, optimized images, caching only where valid, timeouts and recoverable background work—not from creating many deployable services.

---

## 2. Recommended starting architecture: modular monolith

### 2.1 Shape

```text
One frontend build
      │ HTTPS
      ▼
One FastAPI deployable
  ├─ identity/auth module
  ├─ catalogue module
  ├─ cart/checkout module
  ├─ orders/fulfillment module
  ├─ inventory module
  ├─ payments module + provider adapter
  ├─ promotions/wallet/referrals (only when approved)
  ├─ notifications/outbox worker code (when required)
  └─ admin/reporting module
      │ SQLAlchemy over private network
      ▼
One PostgreSQL database (system of record)
```

Modules have clear interfaces and own their rules, schemas and persistence logic. They can be imported and called in-process; do not let every module write arbitrary rows in every other domain. Keep database transactions explicit and short. Begin with one deployable API, even if a lightweight worker process is later deployed from the same codebase.

### 2.2 Benefits for this project

- Lower hosting and operations burden than several separately deployed services.
- Simple local setup and fewer network failure points.
- PostgreSQL transactions can atomically create orders, snapshots, inventory reservations and audit/status events.
- Easier API contract review for a small team.
- Internal module boundaries keep later extraction possible without deciding on distributed infrastructure too early.
- One CI and deploy process can build the complete backend and run migrations in a controlled step.

### 2.3 Module boundary rules

- **Identity:** account/session/verification and actor resolution.
- **Catalogue:** categories, products, variants, approved media/claims.
- **Cart and checkout:** cart intent, serviceability checks, quote calculation and checkout orchestration.
- **Inventory:** balances, reservations, movements and adjustments.
- **Orders:** order snapshots and valid state transitions.
- **Payments:** provider adapter, payment attempts, verified events and reconciliation.
- **Fulfillment:** delivery slots, assignments and delivery lifecycle only as approved.
- **Promotions/ledger:** coupon eligibility/redemption, wallet ledger, referral rewards.
- **Notifications:** message intent, consent and delivery state; provider I/O outside critical transactions.
- **Admin/reporting:** privileged operations and read models/aggregates with audited actions.

Each domain exposes service functions/commands and typed schemas. Avoid circular imports and cross-domain ORM mutation. A checkout service may orchestrate inventory/order/payment interfaces, but the inventory module owns stock invariants and the order module owns order status transitions.

---

## 3. Low-cost performance improvements, in order

### 3.1 Bound work first

- Paginate product, order, customer, notification and audit lists; set a maximum page size.
- Bound search length, date-range filters, cart line count, order quantity, upload size, request body size and report rows.
- Use cursor/keyset pagination for frequently changing lists as scale requires.
- Return only fields required by the screen; do not serialize ORM objects or load entire tables.
- Avoid making one API call per product card. Return the needed catalogue projection in a paginated response.

### 3.2 Database query discipline

- Add indexes for measured filters, foreign key joins, stable ordering, unique keys and idempotency, not every field.
- Inspect SQLAlchemy-generated SQL for critical endpoints and use `EXPLAIN (ANALYZE, BUFFERS)` with representative staging data.
- Prevent N+1 queries with explicit eager loading or targeted join/projection queries.
- Keep transactions short and avoid external provider network calls while holding row locks.
- Use connection pooling sized to the actual host, app-worker count and database connection limit.
- Use PostgreSQL-native constraints and atomic conditional updates for invariants such as stock availability.

### 3.3 Frontend and static asset efficiency

- Keep the frontend as static assets when possible; serve via a low-cost static host or reverse proxy based on approved hosting choice.
- Compress/resize product images, use modern formats where browser support is acceptable, lazy-load below-the-fold images and define dimensions to reduce layout shifts.
- Avoid shipping unused large JS bundles; use existing route/component code splitting and measure before adding build complexity.
- Preserve caching headers for hashed static assets; use short/no-cache behavior for HTML if needed to avoid stale deployment entry points.
- Do not cache private customer/admin responses in a shared CDN cache.

### 3.4 Cache only safe, expensive reads

Start without a separate Redis service unless evidence requires it. In-process short TTL caching can help for immutable configuration in a single process, but it is per-process and may be stale across workers. PostgreSQL or HTTP cache headers may be enough for a small catalogue.

If a shared cache is added later:

- Cache only public, non-sensitive catalogue/lookup responses with explicit TTL and invalidation/version strategy.
- Never treat cache as authoritative for price, stock, wallet balance, payment state, order ownership or admin permission.
- Avoid caching serviceability/slot availability beyond a short safe window; always revalidate at quote/order.
- Include cache outage behavior (fallback to DB or safe failure), maximum memory, eviction policy, network protection, credentials and cost.
- Measure hit rate and DB savings before retaining the service.

### 3.5 Reliable asynchronous work

Use synchronous requests for work that must immediately determine the response, such as validating a quote or creating a durable order. Move slow/noncritical work—email/SMS dispatch, analytics aggregation, image transformations or reconciliation—to a durable worker when required.

For correctness without an expensive message broker at the beginning, consider a **transactional outbox** in PostgreSQL:

1. The request commits the business change and an outbox row in the same transaction.
2. A worker claims due rows with a lease/`FOR UPDATE SKIP LOCKED`.
3. It calls the provider with a stable idempotency key.
4. It records success or a bounded retry with exponential backoff and jitter.
5. After a configured attempt limit, it marks the event for operator review; it does not retry forever.

An outbox is still software to operate: worker health, backlog alerts, cleanup and poison-message handling are required. An in-process `BackgroundTasks` callback alone is not durable across crash/restart and must not be used for critical payment/order notification guarantees.

### 3.6 Timeouts, retries and circuit behavior

- Set connect/read timeouts on all provider and internal network requests.
- Retry only known transient failures and only when the operation is idempotent or protected by a provider idempotency key.
- Use bounded exponential backoff with jitter; cap total retry time and attempts.
- Do not retry validation, authentication, signature or permanent provider errors.
- Use circuit-breaking or temporary fail-fast behavior only when repeated provider failure harms the rest of the app; keep customer messaging honest.
- For payment uncertainty, persist pending state and reconcile. Never interpret timeout as success or failure without provider confirmation.
- Keep a provider outage from blocking catalogue browsing where independent.

---

## 4. Reliability concepts to use

### 4.1 Idempotency

Use persisted idempotency for order creation, payment initiation, webhook events, coupon redemption and wallet/referral entries. A retry with the same key and same normalized payload returns/continues the same operation; same key with changed payload conflicts. In-memory deduplication is insufficient across process restart or multiple workers.

### 4.2 Transaction boundaries and concurrency

Use one database transaction for coupled durable changes. Lock rows in deterministic order to reduce deadlocks. Use unique constraints as the final defense against duplicate records. Validate and update inventory with a locked row or atomic conditional statement. Keep external provider calls outside a long database transaction. Map deadlock/serialization failures to safe retry behavior only for idempotent workflows.

### 4.3 State machines

Represent order/payment/refund/inventory reservation states with explicit allowed transitions. Store transition events with actor/source, time, reason and request ID. Reject arbitrary status strings. Provider webhooks may be duplicated, delayed or out of order; state handlers must be monotonic or have a defined reconciliation path.

### 4.4 Graceful degradation

- If the payment provider is unavailable, do not present online payment as completed; preserve a recoverable pending attempt or offer an approved alternative.
- If analytics/reporting fails, core checkout should remain usable.
- If media host has a temporary issue, show a safe placeholder image.
- If notification delivery fails after an order is committed, keep the order and retry notification separately; do not roll back an accepted order because email failed.
- If PostgreSQL is unavailable, fail closed for writes and report service unavailability; never fake persisted success with local browser state in API mode.

### 4.5 Health and observability

Track request latency/error rate by route, DB pool saturation, slow queries, deadlocks, disk growth, backup completion, worker/outbox backlog, provider failure rate, payment reconciliation mismatch and inventory/wallet drift. Logs include request IDs and safe result metadata, not passwords, OTPs, session values, card data or full sensitive payloads. Health responses must not expose internal secrets or raw DB URLs.

---

## 5. External services and “no cost increase” rule

No third-party product can be promised as permanently free. Free-tier limits and pricing change, can restrict commercial use, may require a card, and may add egress/overage or support costs. Re-check current terms and quote at purchase time. Prefer existing hosting capabilities when adequate, and do not add a service without a need, approver and cost owner.

For every candidate integration, record:

- Required capability and why in-process/current hosting is insufficient.
- Data sent, sensitivity, region, retention, deletion/export process and consent.
- Current plan price, renewal price, quotas, overages, egress and expected monthly use.
- Failure behavior, rate limits, timeout, webhook security, idempotency and fallback.
- Credential storage/rotation, monitoring and who operates it.
- Exit plan to replace provider without rewriting domain logic.

Provider adapters keep vendor SDK and request shape outside business services. Likely adapter boundaries include payment, OTP/messaging, media storage, maps/geocoding and observability. Vendor choice is still open unless separately approved.

---

## 6. When to consider a separately deployed service

Extract only when at least one measurable trigger persists after simpler fixes:

- One domain needs a different scaling profile and is consuming a disproportionate share of CPU/memory/network.
- A provider integration repeatedly destabilizes the core API and cannot be isolated with timeouts/worker separation.
- Background processing volume cannot fit safely in the API process or a small worker from the same codebase.
- An independent release cadence is blocked by the rest of the application.
- Availability requirements require independent failure and scaling boundaries.
- A compliance or data-isolation rule requires a separate security boundary.
- There is an operator/team capacity and budget for service ownership, monitoring, on-call and deployment.

Do not extract based on fashionable architecture, theoretical future traffic, folder count or an unmeasured “microservice makes it faster” assumption.

### 6.1 Candidate extraction order (only if justified)

1. **Notification delivery worker:** Often the clearest first separation because provider latency is asynchronous and it can consume outbox events. Can initially be a separate process using the same repository/codebase, without a new database or broker.
2. **Image/media processing:** Consider only when uploads/transforms cause measurable API load; storage provider and egress costs apply.
3. **Search index:** Consider only when PostgreSQL search is demonstrably inadequate; maintain a source-of-truth sync and rebuild process.
4. **Reporting/read model:** Consider only when analytical queries harm checkout/catalogue latency; define freshness and reconcile to PostgreSQL.
5. **Payments:** Do not split merely for convenience. A separate payment service increases security and reconciliation surface; provider isolation may be enough.
6. **Orders/inventory:** Keep together initially because they share strong transaction and stock invariants. Splitting creates distributed consistency and compensation complexity.

### 6.2 Extraction requirements

Before extracting, write an ADR that includes business reason, current measurements, proposed SLO, API/event schema, data ownership, consistency model, auth between services, timeout/retry/idempotency behavior, deploy/rollback, monitoring, backup/restore, privacy, monthly cost and a migration/exit plan. The service must own its data; do not create two writable sources of truth for the same inventory/order/payment field.

---

## 7. Patterns to avoid at this stage

- One service/container/database per feature without scaling evidence.
- Kubernetes, service mesh, Kafka, Redis, Elasticsearch or paid APM solely because they are common in large systems.
- A new broker/cache/search service that adds a VPS, vendor bill, credentials and on-call burden without a measured benefit.
- Distributed transactions across payment/order/inventory databases.
- Synchronous provider calls inside a database transaction.
- Blind retries for order/payment operations.
- Cache as the authority for price, stock, wallet or payment state.
- A “free” hosting or messaging claim without checking current commercial terms and overages.
- In-memory background tasks for business-critical events.
- Direct database access from browser, Antigravity or frontend build.

---

## 8. Performance and scaling review checklist

Before buying or introducing infrastructure, measure:

- Product count, image sizes, expected daily orders and peak concurrent shoppers.
- p50/p95/p99 latency and error rate by critical endpoint.
- DB query count/time per page/API, slow query plans and connection pool wait.
- CPU, memory, disk/IO, network, DB connections and backup size/growth.
- Provider latency/failure rate, webhook backlog and retry count.
- Static asset/cache hit ratio and image transfer volume.
- Cost per month at expected average and peak, including backups, bandwidth, email/SMS/WhatsApp/payment fees and egress.

Then apply the simplest effective fix: reduce payload, add correct index, fix N+1, resize image, bound query, shorten transaction, adjust pool within limits, cache safe data, isolate worker, or scale current host. Re-measure after the change. Keep baseline and result in the PR/ADR.

---

## 9. Decision record template

```text
Decision ID / date:
Problem and evidence:
Current design and measured limit:
Options considered:
Chosen option and reason:
Monthly cost (current and expected peak):
Data sent/region/retention:
Failure, retry and idempotency behavior:
Security and access controls:
Monitoring and operational owner:
Migration/rollback/exit plan:
Approval:
Review trigger:
```

---

## 10. Summary recommendation

Use one modular FastAPI backend and PostgreSQL for the initial product. Keep modules well separated, use explicit transactions and database constraints, optimize measured queries and frontend assets, and add a transactional outbox/worker only when reliable asynchronous work is required. Keep integrations behind adapters. Add a separately deployed microservice only after a measured bottleneck or isolation need justifies its full recurring and operational cost. This gives the project a path to scale without paying the complexity tax before it has a real reason.

