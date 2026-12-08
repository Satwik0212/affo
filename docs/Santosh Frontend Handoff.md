# Santosh Frontend Handoff

This document records backend feature contracts merged to `main` for frontend integration by Santosh.

---

## F18 — Owner/Admin Authentication

- **Backend PR**: https://github.com/Satwik0212/affo/pull/44
- **PR Head Commit**: `2058ab627bc1a944394dd272190e7eeedc593e5a`
- **Merge Commit SHA**: `ac7a9139050e0a809ab5a765cdf89c5a5aef2551`
- **Owner Provisioning Behavior**:
  - `backend/scripts/create_owner.py` provisions or promotes an active `owner`/`admin` account in PostgreSQL with Argon2id password hashing.
- **Admin Login & RBAC Behavior**:
  - Admin login uses `POST /api/v1/auth/login` with `identifier` (email or phone) and `password`, issuing an `HttpOnly` `affo_session` cookie.
  - Admin endpoints enforce `require_admin` (`backend/app/api/dependencies.py`), allowing `admin` and `owner` roles.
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
  - Admin login page authenticates via `POST /api/v1/auth/login` and redirects to admin routes only when `role` is `admin` or `owner`.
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
