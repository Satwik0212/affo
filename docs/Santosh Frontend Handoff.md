# Santosh Frontend Handoff

This document records backend feature contracts merged to `main` for frontend integration by Santosh.

---

## F18 — Owner/Admin Authentication

- **Backend PR**: https://github.com/Satwik0212/affo/pull/44
- **PR Head Commit**: `2058ab627bc1a944394dd272190e7eeedc593e5a`
- **Merge Commit SHA**: `ac7a9139050e0a809ab5a765cdf89c5a5aef2551`
- **Owner Provisioning Behavior**:
  - `backend/scripts/create_owner.py` provisions or promotes an active `admin` account in PostgreSQL with Argon2id password hashing.
- **Admin Login & RBAC Behavior**:
  - Admin login uses `POST /api/v1/auth/login` with `identifier` (email or phone) and `password`, issuing an `HttpOnly` `affo_session` cookie.
  - Admin endpoints enforce `require_admin` (`backend/app/api/dependencies.py`), allowing the `admin` role.
- **401 / 403 Behavior**:
  - Unauthenticated requests (missing/expired/revoked `affo_session` cookie) return `401 Unauthorized` with standard error envelope (`{"error": {"code", "message", "request_id"}}`).
  - Authenticated non-admin (`customer`) requests to `/api/v1/admin/*` return `403 Forbidden` with `error.code == "forbidden"`.
- **Session / Logout Behavior**:
  - `GET /api/v1/me` returns the authenticated user profile (`id`, `name`, `email`, `phone`, `role`, `created_at`).
  - `POST /api/v1/auth/logout` (requires `Origin` header for CSRF) revokes the active session and clears the `affo_session` cookie (`204 No Content`).
- **Required Frontend Files**:
  - `frontend/src/components/admin/AdminTopbar.tsx`
  - `frontend/src/components/admin/AdminLayout.tsx`
  - `frontend/src/pages/admin/AdminLoginPage.tsx`
- **Frontend Acceptance Criteria**:
  - Admin login page authenticates via `POST /api/v1/auth/login` and redirects to admin routes only when `role` is `admin`.
  - `AdminLayout` / `AdminTopbar` guard admin routes against `401`/`403` and wire logout to `POST /api/v1/auth/logout`.
- **Required Frontend Build / Tests**:
  - `npm run build` and `npm test` in `frontend/`

---

## F16 — Order Confirmation and Receipt

- **Backend PR**: https://github.com/Satwik0212/affo/pull/45
- **PR Head Commit**: `86648bd21ddca1a20e5832b49a44c8d0a5d23987`
- **Merge Commit SHA**: `6308623077f380b67f971014df6210e8da44e4ee`
- **Updated `GET /api/v1/orders/{order_id}` (`OrderDetail`) Response Fields**:
  - Existing fields: `id`, `number`, `status`, `payment_status`, `total`, `created_at`, `items`, `payment_action`
  - Added fields: `payment_method`, `subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `amount_due`, `address_snapshot`, `status_events`
- **Updated `OrderLineItem` Fields**:
  - Added fields: `unit`, `sku`
- **Ownership & 404 Behavior**:
  - `GET /api/v1/orders/{order_id}` enforces `order.user_id == current_user.id`; non-existent or non-owned orders return `404 Not Found` with standard error envelope.
- **Required Frontend Files**:
  - `frontend/src/lib/api/orders.ts`
  - `frontend/src/pages/store/OrderSuccessPage.tsx`
  - `frontend/src/pages/store/OrderDetailPage.tsx`
- **Frontend Acceptance Criteria**:
  - `orders.ts` types and parses `payment_method`, `subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `amount_due`, `address_snapshot`, `status_events`, and item `unit`/`sku`.
  - `OrderSuccessPage` and `OrderDetailPage` render itemized receipt totals, delivery address snapshot, payment method, and status timeline from `GET /api/v1/orders/{order_id}`.
- **Required Frontend Build / Tests**:
  - `npm run build` and `npm test` in `frontend/`

---

## F01 — Home Page, Brand Content, and Navigation

- **Merged PR**: https://github.com/Satwik0212/affo/pull/38 (`3fb2f0e583ee1e42e6ca2f6a2f6065067e15b2e7`)
- **Merge Commit SHA**: `cc9f99666e436fe4192d353ca17cc4e660bbd828`
- **Frontend Files Changed**:
  - `frontend/src/components/storefront/HeroSection.tsx`
  - `frontend/src/components/storefront/StoreFooter.tsx`
  - `frontend/src/components/storefront/StoreHeader.tsx`
  - `frontend/src/pages/store/HomePage.tsx`
  - `frontend/src/pages/store/HomePage.test.tsx`
- **Backend API Contracts Consumed**: `GET /api/v1/categories`, `GET /api/v1/products`
- **API-Mode Behavior**: Renders live categories and featured/active products from backend APIs without demo/localStorage fallback.
- **Acceptance Criteria**: Home page navigation, hero CTAs, and storefront header/footer links resolve cleanly to live routes.
- **Tests / Build Verification**: `Frontend build` (`npm run build` + `npm test`) passed on merge commit.

---

## F03 — Categories, Subcategories, and Category Navigation

- **Merged PR**: https://github.com/Satwik0212/affo/pull/39 (`b69a9ff20c14edec985b804aa4118439ae0d4916`)
- **Merge Commit SHA**: `0f200ecb99c190b7b42e93b58937a7ec52119c91`
- **Frontend Files Changed**:
  - `frontend/src/pages/store/CategoryPage.tsx`
  - `frontend/src/pages/store/CategoryPage.test.tsx`
- **Backend API Contracts Consumed**: `GET /api/v1/categories`, `GET /api/v1/products?category_id=...`
- **API-Mode Behavior**: Loads category hierarchy and filtered products from backend APIs.
- **Acceptance Criteria**: Category and subcategory navigation filters products accurately and handles empty/missing categories gracefully.
- **Tests / Build Verification**: `Frontend build` (`npm run build` + `npm test`) passed on merge commit.

---

## F04 — Product Search, Filters, Sorting, and Pagination

- **Merged PR**: https://github.com/Satwik0212/affo/pull/40 (`fa0bc91837e68a1ba55305e38f5607f791112ff5`)
- **Merge Commit SHA**: `fe9c635377d5587e3f75028c10cb5437f3c7c754`
- **Frontend Files Changed**:
  - `frontend/src/pages/store/ShopPage.tsx`
  - `frontend/src/pages/store/ShopPage.test.tsx`
- **Backend API Contracts Consumed**: `GET /api/v1/products` (`q`, `category_id`, `sort`, `cursor`, `limit`)
- **API-Mode Behavior**: Drives search, filtering, sorting, and cursor pagination directly from backend query parameters.
- **Acceptance Criteria**: Search/filter/sort/pagination controls update results from live API responses without fabricated counts or prices.
- **Tests / Build Verification**: `Frontend build` (`npm run build` + `npm test`) passed on merge commit.

---

## F05 — Product Details, Pack/Variant Selection, Images, and Media

- **Merged PR**: https://github.com/Satwik0212/affo/pull/41 (`80c86c5c01e3d9f2349458a57c41c0300ab181ac`)
- **Merge Commit SHA**: `6cf974f7a479d29788b56570c605c4c925a4671e`
- **Frontend Files Changed**:
  - `frontend/src/lib/media.test.ts`
  - `frontend/src/pages/store/ProductDetailPage.tsx`
  - `frontend/src/pages/store/ProductDetailPage.test.tsx`
- **Backend API Contracts Consumed**: `GET /api/v1/products/{product_id}`
- **API-Mode Behavior**: Renders real product variants, prices, stock availability, and media URLs from backend API.
- **Acceptance Criteria**: Variant selection updates displayed price and add-to-cart target; media gallery handles images safely.
- **Tests / Build Verification**: `Frontend build` (`npm run build` + `npm test`) passed on merge commit.

---

## F32 — WhatsApp and Phone Contact (Reviewed — Pending Final Merge)

- **PR**: https://github.com/Satwik0212/affo/pull/42 (`70eed91004941dd84d9772dc40f60dc3e1e9513a`, **unmerged** pending owner contact-data sign-off)
- **Frontend Files Changed**:
  - `frontend/src/components/storefront/HelpDrawer.tsx`
  - `frontend/src/components/storefront/HelpDrawer.test.tsx`
  - `frontend/src/components/storefront/StoreFooter.tsx`
  - `frontend/src/lib/contact.ts`
  - `frontend/src/lib/contact.test.ts`
  - `frontend/src/pages/store/OrderDetailPage.tsx`
