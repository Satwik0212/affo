# Annapurna Backend–Frontend Coordination Guide

**Purpose:** Specify how the backend must fit the frontend already present in `Satwik0212/affo`. The frontend is the compatibility baseline for route names, request fields, response fields, casing and amount representation. Do not redesign frontend contracts while implementing the backend. If a frontend contract is unsafe or internally inconsistent, record the exact mismatch and agree a coordinated change before changing either side.

**Repository inspected:** `https://github.com/Satwik0212/affo`, `main`, tree commit `ef10e7413dc4e2181ff667268873277c8340f369`.  
**Important current fact:** frontend source and assets are present. Backend, docs and CI files in this new repository are scaffolding placeholders; the backend files are empty in the inspected GitHub tree. Therefore every route below is a frontend-declared contract or an integration requirement, not an already working backend endpoint.

---

## 1. Non-negotiable integration rules

1. Keep the existing React pages, route paths, visual design, component behavior and frontend type names unless Satwik explicitly approves a frontend change.
2. Implement backend paths exactly as the frontend adapter calls them. The browser sends requests below the configured `/api/v1` base; do not add another `/api/v1` prefix inside each route.
3. Preserve snake_case JSON fields exactly as declared in `frontend/src/lib/api/*.ts`. Do not silently translate to camelCase in JSON.
4. Backend response bodies must conform to frontend TypeScript interfaces. Do not return ORM objects directly.
5. JSON time values must be ISO-8601 strings; database column names may differ from API fields if the response schema maps them explicitly.
6. Money in API DTOs uses `Money { amount_minor, currency }`. The existing demo stores rupee values as JavaScript numbers and its adapter multiplies by 100 when producing `amount_minor`. Backend calculations and persistence must use integer minor units (for INR, paise) or another explicitly approved exact representation. Never use floating point for authoritative calculations.
7. `productId` in the demo is not automatically the same concept as a sellable `variant_id` in the API. The current demo adapter maps its one product to a single variant whose ID equals the product ID. Preserve that adapter behavior for demo mode; live mode must use server-issued variant IDs.
8. UI-only state is not authorization. Protect every customer/admin endpoint on the server, regardless of which page called it.
9. The API client currently does not set `credentials: 'include'`. If the chosen auth uses cookies, this is a frontend integration blocker: coordinate and change the client and local/prod CORS configuration together before auth is considered complete. Do not assume cookies are currently transmitted.
10. Keep demo mode working. `VITE_DATA_MODE=demo` must not call live business APIs; `VITE_DATA_MODE=api` must not silently pretend a failed request succeeded.
11. Do not create undocumented endpoints just because a screen exists. If the UI needs an endpoint not listed here, add it to this guide and its fixture first.
12. Current GitHub main has empty backend scaffold files. Before coding a backend module, inspect the actual checked-out branch; never assume an empty placeholder already implements the documented behavior.

## 2. Current frontend layout and integration points

### 2.1 Relevant files

