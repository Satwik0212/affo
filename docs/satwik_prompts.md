# AFFO — Satwik Sequential Prompt Playbook (`backend/**` Only)

**Owner:** Satwik (`Satwik0212/affo`)  
**Scope:** 100% of `backend/**` (FastAPI `main.py`, routers, schemas, endpoints, repositories, services, Alembic, pytest).  
**Zero-Conflict Rule:** Satwik **never** edits `frontend/**`. Santosh **never** edits `backend/**`.  
**Skipped (External Vendor / Infra Gates):** `F08` (OTP/SMS), `F12` (PIN Serviceability), `F13` (Delivery Slots), `F23` (Delivery Personnel), `F25` (Gateway Payment), `F27` (Refunds), `F34` (External Alerts), `F40` (Backups), `F41` (Prod Hosting/DNS/TLS).

---

## How to Use These Prompts (Step-by-Step)

1. Always start from a clean, updated `main` branch (`git checkout main && git pull origin main`).
2. Copy **one prompt at a time** (Prompt **S-P1** → **S-P9**) and paste it into Antigravity.
3. Wait until Antigravity finishes and outputs **`FEATURE IMPLEMENTED — MOVE TO NEXT`**.
4. If it outputs **`FIX REQUIRED`**, follow its exact fix steps in the same chat before moving on.
5. After each prompt passes, commit & merge its PR into `main`, then pull `main` before pasting the next prompt.
6. **Never** force-push `main` or edit `frontend/**`.

---

## Prompt S-P1 — FastAPI Core + Health + Common Schemas (`F38`, `F39`, `F42`)

