# Annapurna Farm Fresh & Organics — Database Reference (Baseline S1–S5 + S6/S7 Addendum)

> **Updated for `main` @ `2d4626e`:** While Sections 1–9 below preserve the detailed S1–S5 baseline reference (`0001`–`0005`), migrations `0006`–`0010` are now merged to `main` (bringing total schema tables to **32** at single Alembic head `0010_order_slot_snapshot`). See **Section 10** below for verified `0006`–`0010` tables and columns.

**Scope:** S2 PostgreSQL and SQLAlchemy Catalogue Persistence Foundation (`categories`, `products`, `product_variants`, `product_media`), S3 Identity & Customer Persistence Foundation (`users`, `addresses`, `user_sessions`, `deletion_requests`), S4 Cart & Inventory Persistence Foundation (`carts`, `cart_items`, `inventory_balances`, `inventory_movements`), S5 Checkout, Orders, Reservations, Provider-Neutral Payments & Idempotency Persistence Foundation (`checkout_quotes`, `checkout_quote_items`, `orders`, `order_items`, `order_status_events`, `inventory_reservations`, `payment_attempts`, `payment_events`, `idempotency_records`), and S6/S7 Engagement, Serviceability & Delivery Slot Extensions (`0006`–`0010`).

**Status:** Reflects delivered migrations `0001_baseline` through `0010_order_slot_snapshot` (`32` PostgreSQL tables total). Deferred/absent tables still excluded from the database schema include `refunds` (`F27`), `otp_challenges` (`F08`), address/order lat/lng coordinates (`F33`), and full driver/fleet tables (`delivery_person`, `delivery_assignment`, `delivery_zone` remain `0` B stubs).

---

## 1. Sources Verified & Missing Referenced Documents

### Sources present and verified in repository
- `docs/satwik_rules.md` — Satwik role lane, S2/S3 scope and boundaries, commit/PR naming (`feat(catalogue): add PostgreSQL catalogue schema`, `feat(identity): add customer and address persistence`).
- `docs/backend_frontend_coordination_guide.md` — Frontend/backend integration contracts (§3–§8), money minor units, auth/cookie transport blockers, and public vs. admin DTO mismatches.
- `docs/features_implementation.md` — Catalogue feature specifications (`F01`–`F05`), visibility/filter expectations, and media/video rules.
- `docs/concept_note_prd.md` — Product principles, server-authoritative pricing, and domain boundaries.
- `docs/architecture.md` — Layered backend boundaries and PostgreSQL persistence principles (§4, §6).
- `docs/Production Project.md` — Database scalability and security baselines (§3.4, §4.5).
- `frontend/src/lib/api/types.ts` — `CatalogueCategory`, `CatalogueProductVariant`, `CatalogueProduct`, and `Money` DTOs.
- `frontend/src/lib/api/catalogue.ts` — `CatalogueQueryParams` and `AdminProductPayload` contracts.
- `frontend/src/lib/api/auth.ts` — `AuthCustomer`, `RegisterRequest`, `LoginRequest`, and `DeletionRequestResponse` DTOs.
- `frontend/src/lib/api/client.ts` — Fetch wrapper currently omitting `credentials: 'include'`.
- `backend/app/db/base.py` — `Base` declarative class and `NAMING_CONVENTION`.
- `backend/migrations/versions/20261205_0001_baseline.py` — S1 baseline revision (`0001_baseline`).
- `backend/migrations/versions/20261205_0002_catalogue_schema.py` — S2 catalogue revision (`0002_catalogue_schema`).
- `backend/migrations/versions/20261205_0003_identity_schema.py` — S3 identity revision (`0003_identity_schema`).
- `backend/migrations/versions/20261205_0004_cart_inventory_schema.py` — S4 cart and inventory revision (`0004_cart_inventory_schema`).
- `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py` — S5 checkout, orders, reservations, payments, and idempotency revision (`0005_checkout_orders_payments_schema`).
- `backend/app/core/config.py` — Configurable TTL defaults (`inventory_reservation_ttl_minutes`, `checkout_quote_ttl_minutes`, `idempotency_ttl_hours`).

### Referenced documents absent from repository
- `docs/API contracts.md` (referenced in `docs/architecture.md`) — substituted by `docs/backend_frontend_coordination_guide.md` §3–§8 and `frontend/src/lib/api/*.ts`.
- `docs/FEATURES_SOURCE_OF_TRUTH.md` — substituted by `docs/features_implementation.md` and `docs/concept_note_prd.md`.
- `docs/creative development phases.md` (referenced in `docs/architecture.md`) — absent; phase sequencing verified from `docs/satwik_rules.md` §3.
- `docs/securitypatches.md` (referenced in `docs/architecture.md`) — absent; security baselines verified from `docs/Production Project.md` §4 and `docs/backend_frontend_coordination_guide.md` §12.
- `docs/operations_runbook.md` (referenced in `docs/architecture.md`) — absent; deferred to S7 hosting/operations readiness.

---

## 2. Naming & Foundation Conventions

Defined in `backend/app/db/base.py`:
- **Declarative base:** `Base` (`sqlalchemy.orm.DeclarativeBase`)
- **Naming convention (`NAMING_CONVENTION`):**
  - `pk`: `pk_%(table_name)s`
  - `fk`: `fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s`
  - `uq`: `uq_%(table_name)s_%(column_0_N_name)s`
  - `ck`: `ck_%(table_name)s_%(constraint_name)s` (ORM `CheckConstraint` uses short `name="<short_name>"`, which expands automatically; Alembic migrations specify the full expanded `ck_<table_name>_<short_name>` name)
  - `ix`: `ix_%(table_name)s_%(column_0_N_name)s`
- **Primary keys & foreign keys:** Native PostgreSQL `UUID` via `Uuid(as_uuid=True)` with client-side `default=uuid.uuid4`.
- **Timestamps:** Timezone-aware UTC `TIMESTAMPTZ` (`DateTime(timezone=True)`) with `server_default=func.now()`, and `onupdate=lambda: datetime.now(UTC)` on mutable tables.
- **Regex & domain check constraints:** Non-empty non-whitespace strings use PostgreSQL POSIX regex `~ '\S'`; enum-like string columns use `IN (...)` checks; Indian postal codes use `^[0-9]{6}$`.
- **Partial & functional unique indexes:** Enforced via `Index(..., unique=True, postgresql_where=text(...))` (e.g., `uq_product_media_primary_per_product`, `uq_users_email_lower`, `uq_addresses_default_per_user`, `uq_deletion_requests_pending_per_user`).
- **PostgreSQL identifier length limit:** Every `pk_*`, `fk_*`, `uq_*`, `ck_*`, and `ix_*` identifier is kept `<= 63` characters.
- **Money representation:** Integer minor units (`price_minor >= 0`, e.g., INR paise) paired with 3-letter uppercase ISO-4217 `currency` (`'INR'` default). No binary floating-point columns are used.

---

## 3. Migration Graph

| Revision | Parent (`down_revision`) | File | Purpose |
|---|---|---|---|
| `0001_baseline` | `None` | `backend/migrations/versions/20261205_0001_baseline.py` | S1 baseline head without domain tables |
| `0002_catalogue_schema` | `0001_baseline` | `backend/migrations/versions/20261205_0002_catalogue_schema.py` | Creates `categories`, `products`, `product_variants`, `product_media` and all constraints/indexes |
| `0003_identity_schema` | `0002_catalogue_schema` | `backend/migrations/versions/20261205_0003_identity_schema.py` | Creates `users`, `addresses`, `user_sessions`, `deletion_requests` and all constraints/indexes |
| `0004_cart_inventory_schema` | `0003_identity_schema` | `backend/migrations/versions/20261205_0004_cart_inventory_schema.py` | Creates `carts`, `cart_items`, `inventory_balances`, `inventory_movements` and all constraints/indexes |
| `0005_checkout_orders_payments_schema` | `0004_cart_inventory_schema` | `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py` | Creates `checkout_quotes`, `checkout_quote_items`, `orders`, `order_items`, `order_status_events`, `inventory_reservations`, `payment_attempts`, `payment_events`, `idempotency_records` and all constraints/indexes |