| Path | Existing responsibility | Backend coordination |
|---|---|---|
| `frontend/src/App.tsx` | React routes and app providers | Browser routes are not backend routes. Preserve these URLs. |
| `frontend/src/types/index.ts` | Demo domain types (`Product`, `Category`, `Address`, `Order`, etc.) | These use camelCase and demo rupee numbers. Do not copy them verbatim as API DTOs. |
| `frontend/src/store/AppStoreContext.tsx` | Demo reducer and `ANNAPURNA_STORE_V1` localStorage persistence | Not shared server state; do not make backend depend on localStorage shape. |
| `frontend/src/data/seedData.ts` | Demo categories/products/customers/orders | Development/demo data only; must not be treated as production database records. |
| `frontend/src/lib/api/config.ts` | `VITE_DATA_MODE`, `VITE_API_BASE_URL`, `isDemoMode()` | Backend base origin must be reachable at configured URL. |
| `frontend/src/lib/api/client.ts` | Fetch wrapper, JSON, errors, health, HTTP verbs | Backend should implement its error envelope and JSON/204 behavior. |
| `frontend/src/lib/api/types.ts` | Shared API DTOs (`Money`, `PaginatedList`, `CatalogueProduct`, etc.) | Treat as contract; there are noted gaps in §8. |
| `frontend/src/lib/api/catalogue.ts` | Catalogue list/detail and admin product create/update adapters | Exact paths and payloads in §4. |
| `frontend/src/lib/api/orders.ts` | Serviceability, cart, quote, order adapters | Exact paths and payloads in §5. |
| `frontend/src/lib/api/auth.ts` | Register/login/logout/profile/deletion adapters | Exact paths and payloads in §6. |
| `frontend/src/lib/api/admin.ts` | Admin order status and inventory adjustment adapters | Exact paths and payloads in §7. |
| `frontend/src/lib/api/demoAdapter.ts` | Maps demo store to API catalogue DTOs | Keep demo/API boundary; no database semantics here. |
| `frontend/src/lib/api/index.ts` | Exports adapters and a second `dataClient` catalogue surface | Avoid duplicate implementations; see §8. |
| `frontend/src/lib/api/useCatalogueData.ts` | React catalogue hook | Use for page integration when pages are explicitly wired to live data. |

### 2.2 Browser route inventory

These routes are in `frontend/src/App.tsx`. They are frontend navigation paths and must not be confused with API paths.

| Browser path | Page / purpose | Current data pattern |
|---|---|---|
| `/` | Home/storefront landing | Demo store |
| `/shop` | Product catalogue | Demo store; catalogue hook exists but must be wired deliberately |
| `/category/:slug` | Category listing | Demo store |
| `/product/:productId` | Product details | Demo store; route parameter is currently a product ID |
| `/cart` | Cart | Demo store |
| `/checkout` | Address/payment/submit UI | Demo store and simulated payment behavior |
| `/order-success/:orderId` | Order confirmation | Demo store order ID |
| `/account` | Customer account/login UI | Demo state |
| `/orders` | Customer order history | Demo state |
| `/orders/:orderId` | Customer order detail | Demo state |
| `/wallet` | Wallet UI | Demo state |
| `/referrals` | Referral UI | Demo state |
| `/profile` | Profile/address UI | Demo state |
| `/admin/login` | Admin sign-in UI | Demo auth flag; not server security |
| `/admin` | Admin dashboard | Demo state |
| `/admin/products` | Product management | Demo state |
| `/admin/products/new` | Create product | Demo state |
| `/admin/products/:productId/edit` | Edit product | Demo state |
| `/admin/orders` | Admin order list | Demo state |
| `/admin/orders/:orderId` | Admin order detail | Demo state |
| `/admin/inventory` | Inventory | Demo state |
| `/admin/customers` | Customer management | Demo state |
| `/admin/wallet` | Admin wallet tools | Demo state |
| `/admin/referrals` | Admin referral tools | Demo state |
| `/admin/analytics` | Reports/analytics | Demo state |

**Do not rename these routes as part of backend work.** API route additions do not require browser route changes unless a separately agreed frontend task calls for one.

## 3. Base URL, modes, serialization and shared errors

### 3.1 Environment variables

| Variable | Defined by frontend | Current default | Backend implication |
|---|---|---|---|
| `VITE_DATA_MODE` | `frontend/src/lib/api/config.ts` | `demo` unless exact value is `api` | No server setting; frontend chooses adapter mode at build/runtime. |
| `VITE_API_BASE_URL` | `frontend/src/lib/api/config.ts` | `http://localhost:8000/api/v1` | FastAPI needs versioned routes under `/api/v1`; health is requested at origin `/health`. |

The frontend `.env.example` is the safe template. Do not copy any machine `.env` or secrets into Git. Production environment variable management is a deployment document decision.

