# Annapurna Farm Fresh & Organics — Feature Implementation Catalogue

**Purpose:** A feature-by-feature implementation map for the new `Satwik0212/affo` repository. For every feature it records user behavior, code locations, API surface, external services and authoritative logic. It also adds dependencies, data/security rules and completion checks so the frontend and backend can be implemented consistently.

**Repository baseline inspected:** `main` commit `ef10e7413dc4e2181ff667268873277c8340f369`.  
**Current implementation status:** The React/Vite frontend and assets are present. Its pages currently use demo state. Frontend API adapters are present for a subset of operations. Backend, docs and CI files in the new repository are scaffolding placeholders; the backend source files are empty in the inspected tree. No production backend route or ecommerce database table is verified in this repository yet.

## 1. Status and authority labels

- **Frontend-present:** a related page/component exists in the current frontend. This does not mean it uses live backend data.
- **Adapter-defined:** a typed API adapter currently declares a route/payload in `frontend/src/lib/api/`. This does not prove a backend route exists.
- **Committed scope:** explicitly listed in the supplied Annapurna Final Project Summary or Development Roadmap.
- **Proposed API/file:** implementation location/route suggested here because the frontend does not yet define it. Agree and add it to the coordination guide before coding.
- **External service candidate:** provider was mentioned or shortlisted, but is not confirmed as purchased/onboarded.
- **Open rule:** business behavior needing owner/client decision. Antigravity must not invent it.

## 2. Project-wide engineering rules

1. Preserve existing visual design and browser paths from `frontend/src/App.tsx`.
2. Backend is the authority for identity, authorization, prices, discounts, tax, serviceability, stock, orders, wallet, payment state and assignment.
3. API JSON uses the current frontend TypeScript contracts where defined. Snake_case names and exact method/path are required. New APIs require a fixture and agreed type first.
4. Demo `AppStoreContext` and localStorage remain demo-only. They are not shared persistence and must never be treated as real customer/order/payment data.
5. Use one FastAPI application and one PostgreSQL database with modular code boundaries. Do not split into microservices for the initial build.
6. Keep external vendors behind adapters. A provider named as “under consideration” is not a selection; do not add credentials or vendor-specific routes until approved.
7. Satwik owns SQLAlchemy models, Alembic migrations, repositories and transaction-critical persistence. Santosh owns frontend and assigned routes/schemas/application orchestration. Fixture/contract changes are coordinated.
8. For independent progress, publish a JSON fixture first. Frontend can implement against it while persistence is developed. Integration is a bounded work package, not a reason to block the other person.
9. Never commit `.env`, keys, customer data, payment data or database dumps.

## 3. Shared implementation conventions

### 3.1 Existing frontend files

- Routes: `frontend/src/App.tsx`
- Demo types: `frontend/src/types/index.ts`
- Demo state/localStorage: `frontend/src/store/AppStoreContext.tsx`
- Demo records: `frontend/src/data/seedData.ts`
- API boundary: `frontend/src/lib/api/{config,client,types,index}.ts`
- Existing API adapters: `frontend/src/lib/api/{catalogue,orders,auth,admin,demoAdapter}.ts`
- Existing UI primitives: `frontend/src/components/ui/`
- Existing feature screens: `frontend/src/pages/store/` and `frontend/src/pages/admin/`

### 3.2 Proposed backend folders

These are target locations, not files currently implemented in GitHub:

```text
backend/app/
  api/v1/endpoints/       HTTP routes and auth dependencies
  core/                   settings, errors, security, logging
  db/                     SQLAlchemy base/session
  models/                 Satwik-owned persistence models
  schemas/                Pydantic request/response DTOs
  repositories/           database query/persistence operations
  services/               business rules and orchestration
  integrations/           payment, OTP, media, messaging adapters
  workers/                durable background work only when needed
backend/migrations/versions/
backend/tests/{unit,integration,contract}/
```

Create files as the corresponding feature is implemented; do not populate empty scaffolding merely to match a tree.

### 3.3 Existing API base and response conventions

- `VITE_API_BASE_URL` defaults to `http://localhost:8000/api/v1`.
- API adapter paths omit `/api/v1`; mount versioned routers once at that prefix.
- `GET /health` is called at the backend origin `/health`, outside `/api/v1`.
- `Money = {amount_minor:number,currency:string}`; demo adapter multiplies demo INR rupees by 100. Avoid floats for backend arithmetic.
- `PaginatedList<T> = {items:T[],next_cursor:string|null}`.
- Error envelope expected by the current API client: `{error:{code,message,fields?:[{field,message}],request_id?}}`.
- `client.ts` parses JSON success and treats 204 as `undefined`. It does not currently add cookie credentials, auth headers, retry or timeout.

---

# 4. Feature specifications

## A. Storefront and catalogue

### F01. Home page, brand content and navigation

**Description / behavior**

Show the Annapurna storefront landing page, brand content, hero, seasonal/category sections, navigation, help/contact affordances and responsive customer layout. Preserve the existing design and copy structure. Catalogue sections must eventually use backend product/category data; static brand content can remain bundled until a content-management requirement is approved.

**Files**

- Existing frontend: `frontend/src/pages/store/HomePage.tsx`; `frontend/src/components/storefront/{StorefrontLayout,StoreHeader,StoreFooter,HeroSection,CategorySpotlightSection,HarvestBeltSection,ProcessTimelineSection,SeasonalRecipesSection,HelpDrawer}.tsx`; `frontend/src/config/brandClaims.ts`; `frontend/src/config/business.ts`.
- Proposed backend: none for static content. Reuse catalogue endpoints for dynamic product/category blocks.
- Tests/fixtures: frontend page/API integration tests; catalogue response fixtures.

**APIs**

- Existing adapter routes: `GET /api/v1/categories`, `GET /api/v1/products` via `catalogueApi`/`dataClient`.
- No homepage CMS API is currently declared. Do not invent a CMS endpoint.

**External services**

- None required for static homepage.
- Product images currently use bundled public assets. Cloudflare R2 was proposed in the final summary but is not confirmed.

**Logic / algorithm**

- Select featured categories/products using explicit backend fields or stable category/product ordering; do not infer “featured” from array position unless contract says so.
- Brand claims such as organic/certified must be backed by owner-approved product data and substantiation; do not generate legal/product claims from code defaults.

**Dependencies and completion**

- Depends on catalogue query contract for dynamic content.
- Complete when all links resolve, API failure/empty/loading states are handled, mobile layout preserves shopping actions, and any displayed claim is approved.

### F02. Product catalogue list

**Description / behavior**

Render active/public products in shop view, with image, name, unit/pack, price, availability, add-to-cart action and supported list/grid behavior. Preserve current interactions. In API mode, use server response; no fake fallback after a live API error.

**Files**

- Existing frontend: `frontend/src/pages/store/ShopPage.tsx`; `frontend/src/components/storefront/ProductCard.tsx`; `frontend/src/lib/api/catalogue.ts`; `frontend/src/lib/api/useCatalogueData.ts`; `frontend/src/lib/api/types.ts`.
- Proposed backend: `backend/app/api/v1/endpoints/products.py`; `backend/app/schemas/catalogue.py`; `backend/app/services/catalogue.py`; `backend/app/repositories/catalogue.py`; `backend/app/models/{product,product_variant,category,inventory}.py`.
- Satwik: models, migration, persistence/query, visibility constraints. Santosh: adapter/page integration and route/schema work assigned in feature PR.

