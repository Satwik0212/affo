# API Alignment Audit — Annapurna (`Satwik0212/affo`)

- **Baseline:** `main` @ `cd684d054410743e10a78ce6372ffcb32cad79ab`
- **Authoritative Spec:** `docs/backend_frontend_coordination_guide.md`
- **Frontend API Modules:** `frontend/src/lib/api/*.ts`
- **Backend HTTP & Schema Modules:** `backend/app/main.py`, `backend/app/api/**`, `backend/app/schemas/**` (currently **all 0-byte empty files**)

---

## 1. Global Transport & Contract Alignment Summary

| Concern | Authoritative Guide (`backend_frontend_coordination_guide.md`) | Frontend (`frontend/src/lib/api/client.ts`) | Backend (`backend/app/`) | Status / Next Action |
|---|---|---|---|---|
| **Base URL** | `/api/v1` (dev `http://localhost:8000/api/v1`) | `VITE_API_BASE_URL` defaults to `http://localhost:8000/api/v1` | `app/main.py` & `app/api/v1/router.py` are **0 B** | Implement FastAPI app & mount `/api/v1` router |
| **Auth Transport** | Cookie or bearer decision required; `credentials: 'include'` needed if cookie | `apiRequest()` omits `credentials: 'include'` and `Authorization` | `security.py`, `dependencies.py`, `endpoints/auth.py` are **0 B** | **BLOCKED:** Decide cookie vs token; update `client.ts` & BE auth |
| **Error Envelope** | `{ error: { code, message, fields?, request_id? } }` | `parseErrorResponse()` parses `error.{code,message,fields,request_id}` | `app/core/errors.py` defines `DomainError` subclasses; no FastAPI exception handler yet | Add FastAPI exception handlers in `app/main.py` mapping `DomainError` -> JSON envelope |
| **Money & Pagination** | `Money: {amount_minor, currency}`, `PaginatedList: {items, next_cursor}` | `types.ts` defines `Money` & `PaginatedList<T>` | `app/schemas/common.py` is **0 B** | Implement `Money` & `PaginatedList` Pydantic schemas |
| **204 No Content** | Empty body (`DELETE /cart/items/{id}`, `POST /auth/logout`) | `apiRequest()` returns `undefined` on `204` | No endpoints yet | Return `Response(status_code=204)` |

---

## 2. Method-by-Method API Alignment Table

### Health (`frontend/src/lib/api/client.ts`)
| Frontend Method | Method & Route | Request Payload | Response Type | Backend Status | Mismatch / Gap & Next Action |
|---|---|---|---|---|---|
| `apiClient.getHealth()` | `GET /health` (root, outside `/api/v1`) | None | `HealthResponse` (`{ status, mode? }`) | **MISSING** (`endpoints/health.py` is 0 B) | Guide notes `HealthResponse` may differ from backend readiness payload; align `GET /health` schema & implement `health.py`. |

### Catalogue (`frontend/src/lib/api/catalogue.ts`)
| Frontend Method | Method & Route | Request Payload | Response Type | Backend Status | Mismatch / Gap & Next Action |
|---|---|---|---|---|---|
| `catalogueApi.getCategories()` | `GET /api/v1/categories` | None | `PaginatedList<CatalogueCategory>` | **MISSING** (`endpoints/categories.py`, `schemas/catalogue.py` 0 B) | DB table `categories` ready (S2). Implement endpoint + schema + `services/catalogue.py`. |
| `catalogueApi.getProducts(params?)` | `GET /api/v1/products` | Query: `q`, `category_id`, `available_only`, `sort`, `cursor`, `limit` | `PaginatedList<CatalogueProduct>` | **MISSING** (`endpoints/products.py`, `schemas/catalogue.py` 0 B) | DB tables `products`, `product_variants`, `product_media` ready (S2). Implement cursor pagination, `available_only` join with `inventory_balances`, and `Money` projection. |
| `catalogueApi.getProductById(id)` | `GET /api/v1/products/{id}` | Path: `id` | `CatalogueProduct` | **MISSING** (`endpoints/products.py` 0 B) | Implement `GET /products/{id}` returning 404 envelope when missing/inactive. |
| `catalogueApi.createAdminProduct(payload)` | `POST /api/v1/admin/products` | `AdminProductPayload` (flat 1-unit: `name, description, category_id, unit, price_minor, is_active, image_url?`) | `CatalogueProduct` | **MISSING** (`endpoints/admin_products.py` 0 B) | **Mismatch note:** Flat 1-unit payload maps to `Product` + 1 `ProductVariant` + optional `ProductMedia`. Multi-variant admin creation is not yet in `AdminProductPayload`. |
| `catalogueApi.updateAdminProduct(id, payload)` | `PATCH /api/v1/admin/products/{id}` | `Partial<AdminProductPayload>` | `CatalogueProduct` | **MISSING** (`endpoints/admin_products.py` 0 B) | Must enforce owner auth and never mutate stock. |

