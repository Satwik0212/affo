# Annapurna Farm Fresh & Organics — Database Reference (S2 Catalogue, S3 Identity & S4 Cart/Inventory)

**Scope:** S2 PostgreSQL and SQLAlchemy Catalogue Persistence Foundation (`categories`, `products`, `product_variants`, `product_media`), S3 Identity & Customer Persistence Foundation (`users`, `addresses`, `user_sessions`, `deletion_requests`), and S4 Cart & Inventory Persistence Foundation (`carts`, `cart_items`, `inventory_balances`, `inventory_movements`).

**Status:** Reflects delivered S2 ORM models and Alembic migration `0002_catalogue_schema`, S3 ORM models and Alembic migration `0003_identity_schema`, and S4 ORM models and Alembic migration `0004_cart_inventory_schema`. Deferred domains (`inventory_reservations`, `checkout_quotes`, `checkout_quote_items`, `delivery_zones`, `delivery_slots`, `orders`, `payments`, `wallet`, `referrals`, `audit_events`, `otp_challenges`, tax, coupons, guest carts / guest-cart tokens, and backend API routes) are intentionally excluded and not yet created.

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

- **S2 Upgrade (`0001_baseline` → `0002_catalogue_schema`):** Creates tables in dependency order (`categories` → `products` → `product_variants` → `product_media`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, `ix_*`, and partial unique index `uq_product_media_primary_per_product`.
- **S2 Downgrade (`0002_catalogue_schema` → `0001_baseline`):** Drops indexes and tables in strict reverse dependency order (`product_media` → `product_variants` → `products` → `categories`).
- **S3 Upgrade (`0002_catalogue_schema` → `0003_identity_schema`):** Creates tables in dependency order (`users` → `addresses` → `user_sessions` → `deletion_requests`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, `ix_*`, and partial/functional unique indexes (`uq_users_email_lower`, `uq_addresses_default_per_user`, `uq_deletion_requests_pending_per_user`).
- **S3 Downgrade (`0003_identity_schema` → `0002_catalogue_schema`):** Drops explicit indexes (`uq_deletion_requests_pending_per_user`, `ix_user_sessions_user_id_expires_at`, `uq_addresses_default_per_user`, `ix_addresses_user_id`, `ix_users_role_status`, `uq_users_email_lower`) and tables in strict reverse dependency order (`deletion_requests` → `user_sessions` → `addresses` → `users`), leaving S2 catalogue tables intact.
- **S4 Upgrade (`0003_identity_schema` → `0004_cart_inventory_schema`):** Creates tables in dependency order (`carts` → `cart_items` → `inventory_balances` → `inventory_movements`) with explicit `pk_*`, `fk_*`, `uq_*`, `ck_*`, and `ix_*` (`ix_cart_items_variant_id`, `ix_inventory_movements_variant_id_created_at_id`, `ix_inventory_movements_reference_type_reference_id`).
- **S4 Downgrade (`0004_cart_inventory_schema` → `0003_identity_schema`):** Drops explicit indexes and tables in strict reverse dependency order (`inventory_movements` → `inventory_balances` → `cart_items` → `carts`), leaving S2 catalogue and S3 identity tables intact.
- **Single-head invariant:** `alembic heads` reports only `0004_cart_inventory_schema (head)`.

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

## 7. Public vs. Private Field Mapping, Session Transport & Security

### 7.1 S2 Catalogue DTO Mapping (`frontend/src/lib/api/types.ts`)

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

### 7.2 S3 Identity & Deletion DTO Mapping (`frontend/src/lib/api/auth.ts`)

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

### 7.3 Cookie-Based Session Transport, CORS & CSRF Coordination

- **Cookie-based session transport:** Browser sessions use `HttpOnly`, `Secure`, `SameSite=Lax` cookies backed by `user_sessions`. PostgreSQL persists only `token_hash` (never raw opaque session tokens) alongside `expires_at` and `revoked_at`.
- **Frontend/CORS/CSRF coordination requirement:** `frontend/src/lib/api/client.ts` currently calls `fetch(url, ...)` without `credentials: 'include'`. Before cookie-based auth endpoints (`POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /me`, `PATCH /me`, `POST /me/deletion-requests`) are integrated, the frontend client must add `credentials: 'include'` in coordination with backend CORS configuration using an explicit origin allowlist (never wildcard `*` when `allow_credentials=True`) and CSRF defense on state-changing requests.

---

## 8. Deferred Domains & Unresolved Decisions

1. **Explicitly deferred domains not created in S4:** `inventory_reservations`, `checkout_quotes`, `checkout_quote_items`, `delivery_zones`, `delivery_slots`, `orders`, `payments`, `wallet`, `referrals`, `audit_events`, `otp_challenges`, tax, coupons, guest carts (guest-cart tokens), and backend API routes/Pydantic schemas are intentionally excluded from `0004_cart_inventory_schema` and remain uncreated until their respective phases are approved.
2. **Phone/email verification & account deletion lifecycle:** Verification challenge flows (`otp_challenges`) and retention/anonymization steps after `deletion_requests` approval (`pending` → `approved` → `completed` / `rejected`) remain deferred pending product/legal approval.
3. **Admin flat payload vs. normalized variants (`AdminProductPayload`):** `frontend/src/lib/api/catalogue.ts` defines a flat single-unit admin payload (`unit`, `price_minor`), whereas the database and public DTO (`CatalogueProduct.variants[]`) are normalized multi-variant. S2 preserves the normalized schema; API/admin mapping or coordinated frontend update remains pending.
4. **`compare_at_price_minor`:** Omitted from S2 (`product_variants`) because it is absent from `frontend/src/lib/api/types.ts` (`CatalogueProductVariant`) and `AdminProductPayload` (present only in demo-only `frontend/src/types/index.ts`). Revisit only if approved in the shared API contract.
5. **Reservations, checkout quotes, delivery zones/slots, tax, coupons & guest carts (S5+):** Timed `inventory_reservations`, `checkout_quotes`, `checkout_quote_items`, `delivery_zones`, `delivery_slots`, tax/GST slabs, coupons, and guest-cart token flows are deferred beyond S4 (`0004_cart_inventory_schema`).
6. **Category hierarchy depth & ancestor visibility rules:** DB enforces non-self-parenting (`parent_id IS NULL OR parent_id <> id`) and allows arbitrary nesting. Multi-hop cycle detection, maximum category depth (if any), and whether an inactive ancestor category hides descendant categories/products are deferred to the future service/query layer.
7. **Currency, tax/GST, and rounding rules:** `INR` is the default ISO-4217 currency; multi-currency support, GST slabs, and rounding policies remain pending business confirmation.
8. **Media hosting & YouTube allowlisting:** Storage provider (bundled assets vs. Cloudflare R2 or another object store) and YouTube URL/ID allowlisting/sanitization rules remain pending.
9. **Database roles, hosting, backups, and RPO/RTO (S7):** Runtime least-privilege DB role vs. isolated migrator role grants, production PostgreSQL hosting, backup retention, and RPO/RTO targets remain pending S7 / infrastructure decisions.