**APIs**

- Existing adapter: `GET /api/v1/products?q=&category_id=&available_only=&sort=&cursor=&limit=` → `{items:CatalogueProduct[],next_cursor:string|null}`.
- Query enum in frontend: `sort=featured|price_asc|price_desc`; `available_only` is sent only when true.
- `GET /api/v1/categories` supplies category navigation/filter data.

**External services**

- No search provider selected. Start with PostgreSQL query/search unless measured requirements justify a service.
- Image hosting provider is open; bundled assets can support the initial catalog.

**Logic / algorithm**

- Filter only active/public products; apply category/search/availability filters deterministically; use stable sorting with a tie-breaker for cursor paging.
- Availability is a display hint. Revalidate on cart/quote/order.
- Do not return internal costs, private notes or unauthorized inventory details.

**Dependencies and completion**

- Needs category/product/variant fixture, visibility fields, money shape and pagination rules.
- Complete when filters compose correctly, empty/error/loading states are distinguishable, and response matches `CatalogueProduct`.

### F03. Categories, subcategories and category navigation

**Description / behavior**

Show category cards/navigation, resolve `/category/:slug`, filter products by the corresponding category ID, and support the actual hierarchy depth selected by the owner.

**Files**

- Frontend: `frontend/src/pages/store/CategoryPage.tsx`; `frontend/src/components/storefront/CategorySpotlightSection.tsx`; API types/adapter.
- Proposed backend: category model/schema/repository/service and `categories.py` endpoint.

**APIs**

- Existing: `GET /api/v1/categories` returns `PaginatedList<CatalogueCategory>` with `id`, `name`, `slug`, optional nullable `parent_id`.
- Existing product filter uses `category_id`; browser route uses slug. Add slug resolution behavior or a coordinated slug lookup query/route before wiring live mode.

**External services**

- None. Category imagery can use bundled assets; external media storage is optional/unselected.

**Logic / algorithm**

- Slug must uniquely resolve to category; unknown slug shows not-found/empty category state.
- Parent-child navigation must not assume arbitrary nesting unless supported by schema/UI.

**Dependencies and completion**

- Agree hierarchy depth, category ordering and slug-change behavior.
- Complete when direct category URL refresh works, correct category ID filter is applied, and inactive categories are not exposed publicly.

### F04. Product search, filters, sorting and pagination

**Description / behavior**

Allow customers to search product names/descriptions, filter by category and availability, sort by featured/price ascending/descending, and move through results without losing the current filter state.

**Files**

- Frontend: `ShopPage.tsx`, `CategoryPage.tsx`, `useCatalogueData.ts`, `catalogue.ts`.
- Backend: product endpoint/schema/service/repository; query indexes only after query patterns are known.

**APIs**

- Existing `GET /api/v1/products` query fields above.
- Search provider API: none defined.

**External services**

- No external search vendor selected or needed by current contract.

**Logic / algorithm**

- Normalize/bound query length; use parameterized SQL; deterministic ordering and cursor; encode URL query parameters.
- When query/filter changes, reset cursor. Reject invalid sort and limit with field-safe validation error.

**Dependencies and completion**

- Agree max query length, default/max page size, ordering and whether server search is exact/prefix/full-text.
- Complete when combined queries return stable pages and frontend preserves state on refresh/back navigation if that is the accepted UX.

### F05. Product details, pack/variant selection, images and video

**Description / behavior**

Show full product detail, selected sellable pack, corresponding price/availability, image gallery and optional safe YouTube embed. Add-to-cart submits the selected variant, not a guessed product price.

**Files**

- Frontend: `ProductDetailPage.tsx`, `ProductCard.tsx`, `frontend/src/types/index.ts`, API DTOs.
- Proposed backend: product/variant/media models/schemas/services/repository; `products.py` endpoint.

**APIs**

- Existing: `GET /api/v1/products/{id}` returns `CatalogueProduct`.
- `CatalogueProduct.variants[]`: `id`, optional `sku`, `label`, `unit`, `price:Money`, `available`.
- Images: `{url,alt}`; optional `media_video_url`.

**External services**

- Existing assets are bundled. Cloudflare R2 is only a candidate, not selected.
- YouTube embed is an external content surface; sanitize/allowlist video identifiers and do not accept arbitrary iframe HTML.

**Logic / algorithm**

- Product can have multiple sellable variants; current demo adapter maps a flat product to a single variant with variant ID equal to product ID. Preserve demo adapter but do not use that alias as production ID rule.
- Variant availability and price are recalculated by the server at checkout.

**Dependencies and completion**

- Decide product/variant schema, unit labels, currency, image ownership and whether every product requires at least one active variant.
- Complete when switching variant updates display and cart payload uses its ID; media failure has fallback; no price is client-authoritative.

### F06. Product reviews and ratings

**Description / behavior**

Display product rating/review summary and allow customers to submit reviews if the eligibility/moderation policy is approved. This feature is in committed project scope but has no existing page or API adapter identified in the new frontend.

**Files**

- Proposed frontend: `frontend/src/features/reviews/` or `frontend/src/components/storefront/ProductReviews.tsx`; integrate into `ProductDetailPage.tsx` without redesigning product page.
- Proposed backend: `reviews.py` endpoint, review schema/model/repository/service, admin moderation page only if approved.

**APIs**

- Proposed additions: `GET /api/v1/products/{id}/reviews`; `POST /api/v1/products/{id}/reviews`; optional admin moderation route.
- These are not currently defined by frontend adapters. Add TypeScript DTOs and fixtures first.

**External services**

- None required. Optional image moderation/storage vendor is not selected.

**Logic / algorithm**

- Rating bounds, verified-purchase eligibility, one-review rule, moderation, edit/delete and aggregate calculation must be approved.
- Public average must exclude hidden/rejected reviews and avoid exposing reviewer private data.

**Dependencies and completion**

- Requires policy decision and customer auth/order verification.
- Complete when eligibility is enforced server-side, moderation is auditable, aggregate recalculates correctly and spam limits exist.

## B. Account, profile and address

### F07. Customer registration and login

**Description / behavior**

Create customer identity, authenticate, preserve session across protected pages and expose current customer profile. Existing account/login screens are demo behavior; server auth is not present in the new backend.

**Files**

- Frontend: `AccountPage.tsx`, `ProfilePage.tsx`, proposed `frontend/src/features/auth/`; `lib/api/auth.ts`, `client.ts`, `config.ts`.
- Backend: `auth.py` endpoint, auth/profile schemas, customer/session models, auth/security service and dependencies.

**APIs**

- Existing adapter: `POST /api/v1/auth/register` body `{name,email?,phone,password}` → `AuthCustomer {id,name,email?,phone,created_at}`.
- Existing: `POST /api/v1/auth/login` body `{identifier,password}` → `AuthCustomer`.
- Existing: `POST /api/v1/auth/logout` → no content.
- Existing: `GET /api/v1/me` and `PATCH /api/v1/me` (`{name?,email?,phone?}`) → `AuthCustomer`.