### Auth & Profile (`frontend/src/lib/api/auth.ts` — *unused in UI*)
| Frontend Method | Method & Route | Request Payload | Response Type | Backend Status | Mismatch / Gap & Next Action |
|---|---|---|---|---|---|
| `authApi.register(payload)` | `POST /api/v1/auth/register` | `{ name, email?, phone, password }` | `AuthCustomer` (`{ id, name, email?, phone, created_at }`) | **MISSING** (`endpoints/auth.py`, `schemas/auth.py` 0 B) | DB `users` & `user_sessions` ready (S3). **Gap:** Response has no token field—assumes HttpOnly cookie, yet `client.ts` lacks `credentials: 'include'`. |
| `authApi.login(payload)` | `POST /api/v1/auth/login` | `{ identifier, password }` | `AuthCustomer` | **MISSING** (`endpoints/auth.py` 0 B) | Same auth-transport gap as `register`. |
| `authApi.logout()` | `POST /api/v1/auth/logout` | None | `void` (`204`) | **MISSING** (`endpoints/auth.py` 0 B) | Implement session revocation in `user_sessions`. |
| `authApi.getMe()` | `GET /api/v1/me` | None | `AuthCustomer` | **MISSING** (`endpoints/profile.py` 0 B) | Implement `GET /me` with auth dependency. |
| `authApi.updateMe(payload)` | `PATCH /api/v1/me` | `{ name?, email?, phone? }` | `AuthCustomer` | **MISSING** (`endpoints/profile.py` 0 B) | Implement allowlisted profile update (no `role`/`status` mutation). |
| `authApi.requestDeletion()` | `POST /api/v1/me/deletion-requests` | None | `{ request_id, status, submitted_at }` | **MISSING** (`endpoints/profile.py` 0 B) | DB `deletion_requests` ready (S3). Implement endpoint. |