- **Backend API Contracts Consumed**: None (client-side contact link formatting via `formatTelHref`, `formatWhatsAppHref`, `formatMailtoHref`).
- **API-Mode Behavior**: Sanitizes phone/WhatsApp/email strings into `tel:`, `https://wa.me/<digits>`, and `mailto:` URIs.
- **Acceptance Criteria**: No merge conflicts against `main` (`NO_CONFLICT`); `Frontend build` passed; confirm owner-approved production contact values before merging.
- **Tests / Build Verification**: `Frontend build` (`npm run build` + `npm test`) passed on PR #42 head.

---

## F10 — Saved Addresses and Default Address

- **Merged PR**: https://github.com/Satwik0212/affo/pull/46 (`3cb90b0bca7f0bc4bc5de8c10255aaae1a8616a3`)
- **Merge Commit SHA**: `e28dad5e3fcfb925b600f245cfe8a3dff468e437`
- **Address CRUD Contract**:
  - `GET /api/v1/addresses`, `POST /api/v1/addresses`, `PATCH /api/v1/addresses/{address_id}`, `DELETE /api/v1/addresses/{address_id}`
  - Fields: `id`, `recipient_name`, `phone`, `line1`, `locality`, `city`, `pincode` (`^[0-9]{6}$`), `delivery_note`, `is_default`
- **Default-Address Behavior**:
  - Setting `is_default: true` serializes default switching per user and clears previous defaults; deleting a default address deterministically promotes a fallback default if another address exists.
- **Quoted-Address Deletion Behavior**:
  - Deleting an address referenced by an active/historical checkout quote no longer raises an unhandled `500`; quote cleanup preserves historical order data.
- **Validation / Error Behavior**:
  - Blank/whitespace-only fields are rejected with `422`; non-owned or missing address IDs return `404`.
- **Required Frontend Files**:
  - `frontend/src/lib/api/addresses.ts`
  - `frontend/src/pages/store/AccountPage.tsx`
  - `frontend/src/pages/store/CheckoutPage.tsx`
- **Frontend Acceptance Criteria**:
  - Address book supports create, edit, delete (including quoted addresses), and default-address switching against live APIs.
- **Frontend Test Requirements**:
  - `npm run build` and `npm test` in `frontend/`

---

## F20 — Inventory Operations and Availability

- **Merged PR**: https://github.com/Satwik0212/affo/pull/47 (`8be1bcc312b5d5f9a3dcf6b24e28805231d26055`)
- **Merge Commit SHA**: `6a5d6915fb98960a5bc13f0b53f5fce88a668c6e`
- **Inventory List Query Parameters**:
  - `GET /api/v1/admin/inventory` supports `cursor`, `limit`, and server-side `low_stock` filtering.
- **Low-Stock Filtering Contract**:
  - Filtering is executed server-side in PostgreSQL (`on_hand - reserved <= threshold`) with deterministic pagination.
- **Movement-History Endpoint**:
  - `GET /api/v1/admin/inventory/{variant_id}/movements` returns paginated inventory movement history (`delta`, `reason`, `reference_type`, `created_at`).
- **Pagination Response**:
  - Standard `PaginatedList` envelope (`items`, `next_cursor`, `has_more`, `total_count`).
- **Admin Authorization Behavior**:
  - All inventory and movement endpoints enforce `require_admin` (`401` unauthenticated, `403` customer).
  - Stock adjustments use `FOR UPDATE` locking and reject negative `on_hand` or `reserved > on_hand`.
- **Required Frontend Files**:
  - `frontend/src/lib/api/admin.ts`
  - `frontend/src/pages/admin/AdminInventoryPage.tsx`
- **Frontend Acceptance Criteria**:
  - Admin inventory page displays live stock/reserved/available counts, server-side low-stock filter, stock adjustment form, and movement history.
- **Frontend Test Requirements**:
  - `npm run build` and `npm test` in `frontend/`

---

## F11 — Persistent Shopping Cart

- **Merged PR**: https://github.com/Satwik0212/affo/pull/48 (`7dccc0dfa31a6d7f1c68bf18667fb3d49bf361fb`)
- **Merge Commit SHA**: `853bd930c71994434d9ea8145e270c12d36bfd39`
- **F11 Response Fields (`CartResponse` / `CartLine`)**:
  - `items`: list of `CartLine` (`variant_id`, `quantity`, `display_price`, plus persisted catalogue metadata: `product_id`, `product_name`, `variant_label`, `unit`, `sku`, `image_url`, `available`, `unavailable_reason`)
- **Cart Quantity Semantics**:
  - `PUT /api/v1/cart/items/{variant_id}` uses exact set-quantity semantics (`quantity >= 1`; `0` or negative returns `422`).
  - `DELETE /api/v1/cart/items/{variant_id}` removes the item (`204 No Content`).
  - Cart creation and item upserts are concurrency-safe in PostgreSQL.
- **Stale-Item Behavior**:
  - `available` and `unavailable_reason` are server-derived from persisted catalogue/inventory state (inactive product/variant or insufficient available stock).
- **Frontend Files Requiring Updates**:
  - `frontend/src/lib/api/cart.ts`
  - `frontend/src/components/storefront/CartDrawer.tsx`
  - `frontend/src/pages/store/CartPage.tsx`
- **Frontend Acceptance Criteria**:
  - Cart drawer and cart page render server-derived product/variant metadata, `available` state, and `unavailable_reason` without demo/localStorage fallback, and send exact set-quantity updates.
- **Required Frontend Build / Tests**:
  - `npm run build` and `npm test` in `frontend/`

---

## Frontend Handoff Completion Log (Santosh)

- **F18 — Owner/Admin Authentication**: Frontend handoff **COMPLETE** — PR #49 (`https://github.com/Satwik0212/affo/pull/49`), merge commit `fdf38ea89f019d9782557aa99dddaea4ce9e177c` (`Frontend build` passed).
- **F16 — Order Confirmation and Receipt**: Frontend handoff **COMPLETE** — PR #50 (`https://github.com/Satwik0212/affo/pull/50`), merge commit `796e6cd37b04602972966a5c5783d97d2aee57cd` (`Frontend build` passed).
- **F10 — Saved Addresses and Default Address**: Frontend handoff **COMPLETE** — PR #51 (`https://github.com/Satwik0212/affo/pull/51`), merge commit `e300f392ac7126369ec74db6363c665e3212d46d` (`Frontend build` passed).
- **F20 — Inventory Operations and Availability**: Frontend handoff **COMPLETE** — PR #52 (`https://github.com/Satwik0212/affo/pull/52`), merge commit `b641cedc4bd8a5da37ed887f308f335d5f873855` (`Frontend build` passed).

---

## F21 — Admin Dashboard and Analytics

- **Merged PR**: https://github.com/Satwik0212/affo/pull/53 (`391bd887c6ae9319a6cfea567381931d1d805151`)
- **Merge Commit SHA**: `976722c75fa504b985668389dc53bbb26e8bf749`
- **API Endpoints & Query Parameters** (all protected by `require_admin` — `401`/`403` for non-admins):
  - `GET /api/v1/admin/reports/summary` (`start_date`, `end_date`, `all_time=false`)
  - `GET /api/v1/admin/reports/trends` (`granularity=daily|weekly|monthly`, `start_date`, `end_date`, `all_time=false`)
  - `GET /api/v1/admin/reports/breakdowns` (`start_date`, `end_date`, `all_time=false`, `limit=10` `1..50`)
  - `GET /api/v1/admin/reports/orders.csv` (`start_date`, `end_date`, `all_time=false`, hard limit of `5000` rows; returns `422` if exceeded; formula-escaped cells)
- **Revenue Metric Definitions**:
  - `gross_revenue`: Sum of `total_minor` for non-`cancelled`/non-`failed` orders.
  - `collected_revenue` (and `total_revenue`): Sum of `total_minor` for non-`cancelled`/non-`failed` orders with `payment_status == "captured"` only (excludes `pending_payment` and `cod_pending`).
  - `net_revenue`: Currently equals `collected_revenue` with `refunds_represented: false` explicitly returned until a `refunds` table is added.
- **Asia/Kolkata Date-Range Behavior**:
  - Defaults to the last 30 calendar days in `Asia/Kolkata` (`timezone: "Asia/Kolkata"`). `all_time=true` cannot be combined with `start_date` or `end_date` (`422`).
- **Response Shapes**:
  - `AdminRevenueTrendsResponse`: `granularity`, `timezone`, `start_date`, `end_date`, `all_time`, `refunds_represented`, `points` (`bucket_start`, `label`, `order_count`, `gross_revenue`, `collected_revenue`, `net_revenue`).
  - `AdminAnalyticsBreakdownsResponse`: `timezone`, `start_date`, `end_date`, `all_time`, `top_products`, `categories`, `order_statuses`.
- **Required Frontend Files**:
  - `frontend/src/lib/api/admin.ts`
  - `frontend/src/pages/admin/AdminAnalyticsPage.tsx`