**External services**

- None for password auth. OTP/SMS is a separate feature and not automatically part of login.

**Logic / algorithm**

- Password hash only, generic invalid-login response, rate limits, normalized identity uniqueness, server-side session/token validation and logout revocation.
- Current frontend login DTO does not define a token/session response; API client does not send cookies. Resolve session transport before auth integration is considered functional.

**Dependencies and completion**

- Decide phone/email requirements, password rules, cookie vs token, cookie credentials/client behavior, session expiry and device limits.
- Complete when protected page reload retains correct identity, logout revokes session, and customer cannot access another account's data.

### F08. OTP account recovery

**Description / behavior**

Recover account access through phone OTP as stated in project summary. Do not silently extend it to OTP login, registration or marketing messages.

**Files**

- Frontend: proposed recovery UI in `AccountPage.tsx` or auth feature; new typed API adapter and DTOs.
- Backend: recovery endpoints, challenge model, provider adapter, rate limit and audit-safe service.

**APIs**

- Proposed (not in current frontend): `POST /api/v1/auth/recovery/request` and `/verify`, with explicit request/response types and fixtures.
- Existing frontend auth adapter has no OTP methods; add those before implementation.

**External services**

- SMS/OTP provider not selected; cost, sender registration, delivery limits and onboarding must be verified.

**Logic / algorithm**

- Challenge purpose-bound, hashed at rest, expiring, single use, bounded attempts/resends, throttled by account/phone/IP; return generic result to prevent account enumeration.

**Dependencies and completion**

- Requires auth/session policy, approved provider and credentials handled securely.
- Complete when challenge cannot be replayed/guessed, logs exclude OTP, and success recovers only the intended account.

### F09. Customer profile and deletion request

**Description / behavior**

Allow customer to view/update approved profile attributes and request profile deletion while retaining legally required order evidence.

**Files**

- Frontend: `ProfilePage.tsx`, `AccountPage.tsx`, auth adapter.
- Backend: profile endpoint/schema/service, customer model, deletion request model/workflow.

**APIs**

- Existing: `GET/PATCH /api/v1/me`.
- Existing: `POST /api/v1/me/deletion-requests` → `{request_id,status,submitted_at}`.

**External services**

- None required.

**Logic / algorithm**

- PATCH is allowlisted; cannot alter roles/admin flags. Deletion request is not immediate cascade deletion; records are retained/anonymized according to approved retention policy.

**Dependencies and completion**

- Auth and retention/legal policy.
- Complete when user owns the profile, deletion request is traceable, and order/financial history is preserved appropriately.

### F10. Saved addresses and default address

**Description / behavior**

Manage multiple addresses, select a default address and choose an address for checkout. Summary confirms multiple addresses.

**Files**

- Frontend: `ProfilePage.tsx`, `CheckoutPage.tsx`, demo `Address` type/context; new address adapter.
- Backend: `addresses.py`, address DTO/model/repository/service, ownership dependency.

**APIs**

- Not currently defined by frontend adapter. Proposed: `GET/POST /api/v1/addresses`, `PATCH/DELETE /api/v1/addresses/{id}`, `PUT /api/v1/addresses/{id}/default` or default flag in create/update. Choose one contract before implementation.
- Address fields in demo: `name`, `mobile`, `line`, `locality`, `city`, `pinCode`, `isDefault?`, `deliveryNote?`; convert to API snake_case by an agreed adapter.

**External services**

- None required for manual entry. Maps/GPS is a separate optional integration.

**Logic / algorithm**

- Address access scoped to authenticated customer; at most one default per customer; removing default selects a replacement only under agreed behavior; order stores address snapshot.

**Dependencies and completion**

- Auth, address fields/normalization, PIN validation and deletion behavior.
- Complete when CRUD/default selection works and cross-customer IDs are denied.

## C. Cart, checkout and orders

### F11. Persistent shopping cart

**Description / behavior**

Add, update and remove product packs; keep a server-backed cart for signed-in users and synchronize across devices as committed. Demo localStorage stays separate.

**Files**

- Frontend: `CartDrawer.tsx`, `CartPage.tsx`, `ProductCard.tsx`, `QuantityStepper.tsx`, `AppStoreContext.tsx` (demo only), `orders.ts` adapter.
- Backend: cart endpoint/schema/model/repository/service and auth dependency.

**APIs**

- Existing: `GET /api/v1/cart` → `{items:[{variant_id,quantity,display_price?}]}`.
- Existing: `PUT /api/v1/cart/items/{variant_id}` body `{quantity}` → full cart.
- Existing: `DELETE /api/v1/cart/items/{variant_id}` → 204.

**External services**

- None.

**Logic / algorithm**

- PUT sets quantity, does not increment. Validate integer bounds, active variant and stock hint. Merge anonymous cart only if guest-cart behavior is approved; current API has no merge endpoint.
- Cart display prices are hints; quote/order reprice.

**Dependencies and completion**

- Auth/session, variant IDs, quantity maximum, guest cart/merge policy.
- Complete when authenticated cart persists across devices, retries don't duplicate lines, and stale/unavailable lines are surfaced.

### F12. PIN-code serviceability

**Description / behavior**

Tell customer whether an address PIN is served and return available slots. Multiple PIN zones are committed.

**Files**

- Frontend: `CheckoutPage.tsx`, serviceability adapter in `orders.ts`.
- Backend: `serviceability.py`, zone/slot schemas/models/repository/service.

**APIs**

- Existing: `POST /api/v1/serviceability/check` body `{pincode:string}` → `{serviceable:boolean,available_slots:[{id,label,start_utc?,end_utc?}]}`.
- Proposed additional slot retrieval route only if UI needs it; do not add duplicate APIs without need.

**External services**

- No external PIN lookup provider selected; owner-managed zones or approved source required.

**Logic / algorithm**

- Normalize PIN string, match active delivery zone, produce eligible slots using server timezone/capacity rules. Recheck at order creation.

**Dependencies and completion**

- Actual served PIN list, zone mapping, slot capacity/cutoff and fee rules.
- Complete when unsupported PIN blocks checkout and every order revalidates address serviceability.

### F13. Delivery slots

**Description / behavior**

Let customer choose a preferred delivery window and let owner configure available windows, per committed summary.

**Files**

- Frontend: `CheckoutPage.tsx`, slot state in demo context; `orders.ts` response.
- Backend: slot endpoints/schemas/model/service, capacity protection in checkout transaction.

**APIs**

- Existing slot fields are nested in serviceability response. No admin slot configuration API is declared.
- Proposed admin slot CRUD endpoints must be specified before UI wiring.

**External services**

- None required.

**Logic / algorithm**

- Slot availability/capacity and timezone need owner rules; lock or atomically reserve capacity at order creation to prevent overbooking.

**Dependencies and completion**

- Zones, schedule/cutoff/capacity/timezone and delivery fee decisions.
- Complete when expired/full slots cannot be selected or ordered and order records chosen slot snapshot.

### F14. Cart totals, coupon and checkout quote

**Description / behavior**