### 3.2 URL composition

- Normal API calls: `${VITE_API_BASE_URL}{path}`. For the default, `'/products'` becomes `http://localhost:8000/api/v1/products`.
- Health: `apiClient.getHealth()` strips a trailing `/api/v1` from the base and calls `http://localhost:8000/health`.
- Endpoint modules pass paths without `/api/v1`; backend router registration should mount those endpoint routers at `/api/v1` exactly once.
- IDs placed in path segments are URL-encoded by the adapter.

### 3.3 Request/response transport

- Requests use browser `fetch` and JSON bodies; body methods add `Content-Type: application/json` when a body exists.
- Successful non-204 responses are parsed as JSON.
- `204 No Content` is returned as `undefined`.
- No automatic retry, auth header, cookie credential mode, timeout, or request ID header is currently added by `client.ts`.
- The create-order adapter explicitly sends `Idempotency-Key`.

### 3.4 Error response expected by client

The client recognizes this envelope when both `error.code` and `error.message` are present:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Please correct the highlighted fields.",
    "fields": [{"field": "quantity", "message": "Must be at least 1."}],
    "request_id": "req_example"
  }
}
```

`fields` entries use `{field, message}` in the current TypeScript interface. Do not return FastAPI's default `{"detail": [...]}` for API errors if the frontend needs field-level handling; install exception handlers that map validation, auth, not-found, conflict, rate-limit and unexpected errors to the agreed envelope. Keep status codes semantically correct and never expose stack traces, credentials, password values, OTP codes or provider secrets.

## 4. Catalogue and product endpoints declared by frontend

All paths in this section are relative to `/api/v1`.

### 4.1 `GET /categories`

Called by `catalogueApi.getCategories()` and `dataClient.getCategories()`.

**Query:** none in current adapters.  
**Response:** `PaginatedList<CatalogueCategory>`.

```json
{
  "items": [
    {"id":"cat-fruits","name":"Fruits","slug":"fruits","parent_id":null}
  ],
  "next_cursor": null
}
```

The current `CatalogueCategory` interface requires `id`, `name`, `slug`; `parent_id` is optional and nullable. `PaginatedList<T>` requires both `items` and `next_cursor` (string or null). Return an empty list as `{"items":[],"next_cursor":null}`, not a bare array.

### 4.2 `GET /products`

Called by `catalogueApi.getProducts(params)` and `dataClient.getProducts(params)`.

**Recognized query fields in `catalogueApi`:**

| Field | Type | Sent when |
|---|---|---|
| `q` | string | truthy/non-empty |
| `category_id` | string | truthy/non-empty |
| `available_only` | boolean | only sent as `true` when true; false is omitted |
| `sort` | `featured \| price_asc \| price_desc` | truthy |
| `cursor` | string | truthy |
| `limit` | number | truthy; zero is omitted |

`dataClient.getProducts` currently sends only `q` and `category_id`. Backend should accept the full catalogue adapter query while ignoring omitted filters by default. Define deterministic sort/pagination behavior in the API implementation; do not make the frontend depend on unspecified ordering.

**Response:** `PaginatedList<CatalogueProduct>`.

```json
{
  "items": [
    {
      "id":"prod-apple",
      "slug":"prod-apple",
      "name":"Shimla Royal Apple",
      "description":"Crisp, sweet apples.",
      "category":{"id":"cat-fruits","name":"Fruits","slug":"fruits","parent_id":null},
      "images":[{"url":"/images/products/apple.jpg","alt":"Shimla Royal Apple"}],
      "media_video_url":null,
      "variants":[
        {"id":"variant-apple-1kg","sku":"APPLE-1KG","label":"1 kg (approx 4-5 pcs)","unit":"1 kg (approx 4-5 pcs)","price":{"amount_minor":14000,"currency":"INR"},"available":true}
      ]
    }
  ],
  "next_cursor":null
}
```

Required product fields in `frontend/src/lib/api/types.ts`: `id`, `slug`, `name`, `description`, `category`, `images`, `variants`. `media_video_url` is optional nullable. Each variant requires `id`, `label`, `unit`, `price`, `available`; `sku` is optional. `Money` is `{amount_minor:number,currency:string}`.

### 4.3 `GET /products/{id}`

Called by `catalogueApi.getProductById(id)`; path ID is URL encoded.  
**Success:** one `CatalogueProduct`, not a paginated wrapper.  
**Not found:** 404 with the common error envelope. In demo mode the adapter returns `null` when absent, but live adapter is typed as `CatalogueProduct` and expects HTTP error behavior. Do not return JSON `null` for a missing live product without coordinating a frontend type change.

### 4.4 `POST /admin/products`

Called by `catalogueApi.createAdminProduct(payload)` in API mode. Requires server-side owner/admin authorization.

```json
{
  "name":"Fresh Apples",
  "description":"Description",
  "category_id":"cat-fruits",
  "unit":"1 kg",
  "price_minor":14000,
  "is_active":true,
  "image_url":"/images/products/apple.jpg"
}
```

`AdminProductPayload`: required `name:string`, `description:string`, `category_id:string`, `unit:string`, `price_minor:number`, `is_active:boolean`; optional `image_url:string`. Return one `CatalogueProduct`. Note the admin input is currently a flat one-unit payload, while the public DTO uses `variants[]`. Backend must map this contract consistently; do not invent a multi-variant request body until frontend type and form are changed together.

### 4.5 `PATCH /admin/products/{id}`

Called by `catalogueApi.updateAdminProduct(id, Partial<AdminProductPayload>)`.

- Path ID is encoded.
- Body may contain any subset of the `AdminProductPayload` fields; omitted means unchanged.
- Empty body behavior should be explicitly rejected as validation error or treated as no-op and documented.
- Return updated `CatalogueProduct`.
- Product edit must not implicitly modify stock unless an explicit stock field/operation is later added to the contract. The current payload has no stock field.

## 5. Serviceability, cart, quote and customer order endpoints

### 5.1 `POST /serviceability/check`

Body:

```json
{"pincode":"400001"}
```

`pincode` is a string, not a number, to preserve leading zeroes. Response:

```json
{
  "serviceable":true,
  "available_slots":[
    {"id":"morning","label":"Morning (6 AM - 9 AM)","start_utc":"2026-12-08T00:30:00Z","end_utc":"2026-12-08T03:30:00Z"}
  ]
}
```

Slot fields `id` and `label` are required; `start_utc` and `end_utc` are optional strings. Demo adapter returns two hard-coded slots without timestamps. A live backend must not promise actual capacity until slot policy/data are implemented.

### 5.2 `GET /cart`

Current `CartResponse` is `{items: CartLine[]}`. Each line has `variant_id:string`, `quantity:number`, and optional `display_price:Money`.

```json
{"items":[{"variant_id":"variant-apple-1kg","quantity":2,"display_price":{"amount_minor":14000,"currency":"INR"}}]}
```

Demo `getCart()` returns an empty list; it does not implement persistence. Live endpoint must return the authenticated customer's cart after auth is integrated. Do not assume guest cart or cross-device behavior until session/guest policy is agreed.

### 5.3 `PUT /cart/items/{variant_id}`

Body: `{"quantity":2}`. Path variant ID is URL encoded. Response: full `CartResponse`. The API method is named `upsertCartItem`; therefore repeated PUTs for one variant set its quantity, they must not increment it. Define integer bounds, unavailable product response and quantity zero behavior. Since a separate DELETE exists, a zero quantity should be rejected unless coordinated otherwise.

### 5.4 `DELETE /cart/items/{variant_id}`

No body. Success must be `204 No Content` (client returns `undefined`). It is safe to define removal of an already absent line as idempotent 204.

### 5.5 `POST /checkout/quote`

Request (`QuoteRequest`):

```json
{
  "address_id":"addr-123",
  "slot_id":"morning",
  "coupon_code":"ANNA10",
  "wallet_amount_minor":5000
}
```

Required `address_id`; optional `slot_id`, `coupon_code`, `wallet_amount_minor`. Response (`QuoteResponse`):

```json
{
  "quote_id":"quote-123",
  "expires_at":"2026-12-08T02:00:00Z",
  "items":[{"variant_id":"variant-apple-1kg","name":"Shimla Royal Apple","quantity":2,"unit_price":{"amount_minor":14000,"currency":"INR"},"line_total":{"amount_minor":28000,"currency":"INR"}}],
  "subtotal":{"amount_minor":28000,"currency":"INR"},
  "discount":{"amount_minor":0,"currency":"INR"},
  "delivery_fee":{"amount_minor":0,"currency":"INR"},
  "tax":{"amount_minor":0,"currency":"INR"},
  "total":{"amount_minor":28000,"currency":"INR"},
  "wallet_applied":{"amount_minor":0,"currency":"INR"},
  "amount_due":{"amount_minor":28000,"currency":"INR"},
  "issues":[]
}
```

Every amount is a `Money` object. `issues` is a string array in the current interface. `quote_id` and expiry are required by the current type even though persistence/signing semantics are not defined. The backend must issue a stable quote token/record or coordinate a frontend contract change; never accept client-submitted totals as authoritative. Tax, delivery, wallet and coupon calculations require approved business rules.

### 5.6 `POST /orders`

Body (`CreateOrderRequest`):

```json
{
  "address_id":"addr-123",
  "slot_id":"morning",
  "coupon_code":"ANNA10",
  "payment_method":"cod",
  "wallet_amount_minor":0
}
```

Required `address_id` and `payment_method:string`; other fields optional. Adapter also sends header `Idempotency-Key: <opaque unique value>`. The backend must scope idempotency to actor and operation, return the original result for an identical retry, reject key reuse with different normalized request, and persist safely across restarts.

Return `OrderDetail`: `id`, `number`, `status`, `payment_status`, `total:Money`, `created_at`, `items[]`, optional `payment_action`. Each item has `variant_id`, `name`, `quantity`, `unit_price:Money`, `line_total:Money`. Do not return a demo-shaped order with camelCase properties.

### 5.7 `GET /orders`, `GET /orders/{id}`, `POST /orders/{id}/cancel`

- `GET /orders?cursor=<opaque>` returns `PaginatedList<OrderSummary>`. Summary fields: `id`, `number`, `status`, `payment_status`, `total:Money`, `created_at`. No `limit` parameter is currently sent.
- `GET /orders/{id}` returns `OrderDetail`; enforce customer ownership. Cross-customer lookup must not disclose order existence.
- `POST /orders/{id}/cancel` sends `{ "reason": "..." }` if reason is truthy, otherwise `{}`; returns updated `OrderDetail`.
- Current frontend types leave `status` and `payment_status` as strings. The UI demo enum is in `frontend/src/types/index.ts`: order status `Pending | Confirmed | Processing | Out for Delivery | Delivered | Cancelled`; payment status `Paid (simulated) | Pending (COD) | Failed | Refunded`. Live values should be agreed and rendered compatibly before implementation; do not assume these demo labels are a finalized production state machine.

## 6. Authentication, profile and deletion endpoints

These routes are declared in `frontend/src/lib/api/auth.ts`; all require an agreed auth transport and server-side ownership/security behavior.

### 6.1 `POST /auth/register`

`RegisterRequest`: `{name:string,email?:string,phone:string,password:string}`. Return `AuthCustomer`: `{id,name,email?,phone,created_at}`. Never return a password/hash. Validation and identity normalization must be defined. Because the frontend currently sends no `credentials` option, cookie-based session integration is not complete until client changes are approved.

### 6.2 `POST /auth/login`

`LoginRequest`: `{identifier:string,password:string}`. Return `AuthCustomer`. The type does not currently define a token/session object. If auth uses a cookie, coordinate frontend credentials behavior; if it uses a token, the frontend needs a typed token contract and storage/security decision. Backend must not invent an unconsumed response shape and call login integrated.

### 6.3 `POST /auth/logout`

No request body. Adapter expects `Promise<void>`; return `204 No Content` and revoke the current server session/credential. If logout needs response JSON, change frontend contract first.

### 6.4 `GET /me`, `PATCH /me`

- `GET /me` returns `AuthCustomer` for current authenticated actor.
- `PATCH /me` accepts partial `{name?,email?,phone?}` and returns updated `AuthCustomer`.
- Reject unknown or privileged fields such as role/status. Validate uniqueness/normalization consistently.

### 6.5 `POST /me/deletion-requests`

No request body. Return `DeletionRequestResponse`: `{request_id:string,status:string,submitted_at:string}`. A request is not necessarily immediate deletion; retention and status lifecycle need business/legal approval.

## 7. Admin endpoints

All admin API calls require server-side owner authorization. Current `AdminLayout` and `isAdminLoggedIn` demo state are not security controls.

### 7.1 `PATCH /admin/orders/{orderId}/status`

Request: `{status:string,reason?:string}`. Return `OrderDetail`. Path ID is URL encoded. Backend must validate allowed transition and actor; do not allow arbitrary status assignment. The client method currently uses PATCH to this exact path, so if a safer transition-action endpoint is desired, coordinate frontend change rather than implementing a different hidden path.

### 7.2 `POST /admin/inventory/adjustments`

Request (`AdminInventoryAdjustmentPayload`):

```json
{"variant_id":"variant-apple-1kg","delta":5,"reason":"stock_count_correction"}
```

All three fields are required; `delta` is a signed number (backend should validate integer). Response (`AdminInventoryAdjustmentResponse`):

```json
{"movement_id":"movement-123","variant_id":"variant-apple-1kg","on_hand":33,"reserved":0}
```

The type requires `movement_id`, `variant_id`, `on_hand:number`, `reserved:number`. Record actor, reason, delta, resulting stock and timestamp. The current admin product payload has no inventory field; do not use product update to bypass this adjustment endpoint.

## 8. Contract mismatches and decisions to resolve before corresponding backend work

These are visible in current frontend files; backend implementation should not hide or guess around them.

| Mismatch / gap | Evidence | Required coordination |
|---|---|---|
| Health type does not describe backend-style health payload | `HealthResponse` currently `{status, mode?}` while prior backend health concept used service/environment/database | Choose one shape. To honor this frontend-first guide, either backend returns current type or change frontend type and adapter together before backend health contract is frozen. |
| API error `fields` type is `{field,message}` | `frontend/src/lib/api/types.ts` | Backend validation handler must emit this shape unless coordinated DTO update. |
| No cookie credentials mode | `client.ts` fetch options omit `credentials` | Decide auth transport; if cookie session, add credentials and CORS configuration in a coordinated frontend/backend task. |
| Login/register response has no session/token field | `AuthCustomer` only | Define how browser remains authenticated before backend auth work is called complete. |
| Public catalogue model has product `variants[]`, but admin payload has one `unit` and `price_minor` | `catalogue.ts` | Map admin one-unit form to one variant, or jointly redesign admin payload/form. Do not implement incompatible multi-variant writes. |
| Demo Product uses `price:number` in rupees; API uses `price_minor`/Money | `types/index.ts`, `demoAdapter.ts`, `catalogue.ts` | Use exact conversion boundary: demo rupee value × 100 for INR minor units; API request field `price_minor` is already minor units. Confirm no double conversion in frontend adapter. |
| Cart adapter uses `variant_id`; demo cart uses `productId` | `orders.ts`, `types/index.ts`, `demoAdapter.ts` | In API mode use server variant ID. Demo adapter currently aliases product ID to its single variant. |
| `getProductById` returns `null` in demo but `CatalogueProduct` in API mode | `catalogue.ts` | Live 404 should be HTTP error; coordinate nullable type only if UI expects null. |
| `dataClient` and `catalogueApi` overlap for categories/products | `index.ts`, `catalogue.ts` | Treat `catalogueApi` as the richer feature contract. Avoid building two independent backend semantics; frontend may later consolidate. |
| Cart response has no `issues` or product display snapshot fields | `orders.ts` | Backend should not add required fields the UI can't consume; if UI must show unavailable cart lines, coordinate DTO expansion. |
| Quote requires quote ID/expiry but quote persistence/signature is unspecified | `orders.ts` | Define a server-verifiable quote reference/expiry; order creation still revalidates all values. |
| Order statuses are strings in API DTOs but demo uses title-case labels | `orders.ts`, `types/index.ts` | Agree production enum and UI label mapping; never persist human-readable labels as unvalidated arbitrary values. |
| Product routes use slug in category browser URL and ID in detail URL | `App.tsx`, `catalogue.ts` | `GET /products/{id}` uses ID; category page should resolve slug to category and query with category ID. Define slug lookup/fixture or coordinate query contract. |
| `available_only=false`, `limit=0` are omitted by adapter | `catalogue.ts` | Backend defaults must be correct when omitted. If explicit false/zero matters, coordinate serializer behavior. |
| Admin UI pages exceed declared admin API adapters | `App.tsx`, `admin.ts`, `catalogue.ts` | Dashboard, customers, wallet, referrals, analytics, order list/detail and bulk product operations have no methods in current `adminApi`. Add contracts before wiring these pages. |
| API adapters are not evidence that pages call them | Existing pages/store architecture | Integrate pages intentionally and document per-screen data source; do not claim live UI from adapter presence. |

## 9. Current coverage boundary: frontend screen versus declared adapter

The browser route list is broad, but current API adapters only declare health/catalogue, selected auth/profile, selected cart/checkout/orders, admin product mutation, admin order status and inventory adjustment calls. There are no current adapter methods for admin dashboard metrics, admin order list/detail, customer search/management, wallet, referrals, coupons, reports/export, delivery personnel/assignment, reviews, invoices, OTP, payment intent/status/webhook, media upload or notification management. Those are contract gaps, not permission to invent endpoints. Add each API contract before implementing its backend route.

## 10. Backend implementation pattern required for integration

For each endpoint:

1. Route path/method exactly matches the adapter above and is mounted once under `/api/v1` (except `/health`).
2. Pydantic request/response schema mirrors TypeScript field names, optionality and null behavior.
3. Route performs parsing and auth dependency; service owns behavior; repository/model owns persistence. Do not place business logic in React or route handlers.
4. Response is explicitly serialized to the TypeScript DTO and has no extra internal fields.
5. Errors use the shared envelope and matching HTTP status.
6. Customer and admin ownership/authorization enforced server-side.
7. Mutation semantics are documented: idempotency, transaction boundary, side effects, audit events, retry behavior and concurrency.
8. Add a fixture for success, empty state (where relevant), validation, unauthorized/forbidden, not found and conflict; frontend and backend use the same fixture.
9. Add backend contract tests asserting exact key casing/types and status codes. Frontend integration test/build is a separate check.
10. Record the endpoint in the API index and update this guide in the same feature PR if contract changes.

### Suggested endpoint implementation order

Order is a dependency proposal, not an additional business decision:

1. Health and shared error envelope.
2. Categories/product list/detail and admin product create/update; resolve product/variant and currency contract.
3. Authentication/session transport before any protected customer/admin endpoint is exposed.
4. Profile/addresses and serviceability.
5. Cart and quote.
6. Transaction-safe order creation, cancellation and customer order reads.
7. Admin order reads/transitions and inventory adjustment.
8. Add further admin/dashboard, payment, OTP, wallet, referrals, delivery, notifications, reviews and exports only after their frontend methods/contracts are specified.

## 11. Parallel development agreement

To avoid either developer waiting for the other's schedule:

### Santosh owns

- Existing `frontend/**` pages, components, adapters and UI integration.
- Backend endpoint/router and Pydantic schema files explicitly assigned in a feature package, once payloads are agreed.
- API fixture consumer changes and demo/API mode behavior.

### Satwik owns

- Backend SQLAlchemy models, Alembic migrations, repositories and DB constraints/indexes.
- Transaction-critical persistence for inventory, checkout, order creation/cancellation, payment and ledger features.
- Database test setup and migration integrity.

### Shared handoff contract

Before either implementation starts, create one fixture with exact route, query, body, response and representative errors. Santosh can then implement UI behavior against fixture/mock responses while Satwik implements DB and persistence. Neither waits for the other's branch to finish. At integration, compare live response to fixture and fix whichever side violates the agreed contract. Shared API types or fixture changes are announced and reviewed by both owners.

Each feature PR must state: API paths, fixture paths, exact owned files, migration revision owner, checks actually run, known gaps, and integration order. Do not have two parallel branches generate competing Alembic revisions.

## 12. Security and production requirements for every backend endpoint

- Never trust client-supplied totals, discounts, stock, user IDs, admin flags or payment results.
- Enforce customer ownership on `/me`, addresses, cart, order and wallet resources.
- Enforce owner authorization on every `/admin/*` route, including direct API calls.
- Validate and bound strings, arrays, pagination, quantities, money and IDs.
- Use parameterized ORM queries; do not concatenate SQL from user input.
- Redact passwords, reset tokens, OTPs, cookies, authorization headers and provider secrets from logs/errors.
- Use idempotency for order creation and provider events; persist deduplication state.
- Verify provider signatures over raw webhook body before state mutation.
- Return generic auth failures that do not reveal account existence.
- Never mark payment paid from a browser redirect alone.
- Ensure DB credentials and provider credentials exist only in protected runtime configuration, never frontend variables or Git.

## 13. Integration definition of done

An endpoint is not “integrated” merely because it exists or a TypeScript adapter compiles. Mark a UI/API slice complete only when:

- Backend endpoint is registered at the exact path and verb.
- Request and response match the committed fixture and TypeScript type.
- Required auth/ownership is tested server-side.
- Data persists and is read back correctly from PostgreSQL where persistence is expected.
- UI page actually calls the adapter in API mode and renders loading, empty, validation, auth, conflict and server-failure states appropriately.
- Demo mode remains functional and does not accidentally call live endpoints.
- Build and relevant automated/manual checks are run and reported accurately.
- No credentials or real personal/customer/payment data are included in code, fixtures or logs.
- Documentation and ownership map reflect the actual delivered state.

---

## 14. Source files used to derive this guide

- `frontend/src/App.tsx`
- `frontend/src/types/index.ts`
- `frontend/src/store/AppStoreContext.tsx`
- `frontend/src/data/seedData.ts`
- `frontend/src/lib/api/config.ts`
- `frontend/src/lib/api/client.ts`
- `frontend/src/lib/api/types.ts`
- `frontend/src/lib/api/index.ts`
- `frontend/src/lib/api/catalogue.ts`
- `frontend/src/lib/api/orders.ts`
- `frontend/src/lib/api/auth.ts`
- `frontend/src/lib/api/admin.ts`
- `frontend/src/lib/api/demoAdapter.ts`
- `frontend/src/lib/api/useCatalogueData.ts`
- `frontend/.env.example`

If these frontend contracts change, update this guide only with the corresponding approved frontend contract change. The backend should not quietly fork these definitions.