### Serviceability, Cart, Quote & Orders (`frontend/src/lib/api/orders.ts` — *unused in UI*)
| Frontend Method | Method & Route | Request Payload | Response Type | Backend Status | Mismatch / Gap & Next Action |
|---|---|---|---|---|---|
| `ordersApi.checkServiceability(pincode)` | `POST /api/v1/serviceability/check` | `{ pincode }` | `{ serviceable, available_slots }` | **MISSING** (`endpoints/serviceability.py` 0 B; `delivery_zones`/`delivery_slots` models 0 B) | **BLOCKED:** Served PINs, zones & slots policy undecided. |
| `ordersApi.getCart()` | `GET /api/v1/cart` | None | `CartResponse` (`{ items: [{ variant_id, quantity, display_price? }] }`) | **MISSING** (`endpoints/cart.py`, `services/cart.py` 0 B) | DB `carts`, `cart_items` ready (S4). Implement endpoint & wire FE. |
| `ordersApi.upsertCartItem(variantId, quantity)` | `PUT /api/v1/cart/items/{variant_id}` | `{ quantity }` | `CartResponse` | **MISSING** (`endpoints/cart.py` 0 B) | Must set quantity (not increment) and reject `<= 0`. |
| `ordersApi.removeCartItem(variantId)` | `DELETE /api/v1/cart/items/{variant_id}` | None | `void` (`204`) | **MISSING** (`endpoints/cart.py` 0 B) | Implement idempotent delete. |
| `ordersApi.getCheckoutQuote(payload)` | `POST /api/v1/checkout/quote` | `{ address_id, slot_id?, coupon_code?, wallet_amount_minor? }` | `QuoteResponse` (`quote_id, expires_at, items, subtotal, discount, delivery_fee, tax, total, wallet_applied, amount_due, issues`) | **PARTIAL** (`services/checkout.py:create_checkout_quote` exists; `endpoints/checkout.py` & `schemas/checkout.py` 0 B) | **Gap:** Backend `create_checkout_quote` does not yet process `slot_id`, `coupon_code`, or `wallet_amount_minor` (delivery/tax/discount are `0`). |
| `ordersApi.createOrder(payload, idempotencyKey)` | `POST /api/v1/orders` | Header `Idempotency-Key` + `{ address_id, slot_id?, coupon_code?, payment_method, wallet_amount_minor? }` | `OrderDetail` | **PARTIAL** (`services/checkout.py:create_order_from_cart` exists; `endpoints/orders.py` 0 B) | **Gap:** Backend service accepts `quote_id` & `provider` (not in FE `CreateOrderRequest`), while FE sends `slot_id`, `coupon_code`, `wallet_amount_minor` (not yet in BE service). Align DTO before wiring! |
| `ordersApi.getOrders(cursor?)` | `GET /api/v1/orders` | Query: `cursor` | `PaginatedList<OrderSummary>` | **MISSING** (`endpoints/orders.py` 0 B) | Implement cursor-paginated order history. |
| `ordersApi.getOrderById(orderId)` | `GET /api/v1/orders/{id}` | Path: `orderId` | `OrderDetail` | **MISSING** (`endpoints/orders.py` 0 B) | Implement with ownership check. |
| `ordersApi.cancelOrder(orderId, reason?)` | `POST /api/v1/orders/{id}/cancel` | `{ reason? }` | `OrderDetail` | **PARTIAL** (`services/orders.py:cancel_order` exists; `endpoints/orders.py` 0 B) | Expose `cancel_order` via FastAPI route. |

### Admin (`frontend/src/lib/api/admin.ts` — *unused in UI*)
| Frontend Method | Method & Route | Request Payload | Response Type | Backend Status | Mismatch / Gap & Next Action |
|---|---|---|---|---|---|
| `adminApi.updateOrderStatus(orderId, payload)` | `PATCH /api/v1/admin/orders/{orderId}/status` | `{ status, reason? }` | `OrderDetail` | **PARTIAL** (`services/orders.py:transition_order_status` exists; `endpoints/admin_orders.py` 0 B) | Expose route with owner auth dependency. |
| `adminApi.adjustInventory(payload)` | `POST /api/v1/admin/inventory/adjustments` | `{ variant_id, delta, reason }` | `{ movement_id, variant_id, on_hand, reserved }` | **MISSING** (`endpoints/admin_inventory.py`, `services/inventory.py` 0 B) | DB `inventory_balances` & `inventory_movements` ready (S4). Implement service + route. |

---

## 3. UI Flows With No Declared API Adapter Yet
The following existing UI screens or documented features have **no** adapter in `frontend/src/lib/api/` and **no** backend endpoints:
- Customer Addresses CRUD (`ProfilePage.tsx`, `CheckoutPage.tsx`)
- Admin Login (`AdminLoginPage.tsx`), Admin Dashboard & Analytics (`AdminDashboardPage.tsx`, `AdminAnalyticsPage.tsx`), Admin Order List/Detail (`AdminOrdersPage.tsx`, `AdminOrderDetailPage.tsx`), Admin Inventory List/History (`AdminInventoryPage.tsx`), Admin Customers (`AdminCustomersPage.tsx`)
- Wallet & Admin Wallet (`WalletPage.tsx`, `AdminWalletPage.tsx`)
- Referrals & Admin Referrals (`ReferralsPage.tsx`, `AdminReferralsPage.tsx`)
- Payment Gateway Intent / Status / Webhook / Refunds / COD Collection
- Coupons CRUD, Delivery Slots Admin CRUD, Delivery Personnel/Assignment, Reviews, Website Notifications, Invoices, CSV/Data Exports, Contact Form (`HelpDrawer.tsx`).