Show a server-computed pre-order breakdown of items, subtotal, discount, delivery fee, tax, wallet application and amount due.

**Files**

- Frontend: `CartPage.tsx`, `CheckoutPage.tsx`, `orders.ts` types/adapter, `config/pricing.ts` demo only.
- Backend: checkout endpoint/schema/service, pricing/promotion service, repository, quote/idempotency storage if required.

**APIs**

- Existing: `POST /api/v1/checkout/quote` body `{address_id,slot_id?,coupon_code?,wallet_amount_minor?}`.
- Response exact fields: `quote_id`, `expires_at`, `items[]`, `subtotal`, `discount`, `delivery_fee`, `tax`, `total`, `wallet_applied`, `amount_due` (Money objects), `issues:string[]`.

**External services**

- None for calculation. Tax/accounting advice may be needed; no tax service selected.

**Logic / algorithm**

- Server reloads prices, stock, address/slot serviceability, coupon eligibility and wallet balance; calculates in integer minor units using approved rounding policy. Client never submits trusted totals.
- Quote ID must be verifiable/expiring or stored. Order revalidates regardless of quote.

**Dependencies and completion**

- Currency, GST/tax, discount stacking, minimum order, free delivery threshold, quote expiry, inventory policy.
- Complete when quote components sum consistently, stale quote issues are clear, and no client-supplied amount changes payable value.

### F15. Checkout and order creation

**Description / behavior**

Collect address, slot, payment choice and optional coupon/wallet intent; submit once; show confirmed order only after server success.

**Files**

- Frontend: `CheckoutPage.tsx`, `OrderSuccessPage.tsx`, `orders.ts`, API error UI.
- Backend: `checkout.py`, `orders.py`, order/order item models, transaction service/repository.

**APIs**

- Existing: `POST /api/v1/orders` body `{address_id,slot_id?,coupon_code?,payment_method:string,wallet_amount_minor?}`.
- Required header: `Idempotency-Key` supplied by adapter.
- Response `OrderDetail`: summary fields plus item snapshots and optional `payment_action`.

**External services**

- COD does not require gateway. Online payment provider is separate F20.

**Logic / algorithm**

- Validate actor, address/slot, cart, prices, coupon, inventory and method in one controlled transaction. Write immutable order item/address/price snapshots and idempotency result. Retry same key/body returns same result; different body conflicts.

**Dependencies and completion**

- Auth, cart, address/serviceability, quote, stock strategy, payment/COD semantics.
- Complete when concurrent/retried submission cannot duplicate order or oversell, and failed transaction yields no success UI.

### F16. Order confirmation and receipt

**Description / behavior**

Show server order number, status, items, totals, payment state and next steps after successful creation. Receipt is distinct from tax invoice until tax requirements are confirmed.

**Files**

- Frontend: `OrderSuccessPage.tsx`, `OrderDetailPage.tsx`, `orders.ts`.
- Backend: order response schema/service; invoice service only for F28.

**APIs**

- Existing order create response; `GET /api/v1/orders/{id}` for reload.

**External services**

- None.

**Logic / algorithm**

- Route `orderId` must resolve server-side and enforce ownership. Display persisted snapshots, not current product prices.

**Dependencies and completion**

- Order contract/auth; client may not render simulated success for failed live request.

### F17. Customer order list, detail, status timeline and cancellation

**Description / behavior**

Show history/detail/status timeline; allow cancellation within approved cutoff. Summary specifies cancellation before packing.

**Files**

- Frontend: `OrdersPage.tsx`, `OrderDetailPage.tsx`, `orders.ts`.
- Backend: orders endpoint/schema/service, status event model, transaction-safe cancellation.

**APIs**

- Existing: `GET /api/v1/orders?cursor=...` → `PaginatedList<OrderSummary>`.
- Existing: `GET /api/v1/orders/{id}` → `OrderDetail`.
- Existing: `POST /api/v1/orders/{id}/cancel` body `{reason?}` → updated detail.

**External services**

- None for basic status history. Notification channels are separate.

**Logic / algorithm**

- Server ownership check; allowed transition table; cancellation and stock/payment effects in transaction or durable reconciliation; append status event. Never accept arbitrary customer status changes.

**Dependencies and completion**

- Status enum, packing cutoff, cancellation reason, COD/payment refund, stock restoration.
- Complete when cross-customer reads fail safely, invalid transitions rejected, repeated cancellation is safe, timeline matches event log.

## D. Admin, catalogue operations and inventory

### F18. Owner/admin authentication and protected admin area

**Description / behavior**

Provide owner-only sign-in, protected admin navigation and server-protected admin functions. Current admin login flag is demo-only.

**Files**

- Frontend: `AdminLoginPage.tsx`, `AdminLayout.tsx`, `AdminSidebar.tsx`, `AdminTopbar.tsx`, `auth.ts`, `client.ts`.
- Backend: auth endpoints/security/session/admin dependencies; seeded owner creation script; audit service.

**APIs**

- Existing customer auth routes are not sufficient to establish admin roles. Proposed admin auth route/role contract required before implementation.
- Existing adapter `PATCH /admin/orders/{id}/status`, `POST /admin/inventory/adjustments`, product admin routes must require owner authorization.

**External services**

- None mandatory. MFA provider not selected.

**Logic / algorithm**

- No public admin registration. Seed owner securely. Enforce server auth and role on every admin request. Single-device login is in summary but revocation/locking behavior must be specified.

**Dependencies and completion**

- Session transport and client credentials mismatch in §3; owner account provisioning; single-device policy.
- Complete when direct API call without owner session is denied regardless of UI state.

### F19. Product CRUD, duplication and bulk editing

**Description / behavior**

Owner creates/edits/duplicates product, manages activation, and bulk edits selected products. Bulk product editing and duplication are committed scope; duplication page behavior may be implemented through existing `AdminProductsPage` actions.

**Files**

- Frontend: `AdminProductsPage.tsx`, `AdminProductNewPage.tsx`, `AdminProductEditPage.tsx`, `ProductForm.tsx`, `BulkActionToolbar.tsx`, `catalogue.ts`.
- Backend: `admin_products.py`, product schemas/model/service/repository, audit events; bulk endpoint proposed.

**APIs**

- Existing: `POST /api/v1/admin/products` with `{name,description,category_id,unit,price_minor,is_active,image_url?}`.
- Existing: `PATCH /api/v1/admin/products/{id}` with partial same fields.
- Proposed: `POST /api/v1/admin/products/{id}/duplicate`; `POST /api/v1/admin/products/bulk` only after payload/limits/partial-failure semantics are specified.

**External services**

- Image hosting/upload service not selected. Existing bundled/static image URLs can be used until approved.

**Logic / algorithm**

- Validate category, slug/SKU uniqueness, price nonnegative, permitted field set. Duplicate creates new draft identity and copies product content, but never stock/orders/reviews/financial history. Bulk operation validates all rows and returns per-item outcome or atomic all-or-nothing behavior—choose before API implementation.

**Dependencies and completion**

- Admin auth; variant mapping; product publish/archive; media policy; bulk max batch and conflict behavior.
- Complete when invalid/unauthorized changes are blocked, stock is not mutated via product edit, duplicate is a distinct product and bulk results are auditable.

