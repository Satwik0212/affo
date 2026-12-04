# Annapurna Farm Fresh & Organics — Production Project Standard

**Purpose:** Define the production quality bar for a hosted, multi-user ecommerce application: scale target, engineering practices, security controls, verification, deployment preparation, operations, recovery and launch gates.

**Scale requirement:** The project owner has stated a target of **2,000 users at once**. This is a capacity target to design for and demonstrate with a documented workload and load test. It is not a guarantee made by this document, the programming language, the database, or an unverified VPS plan. “2,000 concurrent users” must be translated into realistic active sessions, request rates, traffic mix, checkout bursts and provider behavior before sizing.

**Current architecture baseline:** React/Vite frontend, Python/FastAPI backend, PostgreSQL with SQLAlchemy/Alembic; modular monolith recommended initially. Current repository has significant frontend design/demo behavior, but a production feature is complete only when its real API, persistent data, security and failure behavior are verified. Hosting/vendor/cost and many commercial policies are not yet confirmed.

**Status:** Production requirements and proposed engineering gates. Values marked “target proposal” require owner approval and must be measured against the selected host. This is not evidence that the current implementation is production-ready.

---

## 1. Production mindset

This is a customer-facing commerce product that will handle accounts, addresses, orders, inventory and potentially payments. A polished screen alone is not delivery-ready. Production quality means the system behaves correctly under normal use, retries, malformed requests, concurrent checkout, provider outages, deployment, restore and support operations.

The build must be:

- **Correct:** server owns price, stock, order, authorization and payment truth.
- **Secure:** access is constrained, secrets are protected, inputs are validated and sensitive data minimized.
- **Reliable:** failures are explicit, recoverable and do not fabricate success.
- **Scalable:** the 2,000-concurrent-user target is validated on realistic traffic and measured hardware.
- **Operable:** logs, alerts, backups, rollback/forward-fix and an owner for incidents exist.
- **Maintainable:** clear domain boundaries, migrations and contracts let the product evolve without fragile rewrites.
- **Honest:** demo features, placeholder claims, simulated payment and unselected providers are never described as live production behavior.

### 1.1 Definition of “production feature”

A feature is production only when its intended UI calls the documented API; backend validates and authorizes it; PostgreSQL persists it when required; external provider is verified where relevant; success and failure states are tested; logs contain no secrets; and deployment/recovery consequences are understood. Adapter code, a button, a localStorage record, a model class or a passing frontend build alone does not meet this definition.

---

## 2. Capacity target: 2,000 concurrent users

### 2.1 Define concurrency before sizing

“2,000 at once” can mean 2,000 open browser sessions, 2,000 users actively making requests, or 2,000 requests arriving simultaneously. These produce very different loads. Before selecting host size, write a workload profile including:

- 2,000 authenticated/anonymous sessions and the expected active fraction.
- Think time and session length (how often users browse, search, add to cart, checkout).
- Traffic mix: static assets, catalogue reads, search, auth, cart writes, quote, order create, admin and webhook calls.
- Peak arrival rate and burst shape (sale push, notification campaign, opening hour).
- Product catalogue and media volume; image sizes and caching assumptions.
- Order rate and checkout contention on popular variants/last-stock items.
- Database reads/writes per request and expected webhook retries.
- External provider latency, rate limits and outages.
- Growth horizon and expected geographic distribution/network latency.

Translate scenarios into requests per second (RPS), concurrent in-flight API requests, database connection demand and bytes/sec. Do not equate 2,000 browser sessions to 2,000 DB connections; the API must use bounded pooling and short transactions.

### 2.2 Capacity planning formulae (starting estimates only)