- **Frontend Acceptance Criteria**:
  - Dashboard displays `gross_revenue`, `collected_revenue`, `net_revenue`, `refunds_represented` notice, IST date-range filters, trend charts, product/category/status breakdowns, and CSV export download handling `422` row-limit errors cleanly.
- **Required Frontend Tests**:
  - `npm run build` and `npm test` in `frontend/`

---

## F14 — Cart Totals, Coupon Validation, and Checkout Quote

- **Merged PRs**: https://github.com/Satwik0212/affo/pull/55 (`a99a44adb45f762bc2210e857e449da526d9f0ad`) + F12/F13 Integration https://github.com/Satwik0212/affo/pull/89 (`25db9e044256adddcdedeeedb86503cd39fc6d62`, `0009_checkout_quote_slot`)
- **Latest Integration Commit SHA**: `31a99968021e628a8163e19c4a5a3eb47df8c5b8`
- **Quote Endpoint Contract (`POST /api/v1/checkout/quote`)**:
  - Request body: `{ address_id, slot_id?, coupon_code?, wallet_amount_minor? }`
  - Response (`QuoteResponse`): `quote_id`, `expires_at`, `slot_id`, `slot_snapshot`, `items` (`variant_id`, `name`, `quantity`, `unit_price`, `line_total`), `subtotal`, `discount`, `delivery_fee`, `tax`, `total`, `wallet_applied`, `amount_due`, `issues`.
  - **F12 PIN Serviceability Enforcement**: Looks up `ServiceablePincode` for `address.pincode` (rejects unconfigured/inactive PINs with `422`), enforces `subtotal_minor >= min_order_minor` (`422`), and computes authoritative `delivery_fee` from `ServiceablePincode.delivery_fee_minor` in integer minor units (`INR`).
  - **F13 Slot Validation**: Non-empty `slot_id` is validated (`422` invalid UUID, `404` missing, `409` inactive/full/expired `Asia/Kolkata` cutoff) with `FOR UPDATE` locking and persisted on `CheckoutQuote` (`slot_id` + `slot_snapshot`) without incrementing `reserved_count`.
- **Idempotency & Unsupported-Field Behavior**:
  - Optional `Idempotency-Key` header (`scope="checkout:quote"`): replays cached response for identical payload, returns `409` on payload mismatch, and rejects blank header with `422`.
  - Non-empty `coupon_code` and positive `wallet_amount_minor` return explicit `422` (`ValidationDomainError`) and are never silently ignored.
- **Required Frontend Files**:
  - `frontend/src/lib/api/checkout.ts`
  - `frontend/src/pages/store/CheckoutPage.tsx`
- **Frontend Acceptance Criteria**:
  - Checkout page sends `Idempotency-Key` and selected `slot_id` on quote requests, displays only server-authoritative `delivery_fee` / `total` / `slot_snapshot`, and surfaces `404`/`409`/`422` errors cleanly without client-side fee/coupon/wallet fabrication.
- **Required Frontend Tests**:
  - `npm run lint`, `npm test`, and `npm run build` in `frontend/`

---

## F15 — Checkout and Order Creation

- **Merged PRs**: https://github.com/Satwik0212/affo/pull/57 (`ee46127f3cc01156f6e8fb3a971921959f6dac93`) + F12/F13 Integration https://github.com/Satwik0212/affo/pull/90 (`ef6b86956da0c3ffecf38d911ab3c2f2bee39a00`, `0010_order_slot_snapshot`)
- **Latest Integration Commit SHA**: `a1672ad2219832a4c5a71f6b69ce8063f23a14cd` (check `a1672ad` on `main`)
- **API Contract (`POST /api/v1/orders`)**:
  - Requires `Idempotency-Key` header (`422` if missing/blank; `409` on payload mismatch for reused key; idempotent replay returns original order without double-reserving inventory or slot capacity).
  - Request body: `{ quote_id?, address_id, payment_method: "cod", slot_id?, coupon_code?, wallet_amount_minor? }`
  - Enforces quote ownership (`403`), quote-to-address match (`422`), quote-to-slot match (`422`), quote expiry (`409`), and unresolved quote `issues` (`409`).
  - Revalidates F12 `ServiceablePincode` (`is_active`, `min_order_minor`, authoritative `delivery_fee_minor`) and atomically locks & reserves `delivery_slots` (`FOR UPDATE`, `Asia/Kolkata` cutoff, capacity check -> `409` if full/inactive/expired) alongside inventory reservations (`201 Created`).
  - Persists `slot_id` and immutable `slot_snapshot` on `Order` (returned in `OrderDetail`), and releases slot capacity automatically on order failure, cancellation (`POST /api/v1/orders/{order_id}/cancel`), or stale reservation expiry.
  - Rejects non-empty `coupon_code` and positive `wallet_amount_minor` with `422`.
- **Required Frontend Files**:
  - `frontend/src/lib/api/orders.ts`
  - `frontend/src/pages/store/CheckoutPage.tsx`
  - `frontend/src/pages/store/OrderCreation.test.tsx`
- **Frontend Acceptance Criteria**:
  - Checkout submits `POST /api/v1/orders` with `Idempotency-Key`, `quote_id`, and selected `slot_id`, handles `404`/`409`/`422` errors (clearing/refreshing stale slots or quotes), and navigates to order confirmation on `201`.

---

## F22 — Customer Administration

- **Merged PR**: https://github.com/Satwik0212/affo/pull/58 (`d8e40e86193b4f996bb4432beaafe09238ba93fc`)
- **Merge Commit SHA**: `c1bf12cb130f66819a360d42c900de26ba19f570`
- **API Endpoints** (all protected by `require_admin` — `401`/`403` for non-admins):
  - `GET /api/v1/admin/customers` (`query`, `status=active|suspended|pending_deletion|deleted`, `cursor`, `limit=1..100`) — keyset cursor pagination `(created_at DESC, id DESC)`, normalized wildcard-safe search.
  - `GET /api/v1/admin/customers/{customer_id}` — returns `AdminCustomerDetail` (`order_count`, `deletion_requests`, `updated_at`, no secrets/tokens).
  - `PATCH /api/v1/admin/customers/{customer_id}/status` (`{ status: "active" | "suspended", reason, expected_updated_at? }`) — optimistic concurrency check (`409`), revokes active sessions on `suspended`, persists `AuditEvent`.
  - `POST /api/v1/admin/customers/{customer_id}/deletion-requests/{request_id}/resolve` (`{ action: "approve" | "reject", reason? }`) — updates request status & audit event without destructive PII purge.
- **Required Frontend Files**:
  - `frontend/src/lib/api/admin.ts`
  - `frontend/src/pages/admin/AdminCustomersPage.tsx`
- **Frontend Acceptance Criteria**:
  - Admin customers page supports search, status filtering, cursor pagination, customer detail drawer/view with `order_count` & deletion requests, status toggling with `reason` + `expected_updated_at` (`409` conflict handling), and deletion request resolution.

---

## F17 — Customer Order List, Detail, Status Timeline & Cancellation

- **Merged PR**: https://github.com/Satwik0212/affo/pull/63 (`28101f85f719e8c4da40423beb34486b83c1ee08`)
- **Merge Commit SHA**: `fa07e70d6be28bb0e5206775169ca48b757c79aa`
- **API Contracts**:
  - `GET /api/v1/orders` (`cursor`, `limit`) — keyset pagination `(created_at DESC, id DESC)` returning customer's own orders (`422` on malformed cursor).
  - `GET /api/v1/orders/{order_id}` — enforces `order.user_id == current_user.id` (`404` otherwise); returns sorted `status_events` `(created_at, id)`, totals, `address_snapshot`, `payment_method`, and `cancellation_reason`.
  - `POST /api/v1/orders/{order_id}/cancel` (`{ reason? }`) — rejects blank `reason` (`422`), enforces cancellation cutoff & ownership, releases/restocks inventory atomically, and does not fabricate gateway refunds for captured online payments.
- **Required Frontend Files**:
  - `frontend/src/lib/api/orders.ts`
  - `frontend/src/pages/store/OrdersPage.tsx`
  - `frontend/src/pages/store/OrderDetailPage.tsx`
- **Frontend Acceptance Criteria**:
  - Order history uses keyset cursor pagination, order detail renders sorted `status_events` and `cancellation_reason`, and cancel modal/form handles `422`/`409` errors cleanly.

---

## F24 — Audit Log and Internal Admin Notifications