### F20. Inventory, stock adjustment, low-stock and availability

**Description / behavior**

Owner sees stock status, manually adjusts stock, reviews history and receives low/out-of-stock signals. Checkout automatically applies stock changes according to approved policy.

**Files**

- Frontend: `AdminInventoryPage.tsx`, `ProductForm.tsx` (do not put stock mutation in product payload), `admin.ts`, `ProductCard.tsx` availability state.
- Backend: `admin_inventory.py`, inventory model/movement, repository, inventory/checkout services and transaction tests.

**APIs**

- Existing: `POST /api/v1/admin/inventory/adjustments` `{variant_id,delta,reason}` → `{movement_id,variant_id,on_hand,reserved}`.
- Proposed read endpoints: `GET /api/v1/admin/inventory`, `GET /api/v1/admin/inventory/{variant_id}/movements`; add DTOs first.

**External services**

- None required; internal dashboard notifications in F27.

**Logic / algorithm**

- Inventory belongs to sellable variant. Nonnegative atomic update; adjustment movement records actor/reason/delta/result. Define `on_hand`/`reserved` meaning, deduction/reservation timing, cancellation/expiry/returns. Prevent concurrent checkout from selling last unit twice.

**Dependencies and completion**

- Variant mapping, stock policy, low-stock threshold (demo threshold 10 is code, not necessarily approved policy).
- Complete when adjustments are auditable, concurrent order attempts cannot oversell, and cancellation/restock happens exactly once.

### F21. Admin dashboard and analytics

**Description / behavior**

Display operational totals, revenue/order stats and daily/weekly/monthly charts. Current dashboard/analytics screens are demo-derived.

**Files**

- Frontend: `AdminDashboardPage.tsx`, `AdminAnalyticsPage.tsx`.
- Backend: proposed `admin_reports.py`, report schemas/service/query repository/indexes.

**APIs**

- No current frontend adapter. Proposed `GET /api/v1/admin/dashboard/summary` and `GET /api/v1/admin/reports?...`; define filters/DTOs before wiring.

**External services**

- None; chart library is frontend dependency.

**Logic / algorithm**

- Agree gross/net revenue, refunds, COD status, timezone/date boundaries and treatment of cancelled orders. Report totals must reconcile with source orders/payments.

**Dependencies and completion**

- Orders/payment data definitions, auth and metric decisions.
- Complete when server totals match fixtures and user cannot access admin aggregates.

### F22. Customer administration

**Description / behavior**

Owner views/searches customer records for operational support, without exposing authentication secrets or unrelated private data.

**Files**

- Frontend: `AdminCustomersPage.tsx`.
- Backend: proposed `admin_customers.py`, customer response schemas, repository/service and audit.

**APIs**

- No current adapter methods. Proposed `GET /api/v1/admin/customers?query=&cursor=` and customer detail/action routes must be approved.

**External services**

- None.

**Logic / algorithm**

- Least-data search; paginate; avoid broad PII export. Account disable/deletion behavior must be policy-driven.

**Dependencies and completion**

- Auth, customer profile fields and support policy.
- Complete when only owner can access and password/session/OTP fields never serialize.

### F23. Delivery personnel, assignment and owner reassignment

**Description / behavior**

Maintain owner-managed delivery personnel; automatically assign eligible orders and allow manual override/reassignment. Summary says no delivery-person login/app and no live driver tracking.

**Files**

- Frontend: proposed `frontend/src/pages/admin/AdminDeliveryPage.tsx` or delivery panel integrated into order pages; no dedicated route identified in current `App.tsx`.
- Backend: proposed delivery personnel/assignment model, `admin_delivery.py`, assignment service and audit.

**APIs**

- None defined by current frontend adapters. Proposed `GET/POST/PATCH /api/v1/admin/delivery-personnel`, `POST /api/v1/admin/orders/{id}/assignment`; finalize fixtures before coding.

**External services**

- No delivery aggregator selected. Google Maps directions link is a convenience candidate, not dispatch integration.

**Logic / algorithm**

- Auto-assignment must honor active person, zone and capacity policy; manual reassign creates history; validate order state. The assignment algorithm is open.

**Dependencies and completion**

- Personnel data, zones, capacity, assignment timing, notification and customer visibility.
- Complete when invalid/inactive assignee is rejected, reassignment is audited and no driver login/live tracking is added unintentionally.

### F24. Audit log and internal admin notifications

**Description / behavior**

Record critical owner actions and show internal operational notifications. Both appear in committed scope.

**Files**

- Frontend: `AdminTopbar.tsx`, proposed activity/notification views.
- Backend: audit event model/service; notification model and endpoints.

**APIs**

- No current adapter. Proposed `GET /api/v1/admin/notifications`, read endpoint and restricted `GET /api/v1/admin/audit-events`.

**External services**

- None for in-app notifications; monitoring alert provider is separate F34.

**Logic / algorithm**

- Audit actor/action/entity/time/request ID and safe change summary; exclude passwords/OTP/secrets. Notifications persist independently of UI; delivery failure must not undo committed order.

**Dependencies and completion**

- Auth, audit retention, event types and read/unread behavior.
- Complete when each critical mutation records one audit event and owner-only view can filter safely.

## E. Payments, promotions and loyalty

### F25. Payment method selection and gateway payment

**Description / behavior**

Allow online UPI/card/netbanking checkout as committed. Cashfree is under consideration in summary, not confirmed selected. COD is a distinct payment method.

**Files**

- Frontend: `CheckoutPage.tsx`, payment method type in `frontend/src/types/index.ts`, `orders.ts`; current API `payment_method:string` is weakly typed and should be narrowed with coordinated change.
- Backend: payment endpoint/service/model, provider interface/adapter, webhook endpoint, config variables and tests.

**APIs**

- Existing order payload has `payment_method`; `OrderDetail` has optional `payment_action`.
- No current payment intent/status adapter or webhook route is declared. Proposed provider initiation and `POST /api/v1/payments/webhooks/{provider}` require contract approval.

**External services**

- Cashfree gateway candidate; onboarding, merchant KYC, methods, fees, settlement and production credentials unverified.

**Logic / algorithm**

- Create provider order/intent server-side for exact amount/currency; verify signature/webhook; deduplicate events; match order, amount and currency. Never mark paid from browser return/redirect alone.

**Dependencies and completion**

- Provider account and sandbox, auth, currency/tax, order flow, webhook public endpoint, refund rules.
- Complete when success/failure/pending/retry/webhook duplicate/mismatch cases are tested in sandbox and production credentials are separately secured.

### F26. COD order handling and collection

**Description / behavior**

Allow cash-on-delivery order if eligible; show pending collection and record collection outcome for admin/operations.

**Files**

- Frontend: checkout and order status components; demo `PaymentMethod` type.
- Backend: order/payment schema and state service; admin order transition workflow.

**APIs**

- Existing `POST /api/v1/orders` accepts `payment_method` string; frontend enum includes `cod`.
- Proposed admin collection recording route requires DTO/authorization contract.

**External services**

- None.

**Logic / algorithm**

- COD is unpaid until recorded collected; cancellation/refusal/return policy must be explicit. Do not reuse online `paid` status.

