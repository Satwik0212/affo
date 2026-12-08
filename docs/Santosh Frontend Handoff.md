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