- **Merged PR**: https://github.com/Satwik0212/affo/pull/62 (`851a9f911ecb9f6384d0acf8909c06289b176d17`)
- **Merge Commit SHA**: `d864f08ea97155f94e43e25c79fb79170643356a`
- **API Endpoints** (all protected by `require_admin` — `401`/`403` for non-admins):
  - `GET /api/v1/admin/audit-events` (`actor_user_id`, `action`, `entity_type`, `entity_id`, `start_date`, `end_date`, `cursor`, `limit=1..100`) — paginated, sanitized audit events (secrets/tokens/PII redacted).
  - `GET /api/v1/admin/audit-events/{event_id}` — single audit event detail.
  - `GET /api/v1/admin/notifications` (`is_read`, `channel=in_app|email|sms|whatsapp`, `cursor`, `limit=1..100`) — returns `items`, `unread_count`, `next_cursor`, `has_more`.
  - `POST /api/v1/admin/notifications` (`{ target_user_id?, channel, title, body }`) — validates `target_user_id` is an active admin (`404` otherwise).
  - `POST /api/v1/admin/notifications/{notification_id}/read` — idempotent mark-as-read.
  - `POST /api/v1/admin/notifications/read-all` — bulk mark-as-read for authenticated admin.
- **Required Frontend Files**:
  - `frontend/src/lib/api/admin.ts`
  - `frontend/src/components/admin/AdminTopbar.tsx`
  - `frontend/src/pages/admin/AdminAuditPage.tsx` (or admin audit/notifications views)
- **Frontend Acceptance Criteria**:
  - Admin notifications bell/feed shows live `unread_count`, supports mark-read & read-all, and admin audit log view filters/paginates sanitized `AuditEvent` records.

---

## F26 — COD Order Handling and Collection

- **Merged PR**: https://github.com/Satwik0212/affo/pull/65 (`19b678d56203055f244da63df5a9e1e281215592`)
- **Merge Commit SHA**: `6ea9b7bf0ca97ab97b80e013fcc3e6a40075ecdf`
- **API Endpoints** (all protected by `require_admin` — `401`/`403` for non-admins):
  - `POST /api/v1/admin/orders/{order_id}/cod/capture` (supports `Idempotency-Key` replay/`409`; transitions COD `payment_status` to `captured` with `FOR UPDATE` locking)
  - `POST /api/v1/admin/orders/{order_id}/cod/refuse` (`{ reason? }`, supports `Idempotency-Key` replay/`409`; releases inventory reservations and records failed payment/order/status-event state)
  - `PATCH /api/v1/admin/orders/{order_id}/status` — blocks COD orders from transitioning to `delivered` while `payment_status != "captured"` (`409`).
  - Non-COD orders calling COD capture/refusal endpoints are rejected (`409`/`422`).
- **Required Frontend Files**:
  - `frontend/src/lib/api/admin.ts`
  - `frontend/src/pages/admin/AdminOrderDetailPage.tsx`
- **Frontend Acceptance Criteria**:
  - Admin order detail exposes COD collection (capture) and refusal actions only for COD orders with `payment_status != "captured"`, passes `Idempotency-Key`, and blocks/guides `delivered` transitions until COD payment is captured.

---

## F07 — Customer Registration and Login Hardening

- **Merged PR**: https://github.com/Satwik0212/affo/pull/69 (`b08cc9fbe1958c8e5cffde8ccc77e68ba5ee0ead`)
- **Merge Commit SHA**: `aacfea14c65b15a88480ddf687ab07f2ebf68bd0`
- **Phone-Format Behavior**:
  - `normalize_phone` canonicalizes phone numbers to E.164 (`+91XXXXXXXXXX` for 10-digit, `0`-prefixed 11-digit, or `91`-prefixed 12-digit Indian numbers, plus `00`/`+` E.164 8–15 digits).
  - Equivalent duplicate accounts (e.g., `9876543210` vs `+919876543210`) are rejected with `409 Conflict` (including concurrent race `IntegrityError` handling).
  - Invalid phone formats and blank/whitespace passwords are rejected with `422`.
- **Auth Error & Rate-Limit Behavior**:
  - `POST /api/v1/auth/login` returns generic `401` without revealing whether the phone/email exists; inactive/suspended users cannot authenticate.
  - Register and login endpoints enforce F39 sliding-window rate limiting and return `429 Too Many Requests` with `Retry-After` when exceeded.
- **Required Frontend Files**:
  - `frontend/src/lib/api/auth.ts`
  - `frontend/src/pages/store/LoginPage.tsx`
  - `frontend/src/pages/store/RegisterPage.tsx`
- **Frontend Acceptance Criteria**:
  - Registration and login forms accept valid phone formats or email, surface `409` duplicate, `422` validation, `401` invalid credentials, and `429` rate-limit errors cleanly without leaking sensitive fields.