**Dependencies and completion**

- COD eligibility, collection actor and payment status enum.
- Complete when COD order cannot be mislabeled paid and collection/refusal is auditable.

### F27. Refunds and payment reconciliation

**Description / behavior**

Process original-method refunds and admin-recorded refund events, per summary.

**Files**

- Frontend: proposed payment/refund panel in admin order detail; current `AdminOrderDetailPage.tsx`.
- Backend: refund/payment models, provider adapter, webhook/reconciliation worker, audit.

**APIs**

- No refund methods currently in frontend adapter. Proposed admin refund/record route and payment status read API need contract first.

**External services**

- Selected payment gateway required for online refund; Cashfree still candidate.

**Logic / algorithm**

- Refund references original payment, amount/currency, reason, idempotency and provider reference. Partial/full amounts cannot exceed refundable balance. Reconcile asynchronous provider result; do not mutate original charge row to erase history.

**Dependencies and completion**

- Payment provider, refund/cancellation/COD policies and admin auth.
- Complete when duplicate refund request cannot over-refund and event history reconciles.

### F28. Coupons, manual discounts and delivery thresholds

**Description / behavior**

Apply percentage/fixed promotions and owner-configured minimum order/free-delivery threshold; manage coupons in admin. Demo code contains `ANNA10` and pricing config, not live promotion logic.

**Files**

- Frontend: `CartPage.tsx`, `CheckoutPage.tsx`, `frontend/src/config/pricing.ts`, admin promotions UI if existing within products/dashboard; `catalogue.ts` does not currently define coupon APIs.
- Backend: coupon model/service/repository, checkout pricing and proposed admin promotion routes.

**APIs**

- Existing quote accepts `coupon_code`.
- No coupon CRUD API in frontend. Proposed admin list/create/update and enable/disable routes require contracts.

**External services**

- None.

**Logic / algorithm**

- Server checks active dates, product/customer eligibility, minimum spend, usage limits, stacking, rounding and redemption atomically. Price snapshot stores applied discount.

**Dependencies and completion**

- Discount rules, time zone, thresholds, refund reversal and manual-discount permission.
- Complete when expired/ineligible coupon is rejected, usage limits are race-safe and duplicate order retry redeems once.

### F29. Wallet balance and transactions

**Description / behavior**

Customer views wallet and ledger; owner manages wallet/referrals; partial wallet payment can combine with online payment/COD only as approved.

**Files**

- Frontend: `WalletPage.tsx`, `AdminWalletPage.tsx`, `CheckoutPage.tsx`, `ReferralsPage.tsx`; demo types in `types/index.ts`.
- Backend: wallet account/ledger model, services/repository, admin/customer endpoints.

**APIs**

- Current quote accepts `wallet_amount_minor`; no wallet balance/history adapter exists.
- Proposed `GET /api/v1/me/wallet`, `/wallet/transactions`, admin wallet adjustment routes need exact DTOs.

**External services**

- None required; gateway only if wallet top-up is approved (not established here).

**Logic / algorithm**

- Append-only debit/credit/refund/reward ledger with unique source event; balance derived/reconciled transactionally; never trust frontend requested wallet amount or allow negative balance.

**Dependencies and completion**

- Accounting, expiry, partial payment, refund/cancel, adjustment authorization and currency rules.
- Complete when duplicate event posts once and balance/ledger reconcile.

### F30. Referral program and rewards

**Description / behavior**

Allow customer to share referral code, track referred customer/order status and credit reward after first qualifying order and return period. Summary commits first-order eligibility and delayed reward.

**Files**

- Frontend: `ReferralsPage.tsx`, `AdminReferralsPage.tsx`; proposed referral adapter.
- Backend: referral model/service, wallet ledger integration, qualified-order worker/job and admin routes.

**APIs**

- No current referral API adapter. Proposed customer referral summary/share and admin management endpoints.

**External services**

- Share sheet/link can be native browser; WhatsApp share/manual click-to-chat is not an automated messaging service.

**Logic / algorithm**

- Referral code attribution; first qualified order per referred account; reward only after defined return period; anti-self-referral/fraud checks; idempotent wallet credit.

**Dependencies and completion**

- Reward amount, qualification, return period, cancellation/refund reversal, fraud rules.
- Complete when duplicate job/event cannot issue reward twice and admin can audit eligibility.

## F. Communication, location and operational features

### F31. Website customer notifications

**Description / behavior**

Show in-website notifications for customer/order events. Summary specifies website-only customer notifications.

**Files**

- Frontend: notification component/bell to add to `StoreHeader.tsx` or account pages; no current API adapter.
- Backend: notification model/service/endpoints, optional outbox/worker only if asynchronous creation is needed.

**APIs**

- Proposed `GET /api/v1/me/notifications`, `PATCH/POST /api/v1/me/notifications/{id}/read`; define pagination and unread count.

**External services**

- None for in-app. Do not assume SMS/email/push.

**Logic / algorithm**

- Authenticated owner-scoped records, read/unread state, dedup by triggering business event; notification failure does not roll back order.

**Dependencies and completion**

- Event list, retention and read policy.
- Complete when only customer sees own records and counts match unread rows.

### F32. WhatsApp and phone contact

**Description / behavior**

Provide phone/WhatsApp contact links and owner-initiated click-to-chat. Summary specifies owner manually sends messages; automated WhatsApp send is not confirmed.

**Files**

- Frontend: `HelpDrawer.tsx`, contact UI, `AdminOrderDetailPage.tsx` for owner link if approved.
- Backend: no backend required for click-to-chat; optional message-generation endpoint only if approved.

**APIs**

- No current adapter. Do not add WhatsApp API endpoint for a simple link.

**External services**

- WhatsApp app/web deep link, user-initiated. WhatsApp Business API/provider automation is separate, unselected and may incur costs/approval.

**Logic / algorithm**

- Construct safe `wa.me`/tel URI from approved business/customer contact and URL-encoded text. Do not auto-send or expose customer phone to unauthorized users.

**Dependencies and completion**

- Approved support phone, message templates, consent and whether automation is truly required.
- Complete when link opens correct conversation and no message is sent without explicit user action.

### F33. Browser GPS, order coordinates and Maps directions

**Description / behavior**

Optionally let customer share location to assist delivery, store coordinates per order, and show a Google Maps directions link to the owner. Summary excludes live driver tracking.

**Files**

- Frontend: `CheckoutPage.tsx` and address feature; no current GPS adapter.
- Backend: address/order snapshot schema fields and access policy; no standalone endpoint required if fields are submitted with address/order.

**APIs**

- Add optional coordinate fields only after agreed precision, consent and retention contract.
- No Maps backend API is required for a basic directions URL.

**External services**

- Browser Geolocation API is built into browsers and requires permission.
- Google Maps directions link proposed. Google Maps Platform API usage is not automatically required for a URL link; billing/key requirements depend on chosen implementation.

**Logic / algorithm**

- Request only after user action; validate latitude/longitude ranges; manual address remains available if denied; order stores immutable coordinate snapshot; no driver location collection.

**Dependencies and completion**

