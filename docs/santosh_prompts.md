# AFFO — Santosh Sequential Prompt Playbook (`frontend/**` Only)

**Owner:** Santosh (`Satwik0212/affo`)  
**Scope:** 100% of `frontend/**` (pages, components, `lib/api/**`, `App.tsx`, `types/`).  
**Zero-Conflict Rule:** Santosh **never** edits `backend/**`. Satwik **never** edits `frontend/**`.  
**Already Merged on `main`:** `T0`, `T1` (PR #1), `T2` (`F01`–`F05`, PR #2), `T8` storefront a11y (PR #3, PR #11), Customer `/login` & `/register` UI (PR #12).  
**Skipped (External Vendor / Business Gates):** `F08` (OTP/SMS), `F12` (PIN Serviceability), `F13` (Delivery Slots), `F23` (Delivery Personnel), `F25` (Gateway Payment), `F27` (Refunds), `F34` (External Alerts), `F40` (Backups), `F41` (Prod Hosting/DNS/TLS).

---

## How to Use These Prompts (Step-by-Step)

1. Always start from a clean, updated `main` branch (`git checkout main && git pull origin main`).
2. **Wait for Satwik's matching backend PR (`S-P#`) to merge** before running live API tests in `VITE_DATA_MODE=api`, **or** build UI/adapters cleanly against the approved DTOs in `frontend/src/lib/api/` in parallel.
3. Copy **one prompt at a time** (Prompt **F-P1** → **F-P5**) and paste it into Antigravity.
4. Wait until Antigravity finishes and outputs **`FEATURE IMPLEMENTED — MOVE TO NEXT`**.
5. If it outputs **`FIX REQUIRED`**, follow its exact fix steps in the same chat before moving on.
6. After each prompt passes, commit, push, open PR to `main` for Satwik's review, and pull `main` after merge before starting the next prompt.

---

## Prompt F-P1 — Auth Transport, Profile & Saved Addresses (`F07`, `F09`, `F10`, `F18`)

```text
You are working on Santosh's frontend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/santosh_rules.md (§3 T3), docs/backend_frontend_coordination_guide.md (§6), and frontend/src/lib/api/{client.ts,auth.ts}.

STRICT BOUNDARIES:
- Only edit frontend/**. NEVER touch backend/**.
- Confirm Satwik has merged `feat/identity-api` (HttpOnly cookie auth) before enabling live API auth.
- Create branch `feat/account-address-ui` from updated `main`.

TASK:
1. Update `frontend/src/lib/api/client.ts` to include `credentials: 'include'` in `apiRequest` (and `getHealth` if needed) for HttpOnly session cookies.
2. Add address CRUD adapter (`frontend/src/lib/api/addresses.ts` or in `auth.ts`) matching `GET/POST /addresses`, `PATCH/DELETE /addresses/{id}`.
3. Wire `LoginPage.tsx` (`/login`) and `RegisterPage.tsx` (`/register`) to `authApi.login` / `authApi.register` in API mode (`!isDemoMode()`), keeping demo mode isolated.
4. Wire `AccountPage.tsx` and `ProfilePage.tsx` to `authApi.getMe`, `authApi.updateMe`, `authApi.logout`, `authApi.requestDeletion`, and saved address CRUD in API mode, handling 401 redirect to `/login`, loading, error, and retry states.
5. Wire `AdminLoginPage.tsx` and `AdminLayout.tsx` in API mode to real session verification (`role === 'admin'`) — never default `isAdminLoggedIn: true` in API mode.

VERIFY & CROSS-CHECK:
- Run `npm run build` (`tsc && vite build`) in `frontend/` and `git diff --check`.
- Confirm demo mode (`VITE_DATA_MODE=demo`) still works and API mode never falls back to demo data.
- Confirm zero `backend/**` files changed.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt F-P2 — Variant-Aware Cart & Checkout Quote (`F11`, `F14`)

```text
You are working on Santosh's frontend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/santosh_rules.md (§3 T4), docs/backend_frontend_coordination_guide.md (§5), and frontend/src/lib/api/orders.ts.

STRICT BOUNDARIES:
- Only edit frontend/**. NEVER touch backend/**.
- Do NOT compute authoritative totals in React; render server `QuoteResponse` values (`amount_minor / 100`).
- Create branch `feat/cart-checkout-ui` from updated `main`.

TASK:
1. Enable variant-aware add-to-cart in API mode (`ordersApi.upsertCartItem(variantId, quantity)`) in `ProductDetailPage.tsx` and `ProductCard.tsx` (single-variant only on card; multi-variant still routes to `/product/:id`).
2. Wire `CartPage.tsx` and `CartDrawer.tsx` in API mode to `ordersApi.getCart`, `upsertCartItem` (idempotent quantity set), and `removeCartItem` (`DELETE`), handling 401 (prompt `/login`), empty, loading, error, and retry states.
3. Wire `CheckoutPage.tsx` quote summary in API mode to `ordersApi.getCheckoutQuote`, rendering `subtotal`, `discount`, `delivery_fee`, `tax`, `total`, `wallet_applied`, `amount_due`, `issues[]`, and `expires_at` expiry handling.
4. Keep demo mode (`AppStoreContext`) working identically when `VITE_DATA_MODE=demo`.

VERIFY & CROSS-CHECK:
- Run `npm run build` and `git diff --check`.
- Confirm zero client-side authoritative total calculations in API mode and zero `backend/**` edits.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt F-P3 — COD Order Submission, History & Cancellation (`F15`, `F16`, `F17`, `F26`)

```text
You are working on Santosh's frontend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/santosh_rules.md (§3 T5) and frontend/src/lib/api/orders.ts.

STRICT BOUNDARIES:
- Only edit frontend/**. NEVER touch backend/**.
- Never fake payment success; support COD (`cod_pending`) only until gateway provider is approved.
- Create branch `feat/orders-ui` from updated `main`.

TASK:
1. In `CheckoutPage.tsx` (API mode): generate and retain an `Idempotency-Key` per submit attempt, call `ordersApi.createOrder(payload, idempotencyKey)`, and navigate to `/order-success/:orderId` only on 2xx server confirmation.
2. Wire `OrderSuccessPage.tsx`, `OrdersPage.tsx`, and `OrderDetailPage.tsx` in API mode to `ordersApi.getOrderById`, `ordersApi.getOrders` (with `next_cursor` pagination), and `ordersApi.cancelOrder(id, reason)`.
3. Render server `status` and `payment_status` badges cleanly with loading, empty, 404, error, and retry states.

VERIFY & CROSS-CHECK:
- Run `npm run build` and `git diff --check`.
- Confirm zero fake payment success or `backend/**` edits.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt F-P4 — Admin Operations UI (`F19`, `F20`, `F21`, `F22`, `F24`, `F26`, `F36`)

```text
You are working on Santosh's frontend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/santosh_rules.md (§3 T6) and frontend/src/lib/api/{admin.ts,catalogue.ts}.

STRICT BOUNDARIES:
- Only edit frontend/**. NEVER touch backend/**.
- Only wire admin pages to endpoints declared in `admin.ts` / `catalogue.ts` (and Satwik's `feat/admin-api` PR).
- Create branch `feat/admin-ops-ui` from updated `main`.

TASK:
1. Add typed adapter methods in `frontend/src/lib/api/admin.ts` matching Satwik's `feat/admin-api` endpoints (`getAdminOrders`, `getAdminOrderById`, `captureCodPayment`, `getAdminInventory`, `getAdminCustomers`, `getAdminSummary`, `exportOrdersCsvUrl`).
2. Wire `AdminProductsPage`, `AdminProductNewPage`, `AdminProductEditPage` to `catalogueApi.createAdminProduct` / `updateAdminProduct`.
3. Wire `AdminInventoryPage`, `AdminOrdersPage`, `AdminOrderDetailPage`, `AdminDashboardPage`, `AdminCustomersPage`, `AdminAnalyticsPage` in API mode with loading, empty, 403 forbidden, error, and retry states.

VERIFY & CROSS-CHECK:
- Run `npm run build` and `git diff --check`.
- Confirm demo mode preserved and zero `backend/**` edits.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt F-P5 — Engagement, Support & Final Polish (`F06`, `F28`–`F33`, `F35`, `F37`, `F42`)

```text
You are working on Santosh's frontend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/santosh_rules.md (§3 T7, T8) and docs/features_implementation.md (F06, F28–F33, F35, F37, F42).

STRICT BOUNDARIES:
- Only edit frontend/**. NEVER touch backend/**.
- Create branch `feat/engagement-polish-ui` from updated `main`.

TASK:
1. Wire `WalletPage`, `AdminWalletPage`, `ReferralsPage`, `AdminReferralsPage`, `ProductDetailPage` reviews tab, `CheckoutPage` coupon input, `HelpDrawer` support submission, and `OrderDetailPage` invoice view to Satwik's `feat/engagement-ops-api` endpoints in API mode.
2. Add optional browser geolocation capture on `ProfilePage` / `CheckoutPage` address form (with user permission) and Maps link on `AdminOrderDetailPage`.
3. Run final T8 UI quality & release check: responsive audit, keyboard focus, `aria-live` on filter counts, no debug/demo credentials in API mode, no secrets in JS.

VERIFY & CROSS-CHECK:
- Run `npm run build` and `git diff --check`.
- Confirm zero `backend/**` edits and clean working tree.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```