- **F11 — Persistent Shopping Cart**: Frontend handoff **COMPLETE** — PR #54 (`https://github.com/Satwik0212/affo/pull/54`), merge commit `de943295c76568e7f94d34d1bd43ad7bebea4b96` (`Frontend build` passed).
- **F21 — Admin Dashboard and Analytics**: Frontend handoff **COMPLETE** — PR #56 (`https://github.com/Satwik0212/affo/pull/56`), merge commit `b5ce3b70ba41060619512c420bb51a10c6d19fc0` (`Frontend build` passed).
- **F14 — Cart Totals and Checkout Quote**: Frontend handoff **COMPLETE** — PR #59 (`https://github.com/Satwik0212/affo/pull/59`), merge commit `a3c42adcf18c44cc243f8aded76d5122ca96bcce` (`Frontend build` passed).
- **F15 — Checkout and Order Creation**: Frontend handoff **COMPLETE** — PR #60 (`https://github.com/Satwik0212/affo/pull/60`), merge commit `4d0715cca16f32d66c2218728801652a2ff0a97d` (`Frontend build` passed).
- **F17 — Customer Order History, Detail, and Cancellation**: Frontend handoff **COMPLETE** — PR #66 (`https://github.com/Satwik0212/affo/pull/66`), merge commit `e55666757d182cb3be17abaac269ac58241de5b7` (`Frontend build` passed).
- **F24 — Audit Log and Internal Admin Notifications**: Frontend handoff **COMPLETE** — PR #67 (`https://github.com/Satwik0212/affo/pull/67`), merge commit `276937bec4ccaad2e8d1f53fb846c15a9e90657e` (`Frontend build` passed).
- **F26 — COD Order Handling and Collection**: Frontend handoff **COMPLETE** — PR #70 (`https://github.com/Satwik0212/affo/pull/70`), merge commit `14416cc9d5ddf31e3328d33ac839125d7bb49a8b` (`Frontend build` passed).
- **F22 — Customer Administration**: Frontend handoff **COMPLETE** — PR #61 (`https://github.com/Satwik0212/affo/pull/61`), merge commit `fce49de38c61f3f25d13654772083650d0f4db54` (`Frontend build` passed).
- **F09 — Customer Profile and Deletion Request**: Frontend handoff **COMPLETE** — PR #75 (`https://github.com/Satwik0212/affo/pull/75`), merge commit `bb37c5a71ec1783489717e154950d15b4effc91b` (`Frontend build` passed).
- **F32 — WhatsApp & Phone Contact (PR #42)**: Blocked pending owner approval of production contact details and resolution of `StoreFooter.tsx` / `OrderDetailPage.tsx` overlap.

---

## F09 — Customer Profile and Deletion Request

- **Merged PR**: https://github.com/Satwik0212/affo/pull/71 (`344d989af53ee405f32b4545c99095bf580969e9`)
- **Merge Commit SHA**: `d0cb83dbc43551eaa3d2d7b098b35d25578e833a`
- **API Contracts**:
  - `GET /api/v1/me`, `PATCH /api/v1/me` (`UpdateProfileRequest` with `extra="forbid"`; normalizes `phone` via `normalize_phone`, validates `email`, resets `phone_verified_at`/`email_verified_at` on change, catches concurrent `IntegrityError` -> `409 Conflict`).
  - `POST /api/v1/me/deletion-requests` — `FOR UPDATE` user-row lock + race-safe pending request deduplication (`DeletionRequestResponse` with `request_id`, `status`, `submitted_at`, `resolved_at`).
  - `GET /api/v1/me/deletion-requests` — lists authenticated user's deletion requests newest-first.
  - `GET /api/v1/me/deletion-requests/{request_id}` — returns single deletion request owned by `current_user` (`404` otherwise).
- **Required Frontend Files**:
  - `frontend/src/lib/api/profile.ts` (or `auth.ts`)
  - `frontend/src/pages/store/ProfilePage.tsx`
- **Frontend Acceptance Criteria**:
  - Profile edit handles `409` duplicate phone/email, `422` validation errors, and deletion request list/detail displays `status`, `submitted_at`, and `resolved_at`.

---

## F12 — Configurable PIN Serviceability

- **Merged PR**: https://github.com/Satwik0212/affo/pull/78 (`6b8587bfba742ec8b222e82961c9a34e8696d061`)
- **Merge / Wiring Commit SHAs**: `88916075d57bb65f12ada337b0e958a5c3d9f2f0` (PR merge), `ce3dc8993d05c43afd69b66c7a33c33a6bd112b4` (wiring), `ea72e904c0e7baac41ea6de40153a138a4c33051` (CI green)
- **Alembic Migration**: `0007_serviceability` (`serviceable_pincodes`)
- **Public Endpoint**:
  - `POST /api/v1/serviceability/check` (request `{ "pincode": "560038" }`; `GET /api/v1/serviceability/check?pincode=560038` also supported)
  - **Actual `ServiceabilityCheckResponse` fields**:
    - `pincode`: `string`
    - `serviceable`: `boolean` (**fail-closed**: `false` for unconfigured or inactive PINs)
    - `city`: `string | null`
    - `state`: `string | null`
    - `min_order_minor`: `number | null`
    - `delivery_fee_minor`: `number | null`
    - `notes`: `string | null`
    - `available_slots`: `ServiceabilitySlot[]` (`{ id, label, start_utc?, end_utc? }`)
- **Admin Endpoints** (`require_admin`, `AuditEvent` logged):
  - `GET /api/v1/admin/serviceability/pincodes` (supports `is_active`, `query`, `limit=1..100`, `offset>=0`; returns `PaginatedList<AdminServiceablePincodeResponse>`)
  - `POST /api/v1/admin/serviceability/pincodes` (`201 Created`)
  - `PATCH /api/v1/admin/serviceability/pincodes/{id}` (`200 OK`)
  - `DELETE /api/v1/admin/serviceability/pincodes/{id}` (`204 No Content`)
  - **Admin create/update fields**: `pincode` (create only, 6-digit string), `city`, `state`, `is_active`, `min_order_minor` (`>= 0`), `delivery_fee_minor` (`>= 0`), `notes` (`<= 500` chars)
- **Error Behavior**:
  - `401` unauthenticated, `403` non-admin, `404` missing PIN ID, `409` duplicate PIN on create, `422` invalid 6-digit PIN format or blank `city`/`state` or negative minor amounts.
- **Required Frontend Files**:
  - `frontend/src/lib/api/serviceability.ts`
  - `frontend/src/pages/admin/AdminDeliveryPage.tsx`
  - `frontend/src/pages/store/CheckoutPage.tsx`
- **UI States & Frontend Acceptance Criteria**:
  - **Loading**: show pending indicator while checking PIN or loading admin PIN list.
  - **Empty**: admin table shows empty state prompting initial PIN configuration.
  - **Disabled / Unconfigured**: when `serviceable === false`, block/disable delivery promise in checkout and clearly inform the customer that delivery is unavailable for that PIN.
  - **Error**: surface `401`, `403`, `404`, `409` (duplicate PIN), and `422` (invalid PIN/fields) inline.
  - **Vitest Acceptance Tests**: verify unconfigured PIN (`serviceable: false`) disables checkout delivery, active PIN (`serviceable: true`) renders `min_order_minor`/`delivery_fee_minor`, and admin CRUD handles `409`/`422`/`403`.

---

## F13 — Configurable Delivery Slots & Capacity

- **Merged PR**: https://github.com/Satwik0212/affo/pull/81 (`6994b07124e3075550a2f58577156be049516044`)
- **Merge / Wiring Commit SHAs**: `7f8f4a1ff4a6c604c5a71f6b69ce8063f23a14cd` (PR merge + wiring), `34d6e5faf59f62ddc89982c26baa587b5739f0e8` (CI green)
- **Alembic Migration**: `0008_delivery_slots` (`delivery_slots`)
- **Public Endpoint**:
  - `GET /api/v1/delivery/slots?slot_date=YYYY-MM-DD` (`slot_date` optional)
  - **Actual `AvailableDeliverySlotsResponse`**:
    ```json
    {
      "timezone": "Asia/Kolkata",
      "slots": []
    }
    ```
    Each slot item (`DeliverySlotPublicResponse`) has: `id`, `slot_date`, `label`, `start_time`, `end_time`, `cutoff_time`, `remaining_capacity`, `notes`.
- **Admin Endpoints** (`require_admin`, `AuditEvent` logged):
  - `GET /api/v1/admin/delivery/slots` (`slot_date`, `is_active`, `limit=1..100`, `offset>=0`)
  - `POST /api/v1/admin/delivery/slots` (`201 Created`)
  - `PATCH /api/v1/admin/delivery/slots/{slot_id}` (`200 OK`)
  - `DELETE /api/v1/admin/delivery/slots/{slot_id}` (`204 No Content`)
  - **Admin fields**: `slot_date` (`YYYY-MM-DD`), `label`, `start_time`, `end_time`, `cutoff_time`, `capacity` (`>= 0`), `is_active`, `notes`.
- **Validation & Server Rules**:
  - `start_time < end_time` and `cutoff_time <= end_time` (`422` otherwise).
  - Inactive, full (`reserved_count >= capacity`), or cutoff-expired slots are excluded/unavailable.
  - Capacity is enforced server-side (`FOR UPDATE`); all slot dates/times/cutoffs use `Asia/Kolkata`.
  - No active slots exist until an admin creates them.
- **Required Frontend Files**:
  - `frontend/src/lib/api/delivery.ts`
  - `frontend/src/pages/admin/AdminDeliveryPage.tsx`
- **UI States & Frontend Acceptance Criteria**:
  - **Loading**: spinner/skeleton while fetching `slots`.
  - **Empty / Disabled**: when `slots` is `[]`, render an explicit unconfigured/unavailable message — never fabricate or fall back to demo slots.
  - **Error**: handle `401`, `403`, `404`, `409`, and `422` (invalid time window/cutoff).
  - **Vitest Acceptance Tests**: verify empty `slots: []` renders unconfigured state without fallback slots, valid `slots` render `Asia/Kolkata` windows and `remaining_capacity`, and admin form surfaces `422`/`409`.

---

## F23 — WhatsApp Dispatch Sharing (MVP)

- **Merged PR**: https://github.com/Satwik0212/affo/pull/82 (`cfd81cc861cf7bd836a7fe6001f3bc14082fbc03`)
- **Merge Commit SHA**: `4aad0ae047037fcbb899535eb2e6017b0162da0c` (CI green at `f372cc394922dca24a37d1f26a7f714c0d47a3ec`)
- **API Contract** (`require_admin`, `401`/`403` for non-admins):
  - `POST /api/v1/admin/delivery/orders/{order_id}/dispatch-message`
  - **Response (`AdminDeliveryDispatchMessageResponse`)**: `order_id`, `order_number`, `order_status`, `payment_method`, `payment_status`, `currency`, `total_minor`, `amount_due_minor`, `message_text`, `whatsapp_share_url`, `generated_at`.
  - **Error / Audit Behavior**: returns `409 Conflict` for `cancelled` or `failed` orders, `404` if order is missing, `422` for invalid UUID; persists `AuditEvent` (`delivery.dispatch_message_generated`).
  - **Scope Guardrails**: manual WhatsApp share link (`https://wa.me/?text=...`) only — **no automatic WhatsApp sending** and **no driver management / driver accounts / live tracking**.
- **Required Frontend Files**:
  - `frontend/src/lib/api/admin.ts`
  - `frontend/src/pages/admin/AdminOrderDetailPage.tsx`
- **UI States & Frontend Acceptance Criteria**:
  - **Loading / Error**: disable button while generating, surface `409` (cancelled/failed order) and `404`/`403` errors inline.
  - **Vitest Acceptance Tests**: verify cancelled/failed order rejection (`409` error shown) and successful dispatch-link generation rendering `message_text` / `whatsapp_share_url`.

---

## F31 — Customer Website Notifications

- **Merged PR**: https://github.com/Satwik0212/affo/pull/79 (`d981eeca3a45bc2653a9a29a5edcb15f2fcaa0f3`)
- **Merge / Wiring Commit SHAs**: `c959f31432ccdfb95bda1aeb13021df50fd79505` (PR merge), `1e7b66a4bea9fc6703c063ff553ad18a78979c82` (wiring, CI green)
- **Canonical Routes** (authenticated customer, `401` if unauthenticated):
  - `GET /api/v1/me/notifications?is_read=<bool>&cursor=<str>&limit=1..100` -> `{ items, unread_count, next_cursor, has_more }`
  - `POST /api/v1/me/notifications/{notification_id}/read` -> `CustomerNotificationItem` (idempotent; `404` if missing or owned by another user)
  - `POST /api/v1/me/notifications/read-all` -> `{ marked_count, unread_count }`
- **Exact `CustomerNotificationItem` Fields**:
  - `id`, `channel`, `title`, `body`, `is_read`, `read_at`, `created_at`
- **Retention & Ownership**:
  - Strictly scoped to `current_user.id` (`404` for other users' IDs); 90-day default retention window enforced server-side.
- **Required Frontend Files**:
  - `frontend/src/lib/api/notifications.ts`
  - `frontend/src/components/storefront/StoreHeader.tsx` / customer notifications view
- **UI States & Frontend Acceptance Criteria**:
  - **Loading / Empty / Error**: show loading state, clean empty state when `items` is `[]`, and handle `401`/`404`/`422` without fabricating demo notifications.
  - **Vitest Acceptance Tests**: verify live notification rendering, `unread_count`, cursor pagination (`next_cursor` / `has_more`), `read`, and `read-all`.

---

## F35 — Downloadable Order Receipt / Invoice

- **Merged PR**: https://github.com/Satwik0212/affo/pull/77 (`3d0c57f99e366d61390e3e2efe81da92eb403262`)
- **Merge Commit SHA**: `e4419798011436d9c41f28431457d73b388a29b1`
- **API Contract** (authenticated customer ownership enforced):
  - `GET /api/v1/orders/{order_id}/invoice` -> returns `text/html; charset=utf-8` with `Content-Disposition: attachment; filename="receipt-<order_number>.html"` and `Cache-Control: no-store`.
  - Rendered strictly from immutable `Order`, `address_snapshot`, and `OrderItem` snapshots.
  - Clearly labeled **"Order Receipt"** and explicitly states **"not a GST Tax Invoice"** (no fabricated GSTIN/tax-invoice claims).
  - Returns `401` when unauthenticated and `404` when missing, invalid UUID, or owned by another customer.
- **Required Frontend Files**:
  - `frontend/src/lib/api/orders.ts`
  - `frontend/src/pages/store/OrderDetailPage.tsx`
- **UI States & Frontend Acceptance Criteria**:
  - **Loading / Error**: disable download button while fetching or surface `401`/`404` errors cleanly.
  - **Vitest Acceptance Tests**: verify authenticated download/link action targets `/api/v1/orders/{order_id}/invoice` with credentials, labels the action/document as **Order Receipt** (not GST Tax Invoice), and handles `404`.

---

## Storefront Cleanup Handoff (`WS-FE-Storefront`)

Santosh must open a dedicated cleanup PR removing or gating all remaining demo/unapproved storefront behavior in API mode:
- Remove fake dish ratings and fabricated testimonials.
- Gate or remove `approved: false` entries in `brandClaims.ts`.
- Remove placeholder FSSAI, `.demo` email, phone, and legal details in `business.ts` (keep PR #42 on hold until owner-approved values arrive).
- Remove API-mode `AppStoreContext` demo leakage in `StoreHeader.tsx`, `HarvestBeltSection.tsx`, `SeasonalRecipesSection.tsx`, `HomePage.tsx`, `WalletPage.tsx`, and `ReferralsPage.tsx`.
- Disable/hide fake wallet and referral balances/actions in API mode.
- Fix broken category link `/category/juices` -> `/category/juices-beverages` in `CategorySpotlightSection.tsx`.
- Remove any active API call targeting an unimplemented backend endpoint.

---

## Execution Rules for Santosh

- Create **one PR per feature number** (do not bundle F12, F13, F23, F31, F35, or storefront cleanup together).
- Use the **live backend contracts** above exactly.
- **No backend file edits** (`backend/**` and `migrations/**` untouched).
- **No mock, demo, or `localStorage` data** in API mode.
- Handle **loading, empty, disabled, error (`401`/`403`/`404`/`409`/`422`), and auth states** cleanly.
- Add **Vitest acceptance tests** for every feature PR.
- Rebase each branch from the latest `main` before opening/updating the PR.
- Run `npm run build` and `npm test` in `frontend/` and report exact changed files and verified API contracts.

---

## Santosh Tasks for Today — Local Docker PostgreSQL and Frontend Acceptance

- **Source-of-Truth `origin/main` SHA**: `2d4626ea2809f03c515add1c5ca7aa46e55819a1`

### Local environment

The backend now connects to the persistent local Docker PostgreSQL environment:

- **Backend PostgreSQL target**: `localhost:5433`
- **Database**: `annapurna_dev`
- **Application role**: `annapurna_app`
- **Docker container**: `annapurna-local-postgres`
- **Persistent volume**: `annapurna_local_pgdata`
- **Alembic head**: `0010_order_slot_snapshot`

Santosh must **not** change database ownership, run migrations, drop databases, reset the database, remove Docker volumes, or edit credentials. If the backend is unavailable, report the sanitized error to Nami instead of changing infrastructure.

### Frontend verification tasks

From `frontend/`, run and record:

- `npm run lint`
- `npm test`
- `npm run build`
- `git diff --check`

Then run the application in API mode using the documented local API URL. Confirm that the frontend does **not** silently fall back to demo mode.

### Live user flow acceptance

Using the local Docker-backed API, verify through the actual frontend:

1. Storefront loads successfully.
2. Categories and products come from the backend.
3. Customer registration works.
4. Customer login works.
5. Guest pages do not call authenticated notification endpoints.
6. Authenticated customer notifications load correctly.
7. Address creation works.
8. PIN serviceability check works.
9. Inactive or unavailable PIN codes fail closed.
10. Minimum order and delivery fee shown in checkout match the backend quote.
11. Delivery slots load using the backend `slots` contract.
12. `Asia/Kolkata` slot cutoff and unavailable-slot states are displayed correctly.
13. Checkout sends the selected `slot_id`.
14. Quote totals are taken from the backend response.
15. Order creation sends the selected `slot_id`, `quote_id`, and idempotency key.
16. Unavailable, full, expired, or rejected slots clear from the UI and require a new selection.
17. Order success displays the persisted slot snapshot.
18. Order detail displays the persisted slot snapshot.
19. Receipt download works and is labelled `Order Receipt`.
20. Receipt text does not claim to be a GST Tax Invoice.
21. Admin PIN serviceability screens work for authorized admins.
22. Admin delivery-slot screens work for authorized admins.
23. Admin dispatch sharing generates the WhatsApp share URL and message.
24. Dispatch sharing does not automatically send a WhatsApp message.
25. Cancelled and failed orders do not show an available dispatch action.
26. Wallet and referral admin pages do not expose demo data in API mode.
27. Unsupported wallet, referral, review, and contact endpoints are not called in API mode.
28. Placeholder FSSAI, phone, email, WhatsApp, address, and legal data is not rendered in API mode.
29. Fake ratings, testimonials, and unapproved brand claims are not presented as real customer proof.
30. Demo mode remains available only where explicitly intended.

### Error-state acceptance

Verify the UI gives a clear result for:

- `401` unauthenticated
- `403` forbidden
- `404` missing resource
- `409` conflict, unavailable slot, idempotency conflict, or business rule conflict
- `422` validation error
- `503` backend/database unavailable

Do not hide these errors silently and do not replace them with fabricated success data.

### Test data rules

- Use only developer or test data. Do not use real customer information, real payment credentials, production secrets, or real contact details.
- Do not commit `.env` files, screenshots containing secrets, database dumps, generated credentials, or local test data.
- If temporary customer records are created for UI verification, record the identifiers privately and remove only those temporary records through the supported application or development cleanup procedure. Do not reset the whole database.

### Handoff report

Append a dated completion record containing:

- current `main` SHA;
- frontend branch and commit SHA;
- frontend lint result;
- frontend test count;
- frontend build result;
- live flows passed;
- live flows failed;
- exact API or UI contract mismatch, if any;
- screenshots only when they contain no secrets or personal data;
- whether the issue belongs to Santosh, Satwik/Luffy/Zoro, Nami, or an owner decision.

Mark each task as `PASS`, `FAIL`, or `BLOCKED`.

Do not mark the project production-ready from frontend testing alone. The final release still requires hosted deployment, HTTPS, managed PostgreSQL, production secrets, off-host backups, and hosted smoke tests.

---

## Frontend Acceptance Run Report — 2026-12-15

- **Date & Time:** `2026-12-15 16:12 IST`
- **`main` Commit SHA:** `d3498b420da6cbda174459f797225891baf99f44` (synced via `git pull --ff-only origin main`)
- **Active Branch / Commit:** `main` @ `d3498b420da6cbda174459f797225891baf99f44` *(no new feature branch or PR created per acceptance rules)*
- **Alembic Head Configured in Repo:** `0010_order_slot_snapshot`
- **Production Readiness Note:** **NOT READY FOR PRODUCTION.** This local run does not establish production readiness; hosted deployment, HTTPS/TLS, managed PostgreSQL, production secrets, off-host backups, and hosted smoke tests remain required.

### 1. Frontend & Environment Verification Results

| Check | Command | Result | Details |
|---|---|---|---|
| **Frontend Lint** | `npm run lint` (`frontend/`) | **PASS** *(warnings)* | `exit 0` — `0` errors, `50` warnings (`@typescript-eslint/no-unused-vars`, `react-refresh/only-export-components`) |
| **Frontend Tests** | `npm test` (`frontend/`) | **PASS** | `exit 0` — **`28` test files passed (`28/28`), `71` tests passed (`71/71`)** (`vitest run`, `29.68s`, mocked request boundary) |
| **Frontend Build (default env)** | `npm run build` (`frontend/`) | **PASS** | `exit 0` — `tsc && vite build` succeeded in `12.00s` (with `frontend/.env` absent, `DATA_MODE` defaulted to `'demo'`) |
| **Frontend Build (`VITE_DATA_MODE=api`)** | `$env:VITE_DATA_MODE='api'; $env:VITE_API_BASE_URL='http://localhost:8000/api/v1'; npm run build` | **PASS** | `exit 0` — `tsc && vite build` succeeded in `8.13s`; verified API mode strips demo HomePage/Wallet/Referral chunks (`HomePage` `151.12 kB` vs `222.09 kB`) |
| **Git Diff Whitespace** | `git diff --check` | **PASS** | `exit 0` |
| **Local DB Health** | `python infra/scripts/local_db.py db-health` | **BLOCKED (`exit 1`)** | Sanitized error: `Release smoke check failed: DATABASE_URL is not configured. Set DATABASE_URL in the environment or .env.` |
| **Backend DB Smoke Check** | `python -m scripts.release_smoke_check --check-db` (`backend/`) | **BLOCKED (`exit 1`)** | Sanitized error: `Release smoke check failed: DATABASE_URL is not configured. Set DATABASE_URL in the environment or .env.` |

- **API Mode vs Demo Fallback Verification (`PASS` with Frontend Config Caveat):**
  - When `VITE_DATA_MODE=api` is explicitly supplied, `frontend/src/lib/api/config.ts` enters API mode (`isDemoMode() === false`) cleanly without demo leakage.
  - However, `frontend/.env` does not exist on this workstation, and `frontend/src/lib/api/config.ts:12` (`rawMode === 'api' ? 'api' : 'demo'`) silently defaults to `'demo'` when `VITE_DATA_MODE` is unset (`''`).

### 2. Environment Blocker Root Cause (Stopped Without Editing Infra / `.env` / Backend)

1. `com.docker.service` on Windows is **Stopped**, and Docker Desktop named pipe `npipe:////./pipe/dockerDesktopLinuxEngine` does not exist (`docker ps -a` fails to connect).
2. No PostgreSQL service is listening on `localhost:5433` (nor `8000` for FastAPI, nor `5173` for Vite).
3. Local `.env` files (`backend/.env`, `infra/.env`, `frontend/.env`) are absent (`False`) and `DATABASE_URL` is unset in shell environment.
4. Per run rules, Docker configuration, `.env` files, database ownership, and backend code were **not modified**.

### 3. Live User Flow Acceptance (`1`–`49` vs Local Docker-Backed API)

Because the local Docker PostgreSQL (`annapurna-local-postgres` on `localhost:5433` / `annapurna_dev`) and FastAPI API server are unavailable under the current read-only rules, **all `49` live end-to-end API flows are marked `BLOCKED`** *(isolated Vitest unit tests exist in `frontend/`, not counted as live API runs)*:

| Flow # | Acceptance Item | Status | Endpoint / Details & Blocker | Issue Classification |
|---:|---|---|---|---|
| 1 | Storefront loads | **BLOCKED** | FastAPI offline / Docker PG stopped on `localhost:5433` | Environment / Infrastructure |
| 2 | Categories loaded from backend | **BLOCKED** | `GET /api/v1/categories` unavailable (BE/PG down) | Environment / Infrastructure |
| 3 | Products loaded from backend | **BLOCKED** | `GET /api/v1/products` unavailable (BE/PG down) | Environment / Infrastructure |
| 4 | Product search and category navigation work | **BLOCKED** | `GET /api/v1/products?q=&category_id=` unavailable | Environment / Infrastructure |
| 5 | No fabricated product data in API mode | **BLOCKED** | Runtime API verification blocked (BE/PG down; Vitest passes) | Environment / Infrastructure |
| 6 | No fake testimonials or ratings as verified proof | **BLOCKED** | Runtime API verification blocked (BE/PG down; `StorefrontCleanup.test.tsx` passes) | Environment / Infrastructure |
| 7 | Placeholder business/phone/email/WhatsApp/FSSAI/address/legal not rendered in API mode | **BLOCKED** | Runtime verification blocked (BE/PG down; `getApprovedBusinessInfo()` gated in unit tests; owner copy still pending) | Environment / Owner Decision |
| 8 | Customer registration works | **BLOCKED** | `POST /api/v1/auth/register` unavailable (BE/PG down) | Environment / Infrastructure |
| 9 | Customer login works | **BLOCKED** | `POST /api/v1/auth/login` unavailable (BE/PG down) | Environment / Infrastructure |
| 10 | Guest pages do not make authenticated notification requests | **BLOCKED** | Runtime verification blocked (`CustomerNotifications.test.tsx` covers unit boundary) | Environment / Infrastructure |
| 11 | Authenticated customer notifications load | **BLOCKED** | `GET /api/v1/me/notifications` unavailable (BE/PG down) | Environment / Infrastructure |
| 12 | Notification pagination works | **BLOCKED** | `GET /api/v1/me/notifications?cursor=...` unavailable | Environment / Infrastructure |
| 13 | Mark-one-read works | **BLOCKED** | `POST /api/v1/me/notifications/{id}/read` unavailable | Environment / Infrastructure |
| 14 | Mark-all-read works | **BLOCKED** | `POST /api/v1/me/notifications/read-all` unavailable | Environment / Infrastructure |
| 15 | Logout revokes customer session | **BLOCKED** | `POST /api/v1/auth/logout` unavailable (BE/PG down) | Environment / Infrastructure |
| 16 | Address creation works | **BLOCKED** | `POST /api/v1/addresses` unavailable (BE/PG down) | Environment / Infrastructure |
| 17 | Address editing works | **BLOCKED** | `PATCH /api/v1/addresses/{id}` unavailable (BE/PG down) | Environment / Infrastructure |
| 18 | Address deletion works | **BLOCKED** | `DELETE /api/v1/addresses/{id}` unavailable (BE/PG down) | Environment / Infrastructure |
| 19 | Default-address behavior reflected correctly | **BLOCKED** | `/api/v1/addresses` unavailable (BE/PG down) | Environment / Infrastructure |
| 20 | PIN serviceability lookup works | **BLOCKED** | `POST /api/v1/serviceability/check` unavailable (BE/PG down) | Environment / Infrastructure |
| 21 | Unavailable or unconfigured PIN fails closed | **BLOCKED** | `POST /api/v1/serviceability/check` unavailable (BE/PG down) | Environment / Infrastructure |
| 22 | Minimum-order rules in checkout match backend | **BLOCKED** | `POST /api/v1/checkout/quote` unavailable (BE/PG down) | Environment / Infrastructure |
| 23 | Delivery fee in checkout matches backend quote | **BLOCKED** | `POST /api/v1/checkout/quote` unavailable (BE/PG down) | Environment / Infrastructure |
| 24 | Delivery slots load from backend `slots` response | **BLOCKED** | `GET /api/v1/delivery/slots` unavailable (BE/PG down) | Environment / Infrastructure |
| 25 | Slot timezone & times display as `Asia/Kolkata` | **BLOCKED** | `GET /api/v1/delivery/slots` unavailable (BE/PG down) | Environment / Infrastructure |
| 26 | Expired or unavailable slots not selectable | **BLOCKED** | `GET /api/v1/delivery/slots` unavailable (BE/PG down) | Environment / Infrastructure |
| 27 | Selected `slot_id` sent in quote request | **BLOCKED** | `POST /api/v1/checkout/quote` unavailable (BE/PG down) | Environment / Infrastructure |
| 28 | Same selected `slot_id` sent in order request | **BLOCKED** | `POST /api/v1/orders` unavailable (BE/PG down) | Environment / Infrastructure |
| 29 | Quote totals come only from server response | **BLOCKED** | `POST /api/v1/checkout/quote` unavailable (BE/PG down) | Environment / Infrastructure |
| 30 | Order creation uses server-authoritative quote | **BLOCKED** | `POST /api/v1/orders` unavailable (BE/PG down) | Environment / Infrastructure |
| 31 | Slot snapshot appears on order success | **BLOCKED** | `GET /api/v1/orders/{id}` unavailable (BE/PG down) | Environment / Infrastructure |
| 32 | Slot snapshot appears on order detail | **BLOCKED** | `GET /api/v1/orders/{id}` unavailable (BE/PG down) | Environment / Infrastructure |
| 33 | Full, rejected, or expired slots cleared and refreshed | **BLOCKED** | `POST /api/v1/checkout/quote` & `/orders` unavailable (BE/PG down) | Environment / Infrastructure |
| 34 | Idempotency retry does not create duplicate orders | **BLOCKED** | `POST /api/v1/orders` (`Idempotency-Key`) unavailable (BE/PG down) | Environment / Infrastructure |
| 35 | Receipt download works | **BLOCKED** | `GET /api/v1/orders/{id}/invoice` unavailable (BE/PG down) | Environment / Infrastructure |
| 36 | Receipt is labelled `Order Receipt` | **BLOCKED** | `GET /api/v1/orders/{id}/invoice` unavailable (BE/PG down) | Environment / Infrastructure |
| 37 | Receipt does not claim to be a GST Tax Invoice | **BLOCKED** | `GET /api/v1/orders/{id}/invoice` unavailable (BE/PG down) | Environment / Infrastructure |
| 38 | Admin login and authorization work | **BLOCKED** | `POST /api/v1/auth/login` & `GET /api/v1/me` unavailable | Environment / Infrastructure |
| 39 | Admin PIN serviceability management works | **BLOCKED** | `/api/v1/admin/serviceability/pincodes*` unavailable | Environment / Infrastructure |
| 40 | Admin delivery-slot management works | **BLOCKED** | `/api/v1/admin/delivery/slots*` unavailable | Environment / Infrastructure |
| 41 | Admin inventory pages do not show fake API-mode data | **BLOCKED** | `/api/v1/admin/inventory*` unavailable (BE/PG down) | Environment / Infrastructure |
| 42 | Admin customer management works | **BLOCKED** | `/api/v1/admin/customers*` unavailable (BE/PG down) | Environment / Infrastructure |
| 43 | Admin audit events load | **BLOCKED** | `GET /api/v1/admin/audit-events` unavailable (BE/PG down) | Environment / Infrastructure |
| 44 | Admin notifications load | **BLOCKED** | `GET /api/v1/admin/notifications` unavailable (BE/PG down) | Environment / Infrastructure |
| 45 | WhatsApp dispatch sharing generates backend message and share URL | **BLOCKED** | `POST /api/v1/admin/delivery/orders/{id}/dispatch-message` unavailable | Environment / Infrastructure |
| 46 | WhatsApp dispatch does not automatically send a message | **BLOCKED** | Runtime verification blocked (BE/PG down) | Environment / Infrastructure |
| 47 | Cancelled or failed orders do not show available dispatch action | **BLOCKED** | Runtime verification blocked (BE/PG down) | Environment / Infrastructure |
| 48 | Admin wallet & referral pages do not expose demo data in API mode | **BLOCKED** | Runtime verification blocked (BE/PG down; gated in `AdminWalletPage`/`AdminReferralsPage`) | Environment / Infrastructure |
| 49 | Unsupported wallet, referral, review, contact endpoints not called in API mode | **BLOCKED** | Runtime verification blocked (`StorefrontCleanup.test.tsx` verifies static calls blocked) | Environment / Infrastructure |

### 4. Error-State Checks (`401`, `403`, `404`, `409`, `422`, `503`)

| HTTP Status | Intended Scenario / Endpoint | Status | Exact Observation / Blocker | Issue Classification |
|---|---|---|---|---|
| **401** | Unauthenticated access on `/orders`, `/checkout`, `/admin/*`, `/me` | **BLOCKED** | Live API unreachable (Docker Desktop stopped; `backend/.env` missing) | Environment / Infrastructure |
| **403** | Customer session calling `/api/v1/admin/*` routes | **BLOCKED** | Live API unreachable | Environment / Infrastructure |
| **404** | Missing product, order, receipt, PIN, or slot UUID | **BLOCKED** | Live API unreachable | Environment / Infrastructure |
| **409** | Duplicate PIN, full/unavailable slot, idempotency conflict, COD capture conflict | **BLOCKED** | Live API unreachable | Environment / Infrastructure |
| **422** | Invalid PIN, invalid address, invalid slot cutoff, unaccepted coupon/wallet fields | **BLOCKED** | Live API unreachable | Environment / Infrastructure |
| **503** | Backend/database unavailable (`/api/v1/health/ready` or checkout/orders) | **BLOCKED** | FastAPI server not running; additionally note `backend/app/dependencies/health.py` injects `Depends(get_db)` before `require_database_readiness()`, so an unset `DATABASE_URL` raises `RuntimeError` inside `db/session.py:get_engine()` before the `503` handler in `require_database_readiness()` executes *(recorded per no-backend-edit rule)* | Environment + Backend (`health.py` dependency ordering) |

### 5. Additional Observations & Issue Ownership

- **Environment (`Blocking Today's Live Run` — Ops / Local Setup):** Docker Desktop service (`com.docker.service`) must be started (`annapurna-local-postgres` on port `5433`), and local `infra/.env`, `backend/.env`, `frontend/.env` (`VITE_DATA_MODE=api`) must be configured on the machine before live end-to-end UI acceptance can execute.
- **Frontend (`P1` Config Caveat — Santosh):** `frontend/src/lib/api/config.ts:12` silently defaults to `'demo'` whenever `VITE_DATA_MODE` is unset instead of defaulting production/unconfigured builds safely or failing visibly.
- **Backend (`503` Health Observation — Satwik):** `backend/app/dependencies/health.py` calls `Depends(get_db)` first; missing `DATABASE_URL` raises outside the `try ... except RuntimeError` block (`500` instead of `503`), whereas a failed `SELECT 1` on a configured URL triggers `503`.
- **Owner Decision (`F32` / `F01`):** Real contact details, FSSAI license, legal address, and brand claims approval remain open before production launch.
- **Test Data & Cleanup:** Zero temporary customer, address, or order records were created (`0` DB writes; local database untouched).

---

## Follow-Up Verification & Frontend Polish Update — 2026-12-20

- **Date & Base Commit:** `2026-12-20 IST` on `origin/main` @ `d3498b420da6cbda174459f797225891baf99f44` (Alembic head `0010_order_slot_snapshot`).
- **Local Live API & PostgreSQL Note:** Native local PostgreSQL 17 (`annapurna_dev` / `annapurna_test`, port `2007`) was configured locally (gitignored `.env` files only; zero secrets committed) and used for live verification of `69/69` OpenAPI endpoints. Four backend bugs uncovered during that sweep were fixed separately in PR `#95` (`fix/live-api-cart-media-ilike-csrf`).
- **Frontend-Only Branches Created (zero backend/migration/infra edits, zero fake/demo data):**
  1. `fix/storefront-footer-logo-and-owner-link` — removed `Owner Portal` / `Owner Demo` link from `StoreFooter.tsx` and rendered `logo-full.png` cleanly inside a white rounded badge.
  2. `feat/password-visibility-toggle` — added accessible Show/Hide password eye toggle (`Eye`/`EyeOff`, `aria-label`, `aria-pressed`) in `Input.tsx` with unit tests in `accessibility.test.tsx` and updated selectors in `AdminAuth.test.tsx`.
  3. `feat/admin-ui-polish` — added shared presentational primitives (`AdminPageUI.tsx`), white sidebar header logo (`AdminSidebar.tsx`), topbar breadcrumbs (`AdminTopbar.tsx`, `AdminLayout.tsx`), and consistent API-mode UI polish across `AdminDashboardPage`, `AdminOrdersPage`, `AdminOrderDetailPage`, `AdminProductsPage`, `AdminInventoryPage`, `AdminCustomersPage`, `AdminAnalyticsPage`, `AdminDeliveryPage`, and `AdminAuditPage` (serif headings, `DM Sans` body & `tabular-nums`, `font-mono` reserved for SKUs/IDs/order numbers/audit actions, responsive table + `<768px` stacked cards, loading skeletons, empty states with `Clear filters`, accessible switches & status pills).
  4. `docs/acceptance-report-2026-12-15` — this handoff acceptance report and `2026-12-20` update.
- **Combined Frontend Verification Results (`frontend/`):**
  - `npx tsc --noEmit` — **PASS** (`0` errors)
  - `npx eslint` (changed admin files) — **PASS** (`0` errors, `11` non-blocking warnings)
  - `npm test` — **PASS** (`28/28` test files, `74/74` tests passed)
  - `npm run build` — **PASS** (`vite build` completed in `7.40s`)
  - `git diff --check` — **PASS** (`exit 0`)
- **Production Readiness Note:** **NOT READY FOR PRODUCTION.** Hosted deployment, HTTPS/TLS, managed PostgreSQL, production secrets, off-host backups, owner-approved legal/contact copy, payment/SMS credentials, and hosted smoke tests remain open.