- Consent text, data access roles, retention/deletion and Maps link format.
- Complete when permission denial works, coordinates are private and no live tracking appears.

### F34. External email/SMS/WhatsApp notifications and downtime alerts

**Description / behavior**

Separate operational alerts from the website notification feature. Summary requires downtime owner alerts and mentions manual escalation; SMS provider is unresolved.

**Files**

- Backend: monitoring/alert adapter, worker or hosted monitoring configuration; deployment docs/runbook.
- Frontend: none for server downtime alert.

**APIs**

- Internal provider webhook/email API only after vendor selection; not currently defined by frontend.

**External services**

- Monitoring/alert service: prefer free option but not selected. OTP/SMS vendor is separately unselected. Do not treat WhatsApp Business automation as free click-to-chat.

**Logic / algorithm**

- Health checks, threshold/window, dedup/cooldown, alert escalation, recovery notification and secret redaction.

**Dependencies and completion**

- Provider, recipient, alert threshold, on-call owner and cost.
- Complete when test alert and recovery alert are received and no secrets/customer data appear.

### F35. Invoices and downloadable receipts

**Description / behavior**

Allow customer to download order receipt/invoice and owner to review records. Summary says downloadable invoices. Do not call a document a tax invoice until tax/legal requirements are confirmed.

**Files**

- Frontend: order detail page, invoice download control; current page `OrderDetailPage.tsx`.
- Backend: invoice render/service, order snapshot, authorized download route.

**APIs**

- No current adapter. Proposed `GET /api/v1/orders/{id}/invoice` returning a documented PDF or safe redirect.

**External services**

- PDF generation can be server-side; no vendor required.

**Logic / algorithm**

- Render immutable order snapshot; authorize order ownership; stable invoice number; protect formula/HTML injection; no current-price substitution.

**Dependencies and completion**

- GST/legal fields, invoice numbering, currency/tax, file retention and PDF format.
- Complete when unauthorized access fails and totals match order snapshot.

### F36. Admin reports, CSV/Excel exports and full data export

**Description / behavior**

Owner reviews reports and exports supported records, including requested full data export support.

**Files**

- Frontend: `AdminAnalyticsPage.tsx`, export controls to add.
- Backend: reports/export endpoints, bounded query service, optional worker for large files.

**APIs**

- No current adapters. Proposed `GET /api/v1/admin/reports/...`, `POST /api/v1/admin/exports`, `GET /api/v1/admin/exports/{id}`; fixtures and limits required.

**External services**

- None required; object storage only if export retention/download delivery requires it.

**Logic / algorithm**

- Authorize owner, bound date/row range, define metrics, redact unnecessary PII, escape spreadsheet formula cells, audit exports, expire temporary artifacts.

**Dependencies and completion**

- Metric/timezone definitions, export formats/size, retention, privacy policy.
- Complete when totals reconcile, unsafe cells are escaped and no non-admin can export.

### F37. Contact form and customer support request

**Description / behavior**

Let customer contact the business via approved form or static contact links. Summary lists contact form and phone/WhatsApp links.

**Files**

- Frontend: `HelpDrawer.tsx` and proposed contact form component/page.
- Backend: only if request persistence/triage is approved: `contact.py`, schema/model, rate limit and retention.

**APIs**

- No current API adapter. Proposed `POST /api/v1/contact-requests`; do not build unless the team decides how requests are received/handled.

**External services**

- Email/helpdesk provider unselected. Manual WhatsApp/tel links require no backend provider.

**Logic / algorithm**

- Validate and bound fields; anti-spam throttling; never request password/OTP/payment card information; encode output on admin view.

**Dependencies and completion**

- Recipient workflow, contact details, response SLA, consent and retention.
- Complete when submission has a real destination and reports success only after durable acceptance.

## G. Deployment, security and operations

### F38. Secure application configuration and secrets

**Description / behavior**

Run frontend/backend with per-environment config without exposing credentials; protect database, payment, OTP, media and monitoring secrets.

**Files**

- `frontend/.env.example`; backend `.env.example`; backend `core/config.py`; `.gitignore`; deployment environment config.
- Proposed CI secret configuration only after workflow is implemented.

**APIs**

- No product API; impacts all integrations.

**External services**

- Hosting secret store depends on selected provider. No service selected.

**Logic / algorithm**

- Validate required settings by environment; fail closed in production; redact secrets from exceptions/logs; rotate leaked credentials.

**Dependencies and completion**

- Hosting choice, secret inventory, domain/origin/CORS policy.
- Complete when no secrets exist in Git/bundle/logs and production refuses unsafe/missing config.

### F39. Security controls, privacy and authorization

**Description / behavior**

Protect customer/admin access and sensitive data throughout every feature.

**Files**

- Backend `core/security.py`, API dependencies, schemas, models; audit service; frontend auth-aware states; security guide.

**APIs**

- Cross-cutting: auth, profile, address, order, wallet, admin, payment webhook and export routes.

**External services**

- None required; MFA/monitoring vendor unselected.

**Logic / algorithm**

- Server-side auth, least privilege, owner checks, password hashing, CSRF strategy if cookie auth, CORS allowlist, throttling, parameterized DB access, signed webhook verification, data minimization.

**Dependencies and completion**

- Auth transport, privacy/retention, production origin, threat review.
- Complete when negative authorization tests cover every route class and secrets/PII are not leaked.

### F40. Database backup, restore and retention

**Description / behavior**

Automate daily backups to off-server storage, alert on failures, rehearse restoration, and implement approved retention/deletion rules.

**Files**

- Proposed `infra/scripts/backup_postgres.sh`, deployment/runbook docs, monitoring config; backend retention jobs only when policy exists.

**APIs**

- No customer API.

**External services**

- Backup storage service/location not selected; cost/storage retention must be verified.

**Logic / algorithm**

- Encrypt backup; verify completion/checksum; retain by approved policy; test restore to isolated environment; document RPO/RTO. Backup is not accepted as verified until restore succeeds.

**Dependencies and completion**

- Provider, data sensitivity, retention, recovery objectives, alert recipient.
- Complete when automated backup and restore rehearsal produce a usable DB without public exposure.

### F41. Hosting, domain, DNS, TLS and deployment

**Description / behavior**

Deploy frontend/backend/database to production, connect API securely, configure domain/DNS/TLS/reverse proxy and release process.

**Files**

- `frontend` production build config; backend runtime config; proposed `infra/nginx/`, `infra/systemd/`, deployment scripts/runbook, CI workflows.

**APIs**

- All APIs via chosen public API origin; `/health` for monitoring.

**External services**

- Frontend: Cloudflare Pages proposed.
- Backend/database: Host IT Smart VPS SM 2 shortlisted; not confirmed purchased.
- DNS: Cloudflare proposed; SSL: Let's Encrypt proposed; image R2 proposed. Costs/renewals/limits require verification.

**Logic / algorithm**

- Build immutable artifact, deploy reviewed main, controlled DB migration once, health/smoke checks, rollback/forward-fix strategy; avoid exposing DB port publicly.

**Dependencies and completion**

- Domain, hosting purchase/renewal, accounts, secrets, CORS/cookie topology, backup/monitoring.
- Complete when real public domain uses HTTPS, production APIs persist data, restore/rollback process is documented and client walkthrough passes.