```text
You are working on Satwik's backend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/satwik_rules.md, docs/backend_frontend_coordination_guide.md (§3, §10), and docs/API_ALIGNMENT_AUDIT.md.

STRICT BOUNDARIES:
- Only edit backend/**. NEVER touch frontend/**.
- Create branch `feat/fastapi-core` from updated `main`.

TASK:
1. Implement `backend/app/schemas/common.py`:
   - `Money` (`amount_minor: int`, `currency: str`)
   - `PaginatedList[T]` (`items: list[T]`, `next_cursor: str | None`)
   - `ApiErrorField` (`field: str`, `message: str`), `ApiErrorDetail`, `ApiErrorResponse` (`error: ApiErrorDetail`)
   - `HealthResponse` (`status: str`, `mode: str | None = None`)
2. Implement `backend/app/core/logging.py` and `backend/app/core/request_context.py` (request_id middleware/contextvar, no secrets/PII in logs).
3. Implement `backend/app/api/v1/endpoints/health.py` (`GET /health` at app root, returning `{"status": "ok", "mode": "api"}`).
4. Implement `backend/app/api/v1/router.py`, `backend/app/api/router.py`, and `backend/app/main.py`:
   - Mount `health` at `/health` and `v1` router under `/api/v1`.
   - Register FastAPI exception handlers mapping `DomainError` subclasses (`backend/app/core/errors.py`) and Pydantic `RequestValidationError` to `{"error": {"code", "message", "fields"?, "request_id"?}}`.
   - Configure `CORSMiddleware` using `cors_origins` setting in `backend/app/core/config.py` with `allow_credentials=True`.
5. Add `uvicorn` if needed in `backend/pyproject.toml` and write integration tests in `backend/tests/integration/test_health_api.py` (or `test_api_fixtures.py`).

VERIFY & CROSS-CHECK:
- Run `ruff check app tests migrations`, `python -m alembic heads`, and `pytest` (if `TEST_DATABASE_URL` is configured; otherwise run unit/TestClient tests that do not require prod DB and report honestly).
- Run `git diff --check` and confirm zero `frontend/**` files touched.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT` (if all checks pass, list commit/PR command)
- `FIX REQUIRED — STEPS BELOW` (if anything failed, list exact errors and numbered fix steps)
```

---

## Prompt S-P2 — Public Catalogue API Endpoints (`F01`–`F05`)

```text
You are working on Satwik's backend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/backend_frontend_coordination_guide.md (§4) and frontend/src/lib/api/{catalogue.ts,types.ts}.

STRICT BOUNDARIES:
- Only edit backend/**. NEVER touch frontend/**.
- Create branch `feat/catalogue-api` from updated `main`.

TASK:
1. Implement `backend/app/schemas/catalogue.py`:
   - `CatalogueCategory`, `CatalogueImage`, `CatalogueProductVariant`, `CatalogueProduct` matching `frontend/src/lib/api/types.ts` exactly.
2. Implement `backend/app/repositories/catalogue.py` and `backend/app/services/catalogue.py`:
   - `list_categories()` returning active categories ordered deterministically.
   - `list_products(q, category_id, available_only, sort, cursor, limit)` joining `products`, `categories`, `product_variants`, `product_media`, and `inventory_balances` (`available = (on_hand - reserved) > 0`).
   - `get_product_by_id(product_id)` raising `NotFoundError` (404) if missing or inactive.
3. Implement `backend/app/api/v1/endpoints/categories.py` (`GET /api/v1/categories`) and `products.py` (`GET /api/v1/products`, `GET /api/v1/products/{id}`), and mount them in `v1/router.py`.
4. Add tests in `backend/tests/integration/test_catalogue_api.py` verifying exact JSON keys, `Money`, `PaginatedList`, `available_only`, `q`, `category_id`, `cursor`/`limit`, and 404 envelope.

VERIFY & CROSS-CHECK:
- Run `ruff check app tests migrations`, `python -m alembic heads`, `pytest`, and `git diff --check`.
- Confirm zero `frontend/**` files changed.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt S-P3 — Auth, Session Cookie, Profile & Addresses (`F07`, `F09`, `F10`, `F18`, `F39`)

```text
You are working on Satwik's backend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/database.md (§5, §8.2, §8.3) and docs/backend_frontend_coordination_guide.md (§6).

STRICT BOUNDARIES:
- Only edit backend/**. NEVER touch frontend/**.
- Create branch `feat/identity-api` from updated `main`.

DECISION APPLIED: HttpOnly opaque session cookie (`user_sessions` token_hash) + `SameSite=Lax`.

TASK:
1. Implement `backend/app/core/security.py` (Argon2/PBKDF2 password hashing, opaque token generation + SHA-256 hash for `UserSession`).
2. Implement `backend/app/api/dependencies.py`:
   - `get_current_user` (reads HttpOnly session cookie, verifies non-revoked/unexpired `UserSession`, raises 401 `AuthorizationError` if missing/invalid).
   - `require_admin` (verifies `user.role == 'admin'`, raises 403).
3. Implement `backend/app/schemas/{auth,profile,address}.py` matching `frontend/src/lib/api/auth.ts` (`AuthCustomer`, `RegisterRequest`, `LoginRequest`, `DeletionRequestResponse`) + Address CRUD DTOs.
4. Implement `backend/app/repositories/addresses.py`, `services/{auth,profile}.py`, and endpoints:
   - `endpoints/auth.py`: `POST /auth/register`, `POST /auth/login` (sets HttpOnly cookie), `POST /auth/logout` (revokes session, clears cookie, 204).
   - `endpoints/profile.py`: `GET /me`, `PATCH /me`, `POST /me/deletion-requests`.
   - `endpoints/addresses.py`: `GET /addresses`, `POST /addresses`, `PATCH /addresses/{id}`, `DELETE /addresses/{id}` (strict ownership check).
5. Mount in `v1/router.py` and write `backend/tests/integration/test_auth_api.py`.

VERIFY & CROSS-CHECK:
- Run `ruff check app tests migrations`, `pytest`, and `git diff --check`.
- Confirm zero `frontend/**` files changed and no secrets logged.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt S-P4 — Persistent Cart & Checkout Quote / COD Orders (`F11`, `F14`, `F15`, `F16`, `F17`, `F26`)

```text
You are working on Satwik's backend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/backend_frontend_coordination_guide.md (§5) and backend/app/services/{checkout.py,orders.py,payments.py}.

STRICT BOUNDARIES:
- Only edit backend/**. NEVER touch frontend/**.
- Create branch `feat/cart-orders-api` from updated `main`.

TASK:
1. Implement `backend/app/schemas/{cart,checkout,order}.py`:
   - `CartResponse` (`items: [{ variant_id, quantity, display_price }]`)
   - `QuoteRequest` / `QuoteResponse` (align `quote_id` cleanly)
   - `CreateOrderRequest` / `OrderSummary` / `OrderDetail`
2. Implement `backend/app/repositories/{carts,orders}.py` and `backend/app/services/cart.py`.
3. Implement `backend/app/api/v1/endpoints/cart.py`:
   - `GET /cart`, `PUT /cart/items/{variant_id}` (idempotent set, reject `<= 0`), `DELETE /cart/items/{variant_id}` (204).
4. Implement `backend/app/api/v1/endpoints/checkout.py` (`POST /checkout/quote` calling `services/checkout.py:create_checkout_quote`).
5. Implement `backend/app/api/v1/endpoints/orders.py`:
   - `POST /orders` (requires `Idempotency-Key` header, calls `create_order_from_cart`)
   - `GET /orders` (paginated), `GET /orders/{id}` (ownership enforced), `POST /orders/{id}/cancel` (calls `cancel_order`).
6. Mount in `v1/router.py` and write `backend/tests/integration/test_checkout_api.py`.

VERIFY & CROSS-CHECK:
- Run `ruff check app tests migrations`, `pytest`, and `git diff --check`.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt S-P5 — Admin Product, Inventory, Orders & Customer APIs (`F19`, `F20`, `F21`, `F22`, `F24`, `F26`, `F36`)

```text
You are working on Satwik's backend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/backend_frontend_coordination_guide.md (§7) and docs/features_implementation.md (F19–F22, F24, F26, F36).

STRICT BOUNDARIES:
- Only edit backend/**. NEVER touch frontend/**.
- Every admin endpoint MUST use `Depends(require_admin)`.
- Create branch `feat/admin-api` from updated `main`.

TASK:
1. Implement `backend/app/schemas/{admin,inventory}.py` and `services/inventory.py` (`adjust_inventory` with `inventory_movements` ledger).
2. Implement `endpoints/admin_products.py` (`POST /admin/products`, `PATCH /admin/products/{id}` matching `AdminProductPayload`, never mutating stock).
3. Implement `endpoints/admin_inventory.py` (`GET /admin/inventory`, `POST /admin/inventory/adjustments`).
4. Implement `endpoints/admin_orders.py` (`GET /admin/orders`, `GET /admin/orders/{id}`, `PATCH /admin/orders/{id}/status`, `POST /admin/orders/{id}/cod-capture`).
5. Implement `endpoints/admin_customers.py` (`GET /admin/customers`) and `endpoints/admin_reports.py` (`GET /admin/reports/summary`, `GET /admin/reports/orders.csv`).
6. Mount in `v1/router.py` and add admin RBAC + integration tests.

VERIFY & CROSS-CHECK:
- Verify customer role gets 403 on all `/admin/*` routes.
- Run `ruff check app tests migrations`, `pytest`, and `git diff --check`.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```

---

## Prompt S-P6 — Pure-Software Engagement & Ops (`F06`, `F28`, `F29`, `F30`, `F31`, `F33`, `F35`, `F37`)

```text
You are working on Satwik's backend lane in C:\Users\asus\OneDrive\Desktop\affo.
Read docs/features_implementation.md (F06, F28–F31, F33, F35, F37).

STRICT BOUNDARIES:
- Only edit backend/**. NEVER touch frontend/**.
- No paid external vendors (no SMS/email/payment SDKs).
- Create branch `feat/engagement-ops-api` from updated `main`.

TASK:
1. Add models + single linear Alembic migration `0006_engagement_ops_schema.py` for:
   - `coupons`, `wallets` & `wallet_transactions`, `referrals`, `reviews`, `notifications`, `contact_requests`, plus optional `latitude`/`longitude` on `addresses`.
2. Implement corresponding schemas, services, endpoints (`reviews`, `coupons`, `wallet`, `referrals`, `notifications`, `contact-requests`, `invoices` JSON/HTML receipt).
3. Add migration upgrade/downgrade tests and API integration tests.

VERIFY & CROSS-CHECK:
- Run `python -m alembic heads` (single head), `ruff check`, `pytest`, and `git diff --check`.

END WITH EXACTLY ONE:
- `FEATURE IMPLEMENTED — MOVE TO NEXT`
- `FIX REQUIRED — STEPS BELOW`
```