- Approximate active requests: `arrival_rate (requests/sec) × average_response_time (sec)` (Little's Law).
- Approximate API process capacity depends on CPU, memory, worker model, DB wait time and provider wait time; benchmark the real app rather than multiplying a marketing spec.
- Maximum DB connections must cover all API workers/pool limits, migration job and operational access while staying below the database host limit.
- Static asset traffic should be served/cached separately from API processes where cost and architecture permit.
- Provider-bound work should be isolated with timeouts and background processing when it does not need to block a user response.

Record assumptions and measured results; revise host sizing from evidence. A single small VPS or one database configuration must not be assumed to handle the target without measurement.

### 2.3 Service objectives (proposals to approve)

Set explicit targets before performance sign-off. Example initial targets for discussion, not a guarantee:

| Measure | Proposed initial target | How to assess |
|---|---|---|
| Public read endpoint latency | p95 ≤ 500 ms under agreed steady workload | Load test + production histogram; separate provider calls. |
| Core transactional endpoint latency | p95 ≤ 1,000 ms excluding declared provider redirect/wait | Checkout/cart/order load test. |
| Server error rate | < 1% during agreed load profile, excluding client errors/provider rejection | API metrics and load test. |
| Capacity | Sustain 2,000 concurrent sessions under approved mix without data corruption or unbounded queues | Load test at staging-like scale; report actual active request/RPS. |
| Data integrity | Zero oversell, duplicate order, duplicate reward or false payment success in defined tests | Concurrency, idempotency and reconciliation checks. |
| Recovery | RPO/RTO set by owner before launch | Restore rehearsal and incident drill. |

The owner must approve actual targets, test duration and acceptable failure behavior. Do not report pass/fail without preserving test profile, environment size, commit SHA and result summary.

---

## 3. Scalable code architecture

### 3.1 Start with modular monolith

Use one FastAPI deployable and PostgreSQL initially, organized into domains: identity, catalogue, cart/checkout, inventory, orders, payments, delivery, promotions/ledger, notifications and admin/reporting. Keep module interfaces typed and explicit. This supports multiple application workers and later domain extraction without early service/network overhead.

Do not create one microservice per screen or feature. Split only after telemetry demonstrates independent scaling, isolation or release needs and the team has budget/operations capacity. See `microservices.md` for decision criteria.

### 3.2 Stateless request handling

- API instances should be replaceable and not rely on in-process user/session/cart state.
- Store authoritative state in PostgreSQL or an explicitly approved shared service.
- Do not rely on a single process's memory for idempotency, locks, background jobs, OTP counters or checkout state.
- Static frontend assets should be immutable/versioned; app process restart should not erase business state.
- Session design must work across multiple API workers/instances. Decide cookie/session or token approach and test rotation/revocation.

### 3.3 API scalability rules

- Apply per-route request limits, maximum page sizes, bounded search length, body size and timeout budgets.
- Paginate all potentially large lists; use stable order and cursor/keyset pagination for changing feeds.
- Use explicit response DTOs and projection queries; avoid returning entire ORM graphs.
- Prevent N+1 queries; profile the SQL for product, order and admin screens.
- Set explicit connection/read timeouts for outbound services; bound concurrency to providers.
- Retry only transient/idempotent operations, with bounded exponential backoff and jitter.
- Pass request IDs through proxy, API and provider logs; do not log secrets or whole sensitive bodies.
- Implement graceful shutdown so requests/transactions finish or fail safely and workers release leases.
- Use compatibility-aware API changes; frontend contracts and API schemas evolve together.

### 3.4 Database scalability rules

- PostgreSQL remains the source of truth for inventory, orders, payments and wallet ledger.
- Normalize core business data; add indexes based on actual query/filter/order patterns and FK usage.
- Use integer minor units for money; never use binary float for authoritative totals.
- Use UTC `TIMESTAMPTZ`; convert to business timezone only for display and approved date rules.
- Keep transactions short, lock rows in deterministic order and never call a provider while holding a long database transaction.
- Use atomic conditional updates/row locks for inventory and wallet; constraints are final integrity guards.
- Use one SQLAlchemy engine per process and bounded pools; calculate total pool capacity across all workers/instances against DB limits.
- Test migrations on PostgreSQL of the production major version; SQLite is not a substitute for locking/JSONB/PostgreSQL-specific behavior.
- Profile slow queries with representative data; avoid premature partitioning, replicas or read models.
- Consider connection pooling proxy, read replicas, cache or search service only when measured resource limits justify cost and complexity.

### 3.5 Durable asynchronous processing

Use synchronous processing for immediate validation and durable order creation. Use a transactional outbox/worker for notifications, reconciliation, media processing or other work where a process crash must not lose the task. Workers must have:

- Durable task record and unique event/idempotency key.
- Lease/claim behavior safe across multiple workers.
- Bounded retry/backoff and a visible exhausted/dead-letter state.
- Metrics for queue depth, oldest pending item, attempt count and processing failures.
- Graceful shutdown and safe retry after crash.
- Payload minimization and no secrets/needless personal data.

Do not introduce Kafka, Redis, a paid queue or separate worker host by default. A PostgreSQL outbox and small worker may suffice initially; verify it against real throughput and DB load.

---

## 4. Security baseline and patches that must exist

### 4.1 Authentication and sessions

- Passwords use a maintained adaptive hash (Argon2id or an approved equivalent), with safe cost configuration and rehash path.
- Never store plaintext passwords, OTP codes, reset tokens or raw session tokens. Store verifiers/hashes where appropriate.
- Use short-lived, revocable sessions or a reviewed access/refresh token design; define expiry, rotation, logout, password change and compromise revocation.
- If cookies are used: `Secure`, `HttpOnly`, appropriate `SameSite`, CSRF defense for state-changing requests, correct `credentials` client behavior and tight CORS.
- If bearer tokens are used: define storage/XSS mitigations, expiry, refresh rotation and revocation; do not casually persist long-lived tokens in localStorage.
- OTP/recovery: single-use, short expiry, attempt limit, rate limit, abuse monitoring, generic messages to prevent account enumeration, provider cost controls.
- Admin accounts are separate/privileged; use strong credentials and MFA if available/approved. Do not trust a frontend admin flag.

### 4.2 Authorization and ownership

- Deny by default; every endpoint declares public/customer/admin/provider scope.
- Verify customer ownership on every address, cart, order, wallet, notification and deletion resource query.
- Verify owner/admin permission server-side for every `/admin/*` endpoint including direct HTTP calls.
- Do not accept `role`, `customer_id`, payment state, inventory, totals or audit actor from untrusted body as authority.
- Enforce operation-level permissions for refunds, stock adjustments, coupon changes and wallet adjustments; add actor, reason and audit event.
- Return safe 404/403 without leaking another customer's data.

### 4.3 Input, output and web security

- Validate all path/query/body values with strict types, bounds, allowlisted enums and unknown-field policy.
- Use parameterized queries/SQLAlchemy expressions; protect against injection.
- Escape user-generated text on render; never accept arbitrary HTML or iframe markup for product media.
- Restrict CORS to exact production origins; never use wildcard with credentials.
- Enforce HTTPS, security headers, HSTS after TLS validation, content security policy compatible with the frontend, referrer policy, frame protections and MIME sniffing protections.
- Set upload type/size limits, validate file content, use random storage keys and malware scanning if required by selected media provider.
- Rate-limit login, OTP, search, quote, order, coupon and admin mutation routes; use per-IP and per-identity controls where appropriate.
- Make errors safe and stable; production has debug disabled and never returns tracebacks, SQL or secrets.

### 4.4 Payment and money security

- Never store PAN/CVV. Use provider-hosted/approved payment flow.
- Verify webhook signatures against raw request bytes before any state mutation.
- Persist/deduplicate provider event IDs; match order/payment reference, exact amount and currency.
- Browser success/return URL is not proof of payment; fetch authoritative provider state or await verified webhook/reconciliation.
- Use idempotency for order/payment initiation/refund and prevent replay/double effects.
- Keep payment, refund and wallet ledger events immutable; correct with compensating records.
- Reconcile pending/captured/refunded local state with provider records and alert on mismatch.
- Store secrets in deployment secret store, not frontend variables, DB business tables, logs or Git.

### 4.5 Database, host and secrets

- PostgreSQL is not publicly reachable; app connects over private network/TLS.
- Runtime DB role is least privilege, not owner/superuser; migration role is separate and used only by deployment job.
- Restrict SSH/admin access; apply OS/security updates; firewall unnecessary ports; disable password/root SSH where supported.
- Protect production secrets with access control and rotation; separate dev/staging/prod values.
- Keep `.env` files, DB dumps, backups, keys, certificates and service-account files out of Git.
- Scan repository/build artifacts for secrets; inspect built frontend because all `VITE_*` values are public.
- Encrypt backups and restrict restore/delete access.

### 4.6 Privacy and data minimization

- Collect only data required for the feature. GPS is optional and requires purpose/consent; manual address entry remains possible.
- Define retention and deletion/anonymization for accounts, addresses, orders, payment references, OTP, logs, notifications, provider payloads and backups.
- Do not cascade-delete records needed for financial/order/legal retention; handle deletion requests through a controlled workflow.
- Restrict support/admin views to necessary fields and audit sensitive reads/changes where appropriate.
- Do not use production PII in local development, screenshots, fixtures, AI prompts or public issue trackers.
- Publish accurate privacy/terms/returns/refund and customer-contact information before launch; obtain appropriate business/legal review.

---

## 5. Failure and consistency requirements

| Scenario | Required production behavior |
|---|---|
| PostgreSQL outage | Fail writes safely; readiness reports unavailable; no localStorage fallback in API mode. |
| Price or stock changed after cart | Quote/order revalidates and returns a clear conflict/refresh path. |
| Two users attempt last unit | At most one succeeds; no negative stock; rejected order is not presented as confirmed. |
| Browser retries order request | Persisted idempotency returns original result for same request; changed payload conflicts. |
| Payment provider times out | Record pending attempt; show pending; reconcile; never infer success. |
| Duplicate/out-of-order webhook | Verify signature, deduplicate, apply valid transition once, record anomaly for reconciliation. |
| Notification service fails | Order remains committed; message is retried durably and surfaced operationally. |
| App process restarts | Durable orders, sessions (if selected), idempotency and jobs survive; graceful worker lease recovery. |
| Migration incompatible with old app | Expand/contract release or rollback application to compatible version; do not discard production data. |
| Backup restore | Restore isolated copy, validate, then reconcile payment/webhook/outbox state before traffic switch. |

All critical state transitions should be explicit and auditable. Avoid distributed transactions and duplicate sources of truth. Never turn uncertainty into a success response.

---

## 6. Testing strategy before delivery

Production testing is layered. Use synthetic data and provider sandbox/test environments. Each report must name commit SHA, environment, test profile, duration and result. Do not claim a test passed unless it was run.

### 6.1 Static and build checks

- Frontend typecheck and optimized production build.
- Backend lint, formatting, type/static checks as configured; dependency lock integrity.
- Dependency vulnerability scan and secret scan; triage findings, avoid blind breaking auto-upgrades.
- Migration lint/review; ensure one intended Alembic head and no unexpected destructive operation.
- Validate OpenAPI contract against committed fixtures and frontend TypeScript types.
- Check production bundle for localhost URLs, demo credentials, secret keys, placeholder legal details and accidental source maps if policy disallows them.

### 6.2 Unit tests

Test business calculations and boundaries: money rounding, discounts, delivery fees, minimum order, coupon eligibility, quantity bounds, state transitions, cancellation windows, wallet debit/credit, referral eligibility, session expiry and error mapping. Use approved rules; tests must not codify invented assumptions.

### 6.3 API/contract tests

For every endpoint, verify:

- Method/path/query/body and snake_case/nullability match fixture.
- Success and empty response shape/status.
- Validation, unauthenticated, forbidden, not-found, conflict, rate-limit and server-error envelope.
- Customer ownership and admin permission with positive and negative cases.
- Pagination bounds/stable ordering and idempotency headers.
- No internal fields, password hashes, tokens, private stock/cost or unrelated PII leak.
- CORS/auth/session behavior in browser-like integration environment.

### 6.4 Database and migration tests

- Fresh empty PostgreSQL DB upgrades to head.
- Prior supported schema upgrades successfully.
- Constraints reject negative stock/money, duplicate SKU/event/key, invalid FK and invalid state values.
- Delete/archive behavior preserves order/financial history.
- Database role tests prove runtime cannot DDL or access forbidden schema.
- Concurrent checkout for last stock cannot oversell; repeated idempotency/event requests have one effect.
- Transaction rollback leaves no partial order, stock, coupon, payment or wallet mutations.
- Backup restore is tested separately; a successful backup job alone is not enough.

### 6.5 Integration tests

- Frontend adapter against backend with test DB, not only mocks.
- Auth/session cookie/token lifecycle and CSRF if applicable.
- Payment provider sandbox initiation, verified webhook, invalid signature, duplicate event, delayed event, amount mismatch, timeout and reconciliation.
- OTP provider sandbox including rate limits, invalid/expired/replayed code and account-enumeration-safe response.
- Object/media upload validation and safe display if that feature is used.
- Notification/outbox retry after process restart if durable messaging is in scope.

### 6.6 End-to-end tests

Automate the critical user flows with synthetic accounts:

1. Browse catalogue/category/product and handle empty/unavailable result.
2. Register/login/logout and recover account if enabled.
3. Add/edit/remove cart items and verify changed price/stock handling.
4. Check delivery PIN/address/slot and quote total.
5. Submit COD/sandbox payment order, refresh confirmation, view history/detail and permitted cancellation.
6. Admin login, create/edit/archive product, adjust stock, process order transition and inspect audit result.
7. Verify customer cannot access another customer's address/order/wallet and customer cannot reach admin mutation.
8. Provider webhook retry does not double-settle, redeem, reward or notify.
9. Mobile/responsive layout and accessibility keyboard/focus for core journey.

### 6.7 Performance and capacity testing for 2,000 concurrent users

Create and approve a workload model before running:

- Steady load ramp to target, sustained target, and controlled spike above target to observe graceful degradation.
- Realistic mix of public catalogue, product detail, search, auth, cart, quote and order requests; do not simulate 2,000 users all doing one GET if real load is mixed.
- Separate warm-cache and cold-cache scenarios; include image/static requests or test them separately.
- Realistic catalogue/order data volume, popular-item skew and last-unit contention.
- Provider latency simulation/sandbox limits; do not bombard live payment/OTP services.
- Long enough duration to reveal connection leaks, memory growth, queue backlog and DB pool saturation.
- Verify result accuracy under load: no oversell, duplicate order, false paid state or lost event.

Capture concurrent sessions, active request concurrency, achieved RPS, latency percentiles, throughput, error rate, CPU/memory, DB connections/pool wait, DB query latency, disk/IO, worker queue backlog and provider latency. Use a staging-like instance; results from a developer laptop do not prove production host capacity. Test before and after fixes. Tune one bottleneck at a time and repeat.

### 6.8 Security testing

- Threat model main assets, actors, trust boundaries and abuse paths.
- Test IDOR/cross-customer access, privilege escalation, admin route access, CSRF/XSS/CORS and rate-limit bypass.
- Test SQL injection and unsafe search/filter parameters; ensure ORM/parameterized queries.
- Verify password/session/OTP flows, brute-force protections, secure cookie/token handling and logout/revocation.
- Test payment webhook signature, replay, duplicate and amount/currency mismatch.
- Scan dependency vulnerabilities and exposed secrets; inspect CI artifacts and frontend bundle.
- Run security headers/TLS and external exposure checks on staging.
- Review logging to ensure secrets/PII are redacted.
- Consider an independent penetration test before handling real payment/customer volume if budget/scope requires it; do not claim a scan equals a full pentest.

### 6.9 Resilience/recovery tests

- Stop/restart API during a request and during a worker job; verify safe retry.
- Simulate DB timeout, pool exhaustion and read-only failure; verify safe response and readiness.
- Simulate payment/messaging provider timeout, 429, 5xx and webhook outage.
- Test disk pressure/backup failure alert path in staging where safe.
- Restore latest backup to isolated PostgreSQL and verify schema, row counts/sanity, critical order and ledger reconciliation.
- Rehearse deployment rollback and forward-fix for a representative migration.

---

## 7. Pre-deployment checklist

### 7.1 Product and business readiness

- [ ] Launch scope and deferred features approved by client/owner.
- [ ] Real business name, legal identity, address, support contact and compliance details verified.
- [ ] Product catalog, units, prices, taxes, images and claims approved; demo testimonials/metrics removed.
- [ ] Delivery area, serviceability, fees, minimum/free threshold, slots and timing accurate.
- [ ] Payment/COD, cancellation, refund, wallet, coupon and referral rules approved or explicitly disabled.
- [ ] Privacy, terms, shipping/delivery, return/refund and contact pages are accurate and reviewed.
- [ ] Owner support workflow and fulfillment responsibilities are staffed.

### 7.2 Repository and release readiness

- [ ] Correct repository, base branch and release SHA confirmed.
- [ ] All intended PRs reviewed and merged; no unreviewed local changes required for release.
- [ ] CI passes on release commit; lockfiles and versions are reproducible.
- [ ] `.env`, DB dumps, keys, payment data, `node_modules`, `.venv`, build artifacts and caches are not committed.
- [ ] Production frontend uses approved API origin/data mode and no localhost URL/demo behavior.
- [ ] Backend production debug mode is off; OpenAPI/docs exposure decision is explicit.
- [ ] Migrations are reviewed, tested on empty and upgrade path, one expected head.
- [ ] Static assets are versioned/cached correctly; deployment artifact identified.

### 7.3 Infrastructure and security readiness

- [ ] Host/provider/region, recurring costs, capacity limits and support terms approved.
- [ ] DNS/domain and HTTPS certificate work; renewal monitoring exists.
- [ ] Firewall exposes only necessary ports; PostgreSQL is private-only.
- [ ] Strong production secrets in protected secret manager; no default passwords; rotation owner named.
- [ ] Runtime DB user is least privilege; migration credentials are separate and not available to normal app.
- [ ] CORS, cookies/CSRF or bearer-token controls match auth design.
- [ ] Rate limits/body limits/timeouts/reverse proxy settings reviewed.
- [ ] OS/runtime/dependencies patched; SSH/admin paths restricted and MFA enabled where supported.
- [ ] Backups encrypted/off-host; restore drill passed; RPO/RTO and retention approved.
- [ ] Logging, monitoring, alert routing and incident contact are active.

### 7.4 Feature and data readiness

- [ ] Customer-visible pages call live API for features marked live; demo-only scope is clearly disabled or disclosed.
- [ ] No simulated payment success; provider sandbox/live status is clear.
- [ ] Order idempotency, inventory concurrency and payment webhook dedup tested.
- [ ] Admin authorization tested on direct API calls, not just UI navigation.
- [ ] Initial data is approved, synthetic/demo rows removed, no real secrets in seeds.
- [ ] Reconciliation and outbox/worker schedules are active for enabled features.

---

## 8. Deployment procedure

1. Confirm release approval, commit SHA, feature list and known limitations.
2. Verify hosting configuration and secret values without printing secret contents.
3. Confirm current DB migration head and take/verify a pre-migration backup.
4. Run the exact release migration once through controlled deployment identity; record output/head.
5. Deploy compatible backend artifact and verify startup/readiness.
6. Deploy frontend artifact configured for production API; verify route fallback and asset cache behavior.
7. Run smoke tests: public catalogue, auth, address/serviceability, cart/quote, sandbox/live-approved order path, admin access restrictions and health.
8. Verify payment webhook reaches correct endpoint and duplicate event is safe; do not run unapproved live charges.
9. Check metrics, error logs, database pool, disk, backup job and worker queues.
10. Announce/record release, migration revision, rollback/forward-fix method and operator on duty.
11. Watch critical metrics and support feedback during a defined stabilization window.

Do not deploy directly from a developer's machine with unknown local changes. Do not run Alembic from every app worker startup. Do not apply a destructive migration without owner approval and tested recovery path.

---

## 9. Hosting and deployment failure mistakes to avoid

- Choosing a host because a plan name looks powerful without a representative 2,000-user load test.
- Leaving PostgreSQL open to `0.0.0.0/0` for convenience.
- Using one secret/password for local, staging and production.
- Building frontend with secret values in `VITE_*` variables.
- Forgetting reverse proxy headers, trusted host settings, CORS origin or frontend API base URL.
- Serving stale frontend HTML after deployment or caching private API responses publicly.
- Missing SPA route fallback for direct navigation/refresh on product, order or admin routes.
- Uploading media to local ephemeral disk with no persistence/backup plan.
- Running migrations automatically in every process or editing already-applied migration files.
- Assuming a snapshot is a recoverable backup without restoration test.
- Treating DB restore as rollback of payment provider, SMS, email or WhatsApp events.
- Running load tests against production payment/OTP services or real customer accounts.
- Leaving default admin, demo credentials, debug endpoints or interactive API docs public without a decision.
- No TLS/domain renewal alert, no support path and no person responsible for incident.
- Claiming “2,000 users supported” from an unrepresentative local test or without recording RPS/latency/errors.

---

## 10. Operations after launch

Production ownership includes ongoing work, not just initial deployment:

- Monitor uptime, API latency/errors, DB pool/disk, slow query, backup freshness, TLS expiry and worker backlog.
- Review payment reconciliation, failed/pending orders, inventory reservation drift and wallet ledger consistency daily/according to volume.
- Patch OS/runtime/dependencies on a planned cadence; review security advisories and rotate credentials on exposure/personnel changes.
- Test backup restoration periodically and after host/provider change.
- Review admin access and remove stale accounts.
- Track actual traffic and resource growth; repeat capacity tests before campaigns or major traffic increases.
- Keep a release log, schema head, provider change history, incidents and recovery actions.
- Provide a customer support route for order, payment, delivery and deletion issues.
- Define retention/purge for logs, OTP, sessions, quotes, provider payloads and backups.
- Reassess costs (VPS, database, domain, media, bandwidth, provider fees, OTP/SMS/WhatsApp, monitoring and backups) against actual usage.

### 10.1 Required runbooks

Before production, create actual hosting-specific instructions for:

- Deploy and rollback/forward-fix.
- Database migration and access/grants.
- Backup, restore and point-in-time recovery.
- Payment webhook outage and reconciliation.
- Provider credential rotation and suspected compromise.
- Database/app outage and disk exhaustion.
- Worker/outbox backlog and poison event.
- Admin account loss/compromise.
- Customer deletion/export and privacy request handling.

Generic prose is not a substitute for real commands and actual provider-specific settings; keep secrets out of runbooks.

---

## 11. Launch gate and sign-off

Production launch is approved only when:

1. Core user/business requirements and current limitations are reviewed with the client/owner.
2. Defined 2,000-concurrent-session workload passes on representative staging hardware at approved SLOs, with integrity checks passing.
3. Security, data protection and payment review pass for the actual selected providers and deployment.
4. Migrations, backup/restore, deployment and rollback/forward-fix are rehearsed.
5. Monitoring, alert recipients, support, reconciliation and incident ownership are active.
6. Business/legal content, fees, taxes, privacy and customer support processes are approved.
7. Release commit and all merged PRs are identified; no undocumented local code is required.
8. Open risks are written down with owner and mitigation; no critical/high unresolved issue is hidden.

### Sign-off record template

```text
Release/version and commit:
Hosting provider/region/plan and recurring cost:
Load-test profile, environment, duration, achieved RPS, concurrency, p95/p99, errors:
Database size/migration head:
Backup/restore date and verified result:
Payment/provider sandbox/live verification:
Security review and open findings:
Enabled features / demo-only / deferred features:
RPO/RTO and incident contact:
Known risks and mitigation owners:
Client/owner approval and date:
```

---

## 12. Related source-of-truth documents

- `concept_note_prd.md` — purpose, user experience and product boundaries.
- `creative development phases.md` — features, APIs, files and phase exit gates.
- `architecture.md` — full system and deployment structure.
- `microservices.md` — scalable modularity and extraction criteria.
- `database.md` — schema, access roles, migrations and recovery details.
- `backend_frontend_coordination_guide.md` and `API contracts.md` — exact endpoints/DTOs and known integration gaps.
- `securitypatches.md` — concise security checklist; this document contains production-level details.
- `santosh_rules.md` and `satwik_rules.md` — ownership and PR workflow.

When this document and current code disagree, inspect the release branch and approved decisions, record the discrepancy and reconcile the docs/contracts. Never treat this target guide as evidence that a security patch, load test, provider setup or production deployment has already happened.