### F42. CI, tests, release and client acceptance

**Description / behavior**

Automatically validate frontend/backend/contract changes and perform production smoke acceptance. The new repo currently has empty CI workflow placeholders; they must be implemented before anyone claims CI is running.

**Files**

- `.github/workflows/frontend-ci.yml`, `.github/workflows/backend-ci.yml`, `.github/pull_request_template.md` (currently placeholders in inspected GitHub tree).
- `backend/tests/`; frontend tests to add based on current tooling.

**APIs**

- Contract fixture checks cover API payload compatibility.

**External services**

- GitHub Actions. No paid CI service required.

**Logic / algorithm**

- Frontend install/build; backend lint/type/test; PostgreSQL service for DB integration tests; migration upgrade from empty DB; fixture assertions; no secret values in logs.

**Dependencies and completion**

- Implemented workflows, dependency/toolchain decisions and tests.
- Complete when required checks run on PR and release checklist/manual end-to-end flow passes. Do not count empty workflow files as CI.

---

## 5. API surface index by implementation status

### Already declared in frontend adapter code (backend must match these)

| Method/path | Adapter |
|---|---|
| `GET /health` | `apiClient.getHealth()`; root, no `/api/v1` |
| `GET /api/v1/categories` | `catalogueApi.getCategories`, `dataClient.getCategories` |
| `GET /api/v1/products` | `catalogueApi.getProducts`, `dataClient.getProducts` |
| `GET /api/v1/products/{id}` | `catalogueApi.getProductById` |
| `POST /api/v1/admin/products` | `catalogueApi.createAdminProduct` |
| `PATCH /api/v1/admin/products/{id}` | `catalogueApi.updateAdminProduct` |
| `POST /api/v1/serviceability/check` | `ordersApi.checkServiceability` |
| `GET /api/v1/cart` | `ordersApi.getCart` |
| `PUT /api/v1/cart/items/{variant_id}` | `ordersApi.upsertCartItem` |
| `DELETE /api/v1/cart/items/{variant_id}` | `ordersApi.removeCartItem` |
| `POST /api/v1/checkout/quote` | `ordersApi.getCheckoutQuote` |
| `POST /api/v1/orders` | `ordersApi.createOrder`; requires `Idempotency-Key` |
| `GET /api/v1/orders` | `ordersApi.getOrders` |
| `GET /api/v1/orders/{id}` | `ordersApi.getOrderById` |
| `POST /api/v1/orders/{id}/cancel` | `ordersApi.cancelOrder` |
| `POST /api/v1/auth/register` | `authApi.register` |
| `POST /api/v1/auth/login` | `authApi.login` |
| `POST /api/v1/auth/logout` | `authApi.logout` |
| `GET /api/v1/me` | `authApi.getMe` |
| `PATCH /api/v1/me` | `authApi.updateMe` |
| `POST /api/v1/me/deletion-requests` | `authApi.requestDeletion` |
| `PATCH /api/v1/admin/orders/{id}/status` | `adminApi.updateOrderStatus` |
| `POST /api/v1/admin/inventory/adjustments` | `adminApi.adjustInventory` |

These adapters are **not currently wired to the UI simply because they exist**. Confirm each page import/use during integration.

### Required feature APIs not yet declared by current frontend adapters

These require new DTOs/adapters/fixtures before backend implementation: address CRUD; OTP recovery; customer/admin session detail; dashboard metrics; admin order list/detail; customer management; bulk product edit and duplicate; inventory read/history; delivery personnel and assignments; slot admin; coupons/admin promotions; wallet ledger/history; referrals; reviews/moderation; notification read state; payment intent/status/webhook/refunds; invoice download; reports/exports; contact request; GPS coordinate fields; backup/monitoring are operational interfaces, not public customer APIs.

---

## 6. External service register

| Service/capability | Intended use | Status / cost note |
|---|---|---|
| Cashfree | Online UPI/card/netbanking payment candidate | Under consideration; onboarding, fees and production availability unverified |
| OTP/SMS provider | Phone account recovery | Not selected; per-message cost and India sender/DLT onboarding must be checked |
| WhatsApp | Owner click-to-chat/contact | Manual user-initiated link is in scope; automated WhatsApp Business sending is not confirmed and may cost/require approval |
| Cloudflare Pages | Frontend hosting | Proposed; not confirmed deployed |
| Host IT Smart SM 2 VPS | Backend/PostgreSQL hosting | Shortlisted only; purchase, term and renewal price unconfirmed |
| Cloudflare DNS | Domain DNS | Proposed; account/domain setup not confirmed |
| Let's Encrypt | TLS certificate | Proposed free certificate approach; operational renewal still required |
| Cloudflare R2 | Product image/object storage | Proposed; usage pricing and storage workflow unconfirmed |
| Google Maps | Directions link | Link may not require Maps API; API/key/billing depends on chosen feature implementation |
| YouTube | Product video embeds | Free embed candidate; content URL allowlist and privacy behavior required |
| Backup storage | Off-server DB backups | Provider not selected; storage/retention cost open |
| Monitoring/alerts | Downtime alerts to owner | Provider not selected; prefer free option only after capability/security review |

Do not add a provider SDK, secret variable, vendor webhook or purchase instruction until project owner approves the provider, account, cost and implementation behavior.

## 7. Feature dependencies and parallel lanes

```text
Catalogue contract ──> Catalogue DB/API ──> Storefront live catalogue
Auth/session ──> Addresses ──> Serviceability/slots ──┐
Catalogue variants ──> Cart ──> Quote/pricing ────────┼─> Order transaction ─> Order history/status
Inventory rules ─────────────────────────────────────┘
Order transaction ─> COD/payment adapter ─> verified payment/refund
Admin auth ─> product/inventory/order/customer/operations tools
```

**Santosh can proceed independently:** preserve/refine frontend, connect pages against shared fixtures, implement adapter methods/UI errors, static admin/product forms, responsive and accessibility work.  
**Satwik can proceed independently:** schema/migration/repository/persistence, transaction tests, inventory concurrency and fixtures/OpenAPI examples.  
**Joint gates:** agree field names, money, auth transport, product/variant mapping, stock/order states and provider contracts before either side ships a breaking interface.

For every feature, PR definition of done includes API contract + fixture, exact owned files, migration owner, checks actually run, demo/API behavior, auth/security cases, and a handoff note so different work hours do not block progress.

## 8. Feature completeness checklist

Do not mark a feature complete because a page or endpoint exists. Require all applicable items:

- User behavior and edge cases implemented in the preserved UI.
- Backend route validates inputs and authenticates/authorizes actor.
- Persistence and migration work against PostgreSQL.
- Response matches frontend TypeScript DTO and fixture exactly.
- Errors, empty, loading, retries, duplicate requests and conflicts behave correctly.
- Money/stock/payment/order invariants are server-enforced.
- External service has selected account, tested sandbox/configuration, cost awareness and secure secrets process.
- Tests/checks are run and reported honestly.
- Production configuration, logging, backup, monitoring and recovery are included before launch where relevant.
- Documentation status accurately distinguishes built, demo-only, planned and blocked.