- **S2 Upgrade (`0001_baseline` → `0002_catalogue_schema`):** Creates tables in dependency order (`categories` → `products` → `product_variants` → `product_media`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, `ix_*`, and partial unique index `uq_product_media_primary_per_product`.
- **S2 Downgrade (`0002_catalogue_schema` → `0001_baseline`):** Drops indexes and tables in strict reverse dependency order (`product_media` → `product_variants` → `products` → `categories`).
- **S3 Upgrade (`0002_catalogue_schema` → `0003_identity_schema`):** Creates tables in dependency order (`users` → `addresses` → `user_sessions` → `deletion_requests`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, `ix_*`, and partial/functional unique indexes (`uq_users_email_lower`, `uq_addresses_default_per_user`, `uq_deletion_requests_pending_per_user`).
- **S3 Downgrade (`0003_identity_schema` → `0002_catalogue_schema`):** Drops explicit indexes (`uq_deletion_requests_pending_per_user`, `ix_user_sessions_user_id_expires_at`, `uq_addresses_default_per_user`, `ix_addresses_user_id`, `ix_users_role_status`, `uq_users_email_lower`) and tables in strict reverse dependency order (`deletion_requests` → `user_sessions` → `addresses` → `users`), leaving S2 catalogue tables intact.
- **S4 Upgrade (`0003_identity_schema` → `0004_cart_inventory_schema`):** Creates tables in dependency order (`carts` → `cart_items` → `inventory_balances` → `inventory_movements`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, and `ix_*` (`ix_cart_items_variant_id`, `ix_inventory_movements_variant_id_created_at_id`, `ix_inventory_movements_reference_type_reference_id`).
- **S4 Downgrade (`0004_cart_inventory_schema` → `0003_identity_schema`):** Drops explicit indexes and tables in strict reverse dependency order (`inventory_movements` → `inventory_balances` → `cart_items` → `carts`), leaving S2 catalogue and S3 identity tables intact.
- **S5 Upgrade (`0004_cart_inventory_schema` → `0005_checkout_orders_payments_schema`):** Widens `alembic_version.version_num` from `VARCHAR(32)` to `VARCHAR(64)` to accommodate the 36-character revision ID, then creates tables in dependency order (`checkout_quotes` → `checkout_quote_items` → `orders` → `order_items` → `order_status_events` → `inventory_reservations` → `payment_attempts` → `payment_events` → `idempotency_records`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, `ix_*`, and partial unique indexes (`uq_inventory_reservations_order_variant`, `uq_payment_attempts_provider_provider_order_id`).
- **S5 Downgrade (`0005_checkout_orders_payments_schema` → `0004_cart_inventory_schema`):** Drops explicit indexes (including partial unique indexes) and tables in strict reverse dependency order (`idempotency_records` → `payment_events` → `payment_attempts` → `inventory_reservations` → `order_status_events` → `order_items` → `orders` → `checkout_quote_items` → `checkout_quotes`), leaving S2, S3, and S4 tables intact (and keeping `alembic_version.version_num` at `VARCHAR(64)` for idempotent reversibility).
- **Single-head invariant:** `alembic heads` reports only `0005_checkout_orders_payments_schema (head)`.

---

## 4. S2 Schema Reference

### 4.1 `categories` (`backend/app/models/category.py` → `Category`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_categories` |
| `name` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_categories_name_non_empty` |
| `slug` | `String(120)` / `VARCHAR(120)` | `False` | — | `uq_categories_slug`, `ck_categories_slug_non_empty` |
| `parent_id` | `Uuid(as_uuid=True)` / `UUID` | `True` | `None` | `fk_categories_parent_id_categories` (`categories.id`, `ON DELETE RESTRICT`), `ck_categories_parent_not_self` |
| `sort_order` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_categories_sort_order_non_negative` |
| `is_active` | `Boolean` / `BOOLEAN` | `False` | `default=True`, `server_default=true()` | Visibility flag |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_categories`: `PRIMARY KEY (id)`
  - `uq_categories_slug`: `UNIQUE (slug)`
  - `fk_categories_parent_id_categories`: `FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE RESTRICT`
  - `ck_categories_name_non_empty`: `name ~ '\S'`
  - `ck_categories_slug_non_empty`: `slug ~ '\S'`
  - `ck_categories_parent_not_self`: `parent_id IS NULL OR parent_id <> id`
  - `ck_categories_sort_order_non_negative`: `sort_order >= 0`
- **Indexes:**
  - `ix_categories_parent_id` on `(parent_id)`
  - `ix_categories_is_active_sort_order_id` on `(is_active, sort_order, id)`
- **Delete & Hierarchy Behavior:**
  - Arbitrary multi-level nesting is allowed at the DB level; self-parenting (`parent_id == id`) is rejected by PostgreSQL.
  - Deleting a category that has child categories or products is blocked by `ON DELETE RESTRICT`. ORM relationships `Category.children` and `Category.products` use `passive_deletes="all"` so SQLAlchemy lets PostgreSQL enforce `RESTRICT` rather than issuing `SET NULL` or cascading deletes.

### 4.2 `products` (`backend/app/models/product.py` → `Product`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_products` |
| `category_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_products_category_id_categories` (`categories.id`, `ON DELETE RESTRICT`) |
| `name` | `String(200)` / `VARCHAR(200)` | `False` | — | `ck_products_name_non_empty` |
| `slug` | `String(200)` / `VARCHAR(200)` | `False` | — | `uq_products_slug`, `ck_products_slug_non_empty` |
| `description` | `Text` / `TEXT` | `False` | `default=""`, `server_default=text("''")` | — |
| `status` | `String(32)` / `VARCHAR(32)` | `False` | `default="draft"`, `server_default=text("'draft'")` | `ck_products_status_valid` |
| `is_featured` | `Boolean` / `BOOLEAN` | `False` | `default=False`, `server_default=false()` | — |
| `media_video_url` | `String(500)` / `VARCHAR(500)` | `True` | `None` | `ck_products_media_video_url_non_empty` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_products`: `PRIMARY KEY (id)`
  - `uq_products_slug`: `UNIQUE (slug)`
  - `fk_products_category_id_categories`: `FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT`
  - `ck_products_name_non_empty`: `name ~ '\S'`
  - `ck_products_slug_non_empty`: `slug ~ '\S'`
  - `ck_products_status_valid`: `status IN ('draft', 'active', 'archived')`
  - `ck_products_media_video_url_non_empty`: `media_video_url IS NULL OR media_video_url ~ '\S'`
- **Indexes:**
  - `ix_products_category_id_status` on `(category_id, status)`
  - `ix_products_status_is_featured_created_at_id` on `(status, is_featured, created_at, id)`
- **Delete & Publication Behavior:**
  - Deleting a `Product` with existing `ProductVariant` rows is blocked by `ON DELETE RESTRICT` (`Product.variants` sets `passive_deletes="all"`).
  - Deleting a `Product` with no variants automatically cascades to delete its `product_media` rows (`ON DELETE CASCADE`, `Product.media` sets `cascade="all, delete-orphan", passive_deletes=True`).
  - **Storefront visibility rule:** A product starts in `'draft'` and may exist transiently without variants during admin authoring, but is publicly storefront-visible only when `products.status = 'active'`, `categories.is_active IS TRUE`, and at least one `product_variants` row for that product has `is_active IS TRUE` (enforced in query/service layer).

### 4.3 `product_variants` (`backend/app/models/product_variant.py` → `ProductVariant`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_product_variants` |
| `product_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_product_variants_product_id_products` (`products.id`, `ON DELETE RESTRICT`) |
| `sku` | `String(64)` / `VARCHAR(64)` | `False` | — | `uq_product_variants_sku`, `ck_product_variants_sku_non_empty` |
| `label` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_product_variants_label_non_empty` |
| `unit` | `String(120)` / `VARCHAR(120)` | `False` | — | `uq_product_variants_product_id_unit`, `ck_product_variants_unit_non_empty` |
| `price_minor` | `Integer` / `INTEGER` | `False` | — | `ck_product_variants_price_minor_non_negative` |
| `currency` | `String(3)` / `VARCHAR(3)` | `False` | `default="INR"`, `server_default=text("'INR'")` | `ck_product_variants_currency_iso_upper` |
| `is_active` | `Boolean` / `BOOLEAN` | `False` | `default=True`, `server_default=true()` | Sellable flag |
| `sort_order` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_product_variants_sort_order_non_negative` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_product_variants`: `PRIMARY KEY (id)`
  - `uq_product_variants_sku`: `UNIQUE (sku)`
  - `uq_product_variants_product_id_unit`: `UNIQUE (product_id, unit)`
  - `fk_product_variants_product_id_products`: `FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT`
  - `ck_product_variants_sku_non_empty`: `sku ~ '\S'`
  - `ck_product_variants_label_non_empty`: `label ~ '\S'`
  - `ck_product_variants_unit_non_empty`: `unit ~ '\S'`
  - `ck_product_variants_price_minor_non_negative`: `price_minor >= 0`
  - `ck_product_variants_currency_iso_upper`: `char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'`
  - `ck_product_variants_sort_order_non_negative`: `sort_order >= 0`
- **Indexes:**
  - `ix_product_variants_product_id_is_active_sort_order` on `(product_id, is_active, sort_order)`
  - `ix_product_variants_price_minor` on `(price_minor)`

### 4.4 `product_media` (`backend/app/models/product_media.py` → `ProductMedia`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_product_media` |
| `product_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_product_media_product_id_products` (`products.id`, `ON DELETE CASCADE`) |
| `url` | `String(500)` / `VARCHAR(500)` | `False` | — | `ck_product_media_url_non_empty` |
| `alt_text` | `String(255)` / `VARCHAR(255)` | `False` | `default=""`, `server_default=text("''")` | Maps to `CatalogueProduct.images[].alt` |
| `media_type` | `String(16)` / `VARCHAR(16)` | `False` | `default="image"`, `server_default=text("'image'")` | `ck_product_media_media_type_valid` |
| `is_primary` | `Boolean` / `BOOLEAN` | `False` | `default=False`, `server_default=false()` | At most one `true` per `product_id` |
| `sort_order` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_product_media_sort_order_non_negative` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |

- **Constraints:**
  - `pk_product_media`: `PRIMARY KEY (id)`
  - `fk_product_media_product_id_products`: `FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE`
  - `ck_product_media_url_non_empty`: `url ~ '\S'`
  - `ck_product_media_media_type_valid`: `media_type IN ('image', 'video')`
  - `ck_product_media_sort_order_non_negative`: `sort_order >= 0`
- **Indexes:**
  - `uq_product_media_primary_per_product`: Partial unique index `UNIQUE (product_id) WHERE is_primary = true`
  - `ix_product_media_product_id_sort_order` on `(product_id, is_primary, sort_order, created_at, id)`
- **Deterministic Ordering Rule:**
  - Primary media appears first (`is_primary DESC`), followed by non-primary media ordered by `sort_order ASC`, with deterministic tie-breakers `created_at ASC, id ASC`.

---

## 5. S3 Schema Reference

All S3 identifiers are at most 37 characters (`ck_addresses_recipient_name_non_empty`, `ck_user_sessions_token_hash_non_empty`, `uq_deletion_requests_pending_per_user`), well under PostgreSQL's 63-byte limit.

### 5.1 `users` (`backend/app/models/user.py` → `User`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_users` |
| `name` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_users_name_non_empty` |
| `phone` | `String(20)` / `VARCHAR(20)` | `False` | — | `uq_users_phone`, `ck_users_phone_non_empty` |
| `email` | `String(255)` / `VARCHAR(255)` | `True` | `None` | Case-insensitive uniqueness via `uq_users_email_lower` |
| `password_hash` | `String(255)` / `VARCHAR(255)` | `False` | — | `ck_users_password_hash_non_empty` |
| `role` | `String(32)` / `VARCHAR(32)` | `False` | `default="customer"`, `server_default=text("'customer'")` | `ck_users_role_valid` |
| `status` | `String(32)` / `VARCHAR(32)` | `False` | `default="active"`, `server_default=text("'active'")` | `ck_users_status_valid` |
| `phone_verified_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `True` | `None` | Optional verification timestamp |
| `email_verified_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `True` | `None` | Optional verification timestamp |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_users`: `PRIMARY KEY (id)`
  - `uq_users_phone`: `UNIQUE (phone)`
  - `ck_users_name_non_empty`: `name ~ '\S'`
  - `ck_users_phone_non_empty`: `phone ~ '\S'`
  - `ck_users_password_hash_non_empty`: `password_hash ~ '\S'`
  - `ck_users_role_valid`: `role IN ('customer', 'admin')`
  - `ck_users_status_valid`: `status IN ('active', 'suspended', 'pending_deletion', 'deleted')`
- **Indexes:**
  - `uq_users_email_lower`: Partial functional unique index `UNIQUE (lower(email)) WHERE email IS NOT NULL` (enforces case-insensitive email uniqueness while permitting multiple users with `email IS NULL`)
  - `ix_users_role_status` on `(role, status)`
- **Delete Behavior & Relationships:**
  - `User.addresses` (`ON DELETE CASCADE`) and `User.sessions` (`ON DELETE CASCADE`) use `cascade="all, delete-orphan", passive_deletes=True`.
  - `User.deletion_requests` (`ON DELETE RESTRICT`) uses `passive_deletes="all"` so SQLAlchemy delegates enforcement to PostgreSQL rather than issuing `SET NULL` or cascading deletes.

### 5.2 `addresses` (`backend/app/models/address.py` → `Address`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_addresses` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_addresses_user_id_users` (`users.id`, `ON DELETE CASCADE`) |
| `recipient_name` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_addresses_recipient_name_non_empty` |
| `phone` | `String(20)` / `VARCHAR(20)` | `False` | — | `ck_addresses_phone_non_empty` |
| `line1` | `String(255)` / `VARCHAR(255)` | `False` | — | `ck_addresses_line1_non_empty` |
| `locality` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_addresses_locality_non_empty` |
| `city` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_addresses_city_non_empty` |
| `pincode` | `String(10)` / `VARCHAR(10)` | `False` | — | `ck_addresses_pincode_six_digits` (`^[0-9]{6}$`) |
| `delivery_note` | `String(500)` / `VARCHAR(500)` | `True` | `None` | Optional delivery instructions |
| `is_default` | `Boolean` / `BOOLEAN` | `False` | `default=False`, `server_default=false()` | At most one `true` per `user_id` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_addresses`: `PRIMARY KEY (id)`
  - `fk_addresses_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE`
  - `ck_addresses_recipient_name_non_empty`: `recipient_name ~ '\S'`
  - `ck_addresses_phone_non_empty`: `phone ~ '\S'`
  - `ck_addresses_line1_non_empty`: `line1 ~ '\S'`
  - `ck_addresses_locality_non_empty`: `locality ~ '\S'`
  - `ck_addresses_city_non_empty`: `city ~ '\S'`
  - `ck_addresses_pincode_six_digits`: `pincode ~ '^[0-9]{6}$'`
- **Indexes:**
  - `ix_addresses_user_id` on `(user_id)`
  - `uq_addresses_default_per_user`: Partial unique index `UNIQUE (user_id) WHERE is_default = true` (at most one default address per user; multiple `is_default = false` addresses per user allowed)
- **Delete Behavior:**
  - Deleting a `users` row automatically cascades to delete its `addresses` rows (`ON DELETE CASCADE`).

### 5.3 `user_sessions` (`backend/app/models/user_session.py` → `UserSession`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_user_sessions` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_user_sessions_user_id_users` (`users.id`, `ON DELETE CASCADE`) |
| `token_hash` | `String(128)` / `VARCHAR(128)` | `False` | — | `uq_user_sessions_token_hash`, `ck_user_sessions_token_hash_non_empty` |
| `expires_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | — | Explicit UTC expiry timestamp |
| `revoked_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `True` | `None` | Null while active; set on logout/revocation |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |

- **Constraints:**
  - `pk_user_sessions`: `PRIMARY KEY (id)`
  - `fk_user_sessions_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE`
  - `uq_user_sessions_token_hash`: `UNIQUE (token_hash)`
  - `ck_user_sessions_token_hash_non_empty`: `token_hash ~ '\S'`
- **Indexes:**
  - `ix_user_sessions_user_id_expires_at` on `(user_id, expires_at)`
- **Delete Behavior:**
  - Deleting a `users` row automatically cascades to delete its `user_sessions` rows (`ON DELETE CASCADE`).

### 5.4 `deletion_requests` (`backend/app/models/deletion_request.py` → `DeletionRequest`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_deletion_requests` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_deletion_requests_user_id_users` (`users.id`, `ON DELETE RESTRICT`) |
| `status` | `String(32)` / `VARCHAR(32)` | `False` | `default="pending"`, `server_default=text("'pending'")` | `ck_deletion_requests_status_valid` |
| `submitted_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | Explicit or DB-defaulted UTC submission timestamp |
| `resolved_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `True` | `None` | Set when transitioning out of `'pending'` |

- **Constraints:**
  - `pk_deletion_requests`: `PRIMARY KEY (id)`
  - `fk_deletion_requests_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT`
  - `ck_deletion_requests_status_valid`: `status IN ('pending', 'approved', 'completed', 'rejected')`
- **Indexes:**
  - `uq_deletion_requests_pending_per_user`: Partial unique index `UNIQUE (user_id) WHERE status = 'pending'` (at most one active `'pending'` request per user, while allowing historical `'approved'`/`'completed'`/`'rejected'` records)
- **Delete Behavior:**
  - Deleting a `users` row with any `deletion_requests` row (pending or resolved) is blocked by `ON DELETE RESTRICT` so legal, audit, and future order/retention history cannot be silently destroyed.

---

## 6. S4 Schema Reference

All S4 identifiers are at most 54 characters (`ck_inventory_movements_resulting_reserved_non_negative`), well under PostgreSQL's 63-byte limit.

### 6.1 `carts` (`backend/app/models/cart.py` → `Cart`)

Authenticated customer carts only (one persistent cart per user; guest carts / guest-cart tokens are deferred).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_carts` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_carts_user_id_users` (`users.id`, `ON DELETE CASCADE`), `uq_carts_user_id` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_carts`: `PRIMARY KEY (id)`
  - `fk_carts_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE`
  - `uq_carts_user_id`: `UNIQUE (user_id)`
- **Indexes:** None beyond `pk_carts` and `uq_carts_user_id`.
- **Delete & Concurrency Behavior:**
  - Deleting a `users` row cascades to delete its `carts` row (`ON DELETE CASCADE`) and, transitively, its `cart_items` rows (`ON DELETE CASCADE`).
  - **Safe `ON CONFLICT` get-or-create cart creation:** Concurrent requests initializing a user's cart must use `INSERT INTO carts (id, user_id) VALUES (:id, :user_id) ON CONFLICT (user_id) DO NOTHING` followed by `SELECT ... FROM carts WHERE user_id = :user_id` (under PostgreSQL `READ COMMITTED` isolation, or `ON CONFLICT (user_id) DO UPDATE SET user_id = EXCLUDED.user_id RETURNING id`) to avoid race-condition `UniqueViolation` failures.

### 6.2 `cart_items` (`backend/app/models/cart.py` → `CartItem`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_cart_items` |
| `cart_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_cart_items_cart_id_carts` (`carts.id`, `ON DELETE CASCADE`) |
| `variant_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_cart_items_variant_id_product_variants` (`product_variants.id`, `ON DELETE RESTRICT`) |
| `quantity` | `Integer` / `INTEGER` | `False` | — | `ck_cart_items_quantity_positive` (`quantity >= 1`) |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_cart_items`: `PRIMARY KEY (id)`
  - `fk_cart_items_cart_id_carts`: `FOREIGN KEY (cart_id) REFERENCES carts(id) ON DELETE CASCADE`
  - `fk_cart_items_variant_id_product_variants`: `FOREIGN KEY (variant_id) REFERENCES product_variants(id) ON DELETE RESTRICT`
  - `uq_cart_items_cart_id_variant_id`: `UNIQUE (cart_id, variant_id)`
  - `ck_cart_items_quantity_positive`: `quantity >= 1`
- **Indexes:**
  - `ix_cart_items_variant_id` on `(variant_id)`
- **Delete & Service-Layer Rules:**
  - Deleting a `carts` row cascades to delete its `cart_items` rows (`ON DELETE CASCADE`, `Cart.items` sets `cascade="all, delete-orphan", passive_deletes=True`).
  - Deleting a `product_variants` row referenced by any `cart_items` row is blocked by `ON DELETE RESTRICT`.
  - **Service-layer cart limits:** The service/API layer enforces at most **99** units per variant (`1 <= quantity <= 99`) and at most **50** distinct line items per cart, while the database enforces `ck_cart_items_quantity_positive` (`quantity >= 1`).

### 6.3 `inventory_balances` (`backend/app/models/inventory.py` → `InventoryBalance`)

One stock balance row per sellable variant (`variant_id` is both primary key and foreign key). Mutable balance table with `updated_at` and no `created_at`.

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `variant_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `pk_inventory_balances`, `fk_inventory_balances_variant_id_product_variants` (`product_variants.id`, `ON DELETE RESTRICT`) |
| `on_hand` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_inventory_balances_on_hand_non_negative` |
| `reserved` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_inventory_balances_reserved_non_negative`, `ck_inventory_balances_reserved_lte_on_hand` |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_inventory_balances`: `PRIMARY KEY (variant_id)`
  - `fk_inventory_balances_variant_id_product_variants`: `FOREIGN KEY (variant_id) REFERENCES product_variants(id) ON DELETE RESTRICT`
  - `ck_inventory_balances_on_hand_non_negative`: `on_hand >= 0`
  - `ck_inventory_balances_reserved_non_negative`: `reserved >= 0`
  - `ck_inventory_balances_reserved_lte_on_hand`: `reserved <= on_hand`
- **Indexes:** None beyond `pk_inventory_balances`.
- **Delete & Concurrency Invariants:**
  - Deleting a `product_variants` row referenced by `inventory_balances` is blocked by `ON DELETE RESTRICT`.
  - **Zero-oversell invariant:** Available sellable quantity is always `on_hand - reserved` (`>= 0`). Any stock reservation or capture transaction must lock the target `inventory_balances` row(s) with `FOR UPDATE`, verify `on_hand - reserved >= requested_qty`, update `on_hand` / `reserved`, and append a matching row to `inventory_movements` in the same database transaction.
  - **Admin-only delta adjustments:** Administrative stock adjustments must execute atomically under `FOR UPDATE` (or conditional `UPDATE ... WHERE on_hand + :delta >= reserved`), rejecting any adjustment where `on_hand + delta < reserved` so available stock never becomes negative, and recording an append-only `inventory_movements` row (`movement_type = 'admin_adjustment'`, `actor_user_id`, `reason`) in the same transaction.
  - **Deterministic ascending `variant_id` `FOR UPDATE` locking:** Any transaction locking multiple `inventory_balances` rows (e.g., multi-line cart reservation or capture) must sort target `variant_id` values in strict ascending order and acquire locks via `ORDER BY variant_id ASC FOR UPDATE` to eliminate circular lock waits and deadlocks.

### 6.4 `inventory_movements` (`backend/app/models/inventory_movement.py` → `InventoryMovement`)

Append-only stock ledger recording every mutation to `inventory_balances` (no `updated_at` column).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_inventory_movements` |
| `variant_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_inventory_movements_variant_id_product_variants` (`product_variants.id`, `ON DELETE RESTRICT`) |
| `movement_type` | `String(32)` / `VARCHAR(32)` | `False` | — | `ck_inventory_movements_movement_type_valid` |
| `delta_on_hand` | `Integer` / `INTEGER` | `False` | — | Signed integer delta applied to `on_hand` |
| `delta_reserved` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | Signed integer delta applied to `reserved` |
| `resulting_on_hand` | `Integer` / `INTEGER` | `False` | — | `ck_inventory_movements_resulting_on_hand_non_negative` |
| `resulting_reserved` | `Integer` / `INTEGER` | `False` | — | `ck_inventory_movements_resulting_reserved_non_negative`, `ck_inventory_movements_resulting_reserved_lte_on_hand` |
| `reason` | `String(255)` / `VARCHAR(255)` | `False` | — | `ck_inventory_movements_reason_non_empty` |
| `actor_user_id` | `Uuid(as_uuid=True)` / `UUID` | `True` | `None` | `fk_inventory_movements_actor_user_id_users` (`users.id`, `ON DELETE RESTRICT`) |
| `reference_type` | `String(32)` / `VARCHAR(32)` | `True` | `None` | `ck_inventory_movements_reference_type_non_empty` |
| `reference_id` | `Uuid(as_uuid=True)` / `UUID` | `True` | `None` | Optional reference UUID (e.g., future order/reservation) |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | Append-only ledger timestamp; no `updated_at` |

- **Constraints:**
  - `pk_inventory_movements`: `PRIMARY KEY (id)`
  - `fk_inventory_movements_variant_id_product_variants`: `FOREIGN KEY (variant_id) REFERENCES product_variants(id) ON DELETE RESTRICT`
  - `fk_inventory_movements_actor_user_id_users`: `FOREIGN KEY (actor_user_id) REFERENCES users(id) ON DELETE RESTRICT`
  - `ck_inventory_movements_movement_type_valid`: `movement_type IN ('admin_adjustment', 'reserve', 'release', 'capture', 'restock', 'expire')`
  - `ck_inventory_movements_resulting_on_hand_non_negative`: `resulting_on_hand >= 0`
  - `ck_inventory_movements_resulting_reserved_non_negative`: `resulting_reserved >= 0`
  - `ck_inventory_movements_resulting_reserved_lte_on_hand`: `resulting_reserved <= resulting_on_hand`
  - `ck_inventory_movements_reason_non_empty`: `reason ~ '\S'`
  - `ck_inventory_movements_reference_type_non_empty`: `reference_type IS NULL OR reference_type ~ '\S'`
- **Indexes:**
  - `ix_inventory_movements_variant_id_created_at_id` on `(variant_id, created_at, id)`
  - `ix_inventory_movements_reference_type_reference_id` on `(reference_type, reference_id)`
- **Delete & Ledger Behavior:**
  - Deleting a `product_variants` or `users` row referenced by `inventory_movements` is blocked by `ON DELETE RESTRICT` to preserve auditability of historical stock movements.

---

## 7. S5 Schema Reference

All S5 identifiers are at most 53 characters (`ck_checkout_quote_items_unit_price_minor_non_negative`, `fk_inventory_reservations_variant_id_product_variants`, `fk_payment_events_payment_attempt_id_payment_attempts`), well under PostgreSQL's 63-byte limit.

### 7.1 `checkout_quotes` (`backend/app/models/checkout_quote.py` → `CheckoutQuote`)

Advisory pre-order price and availability snapshot. Does **not** alter `inventory_balances` or create `inventory_reservations`. Immutable (`created_at` + `expires_at`, no `updated_at`).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_checkout_quotes` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_checkout_quotes_user_id_users` (`users.id`, `ON DELETE CASCADE`) |
| `address_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_checkout_quotes_address_id_addresses` (`addresses.id`, `ON DELETE RESTRICT`) |
| `currency` | `String(3)` / `VARCHAR(3)` | `False` | `default="INR"`, `server_default=text("'INR'")` | `ck_checkout_quotes_currency_iso_upper` |
| `subtotal_minor` | `Integer` / `INTEGER` | `False` | — | `ck_checkout_quotes_subtotal_minor_non_negative` (`>= 0`) |
| `discount_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_checkout_quotes_discount_minor_non_negative` (`>= 0`) |
| `delivery_fee_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_checkout_quotes_delivery_fee_minor_non_negative` (`>= 0`) |
| `tax_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_checkout_quotes_tax_minor_non_negative` (`>= 0`) |
| `total_minor` | `Integer` / `INTEGER` | `False` | — | `ck_checkout_quotes_total_minor_non_negative` (`>= 0`) |
| `wallet_applied_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_checkout_quotes_wallet_applied_minor_non_negative` (`>= 0`) |
| `amount_due_minor` | `Integer` / `INTEGER` | `False` | — | `ck_checkout_quotes_amount_due_minor_non_negative` (`>= 0`) |
| `issues` | `JSONB` | `False` | `default=list`, `server_default=text("'[]'::jsonb")` | `ck_checkout_quotes_issues_array` (`jsonb_typeof(issues) = 'array'`) |
| `expires_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | — | Advisory quote expiry (default 10-minute TTL; implementation default) |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |

- **Constraints:**
  - `pk_checkout_quotes`: `PRIMARY KEY (id)`
  - `fk_checkout_quotes_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE`
  - `fk_checkout_quotes_address_id_addresses`: `FOREIGN KEY (address_id) REFERENCES addresses(id) ON DELETE RESTRICT`
  - `ck_checkout_quotes_currency_iso_upper`: `char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'`
  - `ck_checkout_quotes_subtotal_minor_non_negative`: `subtotal_minor >= 0`
  - `ck_checkout_quotes_discount_minor_non_negative`: `discount_minor >= 0`
  - `ck_checkout_quotes_delivery_fee_minor_non_negative`: `delivery_fee_minor >= 0`
  - `ck_checkout_quotes_tax_minor_non_negative`: `tax_minor >= 0`
  - `ck_checkout_quotes_total_minor_non_negative`: `total_minor >= 0`
  - `ck_checkout_quotes_wallet_applied_minor_non_negative`: `wallet_applied_minor >= 0`
  - `ck_checkout_quotes_amount_due_minor_non_negative`: `amount_due_minor >= 0`
  - `ck_checkout_quotes_issues_array`: `jsonb_typeof(issues) = 'array'`
- **Indexes:**
  - `ix_checkout_quotes_user_id_created_at` on `(user_id, created_at)`
  - `ix_checkout_quotes_expires_at` on `(expires_at)`
  - `ix_checkout_quotes_address_id` on `(address_id)`
- **Delete Behavior:**
  - Deleting a `users` row cascades to delete its `checkout_quotes` rows (`ON DELETE CASCADE`) and transitively its `checkout_quote_items` rows.
  - Deleting an `addresses` row referenced by `checkout_quotes` is blocked by `ON DELETE RESTRICT`.

### 7.2 `checkout_quote_items` (`backend/app/models/checkout_quote.py` → `CheckoutQuoteItem`)

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_checkout_quote_items` |
| `quote_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_checkout_quote_items_quote_id_checkout_quotes` (`checkout_quotes.id`, `ON DELETE CASCADE`) |
| `variant_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_checkout_quote_items_variant_id_product_variants` (`product_variants.id`, `ON DELETE RESTRICT`) |
| `name_snapshot` | `String(200)` / `VARCHAR(200)` | `False` | — | `ck_checkout_quote_items_name_snapshot_non_empty` |
| `quantity` | `Integer` / `INTEGER` | `False` | — | `ck_checkout_quote_items_quantity_positive` (`quantity >= 1`) |
| `unit_price_minor` | `Integer` / `INTEGER` | `False` | — | `ck_checkout_quote_items_unit_price_minor_non_negative` (`>= 0`) |
| `line_total_minor` | `Integer` / `INTEGER` | `False` | — | `ck_checkout_quote_items_line_total_minor_non_negative` (`>= 0`) |
| `currency` | `String(3)` / `VARCHAR(3)` | `False` | `default="INR"`, `server_default=text("'INR'")` | `ck_checkout_quote_items_currency_iso_upper` |

- **Constraints:**
  - `pk_checkout_quote_items`: `PRIMARY KEY (id)`
  - `fk_checkout_quote_items_quote_id_checkout_quotes`: `FOREIGN KEY (quote_id) REFERENCES checkout_quotes(id) ON DELETE CASCADE`
  - `fk_checkout_quote_items_variant_id_product_variants`: `FOREIGN KEY (variant_id) REFERENCES product_variants.id ON DELETE RESTRICT`
  - `uq_checkout_quote_items_quote_id_variant_id`: `UNIQUE (quote_id, variant_id)`
  - `ck_checkout_quote_items_name_snapshot_non_empty`: `name_snapshot ~ '\S'`
  - `ck_checkout_quote_items_quantity_positive`: `quantity >= 1`
  - `ck_checkout_quote_items_unit_price_minor_non_negative`: `unit_price_minor >= 0`
  - `ck_checkout_quote_items_line_total_minor_non_negative`: `line_total_minor >= 0`
  - `ck_checkout_quote_items_currency_iso_upper`: `char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'`
- **Indexes:**
  - `ix_checkout_quote_items_variant_id` on `(variant_id)`
- **Delete Behavior:**
  - Deleting a `checkout_quotes` row cascades to delete its `checkout_quote_items` rows (`ON DELETE CASCADE`).
  - Deleting a `product_variants` row referenced by `checkout_quote_items` is blocked by `ON DELETE RESTRICT`.

### 7.3 `orders` (`backend/app/models/order.py` → `Order`)

Customer order record with immutable purchase-time totals and address snapshot (`slot_snapshot` is intentionally omitted until delivery slots are designed).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_orders` |
| `order_number` | `String(64)` / `VARCHAR(64)` | `False` | — | `uq_orders_order_number`, `ck_orders_order_number_non_empty` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_orders_user_id_users` (`users.id`, `ON DELETE RESTRICT`) |
| `quote_id` | `Uuid(as_uuid=True)` / `UUID` | `True` | `None` | `fk_orders_quote_id_checkout_quotes` (`checkout_quotes.id`, `ON DELETE SET NULL`) |
| `status` | `String(32)` / `VARCHAR(32)` | `False` | `default="pending_payment"`, `server_default=text("'pending_payment'")` | `ck_orders_status_valid` |
| `payment_status` | `String(32)` / `VARCHAR(32)` | `False` | `default="pending"`, `server_default=text("'pending'")` | `ck_orders_payment_status_valid` |
| `payment_method` | `String(32)` / `VARCHAR(32)` | `False` | — | `ck_orders_payment_method_non_empty` |
| `currency` | `String(3)` / `VARCHAR(3)` | `False` | `default="INR"`, `server_default=text("'INR'")` | `ck_orders_currency_iso_upper` |
| `subtotal_minor` | `Integer` / `INTEGER` | `False` | — | `ck_orders_subtotal_minor_non_negative` |
| `discount_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_orders_discount_minor_non_negative` |
| `delivery_fee_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_orders_delivery_fee_minor_non_negative` |
| `tax_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_orders_tax_minor_non_negative` |
| `total_minor` | `Integer` / `INTEGER` | `False` | — | `ck_orders_total_minor_non_negative` |
| `wallet_applied_minor` | `Integer` / `INTEGER` | `False` | `default=0`, `server_default=text("0")` | `ck_orders_wallet_applied_minor_non_negative` |
| `amount_due_minor` | `Integer` / `INTEGER` | `False` | — | `ck_orders_amount_due_minor_non_negative` |
| `address_snapshot` | `JSONB` | `False` | — | `ck_orders_address_snapshot_object` (`jsonb_typeof(address_snapshot) = 'object'`) |
| `cancellation_reason` | `String(500)` / `VARCHAR(500)` | `True` | `None` | `ck_orders_cancellation_reason_non_empty` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_orders`: `PRIMARY KEY (id)`
  - `fk_orders_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT`
  - `fk_orders_quote_id_checkout_quotes`: `FOREIGN KEY (quote_id) REFERENCES checkout_quotes(id) ON DELETE SET NULL`
  - `uq_orders_order_number`: `UNIQUE (order_number)`
  - `ck_orders_order_number_non_empty`: `order_number ~ '\S'`
  - `ck_orders_status_valid`: `status IN ('pending_payment', 'confirmed', 'processing', 'packed', 'out_for_delivery', 'delivered', 'cancelled', 'failed')`
  - `ck_orders_payment_status_valid`: `payment_status IN ('pending', 'authorized', 'captured', 'failed', 'cod_pending', 'refunded', 'partially_refunded')`
  - `ck_orders_payment_method_non_empty`: `payment_method ~ '\S'`
  - `ck_orders_currency_iso_upper`: `char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'`
  - `ck_orders_subtotal_minor_non_negative`: `subtotal_minor >= 0`
  - `ck_orders_discount_minor_non_negative`: `discount_minor >= 0`
  - `ck_orders_delivery_fee_minor_non_negative`: `delivery_fee_minor >= 0`
  - `ck_orders_tax_minor_non_negative`: `tax_minor >= 0`
  - `ck_orders_total_minor_non_negative`: `total_minor >= 0`
  - `ck_orders_wallet_applied_minor_non_negative`: `wallet_applied_minor >= 0`
  - `ck_orders_amount_due_minor_non_negative`: `amount_due_minor >= 0`
  - `ck_orders_address_snapshot_object`: `jsonb_typeof(address_snapshot) = 'object'`
  - `ck_orders_cancellation_reason_non_empty`: `cancellation_reason IS NULL OR cancellation_reason ~ '\S'`
- **Indexes:**
  - `ix_orders_user_id_created_at_id` on `(user_id, created_at, id)`
  - `ix_orders_status_created_at_id` on `(status, created_at, id)`
  - `ix_orders_quote_id` on `(quote_id)`
- **Delete Behavior:**
  - Deleting a `users` row with any orders is blocked by `ON DELETE RESTRICT`.
  - Deleting a referenced `checkout_quotes` row sets `orders.quote_id = NULL` (`ON DELETE SET NULL`).
  - Deleting an `orders` row with `inventory_reservations` or `payment_attempts` is blocked by `ON DELETE RESTRICT` (`Order.reservations` and `Order.payment_attempts` use `passive_deletes="all"`).

### 7.4 `order_items` (`backend/app/models/order_item.py` → `OrderItem`)

Immutable purchase-time line item snapshots.

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_order_items` |
| `order_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_order_items_order_id_orders` (`orders.id`, `ON DELETE CASCADE`) |
| `variant_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_order_items_variant_id_product_variants` (`product_variants.id`, `ON DELETE RESTRICT`) |
| `name_snapshot` | `String(200)` / `VARCHAR(200)` | `False` | — | `ck_order_items_name_snapshot_non_empty` |
| `sku_snapshot` | `String(64)` / `VARCHAR(64)` | `False` | — | `ck_order_items_sku_snapshot_non_empty` |
| `unit_snapshot` | `String(120)` / `VARCHAR(120)` | `False` | — | `ck_order_items_unit_snapshot_non_empty` |
| `quantity` | `Integer` / `INTEGER` | `False` | — | `ck_order_items_quantity_positive` (`quantity >= 1`) |
| `unit_price_minor` | `Integer` / `INTEGER` | `False` | — | `ck_order_items_unit_price_minor_non_negative` (`>= 0`) |
| `line_total_minor` | `Integer` / `INTEGER` | `False` | — | `ck_order_items_line_total_minor_non_negative` (`>= 0`) |
| `currency` | `String(3)` / `VARCHAR(3)` | `False` | `default="INR"`, `server_default=text("'INR'")` | `ck_order_items_currency_iso_upper` |

- **Constraints:**
  - `pk_order_items`: `PRIMARY KEY (id)`
  - `fk_order_items_order_id_orders`: `FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE`
  - `fk_order_items_variant_id_product_variants`: `FOREIGN KEY (variant_id) REFERENCES product_variants(id) ON DELETE RESTRICT`
  - `ck_order_items_name_snapshot_non_empty`: `name_snapshot ~ '\S'`
  - `ck_order_items_sku_snapshot_non_empty`: `sku_snapshot ~ '\S'`
  - `ck_order_items_unit_snapshot_non_empty`: `unit_snapshot ~ '\S'`
  - `ck_order_items_quantity_positive`: `quantity >= 1`
  - `ck_order_items_unit_price_minor_non_negative`: `unit_price_minor >= 0`
  - `ck_order_items_line_total_minor_non_negative`: `line_total_minor >= 0`
  - `ck_order_items_currency_iso_upper`: `char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'`
- **Indexes:**
  - `ix_order_items_order_id` on `(order_id)`
  - `ix_order_items_variant_id` on `(variant_id)`
- **Delete Behavior:**
  - Deleting an `orders` row cascades to delete its `order_items` rows (`ON DELETE CASCADE`).
  - Deleting a `product_variants` row referenced by `order_items` is blocked by `ON DELETE RESTRICT`.

### 7.5 `order_status_events` (`backend/app/models/order_event.py` → `OrderStatusEvent`)

Append-only order state transition and audit timeline (no `updated_at`).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_order_status_events` |
| `order_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_order_status_events_order_id_orders` (`orders.id`, `ON DELETE CASCADE`) |
| `from_status` | `String(32)` / `VARCHAR(32)` | `True` | `None` | `ck_order_status_events_from_status_valid` |
| `to_status` | `String(32)` / `VARCHAR(32)` | `False` | — | `ck_order_status_events_to_status_valid` |
| `reason` | `String(500)` / `VARCHAR(500)` | `True` | `None` | `ck_order_status_events_reason_non_empty` |
| `actor_user_id` | `Uuid(as_uuid=True)` / `UUID` | `True` | `None` | `fk_order_status_events_actor_user_id_users` (`users.id`, `ON DELETE RESTRICT`) |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | Append-only event timestamp |

- **Constraints:**
  - `pk_order_status_events`: `PRIMARY KEY (id)`
  - `fk_order_status_events_order_id_orders`: `FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE`
  - `fk_order_status_events_actor_user_id_users`: `FOREIGN KEY (actor_user_id) REFERENCES users(id) ON DELETE RESTRICT`
  - `ck_order_status_events_from_status_valid`: `from_status IS NULL OR from_status IN ('pending_payment', 'confirmed', 'processing', 'packed', 'out_for_delivery', 'delivered', 'cancelled', 'failed')`
  - `ck_order_status_events_to_status_valid`: `to_status IN ('pending_payment', 'confirmed', 'processing', 'packed', 'out_for_delivery', 'delivered', 'cancelled', 'failed')`
  - `ck_order_status_events_reason_non_empty`: `reason IS NULL OR reason ~ '\S'`
- **Indexes:**
  - `ix_order_status_events_order_id_created_at_id` on `(order_id, created_at, id)`
  - `ix_order_status_events_actor_user_id` on `(actor_user_id)`
- **Delete Behavior:**
  - Deleting an `orders` row cascades to delete its `order_status_events` rows (`ON DELETE CASCADE`).
  - Deleting a `users` row referenced as `actor_user_id` is blocked by `ON DELETE RESTRICT`.

### 7.6 `inventory_reservations` (`backend/app/models/inventory_reservation.py` → `InventoryReservation`)

Order-bound stock reservation holds with partial uniqueness enforcing at most one `'active'` hold per `(order_id, variant_id)` while preserving historical `'captured'`, `'released'`, or `'expired'` records.

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_inventory_reservations` |
| `order_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_inventory_reservations_order_id_orders` (`orders.id`, `ON DELETE RESTRICT`) |
| `variant_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_inventory_reservations_variant_id_product_variants` (`product_variants.id`, `ON DELETE RESTRICT`) |
| `quantity` | `Integer` / `INTEGER` | `False` | — | `ck_inventory_reservations_quantity_positive` (`quantity >= 1`) |
| `status` | `String(16)` / `VARCHAR(16)` | `False` | `default="active"`, `server_default=text("'active'")` | `ck_inventory_reservations_status_valid` |
| `expires_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | — | Reservation expiry timestamp (default 15-minute TTL; implementation default) |
| `resolved_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `True` | `None` | Set when transitioning out of `'active'` |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_inventory_reservations`: `PRIMARY KEY (id)`
  - `fk_inventory_reservations_order_id_orders`: `FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE RESTRICT`
  - `fk_inventory_reservations_variant_id_product_variants`: `FOREIGN KEY (variant_id) REFERENCES product_variants(id) ON DELETE RESTRICT`
  - `ck_inventory_reservations_quantity_positive`: `quantity >= 1`
  - `ck_inventory_reservations_status_valid`: `status IN ('active', 'captured', 'released', 'expired')`
- **Indexes:**
  - `uq_inventory_reservations_order_variant`: Partial unique index `UNIQUE (order_id, variant_id) WHERE status = 'active'`
  - `ix_inventory_reservations_status_expires_at` on `(status, expires_at)`
  - `ix_inventory_reservations_variant_id` on `(variant_id)`
- **Delete Behavior:**
  - Deleting a referenced `orders` or `product_variants` row is blocked by `ON DELETE RESTRICT`.

### 7.7 `payment_attempts` (`backend/app/models/payment.py` → `PaymentAttempt`)

Provider-neutral payment attempt linked to an order.

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_payment_attempts` |
| `order_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_payment_attempts_order_id_orders` (`orders.id`, `ON DELETE RESTRICT`) |
| `provider` | `String(64)` / `VARCHAR(64)` | `True` | `None` | `ck_payment_attempts_provider_non_empty` |
| `provider_order_id` | `String(128)` / `VARCHAR(128)` | `True` | `None` | `ck_payment_attempts_provider_order_id_non_empty` |
| `payment_method` | `String(32)` / `VARCHAR(32)` | `False` | — | `ck_payment_attempts_payment_method_non_empty` |
| `amount_minor` | `Integer` / `INTEGER` | `False` | — | `ck_payment_attempts_amount_minor_non_negative` (`>= 0`) |
| `currency` | `String(3)` / `VARCHAR(3)` | `False` | `default="INR"`, `server_default=text("'INR'")` | `ck_payment_attempts_currency_iso_upper` |
| `status` | `String(32)` / `VARCHAR(32)` | `False` | `default="pending"`, `server_default=text("'pending'")` | `ck_payment_attempts_status_valid` |
| `payment_action` | `JSONB` | `True` | `None` | Optional provider action / capture audit metadata JSONB |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |
| `updated_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()`, `onupdate=lambda: datetime.now(UTC)` | — |

- **Constraints:**
  - `pk_payment_attempts`: `PRIMARY KEY (id)`
  - `fk_payment_attempts_order_id_orders`: `FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE RESTRICT`
  - `ck_payment_attempts_provider_non_empty`: `provider IS NULL OR provider ~ '\S'`
  - `ck_payment_attempts_provider_order_id_non_empty`: `provider_order_id IS NULL OR provider_order_id ~ '\S'`
  - `ck_payment_attempts_payment_method_non_empty`: `payment_method ~ '\S'`
  - `ck_payment_attempts_amount_minor_non_negative`: `amount_minor >= 0`
  - `ck_payment_attempts_currency_iso_upper`: `char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'`
  - `ck_payment_attempts_status_valid`: `status IN ('pending', 'authorized', 'captured', 'failed', 'cod_pending', 'refunded', 'partially_refunded')`
- **Indexes:**
  - `uq_payment_attempts_provider_provider_order_id`: Partial unique index `UNIQUE (provider, provider_order_id) WHERE provider IS NOT NULL AND provider_order_id IS NOT NULL` (permits multiple COD or uninitiated rows with `NULL` provider fields)
  - `ix_payment_attempts_order_id_created_at` on `(order_id, created_at)`
  - `ix_payment_attempts_status_created_at` on `(status, created_at)`
- **Delete Behavior:**
  - Deleting a referenced `orders` row is blocked by `ON DELETE RESTRICT`.

### 7.8 `payment_events` (`backend/app/models/payment_event.py` → `PaymentEvent`)

Append-only provider-neutral webhook/callback event log with unique deduplication key `(provider, provider_event_id)` (no `updated_at`).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_payment_events` |
| `payment_attempt_id` | `Uuid(as_uuid=True)` / `UUID` | `True` | `None` | `fk_payment_events_payment_attempt_id_payment_attempts` (`payment_attempts.id`, `ON DELETE SET NULL`) |
| `provider` | `String(64)` / `VARCHAR(64)` | `False` | — | `ck_payment_events_provider_non_empty` |
| `provider_event_id` | `String(128)` / `VARCHAR(128)` | `False` | — | `ck_payment_events_provider_event_id_non_empty` |
| `event_type` | `String(64)` / `VARCHAR(64)` | `False` | — | `ck_payment_events_event_type_non_empty` |
| `payload` | `JSONB` | `False` | — | Raw event payload |
| `processed_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `True` | `None` | Null until processed |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | Append-only receipt timestamp |

- **Constraints:**
  - `pk_payment_events`: `PRIMARY KEY (id)`
  - `fk_payment_events_payment_attempt_id_payment_attempts`: `FOREIGN KEY (payment_attempt_id) REFERENCES payment_attempts(id) ON DELETE SET NULL`
  - `uq_payment_events_provider_provider_event_id`: `UNIQUE (provider, provider_event_id)`
  - `ck_payment_events_provider_non_empty`: `provider ~ '\S'`
  - `ck_payment_events_provider_event_id_non_empty`: `provider_event_id ~ '\S'`
  - `ck_payment_events_event_type_non_empty`: `event_type ~ '\S'`
- **Indexes:**
  - `ix_payment_events_payment_attempt_id` on `(payment_attempt_id)`
  - `ix_payment_events_processed_at` on `(processed_at)`
- **Delete Behavior:**
  - Deleting a referenced `payment_attempts` row sets `payment_events.payment_attempt_id = NULL` (`ON DELETE SET NULL`), preserving the deduplication and raw event log.

### 7.9 `idempotency_records` (`backend/app/models/idempotency.py` → `IdempotencyRecord`)

User-scoped request replay and payload conflict store (no `updated_at`).

| Column | ORM / SQL Type | Nullable | Default / Server Default | Notes / Constraints |
|---|---|---|---|---|
| `id` | `Uuid(as_uuid=True)` / `UUID` | `False` | `default=uuid.uuid4` | `pk_idempotency_records` |
| `user_id` | `Uuid(as_uuid=True)` / `UUID` | `False` | — | `fk_idempotency_records_user_id_users` (`users.id`, `ON DELETE CASCADE`) |
| `scope` | `String(64)` / `VARCHAR(64)` | `False` | — | `ck_idempotency_records_scope_non_empty` |
| `idempotency_key` | `String(128)` / `VARCHAR(128)` | `False` | — | `ck_idempotency_records_idempotency_key_non_empty` |
| `request_hash` | `String(128)` / `VARCHAR(128)` | `False` | — | `ck_idempotency_records_request_hash_non_empty` |
| `response_status` | `Integer` / `INTEGER` | `False` | — | `ck_idempotency_records_response_status_valid` (`100 <= response_status <= 599`) |
| `response_body` | `JSONB` | `False` | — | Stored JSON response payload |
| `expires_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | — | Expiry timestamp (default 24-hour TTL; implementation default) |
| `created_at` | `DateTime(timezone=True)` / `TIMESTAMPTZ` | `False` | `server_default=func.now()` | — |

- **Constraints:**
  - `pk_idempotency_records`: `PRIMARY KEY (id)`
  - `fk_idempotency_records_user_id_users`: `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE`
  - `uq_idempotency_records_user_id_scope_idempotency_key`: `UNIQUE (user_id, scope, idempotency_key)`
  - `ck_idempotency_records_scope_non_empty`: `scope ~ '\S'`
  - `ck_idempotency_records_idempotency_key_non_empty`: `idempotency_key ~ '\S'`
  - `ck_idempotency_records_request_hash_non_empty`: `request_hash ~ '\S'`
  - `ck_idempotency_records_response_status_valid`: `response_status >= 100 AND response_status <= 599`
- **Indexes:**
  - `ix_idempotency_records_expires_at` on `(expires_at)`
- **Delete Behavior:**
  - Deleting a `users` row cascades to delete its `idempotency_records` rows (`ON DELETE CASCADE`).

### 7.10 S5 Domain State Machines, Reservation Lifecycle & Concurrency Rules

- **Configurable TTL Implementation Defaults (`backend/app/core/config.py`):**
  - `inventory_reservation_ttl_minutes = 15` (15-minute reservation TTL) and `checkout_quote_ttl_minutes = 10` (10-minute quote TTL), plus `idempotency_ttl_hours = 24`, are **implementation defaults (configurable in `backend/app/core/config.py`), not final business policy**.
  - Checkout quotes (`checkout_quotes`) are advisory only and expire after `checkout_quote_ttl_minutes` without modifying `inventory_balances` or creating `inventory_reservations`.
- **Order State Machine (`backend/app/services/orders.py`):**
  - Allowed `orders.status` values: `pending_payment`, `confirmed`, `processing`, `packed`, `out_for_delivery`, `delivered`, `cancelled`, `failed`.
  - Allowed transitions:
    - `pending_payment` → `confirmed` | `cancelled` | `failed`
    - `confirmed` → `processing` | `packed` | `cancelled`
    - `processing` → `packed` | `cancelled`
    - `packed` → `out_for_delivery`
    - `out_for_delivery` → `delivered`
    - `delivered`, `cancelled`, `failed` → terminal (`∅`)
  - Illegal state transitions raise `InvalidStateTransitionError` (`409` semantics). Every order transition appends an `order_status_events` row recording `from_status`, `to_status`, normalized `reason`, and `actor_user_id`.
- **Cancellation Cutoff:**
  - Cancellation is allowed **only before `packed`** (`pending_payment`, `confirmed`, `processing`) and requires a non-empty, non-whitespace `reason` (persisted on both `orders.cancellation_reason` and `order_status_events.reason`).
  - Cancelling an order with `'active'` reservations releases `inventory_balances.reserved` via `InventoryMovement(movement_type='release')`. Cancelling a paid order in `confirmed`/`processing` with `'captured'` reservations restocks `inventory_balances.on_hand` via `InventoryMovement(movement_type='restock')`. Because `orders` is locked `FOR UPDATE` and `'cancelled'` is terminal, repeated cancel attempts fail with `InvalidStateTransitionError` and never double-restock.
- **Payment State Machine & COD Capture Policy (`backend/app/services/payments.py`):**
  - Allowed `payment_status` values: `pending`, `authorized`, `captured`, `failed`, `cod_pending`, `refunded`, `partially_refunded`.
  - Allowed transitions:
    - `pending` → `authorized` | `captured` | `failed`
    - `authorized` → `captured` | `failed`
    - `cod_pending` → `captured` | `failed`
    - `captured` → `refunded` | `partially_refunded`
    - `partially_refunded` → `refunded` | `partially_refunded`
    - `failed`, `refunded` → terminal (`∅`)
  - **COD capture policy:** COD orders start with `orders.status = 'confirmed'` and `orders.payment_status = 'cod_pending'` (plus an initial `payment_attempts` row with `status = 'cod_pending'`). Transitioning COD to `'captured'` is permitted **only** via an authorized active admin action (`capture_cod_payment`) requiring a non-empty `reason` and recording `actor_user_id`, UTC timestamp, and `reason` in both `payment_attempts.payment_action` and `order_status_events`.
- **Idempotent Reservation Lifecycle & Global Lock Order:**
  - **Global lock order (mandatory across all S5 services):** `Order` (ascending `id`) → `PaymentAttempt` (ascending `id`) → `InventoryReservation` (ascending `(order_id, variant_id, id)`) → `InventoryBalance` (ascending `variant_id`). During `create_order_from_cart`, the user's `Cart` row is locked `FOR UPDATE` before creating the `Order` and locking `InventoryBalance` rows in ascending `variant_id` order.
  - `capture_order_reservations`, `release_order_reservations`, and `expire_stale_reservations` are **idempotent**: repeated calls on already-resolved rows produce no duplicate stock updates or `inventory_movements` entries.
  - Calling `capture_order_reservations` when any reservation is already `'expired'` (or when `enforce_expiry=True` and `expires_at <= now`) raises `ReservationExpiredError` and **never** deducts `on_hand` — an expired reservation cannot be captured by a late payment event.
  - `expire_stale_reservations` targets only `orders.status = 'pending_payment'` holds past `expires_at` (leaving `confirmed` COD orders' `'active'` reservations intact past the 15-minute implementation default so `capture_cod_payment` succeeds at fulfillment with `enforce_expiry=False`, while still rejecting `'expired'` reservations). Expiring a `pending_payment` hold transitions the order and any non-terminal `payment_attempts` (`pending`, `authorized`) to `'failed'` and decrements `inventory_balances.reserved` with an `inventory_movements(movement_type='expire')` row.
  - Every reservation release, expire, capture, or cancel-restock updates `inventory_balances` and appends an `inventory_movements` row in the same database transaction using ascending `variant_id` `FOR UPDATE` locking.
- **Idempotency Replay / 409 Semantics (`backend/app/services/checkout.py`):**
  - Requests keyed by `(user_id, scope, idempotency_key)` compute a canonical SHA-256 `request_hash`.
  - If an unexpired `idempotency_records` row exists with a matching `request_hash`, the stored `(response_status, response_body)` is replayed (`replayed=True`) without re-executing the mutation.
  - If an unexpired row exists with a different `request_hash`, `IdempotencyConflictError` (`409` semantics) is raised.
  - Concurrent first-time requests execute inside a savepoint (`begin_nested()`); on `IntegrityError`, the savepoint rolls back and the existing `idempotency_records` row is inspected for replay vs. `409` conflict (re-raising unrelated `IntegrityError`s when no `idempotency_records` row exists).
- **Webhook Deduplication (`payment_events`):**
  - `process_payment_webhook` inserts into `payment_events` inside a savepoint (`begin_nested()`); duplicate `(provider, provider_event_id)` deliveries hit `uq_payment_events_provider_provider_event_id`, roll back the savepoint, and return the existing `PaymentEvent` with `deduplicated=True, applied=False` without re-applying order or inventory state transitions.

---

## 8. Public vs. Private Field Mapping, Session Transport & Security

### 8.1 S2 Catalogue DTO Mapping (`frontend/src/lib/api/types.ts`)

| Public DTO / Field | Database Source | Visibility / Transformation Notes |
|---|---|---|
| `CatalogueCategory.id` | `categories.id` | UUID serialized as string |
| `CatalogueCategory.name` | `categories.name` | Public |
| `CatalogueCategory.slug` | `categories.slug` | Public |
| `CatalogueCategory.parent_id` | `categories.parent_id` | Optional nullable UUID string |
| `CatalogueProduct.id` | `products.id` | UUID serialized as string |
| `CatalogueProduct.slug` | `products.slug` | Public |
| `CatalogueProduct.name` | `products.name` | Public |
| `CatalogueProduct.description` | `products.description` | Public |
| `CatalogueProduct.category` | `products.category` (`categories`) | Embedded `CatalogueCategory` |
| `CatalogueProduct.images[]` | `product_media` (`url` → `url`, `alt_text` → `alt`) | Filtered by `media_type == 'image'`, ordered by `is_primary DESC, sort_order ASC, created_at ASC, id ASC` |
| `CatalogueProduct.media_video_url` | `products.media_video_url` | Optional nullable video URL; note `product_media` also supports `media_type = 'video'` for future gallery video media |
| `CatalogueProduct.variants[]` | `product_variants` | Ordered by `sort_order ASC, id ASC` (active variants for storefront) |
| `CatalogueProductVariant.id` | `product_variants.id` | UUID serialized as string |
| `CatalogueProductVariant.sku` | `product_variants.sku` | Optional in DTO; `NOT NULL` and unique in DB |
| `CatalogueProductVariant.label` | `product_variants.label` | Public |
| `CatalogueProductVariant.unit` | `product_variants.unit` | Public |
| `CatalogueProductVariant.price` | `product_variants.price_minor`, `currency` | Mapped to `Money { amount_minor, currency }` |
| `CatalogueProductVariant.available` | Derived (`product_variants.is_active` + `inventory_balances`) | S2 stores sellable `is_active`; S4 adds `inventory_balances` (`on_hand - reserved > 0`) |

**Private / internal S2 columns (never returned directly in public storefront DTOs):**
- `categories.sort_order`, `categories.is_active`, `categories.created_at`, `categories.updated_at`
- `products.status`, `products.is_featured`, `products.created_at`, `products.updated_at`
- `product_variants.is_active` (mapped/combined into `available`), `product_variants.sort_order`, `product_variants.created_at`, `product_variants.updated_at`
- `product_media.media_type`, `product_media.is_primary`, `product_media.sort_order`, `product_media.created_at`

### 8.2 S3 Identity & Deletion DTO Mapping (`frontend/src/lib/api/auth.ts`)

| Public DTO / Field | Database Source | Visibility / Transformation Notes |
|---|---|---|
| `AuthCustomer.id` | `users.id` | UUID serialized as string |
| `AuthCustomer.name` | `users.name` | Public to authenticated owner |
| `AuthCustomer.email` | `users.email` | Optional nullable string |
| `AuthCustomer.phone` | `users.phone` | Public to authenticated owner |
| `AuthCustomer.created_at` | `users.created_at` | ISO-8601 UTC timestamp string |
| `DeletionRequestResponse.request_id` | `deletion_requests.id` | UUID serialized as string (`id` → `request_id`) |
| `DeletionRequestResponse.status` | `deletion_requests.status` | Lifecycle status (`'pending'`, `'approved'`, `'completed'`, `'rejected'`) |
| `DeletionRequestResponse.submitted_at` | `deletion_requests.submitted_at` | ISO-8601 UTC timestamp string |

**Credential redaction & private S3 columns (NEVER returned in any API response):**
- `users.password_hash` (adaptive password hash such as Argon2id) and `user_sessions.token_hash` (nor raw opaque session tokens) must **never** appear in API responses, logs, or error payloads.
- Internal/privileged S3 columns (`users.role`, `users.status`, `users.phone_verified_at`, `users.email_verified_at`, `users.updated_at`, `user_sessions.*`, `deletion_requests.user_id`, `deletion_requests.resolved_at`) are never exposed directly in `AuthCustomer` or `DeletionRequestResponse`.
- Profile updates (`PATCH /me`) must reject or ignore privileged fields such as `role` and `status`.

### 8.3 Cookie-Based Session Transport, CORS & CSRF Coordination

- **Cookie-based session transport:** Browser sessions use `HttpOnly`, `Secure`, `SameSite=Lax` cookies backed by `user_sessions`. PostgreSQL persists only `token_hash` (never raw opaque session tokens) alongside `expires_at` and `revoked_at`.
- **Frontend/CORS/CSRF coordination requirement:** `frontend/src/lib/api/client.ts` currently calls `fetch(url, ...)` without `credentials: 'include'`. Before cookie-based auth endpoints (`POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /me`, `PATCH /me`, `POST /me/deletion-requests`) are integrated, the frontend client must add `credentials: 'include'` in coordination with backend CORS configuration using an explicit origin allowlist (never wildcard `*` when `allow_credentials=True`) and CSRF defense on state-changing requests.

---

## 9. Deferred Domains & Unresolved Decisions

1. **Explicitly deferred domains not created in S5:** `refunds`, `delivery_zones`, `delivery_slots`, `slot_snapshot` (omitted from `orders` and `checkout_quotes`), `coupons`, `wallet`, `referrals`, `audit_events`, `otp_challenges`, standalone `payments` table (superseded by provider-neutral `payment_attempts` and `payment_events`), provider-specific payment adapters/credentials/webhook SDKs, tax/GST slabs, guest carts (guest-cart tokens), and backend FastAPI routes/Pydantic schemas remain intentionally excluded until their respective phases are approved.
2. **Phone/email verification & account deletion lifecycle:** Verification challenge flows (`otp_challenges`) and retention/anonymization steps after `deletion_requests` approval (`pending` → `approved` → `completed` / `rejected`) remain deferred pending product/legal approval.
3. **Admin flat payload vs. normalized variants (`AdminProductPayload`):** `frontend/src/lib/api/catalogue.ts` defines a flat single-unit admin payload (`unit`, `price_minor`), whereas the database and public DTO (`CatalogueProduct.variants[]`) are normalized multi-variant. S2 preserves the normalized schema; API/admin mapping or coordinated frontend update remains pending.
4. **`compare_at_price_minor`:** Omitted from S2 (`product_variants`) because it is absent from `frontend/src/lib/api/types.ts` (`CatalogueProductVariant`) and `AdminProductPayload` (present only in demo-only `frontend/src/types/index.ts`). Revisit only if approved in the shared API contract.
5. **Delivery zones, delivery slots, refunds, coupons, wallet & guest carts (S6+):** `delivery_zones`, `delivery_slots`, `slot_snapshot`, `refunds`, tax/GST slabs, `coupons`, `wallet`, and guest-cart token flows remain deferred beyond S5 (`0005_checkout_orders_payments_schema`).
6. **Payment gateway selection & business policy TTLs:** Provider selection/credentials/webhook signature verification remain deferred to the payment integration milestone. The 15-minute `inventory_reservation_ttl_minutes` and 10-minute `checkout_quote_ttl_minutes` defaults in `backend/app/core/config.py` are **implementation defaults, not final business policy**, and remain configurable pending business sign-off.
7. **Category hierarchy depth & ancestor visibility rules:** DB enforces non-self-parenting (`parent_id IS NULL OR parent_id <> id`) and allows arbitrary nesting. Multi-hop cycle detection, maximum category depth (if any), and whether an inactive ancestor category hides descendant categories/products are deferred to the future service/query layer.
8. **Currency, tax/GST, and rounding rules:** `INR` is the default ISO-4217 currency; multi-currency support, GST slabs, and rounding policies remain pending business confirmation.
9. **Media hosting & YouTube allowlisting:** Storage provider (bundled assets vs. Cloudflare R2 or another object store) and YouTube URL/ID allowlisting/sanitization rules remain pending.
10. **Database roles, hosting, backups, and RPO/RTO (S7):** Runtime least-privilege DB role vs. isolated migrator role grants (`annapurna_app` local scripts added in `infra/`), production PostgreSQL hosting, off-host backup retention, and RPO/RTO targets remain pending `F40`/`F41` infrastructure decisions.

---

## 10. Addendum — Migrations `0006` through `0010` (`main` @ `2d4626e`)

Subsequent milestones extended the linear Alembic chain from `0005_checkout_orders_payments_schema` to **`0010_order_slot_snapshot`** (**32 total PostgreSQL tables**):

| Revision | `down_revision` | Migration File | Schema Changes & Tables Added |
|---|---|---|---|
| `0006_engagement_ops_schema` | `0005_checkout_orders_payments_schema` | `20261207_0006_engagement_ops_schema.py` | Creates **9 tables**: `reviews`, `wallets`, `wallet_transactions`, `referral_codes`, `referrals`, `coupons`, `notifications`, `audit_events`, `contact_requests` (note: HTTP endpoints exist for `audit_events` & `notifications` only; review/wallet/referral/coupon/contact routes remain unimplemented/`0` B) |
| `0007_serviceability` | `0006_engagement_ops_schema` | `20261210_0007_serviceability.py` | Creates **1 table**: `serviceable_pincodes` (`pincode` `^[0-9]{6}$` unique, `city`, `state`, `is_active`, `min_order_minor >= 0`, `delivery_fee_minor >= 0`, `notes`) |
| `0008_delivery_slots` | `0007_serviceability` | `20261210_0008_delivery_slots.py` | Creates **1 table**: `delivery_slots` (`slot_date`, `label ~ '\S'`, `start_time < end_time`, `cutoff_time`, `capacity >= 0`, `reserved_count >= 0`, `reserved_count <= capacity`, `is_active`, `notes`) |
| `0009_checkout_quote_slot` | `0008_delivery_slots` | `20261211_0009_checkout_quote_slot.py` | Alters `checkout_quotes`: adds `slot_id` (`FK -> delivery_slots.id`, `ON DELETE RESTRICT`), `slot_snapshot` (`JSONB`), and `ix_checkout_quotes_slot_id` |
| `0010_order_slot_snapshot` | `0009_checkout_quote_slot` | `20261211_0010_order_slot_snapshot.py` | Alters `orders`: adds `slot_id` (`FK -> delivery_slots.id`, `ON DELETE RESTRICT`), `slot_snapshot` (`JSONB`), and `ix_orders_slot_id` |

### Verified Runtime & Client Transport Notes Superseding Earlier S1–S5 Notes
- **Session transport & CORS/CSRF:** `frontend/src/lib/api/client.ts` now sends `credentials: 'include'`, `backend/app/main.py` enforces CSRF Origin checks on unsafe HTTP methods, and `backend/app/core/config.py` validates production CORS/secret/DB URL invariants fail-closed.
- **Password hashing in runtime code:** `backend/app/core/security.py` uses stdlib `PBKDF2-HMAC-SHA256` (`600,000` iterations, 16-byte random salt) rather than Argon2id.
- **Delivery slot & PIN serviceability status:** `delivery_slots`, `serviceable_pincodes`, `checkout_quotes.slot_snapshot`, and `orders.slot_snapshot` are now implemented in DB, backend services, and checkout/admin UIs.
- **Address deletion constraint note:** `checkout_quotes.address_id` retains `ON DELETE RESTRICT`; attempting `DELETE /api/v1/addresses/{id}` on an address referenced by a historical quote raises SQLAlchemy `IntegrityError`, handled globally as HTTP `409 Conflict`.
