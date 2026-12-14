# Annapurna Farm Fresh & Organics (`affo`) — Current Feature Status Audit

> **SUPERSEDED HISTORICAL SNAPSHOT (`ef913ab`, `2026-12-08`):** Preserved as an historical point-in-time audit prior to PRs `#38`–`#91` and Alembic `0007`–`0010`.
> **For the current verified status at `main` @ `2d4626e`**, see [COMPLETE_PROJECT_AUDIT_REPORT.md](COMPLETE_PROJECT_AUDIT_REPORT.md), [PROJECT_COMPLETION_TRACKER.md](PROJECT_COMPLETION_TRACKER.md), and [PRODUCTION_LAUNCH_CHECKLIST.md](PRODUCTION_LAUNCH_CHECKLIST.md).

## 1. Title and Audit Metadata

- **Document:** `docs/Current Feature Status.md` (uncommitted documentation-only audit)
- **Repository:** `d:\annapurna` (`Satwik0212/affo`)
- **Active Branch:** `main` (`## main...origin/main`, GitHub branch protection: `protected=False`)
- **Verified HEAD Commit SHA:** `ef913ab` (`Merge pull request #35 from Satwik0212/feat/backend-security-operations`)
- **Merged Pull Requests Verified in Git History:** `#1`–`#37` (`#1` `6f34108` through `#35` `ef913ab` merged on top of `#37` `c1f76cc`)
- **Alembic Migration Head:** `0006_engagement_ops_schema` (`backend/migrations/versions/20261207_0006_engagement_ops_schema.py`, linear chain `0001` -> `0006`)
- **Audit Date:** `2026-12-08` (`2026-12-08 16:46 IST`)
- **Feature Source Document:** `docs/features_implementation.md`
- **Confirmed Feature Count:** **`42` features (`F01`–`F42`)** — explicitly confirming `42` (NOT `40`; any prior or informal references to "40 features" are incorrect, as `docs/features_implementation.md` specifies `F01`–`F42` across Groups A–G)
- **Audit Integrity Mode:** Direct codebase inspection across `frontend/**`, `backend/**`, `infra/**`, `.github/**`, migrations, and tests (`333` non-cache repository files, including `54` zero-byte files in `backend/` and `51` binary media assets in `frontend/public/`), read-only local test/build verification, and read-only GitHub REST API CI verification. Zero repository files were modified, deleted, or committed; `backend/.env` was never read.

### Status Vocabulary (Single-Status Classification per Feature)

| Status | Strict Classification Criterion |
| --- | --- |
| `COMPLETE` | All applicable layers (frontend behavior, backend route/service, database support, API contract parity, auth/authorization/ownership, verified tests, required external integration, and production-safe behavior) are present, aligned, verified, and free of critical defects or fake/hardcoded data. |
| `PARTIAL` | Core implementation exists across one or more layers, but required functionality, API contract parity, persistence, auth/security hardening, UI decoupling from demo state, or test coverage is incomplete or contains verified bugs. |
| `NOT_STARTED` | No real implementation exists across UI/API/DB/infra (or only `0 B` placeholder files exist), and the feature is neither primarily gated on an unresolved external vendor/owner policy decision nor actively contradicted by fake data or `404` API calls. |
| `BLOCKED` | Implementation cannot proceed to completion without an unselected/un-onboarded external vendor, missing credentials, or an unresolved owner business/operational policy decision (even if an early DB/service scaffold exists). |
| `DEFERRED` | Intentionally deferred out of the current MVP launch milestone (`S-P6` / `F-P5` or post-MVP phase) without active UI calls hitting `404` endpoints or misrepresenting server truth. |
| `CONTRADICTED` | Code, UI, API contracts, or documentation directly contradict repository reality — e.g., active API-mode UI calls unimplemented (`404`) endpoints, storefront UI displays fabricated data as verified customer proof, or unguarded admin pages mutate demo `localStorage` in API mode. |

### Evidence Classification Tag Legend

- `CONFIRMED FACT` — Directly verified invariant or state established by source inspection, git metadata, CI API, or read-only execution.
- `REPOSITORY EVIDENCE` — Exact file path, line range, symbol, migration, or `0 B` file verified in `d:\annapurna` at `a02a522`.
- `MISSING WORK` — Verified absent code, schema, endpoint, UI wiring, infrastructure, or test coverage.
- `BLOCKED WORK` — Work stalled by an external vendor/credential gate or unresolved owner business/legal/operational decision.
- `DEFERRED DECISION` — Architectural, policy, or phase-deferred choice intentionally awaiting future milestone/owner input.
- `CONTRADICTION` — Verified mismatch between two code layers, code vs API contract, UI vs backend reality, or docs/prior reports vs `a02a522`.
- `PROPOSAL` — Recommended engineering remediation or alignment step grounded in verified gaps.

---

## 2. Executive Count Summary Table

> **Progress Delta (`a02a522` → `ef913ab`, PRs #25–#37 & #35):**
> - **PR #26 (`fix/backend-hardening-pass-1`):** `POST /orders` returns `201`, COD-only `payment_method`, idempotency replay status & full request hash, cart max `99` & `50`-line limit, PostgreSQL `ON CONFLICT` `get_or_create_cart`, `IntegrityError` `409` envelope (`F11`, `F15`, `F26`, `F39`).
> - **PR #29 (`feat/admin-product-api-and-order-contracts`):** Added `GET /api/v1/admin/products` and `GET /api/v1/admin/products/{product_id}`, plus `OrderDetail` `subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `amount_due`, `address_snapshot`, and `status_events` (`F15`, `F16`, `F17`, `F19`).
> - **PR #33 (`feat/engagement-ops-schema`):** Landed Alembic `0006_engagement_ops_schema` (`coupons`, `wallets`, `wallet_transactions`, `referrals`, `reviews`, `notifications`, `audit_events`) — DB schema ready for `F06`, `F24`, `F28`, `F29`, `F30`, `F31` (HTTP routes still pending).
> - **PR #34 & PR #37 (`feat/backend-live-http-tests`, `fix/live-tests-csrf-origin`):** Added live HTTP integration tests (`test_live_http_api.py`) with CSRF origin (`F42`).
> - **PR #35 (`feat/backend-security-operations`):** Wired production config fail-closed validation & docs disabling, `SecurityHeadersMiddleware`, CSRF Origin/Referer validation, secure cookie set/delete helpers, sliding-window rate limiting (`login`, `register`, `checkout_quote`, `orders`, `contact`), PII/secret-redacted logging, `GET /health/ready` PostgreSQL readiness check, idempotent `scripts/create_owner.py`, `workers/reservation_expiry.py` worker, and security/operations unit + DB-backed tests (`F38`, `F39`, `F41`, `F42`).
> - **PR #36 (`feat/frontend-pass-4-admin-products-orders`):** Wired frontend admin product reads and aligned order details (`F16`, `F17`, `F19`).

| Status | Count | Feature IDs |
| --- | ---: | --- |
| `COMPLETE` | **0** | *(None)* |
| `PARTIAL` | **24** | `F01, F02, F03, F04, F05, F07, F09, F10, F11, F14, F15, F16, F17, F18, F19, F20, F21, F22, F26, F32, F36, F38, F39, F42` |
| `NOT_STARTED` | **5** | `F24, F33, F35, F40, F41` |
| `BLOCKED` | **7** | `F08, F12, F13, F23, F25, F27, F34` |
| `DEFERRED` | **2** | `F28, F31` |
| `CONTRADICTED` | **4** | `F06, F29, F30, F37` |
| **TOTAL** | **42** | **`F01`–`F42`** |

---

# COMPLETE FEATURES

*(None — 0 features)*

---

# PARTIAL FEATURES

## F01 — Home page, brand content and navigation

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial storefront layout and navigation shell present; partial dynamic catalogue wiring (`useCatalogueData` for featured grid), while hero/spotlight/harvest-belt/recipes/header/footer/newsletter remain hardcoded or demo-store-coupled with unapproved placeholder claims.
- **What is implemented:**
  - `HomePage.tsx` renders the multi-section storefront landing page (`HeroSection`, brand marquee, `CategorySpotlightSection`, `HarvestBeltSection` / `DishOrbitCarousel`, tabbed featured product grid backed by `useCatalogueData()` with `GridSkeleton` / `ErrorState` / `ProductCard`, `SeasonalRecipesSection` / `SushiConveyorMenu`, seasonal harvest banner, `ProcessTimelineSection`, dark "Why Annapurna" section + farm marquee, Wallet & Referrals cards, testimonials marquee, and newsletter form).
  - `StorefrontLayout.tsx`, `StoreHeader.tsx`, `StoreFooter.tsx`, `MobileBottomTabBar.tsx`, `Preloader.tsx`, `TopProgressBar.tsx`, `PageTransition.tsx`, and `DemoGuideModal.tsx` provide responsive desktop/mobile navigation, announcement marquee, expandable search bar, pincode modal, account dropdown, cart drawer trigger, and 404 fallback (`NotFoundPage.tsx`).
- **What is incomplete:**
  - `CategorySpotlightSection.tsx` hardcodes `CATEGORIES_DATA` instead of reading `catalogueCategories`; its Juices card links to `/category/juices` (`line 73`) instead of `/category/juices-beverages` (producing `"Category not found"`), and calls `getCategoryImageUrl('juices')` / `getCategoryImageUrl('salads')` (`lines 72, 83`), missing `defaultCategoryImages` keys `'juices-beverages'` / `'salads-dips'`.
  - `HarvestBeltSection.tsx` hardcodes `HARVEST_DISHES` with fake ratings (`4.8`–`5.0`), fake `likes` (`164`–`520`), prices contradicting `seedData.ts` (e.g., Ghee `₹350` vs `₹920`, Mustard Oil `₹65` vs `₹240`, Avocado `₹180` vs `₹165`, Lettuce `₹85` vs `₹89`), and calls demo-only `AppStoreContext.addToCart` (`line 90`).
  - `SeasonalRecipesSection.tsx` hardcodes 10 `SEASONAL_RECIPES`, bundles inactive `prod-jaggery` (`recipe-apple-oats`, `line 61`), and calls demo-only `AppStoreContext.addToCart` (`line 130`), failing in API mode.
  - `StoreHeader.tsx:26` reads `cartCount`, `cartTotal`, `currentCustomer`, and `products` (for live search dropdown) exclusively from demo `AppStoreContext` instead of API endpoints; header search links to `/product/prod-apple` (`404` against UUID backend), and header pincode modal (`lines 86-92, 368-399`) only sets local state without calling `/api/v1/serviceability/check`.
  - `StoreHeader.tsx:102` `"Offers"` links to `/shop?onOffer=true` and `HomePage.tsx:107-112` `"Special offers"` tab filters on `p.compareAtPrice`, which is always `undefined` on `CatalogueProduct` (falling back to `activeProducts.slice(0, 8)`).
  - Newsletter form (`HomePage.tsx:218-223`) only toggles local state `setNewsletterSubscribed(true)` with no backend API or persistence.
  - Unapproved `brandClaims.ts` (`approved: false` on all 4 claims) and placeholder `business.ts` (`FSSAI 10023000000000`, `.demo` email/phone) render unconditionally across `HeroSection.tsx`, `ProcessTimelineSection.tsx`, `HomePage.tsx`, and `StoreFooter.tsx`.
  - Dead code: `HeroSection.tsx:15,220-273` (`isVideoModalOpen` never set `true`), `HomePage.tsx:187-216` (unused `recipes` array), `components/ui/shadcn-studio-hero-section-41.tsx` (884 lines, unused).
  - `frontend/public/videos/` bundles 15 MP4 files (`92.71 MiB` / `~97.2 MB`), only 2 of which (`hero-farm-bg.mp4`, `mixkit-crops-watering.mp4`) are referenced in `HeroSection.tsx`.
- **What remains to be done:**
  - Replace hardcoded `CategorySpotlightSection`, `HarvestBeltSection`, and `StoreHeader` search/cart/account bindings with live API adapters when `VITE_DATA_MODE=api`.
  - Fix `/category/juices` -> `/category/juices-beverages` and `defaultCategoryImages` keys; resolve or remove `Offers` / `compareAtPrice` dependency; wire or remove newsletter; gate unapproved `brandClaims` and placeholder `businessInfo`; move unreferenced MP4s out of `public/` or behind CDN/R2; add frontend component/routing tests.
- **Frontend evidence:**
  - `frontend/src/App.tsx:48-109` (routes + `Preloader`), `frontend/src/pages/store/HomePage.tsx:32-635` (`useCatalogueData` at `line 34`, dead `recipes` `187-216`, fake testimonials `132-184`, local newsletter `218-223`), `frontend/src/components/storefront/StoreHeader.tsx:23-402` (`useAppStore` at `line 26`, `/shop?onOffer=true` `line 102`, local pincode `86-92`), `frontend/src/components/storefront/StoreFooter.tsx:6-163` (`businessInfo` `112-119`, `/admin` link `150-157`), `frontend/src/components/storefront/HeroSection.tsx:13-277`, `CategorySpotlightSection.tsx:19-86`, `HarvestBeltSection.tsx:6-137`, `SeasonalRecipesSection.tsx:8-179`, `ProcessTimelineSection.tsx:27-345`, `MobileBottomTabBar.tsx:7-55`, `config/brandClaims.ts:15-48`, `config/business.ts:31-59`, `Preloader.tsx:10-214`.
- **Backend evidence:**
  - Reuses `backend/app/api/v1/endpoints/{categories,products}.py` and `health.py`; no homepage CMS or newsletter endpoint exists in `backend/app/api/v1/router.py`.
- **Database evidence:**
  - Reuses `categories`, `products`, `product_variants`, `product_media` (`0002_catalogue_schema`); no CMS, testimonials, or newsletter subscriber tables exist.
- **API evidence:**
  - `HomePage.tsx` calls `GET /api/v1/categories` and `GET /api/v1/products` via `useCatalogueData()`; `StoreHeader`, `CategorySpotlightSection`, `HarvestBeltSection`, `SeasonalRecipesSection`, and newsletter make no API calls.
- **External-service status:**
  - Static assets are bundled in `frontend/public/` (51 files, `117.96 MiB` / `~123.7 MB`), while `frontend/src/lib/images.ts` overrides local `/images/products/*.jpg` and `/images/categories/*.jpg` paths with external `images.unsplash.com` URLs in demo mode; `index.html:12-14` loads Google Fonts externally; Cloudflare R2 / CDN is unselected.
- **Testing evidence:**
  - Frontend: `npx tsc` and `npx vite build` pass (`BASELINE_TESTS.md`; `Frontend CI` Run `#28` `0e83bec` `success`), **but `0` frontend unit, component, or E2E tests exist** (`frontend/package.json` has no test runner).
  - Backend: `119 passed` locally (`BASELINE_TESTS.md`), including `backend/tests/integration/test_catalogue_api.py` (3 mocked-DB tests on `/categories` and `/products`).
- **Security/production gaps:**
  - Unapproved compliance/health claims (`brandClaims.ts` `approved: false`) and placeholder `FSSAI Lic. 10023000000000` (`business.ts:36`, `StoreFooter.tsx:119`) exposed in public UI; `92.71 MiB` of MP4 videos in `frontend/public/videos/` risks origin bandwidth saturation; `StoreFooter.tsx:150-157` exposes `"Owner Demo"` `/admin` link; `Preloader.tsx` enforces a minimum `2000ms` scroll-locked overlay.
- **Blockers or decisions:**
  - Owner sign-off required on `brandClaims.ts` (`approved: false`), legal entity / FSSAI / helpline details in `business.ts`, and whether homepage recipes/spotlight/newsletter should be CMS/API-driven or static.
- **Next implementation step:**
  - Santosh (`frontend/**`): Fix `/category/juices` -> `/category/juices-beverages` and `defaultCategoryImages` keys in `CategorySpotlightSection.tsx`, decouple `StoreHeader` search/cart/account and `HarvestBeltSection`/`SeasonalRecipesSection` cart actions from `AppStoreContext` in API mode, and gate unapproved `brandClaims`/`businessInfo` placeholders.
- **Evidence classification:**
  - `CONFIRMED FACT`: `HomePage.tsx` uses `useCatalogueData()` for the featured grid; `CategorySpotlightSection.tsx`, `HarvestBeltSection.tsx`, `SeasonalRecipesSection.tsx`, and `StoreHeader.tsx` use hardcoded/demo-store data.
  - `REPOSITORY EVIDENCE`: `CategorySpotlightSection.tsx:72-73`, `HarvestBeltSection.tsx:49,64`, `brandClaims.ts:15-48`, `business.ts:36-40`, `StoreHeader.tsx:26,102`, `frontend/public/videos/` (`92.71 MiB`).
  - `MISSING WORK`: API-mode header search/cart/account integration, newsletter backend/removal, frontend UI tests, video asset optimization.
  - `CONTRADICTION`: `HarvestBeltSection` prices contradict `seedData.ts`; `CategorySpotlightSection` `/category/juices` slug contradicts `seedData.ts` (`juices-beverages`); UI displays `brandClaims` marked `approved: false`.

---

## F02 — Product catalogue list

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial (normalized backend catalogue models, migration, repository, service, API endpoint, and frontend `ShopPage`/`ProductCard` UI exist); incomplete due to empty `seed_demo_data.py` (`0 B`), missing pagination/server-query wiring in `ShopPage`, broken `onOffer` (`compareAtPrice`), API-mode quick-add cart UX bug, and absence of frontend tests.
- **What is implemented:**
  - Backend `GET /api/v1/products` (`backend/app/api/v1/endpoints/products.py:16-35`), `catalogue_service.list_products` (`services/catalogue.py:81-115`), `catalogue_repo.list_products` (`repositories/catalogue.py:74-158`), and `CatalogueProduct` DTO (`schemas/catalogue.py:35-45`) return active products (`Product.status == "active"`, `Category.is_active.is_(True)`) with ordered images, `media_video_url`, active variants, `Money` (`amount_minor`, `currency`), and `InventoryBalance`-derived boolean `available` (`(on_hand - reserved) > 0`), hiding internal stock counts.
  - Frontend `ShopPage.tsx` renders products via `useCatalogueData()` and `ProductCard.tsx` in `grid`, `compact`, and `list` layouts (`ANNAPURNA_SHOP_LAYOUT`), with `GridSkeleton`, `ErrorState` + retry, `EmptyState`, and Quick View modal (`ProductCard.tsx:601-712`).
- **What is incomplete:**
  - `backend/scripts/seed_demo_data.py` is **`0 B` (empty)**, so a fresh PostgreSQL database has no seeded catalogue records for `GET /api/v1/products`.
  - `ShopPage.tsx:41` calls `useCatalogueData()` with **zero arguments**, fetching only the backend's default first page (`limit=20`) and never consuming `nextCursor`, truncating live catalogues over 20 products.
  - `ShopPage.tsx:65-84` maps `CatalogueProduct` without `compareAtPrice` (neither `CatalogueProductVariant` nor `product_variants` has `compare_at_price_minor`; `test_catalogue_persistence.py:160-161` asserts its absence). Consequently, `onOfferOnlyParam` (`?onOffer=true`, `ShopPage.tsx:157-161`), `"Harvest Offers"` toggle (`354-365`), `"Biggest Discount"` sort (`379`), and `StoreHeader`'s `"Offers"` link return 0 products in both demo and API mode.
  - In API mode, `ProductCard.tsx:61` hardcodes `cartQty = 0`, so clicking `Add` (`line 104`) calls `ordersApi.upsertCartItem(singleVariantId, 1)` (`PUT`, overwriting quantity to `1` instead of incrementing), never displays a `QuantityStepper`, and never refreshes `StoreHeader` cart count.
  - `catalogue_repo.list_products` (`repositories/catalogue.py:87-96`) does not enforce `Product.variants.any(ProductVariant.is_active.is_(True))`, unlike the visibility rule asserted in `test_catalogue_persistence.py:454`, allowing an active product with 0 active variants to appear as `"Unavailable"`.
  - `demoAdapter.ts:85-93` flattens each seed product to 1 variant with `variant.id = p.id` and drops `compareAtPrice` and `stockQuantity` (suppressing `"Only N left"` badges via `useCatalogueData`).
- **What remains to be done:**
  - Implement idempotent `backend/scripts/seed_demo_data.py`; decide whether `compare_at_price_minor` is in scope or remove `onOffer`/`Biggest Discount` UI; wire `ShopPage` pagination (`nextCursor`) and server query params; fix `ProductCard` API-mode cart state synchronization; add `Product.variants.any(ProductVariant.is_active.is_(True))` to public queries if required; add frontend tests and live-DB API integration tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/ShopPage.tsx:33-733` (`useCatalogueData()` at `line 41`, mapping `65-84`, `onOffer` filter `157-161`), `frontend/src/components/storefront/ProductCard.tsx:34-713` (`cartQty` `60-61`, `handleAddToCart` `86-118`), `frontend/src/lib/api/catalogue.ts:29-97`, `useCatalogueData.ts:20-69`, `demoAdapter.ts:50-98`, `types.ts:37-62`, `lib/images.ts:4-56`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/products.py:16-35`, `schemas/catalogue.py:8-45`, `services/catalogue.py:29-115`, `repositories/catalogue.py:55-158`, `models/{category,product,product_variant,product_media}.py`, `backend/scripts/seed_demo_data.py` (`0 B`).
- **Database evidence:**
  - `backend/migrations/versions/20261205_0002_catalogue_schema.py`: `categories`, `products` (`status IN ('draft','active','archived')`, `is_featured`, `media_video_url`, `uq_products_slug`), `product_variants` (`sku`, `label`, `unit`, `price_minor >= 0`, `currency`, `is_active`, `uq_product_variants_product_id_unit`), `product_media` (`media_type IN ('image','video')`, `uq_product_media_primary_per_product`), joined with `inventory_balances` (`0004`). Explicitly excludes `compare_at_price_minor`.
- **API evidence:**
  - `GET /api/v1/products` -> `PaginatedList<CatalogueProduct>`; backend returns `{ items, next_cursor, has_more, total_count }` (`schemas/common.py:15-21`), whereas frontend `PaginatedList<T>` (`lib/api/types.ts:11-14`) types `{ items, next_cursor }`. `client.ts` uses `credentials: 'include'` and normalizes `ApiErrorResponse`.
- **External-service status:**
  - No external search or image CDN selected; `seedData.ts` points to local `/images/products/*.jpg`, while `lib/images.ts` overrides product IDs with `images.unsplash.com` URLs in demo mode.
- **Testing evidence:**
  - Backend: `test_catalogue_persistence.py` (23 passed against real PostgreSQL, `BASELINE_TESTS.md`) and `tests/integration/test_catalogue_api.py` (3 passed with monkeypatched `catalogue_repo` and dummy DB — NOT live DB).
  - Frontend: `tsc` + `vite build` pass (`BASELINE_TESTS.md`); `0` frontend tests exist.
- **Security/production gaps:**
  - Empty `seed_demo_data.py` prevents live environment catalogue bootstrap; `ShopPage` silent 20-item ceiling without pagination hides products beyond page 1 in API mode; external `images.unsplash.com` dependency in `lib/images.ts` instead of owned/bundled media; `ProductCard` `PUT /cart/items/{variant_id}` overwrites existing cart quantity to `1` in API mode.
- **Blockers or decisions:**
  - Clarify whether `compare_at_price_minor` (strike-through offers) should be added to backend schema/migration or removed from storefront `ShopPage`/`HomePage`; confirm whether products with zero active variants should be hidden from `GET /products`.
- **Next implementation step:**
  - Satwik (`backend/**`): Implement `backend/scripts/seed_demo_data.py` and add `Product.variants.any(ProductVariant.is_active.is_(True))` filter if agreed. Santosh (`frontend/**`): Wire `ShopPage` query/pagination params to `useCatalogueData`, resolve `onOffer`/`compareAtPrice` mismatch, and fix `ProductCard` API-mode cart quantity/header sync.
- **Evidence classification:**
  - `CONFIRMED FACT`: Public `GET /api/v1/products` endpoint, DTOs, schema, and `ShopPage` grid/list/compact rendering are implemented.
  - `REPOSITORY EVIDENCE`: `backend/scripts/seed_demo_data.py` (`0 B`); `ShopPage.tsx:41,157-161`; `ProductCard.tsx:61,104`; `test_catalogue_persistence.py:160-161,454`; `repositories/catalogue.py:87-158`.
  - `MISSING WORK`: Database seed script, frontend pagination UI, API-mode `ProductCard` cart qty sync, frontend tests, live-DB `GET /products` API tests.
  - `CONTRADICTION`: Storefront `ShopPage` / `CategoryPage` / `HomePage` / `StoreHeader` implement `"Offers"` (`onOffer` / `compareAtPrice`) while backend schema/tests explicitly exclude `compare_at_price_minor`.

---

## F03 — Categories, subcategories and category navigation

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (active category list endpoint, hierarchical DB schema, and `CategoryPage` route exist, but subcategory UI/filtering, slug API resolution, category metadata fields, and loading-guard order in `CategoryPage` are incomplete/buggy).
- **What is implemented:**
  - Backend `GET /api/v1/categories` (`endpoints/categories.py:16-21`, `services/catalogue.py:71-78`, `repositories/catalogue.py:45-52`) returns active categories (`Category.is_active.is_(True)`) sorted deterministically by `(sort_order ASC, id ASC)` in `PaginatedList[CatalogueCategory]`.
  - DB model `Category` (`models/category.py:31-93`, `0002_catalogue_schema.py:21-72`) supports arbitrary parent-child hierarchy via `parent_id` (`ForeignKey("categories.id", ondelete="RESTRICT")`), `ck_categories_parent_not_self`, `uq_categories_slug`, and `is_active`.
  - Frontend `App.tsx:71` routes `/category/:slug` to `CategoryPage.tsx`, which renders sibling category pills, breadcrumb, banner, search/filter toolbar, and `ProductCard` grid/compact/list views. `StoreHeader.tsx` and `StoreFooter.tsx` link to top-level category slugs (`fruits`, `vegetables`, `organics`, `exotics`, `juices-beverages`).
- **What is incomplete:**
  - **Loading flash bug in `CategoryPage.tsx:202`:** `if (!category)` runs *before* `if (catalogueLoading)` (`line 419`). In API mode, while categories fetch asynchronously (`categories === []`), `CategoryPage` immediately renders `"Category not found"` (`EmptyState`) instead of `GridSkeleton`.
  - **Subcategories unimplemented above DB:** Neither `CategorySpotlightSection`, `StoreHeader`, `ShopPage`, nor `CategoryPage` renders or navigates `parent_id` child categories; backend `list_products(category_id=...)` (`repositories/catalogue.py:107-108`) filters `Product.category_id == category_id` strictly, so filtering by a parent category will NOT include products in child subcategories.
  - **No slug lookup endpoint/param:** `GET /api/v1/categories` has no `/{slug}` endpoint and `GET /api/v1/products` has no `category_slug` param; `CategoryPage.tsx:40,54-57` fetches all categories and only the first 20 unfiltered products, then filters client-side.
  - **Broken link & image key mismatch in `CategorySpotlightSection.tsx:72-73,83-84`:** Juices spotlight card navigates to `/category/juices` instead of `/category/juices-beverages`, and calls `getCategoryImageUrl('juices')` / `getCategoryImageUrl('salads')` instead of `'juices-beverages'` / `'salads-dips'`.
  - **Missing `image` and `description` in DB/DTO:** `categories` table and `CatalogueCategory` DTO lack `image` and `description` columns, so `HomePage.tsx:48`, `ShopPage.tsx:59`, and `CategoryPage.tsx:48` set `description: ''` and assign `imageUrl` (instead of `Category.image` from `types/index.ts:20`), leaving `category.image` `undefined` at `CategoryPage.tsx:215`.
  - `onOffer` (`?onOffer=true`) and `"Biggest Discount"` sort in `CategoryPage.tsx:154-158,175-181` are broken (`compareAtPrice` omission).
- **What remains to be done:**
  - Fix `CategoryPage.tsx` to render loading skeleton before checking `!category`, pass `category_id` to `useCatalogueData` once resolved, and fix `Category.image` property mapping; fix `/category/juices` -> `/category/juices-beverages` in `CategorySpotlightSection.tsx`; decide owner hierarchy depth (flat vs multi-level) and add descendant filtering + subcategory UI if needed; add `image_url`/`description` to `categories` if dynamic category banners are required; add frontend tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/CategoryPage.tsx:30-558` (`!category` before loading at `202` vs `419`, `imageUrl` mapping `49`, `category.image` `215`), `CategorySpotlightSection.tsx:19-86`, `StoreHeader.tsx:95-103`, `StoreFooter.tsx:35-65`, `types/index.ts:16-22`, `lib/images.ts:27-56`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/categories.py:16-21`, `schemas/catalogue.py:8-15`, `services/catalogue.py:20-26,71-78`, `repositories/catalogue.py:45-52,107-108`, `models/category.py:31-93`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0002_catalogue_schema.py:21-72`: `categories` (`id`, `name`, `slug` unique, `parent_id` self-FK `ON DELETE RESTRICT`, `sort_order >= 0`, `is_active`, `ck_categories_parent_not_self`, `ix_categories_parent_id`, `ix_categories_is_active_sort_order_id`). Lacks `description` and `image_url`.
- **API evidence:**
  - `GET /api/v1/categories` -> `PaginatedList<CatalogueCategory>` (`id`, `name`, `slug`, `parent_id`). No `/categories/{slug}` route; `GET /api/v1/products` accepts `category_id` (UUID) only, not `category_slug`.
- **External-service status:**
  - None required; category images rely on `frontend/public/images/categories/*.jpg` or Unsplash fallbacks in `lib/images.ts:27-34`.
- **Testing evidence:**
  - Backend: `test_catalogue_persistence.py:262-347` tests multi-level hierarchy, `parent_not_self`, `ondelete="RESTRICT"`, non-empty checks, and duplicate slug against real PostgreSQL (`23 passed` in `test_catalogue_persistence.py`, `BASELINE_TESTS.md`); `test_catalogue_api.py:76-96` tests `GET /api/v1/categories` with monkeypatched `catalogue_repo` (dummy DB).
  - Frontend: `0` tests.
- **Security/production gaps:**
  - `CategoryPage` flashes a false 404/empty state during API fetch latency; broken `/category/juices` link in homepage `CategorySpotlightSection` fails to resolve; `CategoryPage` silently misses products beyond the first 20 global products because it does not pass `category_id` to `/products`.
- **Blockers or decisions:**
  - Owner decision on whether subcategories (`parent_id`) are needed at MVP launch (and whether parent category view should aggregate child category products).
- **Next implementation step:**
  - Santosh (`frontend/**`): Move `if (catalogueLoading)` above `if (!category)` in `CategoryPage.tsx`, pass resolved `category.id` (and filters/cursor) into `useCatalogueData`, and fix `/category/juices` -> `/category/juices-beverages` and image keys in `CategorySpotlightSection.tsx`.
- **Evidence classification:**
  - `CONFIRMED FACT`: `GET /api/v1/categories` and self-referential `categories` table exist; `CategoryPage` resolves slug client-side.
  - `REPOSITORY EVIDENCE`: `CategoryPage.tsx:202,419`; `CategorySpotlightSection.tsx:72-73,83-84`; `repositories/catalogue.py:107-108`; `models/category.py:48-53`.
  - `MISSING WORK`: Subcategory navigation UI, descendant product filtering, `category_id` server-side fetch in `CategoryPage`, frontend tests.
  - `CONTRADICTION`: `CategorySpotlightSection` links to `/category/juices` while `seedData.ts`/`StoreHeader`/`StoreFooter` use `juices-beverages`; `HomePage`/`ShopPage`/`CategoryPage` set `imageUrl` while `Category` interface uses `image`.

---

## F04 — Product search, filters, sorting and pagination

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (backend query/filter/sort/cursor-pagination pipeline and frontend URL-param toolbar UI are both built independently, but they are not wired together and several UI filters lack backend/schema support).
- **What is implemented:**
  - Backend `GET /api/v1/products` (`endpoints/products.py:16-35`, `services/catalogue.py:81-115`, `repositories/catalogue.py:19-42,74-158`) implements parameterized SQL `q` search (`Product.name.ilike` / `Product.description.ilike`), `category_id` UUID validation, `available_only` (`exists` on `InventoryBalance` where `on_hand - reserved > 0`), `sort` (`featured`, `price_asc`, `price_desc` via `min_price_subq` + `Product.id.asc()` tie-breaker), base64 `offset:<n>` cursor decoding with `ValidationDomainError` on malformed cursor, and `limit` (`1..100`, default `20`).
  - Frontend `catalogueApi.getProducts(params)` (`lib/api/catalogue.ts:37-65`) and `useCatalogueData(params)` (`lib/api/useCatalogueData.ts:20-69`) support `q`, `category_id`, `available_only`, `sort`, `cursor`, and `limit` in API mode.
  - Frontend `ShopPage.tsx` and `CategoryPage.tsx` sync search `q`, `category`, `inStock`, `onOffer`, `maxPrice`, and `sort` to URL search params (`useSearchParams`) and render active filter chips + filter drawer.
- **What is incomplete:**
  - **Zero server-query wiring in UI pages:** `ShopPage.tsx:41` and `CategoryPage.tsx:40` call `useCatalogueData()` with **no arguments**, running all search/filter/sort purely client-side over the single initial 20-item response.
  - **Zero pagination UI:** Neither `ShopPage.tsx` nor `CategoryPage.tsx` reads `nextCursor` from `useCatalogueData()` or renders "Load more" / next-page controls.
  - **Parameter & feature mismatch between UI and API:** UI sort values are `'featured' | 'price-asc' | 'price-desc' | 'offers'` (hyphens + `'offers'`), whereas backend and `CatalogueQueryParams` expect `'featured' | 'price_asc' | 'price_desc'` (underscores, no `'offers'`); UI `maxPrice` slider (`30..1000`) and `onOffer` (`?onOffer=true`) have no backend params.
  - **Demo adapter omissions:** `catalogueApi.getProducts` in demo mode (`lib/api/catalogue.ts:40-53`) ignores `sort` and `cursor` completely.
  - **Header search disconnect:** `StoreHeader.tsx:68-76` live quick-match dropdown reads `AppStoreContext.products` (demo store) instead of `catalogueApi.getProducts({ q })`.
  - **Backend search limits/indexing:** `q` has no `max_length` constraint on `Query(...)`, unescaped `ILIKE '%...%'` wildcards (`repositories/catalogue.py:99`), no trigram (`pg_trgm`) or full-text search indexes in `0002_catalogue_schema.py`, and offset-based cursor can skip/duplicate rows on concurrent catalogue edits.
- **What remains to be done:**
  - Pass `q`, `category_id`, `available_only`, normalized `sort`, and `cursor` from `ShopPage` / `CategoryPage` into `useCatalogueData(params)` (resetting `cursor` on filter change); add pagination UI using `nextCursor`; align `maxPrice` or remove unbacked filters (`onOffer`/`offers`); add `max_length` bound + wildcard escaping on `q`; wire `StoreHeader` search suggestions to `catalogueApi` in API mode; add frontend and live-DB backend filter/pagination tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/ShopPage.tsx:41,102-195,259-504`, `CategoryPage.tsx:40,106-192`, `lib/api/catalogue.ts:10-65`, `lib/api/useCatalogueData.ts:20-69`, `components/storefront/StoreHeader.tsx:68-84`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/products.py:16-35`, `services/catalogue.py:81-115`, `repositories/catalogue.py:19-42,74-158`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0002_catalogue_schema.py`: indexes `ix_products_category_id_status`, `ix_products_status_is_featured_created_at_id`, `ix_product_variants_price_minor`. No GIN/trigram or full-text search index on `products(name, description)`.
- **API evidence:**
  - `GET /api/v1/products?q=&category_id=&available_only=&sort=&cursor=&limit=` -> `PaginatedList<CatalogueProduct>`; `sort` enum is `featured|price_asc|price_desc` vs UI `price-asc|price-desc|offers`.
- **External-service status:**
  - None selected; uses PostgreSQL SQL queries (`docs/features_implementation.md:131,193`).
- **Testing evidence:**
  - `backend/tests/integration/test_catalogue_api.py:99-168` verifies query param forwarding and `next_cursor`/`has_more` serialization with monkeypatched `catalogue_repo` (dummy DB). No live-DB query execution test for `catalogue_repo.list_products` and no frontend tests exist.
- **Security/production gaps:**
  - Unbounded `q` length on `GET /api/v1/products` with unescaped leading-wildcard `ILIKE '%q%'` allows expensive sequential scans; client-side-only filtering breaks when catalogue exceeds 20 products; `StoreHeader` quick-search leaks demo IDs in API mode.
- **Blockers or decisions:**
  - Agree max `q` length, whether `max_price_minor` filter is needed in API, and whether `compare_at_price` / `offers` is in scope or removed.
- **Next implementation step:**
  - Santosh (`frontend/**`): Pass search/category/availability/sort/cursor params from `ShopPage` and `CategoryPage` to `useCatalogueData`, normalize sort keys (`price_asc`/`price_desc`), and add pagination UI using `nextCursor`. Satwik (`backend/**`): Add `max_length` validation + wildcard escaping on `q` and live-DB integration tests for `catalogue_repo.list_products`.
- **Evidence classification:**
  - `CONFIRMED FACT`: Backend search/filter/sort/cursor-pagination endpoint and frontend toolbar UI both exist separately.
  - `REPOSITORY EVIDENCE`: `ShopPage.tsx:41,170-184`; `CategoryPage.tsx:40`; `endpoints/products.py:19-24`; `repositories/catalogue.py:19-42,85-158`; `lib/api/catalogue.ts:40-65`.
  - `MISSING WORK`: Frontend-to-backend query & pagination wiring, demo-mode sorting/pagination, live-DB repository tests for `list_products`, frontend tests.
  - `CONTRADICTION`: UI sort keys (`price-asc`, `price-desc`, `offers`) and `onOffer`/`maxPrice` filters do not match backend `GET /api/v1/products` contract (`price_asc`, `price_desc`, no `onOffer`/`maxPrice`).

---

## F05 — Product details, pack/variant selection, images and video

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (backend single-product DTO, multi-variant/media DB schema, and frontend variant selection + API-mode add-to-cart work, but multi-image gallery and `media_video_url` are unrendered in UI, fake review content is shown, and admin API only creates 1 variant/1 image without video).
- **What is implemented:**
  - Backend `GET /api/v1/products/{product_id}` (`endpoints/products.py:38-44`, `services/catalogue.py:118-130`, `repositories/catalogue.py:161-186`) validates UUID (returning standardized `404` `not_found` envelope when invalid/missing) and returns `CatalogueProduct` with ordered `images[]`, `media_video_url`, and active `variants[]` with per-variant `Money` and `available`.
  - DB schema `0002_catalogue_schema` enforces unique `(product_id, unit)` and SKU on `product_variants`, `media_video_url` non-empty check on `products`, and `uq_product_media_primary_per_product` partial unique index on `product_media`.
  - `ProductDetailPage.tsx` fetches `catalogueApi.getProductById(productId)`, handles loading (`Skeleton`), `404` (`EmptyState`), and generic error (`ErrorState` with retry), selects the first available variant, lets users switch pack variants (`lines 363-389`), updates displayed price/unit/availability, and submits `selectedVariant.id` + `quantity` to `ordersApi.upsertCartItem` in API mode (`lines 176, 200`, redirecting to `/login` on `401`).
- **What is incomplete:**
  - **Multi-image gallery ignored:** `ProductDetailPage.tsx:132,150-156` reads only `apiProduct.images[0]?.url` and duplicates that single image 3 times (`Harvest photo`, `Detail texture`, `Pack view`), ignoring `apiProduct.images[1..N]`.
  - **Product video completely missing from UI:** `apiProduct.media_video_url` is returned by backend and typed in `lib/api/types.ts:60`, **but never referenced anywhere in `ProductDetailPage.tsx`**.
  - **Hardcoded fake review & static copy:** `ProductDetailPage.tsx:517-541` displays a hardcoded 5-star review (`"Verified household review"`) on every product; `lines 452-466, 483-485` hardcode unverified origin/cold-chain claims; `lines 160-164` leave `relatedProducts = []` in API mode.
  - **Missing image `onError` fallback:** Neither `ProductDetailPage.tsx` nor `ProductCard.tsx` handles broken image URLs via `onError`.
  - **Admin creation/edit gap (`admin_products.py:32-194`):** `AdminProductPayload` only creates/updates 1 primary variant and 1 `image_url`, with no `media_video_url` or multi-variant/multi-media support.
  - **Demo alias:** `demoAdapter.ts:85-93` exposes only 1 variant per seed product with `variant.id = product.id`, and `lib/images.ts:36-46` overrides `/images/products/*.jpg` paths with external Unsplash URLs.
- **What remains to be done:**
  - Render `apiProduct.images` in `ProductDetailPage.tsx` gallery (with `onError` fallback); implement allowlisted/sanitized `media_video_url` player (strict YouTube URL parser/allowlist, no raw HTML); remove hardcoded fake review from `ProductDetailPage`; populate `relatedProducts` in API mode; extend `admin_products` schema/endpoints if multi-variant/multi-image/video management is needed; add frontend tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/ProductDetailPage.tsx:31-595` (API fetch `49-85`, variant selector `363-389`, `upsertCartItem` `166-211`, duplicated gallery `152-156`, unused `media_video_url`, fake review `527-538`, demo-only `relatedProducts` `160-164`), `lib/api/catalogue.ts:67-80`, `lib/api/types.ts:44-62`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/products.py:38-44`, `schemas/catalogue.py:17-45`, `services/catalogue.py:29-68,118-130`, `repositories/catalogue.py:161-186`, `models/{product,product_variant,product_media}.py`, `endpoints/admin_products.py:32-194`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0002_catalogue_schema.py`: `products.media_video_url`, `product_variants`, `product_media` (`is_primary`, `sort_order`, `media_type IN ('image','video')`, `ON DELETE CASCADE`).
- **API evidence:**
  - `GET /api/v1/products/{id}` -> `CatalogueProduct` (`200`) or `ApiErrorResponse` `not_found` (`404`). `PUT /api/v1/cart/items/{variant_id}` called on Add/Buy Now in API mode.
- **External-service status:**
  - External YouTube embed / media hosting not wired or allowlisted yet; `lib/images.ts` falls back to Unsplash URLs.
- **Testing evidence:**
  - `backend/tests/test_catalogue_persistence.py:540-857` (part of `23 passed` against real PostgreSQL, `BASELINE_TESTS.md`) tests variant constraints, media primary uniqueness, deterministic media ordering, and cascade delete; `test_catalogue_api.py:171-187` tests `404` envelope with monkeypatched `catalogue_repo` (dummy DB), while `200` `GET /products/{id}` happy path is not explicitly asserted. No frontend tests exist.
- **Security/production gaps:**
  - Unvalidated/unrendered `media_video_url` (must allowlist safe YouTube IDs/origins before rendering iframe); `ProductDetailPage` `Buy now` / `Add to basket` uses `ordersApi.upsertCartItem` (`PUT` sets quantity instead of adding to existing cart quantity); fake review displayed as `"Verified household review"`.
- **Blockers or decisions:**
  - Confirm whether product video uses YouTube embed allowlist or self-hosted MP4, whether every active product requires `>= 1` active variant, and how admin creates multiple variants/gallery images.
- **Next implementation step:**
  - Santosh (`frontend/**`): Map `apiProduct.images` to gallery thumbnails (with `onError` fallback), add safe allowlisted rendering for `apiProduct.media_video_url`, replace `relatedProducts` demo filter with API category query, and remove the hardcoded fake review in `ProductDetailPage.tsx`.
- **Evidence classification:**
  - `CONFIRMED FACT`: Backend `GET /products/{id}` and frontend variant selection + API-mode `upsertCartItem` are implemented.
  - `REPOSITORY EVIDENCE`: `ProductDetailPage.tsx:152-156,160-164,176,363-389,527-538`; `schemas/catalogue.py:44`; `models/product_media.py`; `admin_products.py:68-95`.
  - `MISSING WORK`: Multi-image gallery rendering, `media_video_url` embed/player, API-mode `relatedProducts`, `200` `GET /products/{id}` integration test, frontend tests.
  - `CONTRADICTION`: `ProductDetailPage.tsx` displays 3 thumbnail tabs as different views (`Harvest photo`, `Detail texture`, `Pack view`) using 3 copies of `images[0]`, ignores `media_video_url`, and displays a fabricated `"Verified household review"`.

---

## F07 — Customer registration and login

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial (core backend auth/session lifecycle and login/register API UI implemented; header/account decoupling, rate limiting, `IntegrityError` handling, and live-DB auth service tests remain incomplete).
- **What is implemented:**
  - Backend `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, and `POST /api/v1/auth/logout` issue and revoke HttpOnly `affo_session` opaque session cookies backed by `users` and `user_sessions` PostgreSQL tables.
  - Password hashing uses PBKDF2-HMAC-SHA256 (`600,000` iterations, 16-byte salt) and session tokens are 32-byte URL-safe secrets stored as SHA-256 hashes (`user_sessions.token_hash`).
  - Login supports either phone or case-insensitive email (`identifier`) and enforces `user.status == "active"`.
  - Frontend `LoginPage.tsx`, `RegisterPage.tsx`, and `AccountPage.tsx` implement API-mode authentication (`VITE_DATA_MODE=api`) using `authApi` and `apiClient` (`credentials: 'include'`), while retaining demo-mode notes when `VITE_DATA_MODE=demo`.
- **What is incomplete:**
  - `AccountPage.tsx` in API mode still displays demo `AppStoreContext` `currentCustomer.walletBalance`, `currentCustomer.referralCode`, `currentCustomer.addresses.length`, and hardcodes `customerOrders = []` instead of fetching orders/addresses from the API.
  - `StoreHeader.tsx` always reads `currentCustomer` (name, mobile, wallet balance) from demo `AppStoreContext` regardless of `VITE_DATA_MODE`, and offers no Login/Register/Logout actions.
  - Phone format validation differs between frontend (`RegisterPage.tsx` requires `/^[0-9]{10}$/`) and backend (`RegisterRequest.phone` accepts any 6–20 chars without normalization, allowing `+919876543210` and `9876543210` as distinct users).
  - `backend/app/models/customer.py` is `0 B` (customer identity lives in `users` with `role='customer'`).
  - No rate limiting, account lockout, session listing/revocation-all, or live-DB HTTP/service tests for `auth_service`.
- **What remains to be done:**
  - Decouple `AccountPage.tsx` and `StoreHeader.tsx` from demo `currentCustomer` in API mode (and add authenticated session hydration plus Sign In / Register / Sign Out controls in `StoreHeader.tsx`).
  - Normalize phone numbers consistently across frontend and backend schemas/services.
  - Catch `IntegrityError` in `auth_service.register_user` so concurrent duplicate registration returns `409 Conflict` instead of `500`.
  - Add login/registration rate limiting and live-DB tests for `auth_service` + frontend auth UI tests.
- **Frontend evidence:**
  - `frontend/src/App.tsx:76-78`, `lib/api/client.ts:49` (`credentials: 'include'`), `lib/api/auth.ts:32-52`, `pages/store/LoginPage.tsx:23-61`, `pages/store/RegisterPage.tsx:37-81`, `pages/store/AccountPage.tsx:42,68,93-95,112-124,210`, `components/storefront/StoreHeader.tsx:26,271-295`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/auth.py:16-67`, `api/dependencies.py:15-22`, `core/security.py:12-52`, `schemas/auth.py:9-33`, `services/auth.py:35-172`, `models/user.py`, `models/user_session.py`, `models/customer.py` (`0 B`).
- **Database evidence:**
  - `backend/migrations/versions/20261205_0003_identity_schema.py`: `users` (`uq_users_phone`, partial `uq_users_email_lower`, `role IN ('customer','admin')`, `status IN ('active','suspended','pending_deletion','deleted')`, `ix_users_role_status`) and `user_sessions` (`token_hash` unique, `expires_at`, `revoked_at`, `ix_user_sessions_user_id_expires_at`).
- **API evidence:**
  - `POST /api/v1/auth/register` (`201`) -> `AuthCustomer` + `Set-Cookie`; `POST /api/v1/auth/login` (`200`) -> `AuthCustomer` + `Set-Cookie`; `POST /api/v1/auth/logout` (`204`); `GET /api/v1/me` (`200` / `401`). `logout` deletes cookie without `httponly`/`secure` attributes.
- **External-service status:**
  - None required for password auth.
- **Testing evidence:**
  - `backend/tests/integration/test_auth_api.py:51-141` (3 mocked-DB `TestClient` tests monkeypatching `auth_service`); `backend/tests/test_identity_persistence.py` (24 passed live-PostgreSQL ORM/constraint tests, `BASELINE_TESTS.md`). Missing: live-DB `auth_service` tests, registration concurrency race test, and frontend UI tests.
- **Security/production gaps:**
  - Unhandled `IntegrityError` race in `auth_service.register_user` (`services/auth.py:68-90`) -> `500` on concurrent duplicate phone/email; no brute-force rate limiting on `/auth/login` or `/auth/register`; cookie auth lacks CSRF token; unnormalized phone format allows duplicate accounts; no session revocation-all on password/status change.
- **Blockers or decisions:**
  - Owner decision on canonical phone format (10-digit Indian vs E.164) and whether email or phone verification is required at registration.
- **Next implementation step:**
  - Satwik (`backend/**`): Wrap `register_user` flush/commit in `IntegrityError` -> `ConflictError(409)`, normalize phone numbers, and add live-DB service/API auth tests. Santosh (`frontend/**`): Remove demo `currentCustomer` fallbacks from `AccountPage.tsx` and `StoreHeader.tsx`.
- **Evidence classification:**
  - `CONFIRMED FACT`: Backend auth endpoints (`register`, `login`, `logout`) and HttpOnly cookie session validation exist and match `frontend/src/lib/api/auth.ts`.
  - `REPOSITORY EVIDENCE`: `client.ts:49`; `services/auth.py:68-90`; `AccountPage.tsx:112-124,210`; `StoreHeader.tsx:26,271-295`.
  - `CONTRADICTION`: `docs/features_implementation.md:71,273,294` claims backend auth does not exist and `client.ts` does not send cookies, which is false at `a02a522`.
  - `MISSING WORK`: `AccountPage`/`StoreHeader` API decoupling, `register_user` race handling, rate limiting, and live-DB `auth_service` + frontend tests.

---

## F09 — Customer profile and deletion request

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (backend profile/deletion endpoints and DB table implemented; frontend deletion UI, admin/worker deletion lifecycle, `IntegrityError` handling, and live-DB tests missing).
- **What is implemented:**
  - Backend `GET /api/v1/me`, `PATCH /api/v1/me`, and `POST /api/v1/me/deletion-requests` in `backend/app/api/v1/endpoints/profile.py:18-42`.
  - `profile_service.get_profile`, `update_profile` (allowlisted `name`, `phone`, `email`), and `request_account_deletion` (idempotent lookup of existing `pending` request) in `backend/app/services/profile.py:33-107`.
  - DB table `deletion_requests` (`0003_identity_schema.py:189-224`) with `ON DELETE RESTRICT` to `users.id` (preserving orders/audit history) and partial unique index `uq_deletion_requests_pending_per_user`.
  - Frontend `authApi.getMe`, `authApi.updateMe`, `authApi.requestDeletion` (`frontend/src/lib/api/auth.ts:49-62`) and `ProfilePage.tsx` wiring `getMe` + `updateMe` in API mode (`lines 98-107, 156-170`).
- **What is incomplete:**
  - **No frontend UI for account deletion:** `authApi.requestDeletion()` is never called anywhere in `ProfilePage.tsx`, `AccountPage.tsx`, or any other frontend file.
  - **Incomplete deletion lifecycle:** `POST /me/deletion-requests` creates a `pending` row without marking `users.status = 'pending_deletion'`, without `GET /me/deletion-requests` to inspect status, and without any admin approval/rejection/anonymization endpoint or retention worker.
  - **Clearing optional email impossible in UI:** `ProfilePage.tsx:160` sends `email: data.email || undefined`, omitting the key on `PATCH /me` instead of sending `null`.
  - **Phone validation mismatch:** `ProfilePage.tsx:30` validates `/^[6-9]\d{9}$/` whereas backend `UpdateProfileRequest.phone` (`schemas/profile.py:13`) allows any 6–20 char string and omits `extra="forbid"`.
  - **Race conditions:** `update_profile` and `request_account_deletion` do not catch `IntegrityError` on concurrent duplicate phone/email or concurrent `POST /me/deletion-requests`.
- **What remains to be done:**
  - Add deletion request UI (button, confirmation dialog explaining order retention, pending status display) in `ProfilePage.tsx` / `AccountPage.tsx`.
  - Add `GET /api/v1/me/deletion-requests` and implement admin resolution + PII anonymization workflow per retention policy.
  - Fix email clearing (`null` when cleared), phone validation parity, and `extra="forbid"`; catch `IntegrityError` in `update_profile` and `request_account_deletion`; add live-DB service tests and frontend tests.
- **Frontend evidence:**
  - `frontend/src/lib/api/auth.ts:25-29,49-62` (`DeletionRequestResponse`, `requestDeletion` with zero UI callers), `frontend/src/pages/store/ProfilePage.tsx:28-32,98-107,156-170`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/profile.py:18-42`, `schemas/profile.py:8-21`, `services/profile.py:33-107`, `models/deletion_request.py`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0003_identity_schema.py:189-224`: `deletion_requests`, `fk_deletion_requests_user_id_users` (`ON DELETE RESTRICT`), `ck_deletion_requests_status_valid` (`'pending'|'approved'|'completed'|'rejected'`), partial unique index `uq_deletion_requests_pending_per_user`.
- **API evidence:**
  - `GET /api/v1/me` -> `AuthCustomer` (`200` / `401`); `PATCH /api/v1/me` -> `AuthCustomer` (`200` / `401` / `409` / `422`); `POST /api/v1/me/deletion-requests` -> `DeletionRequestResponse` (`200` / `401`).
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/integration/test_auth_api.py:99-150` (mocked-DB `TestClient` tests monkeypatching `profile_service`); `backend/tests/test_identity_persistence.py:583-722` (live-PostgreSQL `DeletionRequest` persistence tests, part of `24 passed` in `BASELINE_TESTS.md`). Missing: live-DB `profile_service` tests, concurrency tests, frontend tests.
- **Security/production gaps:**
  - Unhandled `IntegrityError` (`500`) on concurrent duplicate phone/email update or concurrent deletion requests (`services/profile.py:72-102`); `UpdateProfileRequest` lacks `extra="forbid"`; no re-authentication before deletion request or phone/email update; no PII anonymization worker.
- **Blockers or decisions:**
  - Owner/legal decision on retention period, PII anonymization scope, and whether phone/email changes require verification.
- **Next implementation step:**
  - Satwik (`backend/**`): Catch `IntegrityError` in `update_profile` / `request_account_deletion`, add `extra="forbid"`, and add live-DB tests. Santosh (`frontend/**`): Wire `authApi.requestDeletion()` into `ProfilePage.tsx` with confirmation modal and fix clearing optional `email`.
- **Evidence classification:**
  - `CONFIRMED FACT`: Backend `/me` and `/me/deletion-requests` endpoints and `deletion_requests` table exist and match `frontend/src/lib/api/auth.ts`.
  - `REPOSITORY EVIDENCE`: `auth.ts:59-62` uncalled in UI; `ProfilePage.tsx:160` drops empty email; `services/profile.py:72-102` lacks `IntegrityError` handling.
  - `MISSING WORK`: Frontend deletion UI, admin/worker deletion completion & anonymization workflow, live-DB service tests.

---

## F10 — Saved addresses and default address

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial (end-to-end CRUD and default selection wired across UI, API, service, repo, and PostgreSQL; quote-FK delete crash, concurrency handling, inline checkout address add, and live-DB endpoint tests remain incomplete).
- **What is implemented:**
  - Backend CRUD endpoints (`GET/POST /api/v1/addresses`, `PATCH/DELETE /api/v1/addresses/{address_id}`) in `backend/app/api/v1/endpoints/addresses.py:17-54`.
  - User-scoped repository queries (`backend/app/repositories/addresses.py:11-59`) and service orchestration (`backend/app/services/profile.py:110-197`), clearing prior defaults before setting a new default.
  - PostgreSQL `addresses` table (`0003_identity_schema.py:91-154`) with 6-digit PIN constraint (`^[0-9]{6}$`), non-empty text checks, `ON DELETE CASCADE` to `users`, and partial unique index `uq_addresses_default_per_user`.
  - Frontend `addressesApi` (`frontend/src/lib/api/addresses.ts`) and `ProfilePage.tsx:98-109,226-294` implement list, create, update, set-default, and delete in API mode; `CheckoutPage.tsx:133-138,270-303` lists saved addresses and selects default address in API mode.
- **What is incomplete:**
  - **Unhandled 500 `IntegrityError` on deleting a quoted address:** `checkout_quotes.address_id` has `FK ... ON DELETE RESTRICT` (`0005_checkout_orders_payments_schema.py:92`). Once a customer requests a checkout quote for an address, `DELETE /api/v1/addresses/{address_id}` (`profile_service.delete_address`) crashes with an unhandled `IntegrityError` (`500`).
  - **`ProfilePage.tsx` Add Address modal leaks demo data in API mode:** `handleOpenAddAddress` (`lines 175-179`) pre-fills `name: currentCustomer.name`, `mobile: currentCustomer.mobile` from demo `AppStoreContext` and hardcodes `city: 'Gurugram'`, `pinCode: '122002'`.
  - **No inline Add Address on `CheckoutPage.tsx` in API mode:** Users with 0 addresses (`lines 211-222`) are redirected to `/profile` instead of inline creation; `CheckoutPage.tsx:133` calls `apiClient.get('/addresses')` directly rather than `addressesApi.list()`.
  - **Default address edge cases & race conditions:** Deleting the default address does not promote a fallback address; creating a first address with `is_default=False` leaves no default; concurrent `is_default=True` requests lack row locking and can hit `uq_addresses_default_per_user` (`500`).
- **What remains to be done:**
  - Resolve `checkout_quotes.address_id` `ON DELETE RESTRICT` conflict (soft-delete/archive addresses or `ON DELETE SET NULL` / `409` handling).
  - Serialize default-address switches per user (`FOR UPDATE` on `users` row or `IntegrityError` retry) and define default fallback on deletion.
  - Fix `ProfilePage.tsx` `handleOpenAddAddress` demo prefill and add inline address creation on `CheckoutPage.tsx` in API mode via `addressesApi`.
  - Add live-DB service/API tests for `addresses` CRUD + ownership isolation + quote-reference delete behavior, and frontend tests.
- **Frontend evidence:**
  - `frontend/src/lib/api/addresses.ts`, `pages/store/ProfilePage.tsx:47-59,100,173-185,226-294`, `pages/store/CheckoutPage.tsx:133,211-222,270-303`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/addresses.py:17-54`, `schemas/address.py:6-43`, `services/profile.py:110-197`, `repositories/addresses.py:11-59`, `models/address.py`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0003_identity_schema.py:91-154`: `addresses`, `ck_addresses_pincode_six_digits`, `uq_addresses_default_per_user`.
  - `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py:88-93`: `fk_checkout_quotes_address_id_addresses` (`ON DELETE RESTRICT`).
- **API evidence:**
  - `GET /api/v1/addresses` (`200`), `POST /api/v1/addresses` (`201`), `PATCH /api/v1/addresses/{address_id}` (`200`/`404`), `DELETE /api/v1/addresses/{address_id}` (`204`/`404`, or `500` if quoted). Contract matches `addresses.ts`; `docs/features_implementation.md:372` had proposed `PUT /addresses/{id}/default` whereas both FE and BE converged on `PATCH /addresses/{id}`.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/integration/test_auth_api.py:152-207` (mocked-DB `TestClient`); `test_identity_persistence.py:378-502,659-693` (live-PostgreSQL address tests); `test_orders_payments_persistence.py:517-520` explicitly proves `db_session.delete(address)` raises `IntegrityError` when referenced by `CheckoutQuote`. Missing: live-DB `profile_service` ownership/concurrency tests and frontend tests.
- **Security/production gaps:**
  - `ON DELETE RESTRICT` from `checkout_quotes.address_id` causes `500 IntegrityError` on `DELETE /api/v1/addresses/{id}` after any quote is generated; unhandled `IntegrityError` on concurrent `is_default=True`; FE/BE phone validation mismatch (`[6-9]\d{9}` vs `min_length=6`).
- **Blockers or decisions:**
  - Decide address deletion policy when referenced by historical `checkout_quotes` (soft-delete vs `ON DELETE SET NULL`) and whether deleting a default address auto-promotes another.
- **Next implementation step:**
  - Satwik (`backend/**`): Fix `checkout_quotes` address deletion conflict and lock user row on default switch. Santosh (`frontend/**`): Fix `ProfilePage.tsx` `handleOpenAddAddress` demo leakage and add inline address creation in `CheckoutPage.tsx` API mode via `addressesApi`.
- **Evidence classification:**
  - `CONFIRMED FACT`: Full CRUD and default-address endpoints, repository ownership scoping, DB constraints, and `ProfilePage.tsx` API wiring are implemented.
  - `REPOSITORY EVIDENCE`: `0005_checkout_orders_payments_schema.py:92` sets `ON DELETE RESTRICT` while `services/profile.py:196` hard-deletes; `ProfilePage.tsx:176-177` pre-fills demo `currentCustomer` fields.
  - `MISSING WORK`: Safe deletion of quoted addresses, concurrent default-address serialization, inline checkout add-address in API mode, and live-DB service/API + frontend tests.

---

## F11 — Persistent shopping cart

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (authenticated backend cart persistence and API endpoints implemented; rich item display metadata, header badge sync, `ProductCard` increment behavior, stock hints, concurrency safety, and live-DB cart API tests remain incomplete).
- **What is implemented:**
  - Backend `GET /api/v1/cart`, `PUT /api/v1/cart/items/{variant_id}`, `DELETE /api/v1/cart/items/{variant_id}` in `backend/app/api/v1/endpoints/cart.py:17-44`.
  - `cart_service` (`services/cart.py`) and `carts_repo` (`repositories/carts.py`) verify active variant/product/category, upsert quantity (`1..100`), or remove lines.
  - PostgreSQL `carts` (unique `user_id`) and `cart_items` (unique `(cart_id, variant_id)`, `quantity >= 1`) in `0004_cart_inventory_schema.py:21-84`.
  - Frontend `ordersApi.getCart`, `upsertCartItem`, `removeCartItem` (`lib/api/orders.ts:99-121`) wired in `CartDrawer.tsx`, `CartPage.tsx`, `ProductCard.tsx`, and `ProductDetailPage.tsx` when `!demoMode`.
- **What is incomplete:**
  - **Raw `variant_id` UUIDs rendered in API-mode Cart UI:** `CartResponse` (`schemas/cart.py:14-25`) returns only `variant_id`, `quantity`, and `display_price`, lacking `product_id`, product name, variant label/unit, image URL, and availability/stock status. `CartDrawer.tsx:136` and `CartPage.tsx:164` display raw UUID strings to shoppers.
  - **`ProductCard.tsx` overwrites cart quantity to `1` in API mode:** `ProductCard.tsx:61` hardcodes `cartQty = 0` in API mode, so clicking `Add` (`line 104`) calls `upsertCartItem(singleVariantId, 1)`, resetting existing quantities back to `1`.
  - **`StoreHeader.tsx` ignores API cart:** `StoreHeader.tsx:26,322-327` always shows demo `AppStoreContext` `cartCount`/`cartTotal`.
  - **No stock validation / stale item surfacing:** `get_cart` does not flag inactive/out-of-stock items, and `PUT` does not check `InventoryBalance` (`on_hand - reserved`).
  - **Concurrency / `IntegrityError` risk:** `carts_repo.get_or_create_cart` (`repositories/carts.py:23-31`) uses select-then-insert without `ON CONFLICT` or `IntegrityError` handling (note `upsert_cart_item` was tested in `test_inventory_concurrency.py`, while `get_or_create_cart` select-then-insert remains unprotected under concurrent first cart creation).
  - **No guest-cart / login-merge flow** (`POST /api/v1/cart/merge` absent).
- **What remains to be done:**
  - Enrich `CartLine` DTO (coordinated FE/BE fixture update) with product name, variant label/unit, image URL, and `available`/stock hint, and render rich items + subtotal in `CartDrawer.tsx` and `CartPage.tsx`.
  - Add shared frontend cart state/synchronization for API mode so `StoreHeader.tsx` and `ProductCard.tsx` reflect real cart quantities and increment properly.
  - Use PostgreSQL `ON CONFLICT` / `IntegrityError` handling in `carts_repo.get_or_create_cart` and add stock availability hints/checks.
  - Decide guest-cart vs authenticated-only policy; add live-DB service/API tests and frontend tests.
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:15-26,99-121`, `components/storefront/CartDrawer.tsx:41-156` (`item.variant_id` at `136`), `pages/store/CartPage.tsx:56-202` (`item.variant_id` at `164`), `components/storefront/ProductCard.tsx:61,104`, `pages/store/ProductDetailPage.tsx:176,200`, `components/storefront/StoreHeader.tsx:26`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/cart.py:17-44`, `schemas/cart.py:8-25`, `services/cart.py:35-87`, `repositories/carts.py:13-87`, `models/cart.py`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0004_cart_inventory_schema.py:21-84`: `carts` (`uq_carts_user_id`, `fk_carts_user_id_users` `CASCADE`) and `cart_items` (`uq_cart_items_cart_id_variant_id`, `ck_cart_items_quantity_positive`).
- **API evidence:**
  - `GET /api/v1/cart` -> `CartResponse` (`200`/`401`), `PUT /api/v1/cart/items/{variant_id}` (`{quantity: 1..100}`) -> `CartResponse` (`200`/`401`/`404`/`422`), `DELETE /api/v1/cart/items/{variant_id}` -> `204` (`204`/`401`). Matches `orders.ts` verbatim, but DTO lacks display metadata.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/integration/test_checkout_api.py:52-87` (mocked-DB `TestClient` monkeypatching `cart_service`); `backend/tests/test_cart_inventory_persistence.py:255-395` (`9 passed` live-PostgreSQL suite, `BASELINE_TESTS.md`); `test_inventory_concurrency.py` tests cart item `ON CONFLICT` concurrency. Missing: live-DB cart HTTP endpoint tests and frontend tests.
- **Security/production gaps:**
  - Race condition in `carts_repo.get_or_create_cart` (`500 IntegrityError` on concurrent first cart creation); `ProductCard.tsx:104` overwrites cart quantity to `1` in API mode; no stock check/cap on cart `PUT` beyond `le=100`.
- **Blockers or decisions:**
  - Decide guest-cart/login-merge policy and approve extended `CartLine` display fields (`name`, `variant_label`, `unit`, `image_url`, `available`).
- **Next implementation step:**
  - Satwik (`backend/**`): Make `carts_repo.get_or_create_cart` race-safe (`ON CONFLICT`), enrich `CartLine` DTO (with FE agreement), and add live-DB cart API tests. Santosh (`frontend/**`): Sync API cart state into a shared store/hook so `StoreHeader.tsx`, `ProductCard.tsx`, `CartDrawer.tsx`, and `CartPage.tsx` show product names/images, accurate counts, and increment cleanly.
- **Evidence classification:**
  - `CONFIRMED FACT`: Backend cart CRUD endpoints, schemas, `carts`/`cart_items` tables, and `ordersApi` cart methods are implemented and contract-aligned.
  - `REPOSITORY EVIDENCE`: `CartDrawer.tsx:136` and `CartPage.tsx:164` display `item.variant_id`; `ProductCard.tsx:61,104` overwrites quantity to `1`; `StoreHeader.tsx:26` reads demo `cartCount`; `repositories/carts.py:23-31` lacks `ON CONFLICT`.
  - `MISSING WORK`: Rich cart item metadata, shared frontend API cart state, `get_or_create_cart` concurrency safety, stock hint validation, and live-DB cart API + frontend tests.

---

## F14 — Cart totals, coupon and checkout quote

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (server-side advisory quote persistence and line-item/stock validation implemented; coupon, delivery fee, tax, and wallet calculations are hardcoded to zero and `CartPage` API mode lacks pricing/coupon UI).
- **What is implemented:**
  - Backend `POST /api/v1/checkout/quote` (`endpoints/checkout.py:55-76`) computes `CheckoutQuote` + `CheckoutQuoteItem` rows (`services/checkout.py:200-314`) in integer paise (`subtotal_minor`, `total_minor`, `amount_due_minor`), validating user/address ownership, active variant/product/category, INR currency, and available inventory (`on_hand - reserved`) into `issues[]` with a 10-minute `expires_at` and zero stock locking.
  - DB tables `checkout_quotes` and `checkout_quote_items` in `0005_checkout_orders_payments_schema.py:30-209`.
  - Frontend `ordersApi.getCheckoutQuote` (`orders.ts:123-126`) and `CheckoutPage.tsx` API mode (`lines 159-188, 305-391`) display server-calculated items, breakdown fields, `issues[]`, expiry warning, and `Refresh Quote`.
- **What is incomplete:**
  - **Hardcoded zero fees/discounts/tax/wallet:** `create_checkout_quote` (`services/checkout.py:301-306`) hardcodes `discount_minor=0`, `delivery_fee_minor=0`, `tax_minor=0`, `wallet_applied_minor=0`.
  - **Silent drop of `QuoteRequest` inputs:** `QuoteRequest` (`schemas/checkout.py:14-16`) accepts `slot_id`, `coupon_code`, and `wallet_amount_minor`, **but `endpoints/checkout.py:20-30,70-74` ignores them**.
  - **Pricing unit tests missing:** `backend/tests/unit/test_pricing.py` is **`0 B`**.
  - **Frontend API-mode gaps:** `CartPage.tsx:148-201` shows no subtotal, free-delivery bar, or coupon input in API mode; `CheckoutPage.tsx` omits coupon input / wallet toggle and only passes `{ address_id: apiAddressId }`; an empty cart on `/checkout` triggers `422 Cart is empty.` (`ErrorState` instead of `EmptyState`); `isQuoteExpired` (`CheckoutPage.tsx:223`) is not updated by a live timer.
- **What remains to be done:**
  - Confirm pricing rules (delivery fee, free-delivery threshold, GST/tax rounding, coupon stacking, wallet cap) and implement authoritative server pricing module (`test_pricing.py` populated).
  - Wire `coupon_code`, `wallet_amount_minor`, and `slot_id` through `endpoints/checkout.py` -> `services/checkout.py` (or reject unsupported non-null fields cleanly until enabled).
  - Improve `CartPage.tsx` API mode (subtotal/summary) and `CheckoutPage.tsx` API mode (empty-cart handling, expiry timer, coupon input once backed).
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:28-53,123-126`, `pages/store/CheckoutPage.tsx:159-188,223,305-391`, `pages/store/CartPage.tsx:148-201`, `config/pricing.ts:21-58` (demo-only).
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/checkout.py:20-76`, `schemas/checkout.py:10-42`, `services/checkout.py:200-314`, `models/checkout_quote.py`, `backend/tests/unit/test_pricing.py` (`0 B`).
- **Database evidence:**
  - `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py:30-209`: `checkout_quotes` and `checkout_quote_items` with non-negative `*_minor` checks, `currency_iso_upper`, `issues_array`, and `expires_at` index.
- **API evidence:**
  - `POST /api/v1/checkout/quote` -> `QuoteResponse` (`200`/`401`/`403`/`404`/`422`). Response fields match `orders.ts`, **but** request fields `slot_id`, `coupon_code`, and `wallet_amount_minor` are silently ignored by the backend.
- **External-service status:**
  - None required (owner tax/pricing rules needed).
- **Testing evidence:**
  - `backend/tests/integration/test_checkout_api.py:89-171` (mocked-DB `TestClient` monkeypatching `_run_quote_sync`); `test_orders_payments_persistence.py:407-553`, `test_orders_payments_concurrency.py:280-318`, and `unit/test_order_transitions.py:728-766` (live-PostgreSQL quote persistence/advisory tests, all passed in `BASELINE_TESTS.md`). `tests/unit/test_pricing.py` is `0 B`; `0` frontend tests.
- **Security/production gaps:**
  - Silent acceptance of `coupon_code` and `wallet_amount_minor` with `discount_minor=0` / `wallet_applied_minor=0` can mislead external API clients; unbounded `checkout_quotes` accumulation without an expiry purge job.
- **Blockers or decisions:**
  - Owner confirmation on delivery fees, free-delivery threshold, GST/tax rules, coupon eligibility/stacking, and wallet caps (`F28`, `F29`).
- **Next implementation step:**
  - Satwik (`backend/**`): Coordinate with owner/`F28`/`F29` to wire `pricing`/`promotions`/`wallet` calculations into `create_checkout_quote` (or explicitly reject unsupported fields) and populate `tests/unit/test_pricing.py`. Santosh (`frontend/**`): Handle `422 Cart is empty` cleanly on `CheckoutPage.tsx` and add live quote-expiry timer.
- **Evidence classification:**
  - `CONFIRMED FACT`: `POST /api/v1/checkout/quote`, `checkout_quotes` persistence, stock/status issue reporting, and `CheckoutPage.tsx` quote rendering are implemented.
  - `CONTRADICTION`: `QuoteRequest` (`schemas/checkout.py:14-16`) accepts `slot_id`, `coupon_code`, and `wallet_amount_minor`, which `endpoints/checkout.py:20-30,70-74` and `services/checkout.py:301-306` silently ignore and hardcode to `0`.
  - `MISSING WORK`: Server-side coupon/delivery/tax/wallet calculation, `test_pricing.py`, empty-cart checkout UX, and frontend tests.

---

## F15 — Checkout and order creation

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial (atomic, deadlock-free, idempotent order creation with `SELECT ... FOR UPDATE` inventory reservation and strong PostgreSQL concurrency tests implemented; payment method allowlist, quote drift/totals integration, HTTP `201` status parity, and API-mode checkout UX gaps remain).
- **What is implemented:**
  - Backend `POST /api/v1/orders` (`endpoints/orders.py:97-138`) enforces `Idempotency-Key` header and delegates to `checkout_service.create_order_from_cart` (`services/checkout.py:317-623`).
  - Inside `execute_idempotent` (`scope="orders:create"`, 24h TTL, SHA-256 canonical `request_hash`), `create_order_from_cart` validates user active status, address ownership, optional `quote_id` existence/ownership/expiry; locks `Cart` `FOR UPDATE`; locks `InventoryBalance` rows in ascending `variant_id` order `FOR UPDATE`; recomputes prices from `ProductVariant.price_minor`; writes `Order`, `OrderItem` snapshots, `InventoryReservation` (`active`, 15-min TTL), `InventoryMovement` (`reserve`), `OrderStatusEvent`, `PaymentAttempt`, and clears cart lines.
  - COD orders initialize as `status="confirmed"`, `payment_status="cod_pending"`; non-COD initialize as `status="pending_payment"`, `payment_status="pending"`.
  - Frontend `ordersApi.createOrder` (`orders.ts:128-138`) sends `Idempotency-Key` header; `CheckoutPage.tsx` API mode (`lines 231-258`) creates COD orders and navigates to `/order-success/:orderId` only on server success.
- **What is incomplete:**
  - **Missing `payment_method` allowlist:** `create_order_from_cart` (`services/checkout.py:333-337`) accepts *any* non-empty string up to 32 chars (e.g., `"bogus"`).
  - **HTTP status code mismatch:** `create_order_from_cart` records `response_status=201` (`services/checkout.py:600`), whereas `POST /api/v1/orders` (`endpoints/orders.py:97`) always returns `200 OK` (ignoring `result.response_status`).
  - **Silent drop of `slot_id`, `coupon_code`, `wallet_amount_minor` & missing `quote_id` consistency check:** `CreateOrderRequest` (`schemas/order.py:15-18`) accepts `slot_id`, `coupon_code`, `wallet_amount_minor`, which `endpoints/orders.py` ignores (`discount_minor=0`, `delivery_fee_minor=0`, `tax_minor=0`, `wallet_applied_minor=0`). When `quote_id` is passed, `create_order_from_cart` does not verify `quote.address_id == address_id` or `quote.issues == []`, and `CheckoutPage.tsx:236` omits `quote_id` altogether.
  - **Frontend `Idempotency-Key` rotation on error:** `CheckoutPage.tsx:250-254` generates a brand-new UUID in the `catch` block, breaking idempotent replay after a network timeout if the first request actually succeeded on the server.
  - **Online payment & serviceability/slots not wired:** `CheckoutPage.tsx:239` hardcodes `payment_method: 'cod'` and lacks payment choice (`F25`), delivery slots (`F13`), PIN validation (`F12`), coupon/wallet (`F14`/`F28`/`F29`), and `payment_action` population (`endpoints/orders.py:40`).
  - **Reservation expiry worker scheduling:** `expire_stale_reservations` (`services/orders.py:447-592`) is implemented and tested, **but no background worker/cron triggers it periodically in production**.
- **What remains to be done:**
  - Enforce an allowlisted `payment_method` enum in `create_order_from_cart`, validate `quote.address_id == address_id`, propagate `result.response_status` (`201` on creation), and wire periodic `expire_stale_reservations` execution.
  - Integrate delivery fee, tax, coupon, wallet, serviceability, and delivery slot logic once unblocked/implemented.
  - Fix `CheckoutPage.tsx` API mode to pass `quote_id`, preserve `idempotencyKey` on transient network/5xx retries, and add payment/slot/coupon controls as backend supports them.
  - Add live-DB HTTP endpoint tests for `POST /api/v1/orders` and frontend checkout tests.
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:55-61,128-138`, `pages/store/CheckoutPage.tsx:120-124,231-258`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/orders.py:61-78,97-138`, `schemas/order.py:11-20,49-53`, `services/checkout.py:81-176,317-623`, `services/orders.py:447-592`, `models/{order,order_item,order_event,inventory_reservation,idempotency}.py`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py:211-747`: `orders`, `order_items`, `order_status_events`, `inventory_reservations` (partial unique `uq_inventory_reservations_order_variant`), `payment_attempts`, `idempotency_records` (`uq_idempotency_records_user_id_scope_idempotency_key`).
- **API evidence:**
  - `POST /api/v1/orders` with `Idempotency-Key` header -> `OrderDetail` (`200` currently vs `201` in `IdempotencyRecord`; `401`/`403`/`404`/`409`/`422`). Contract drift: `slot_id`, `coupon_code`, `wallet_amount_minor` dropped; `payment_action` always `None`; HTTP `200` vs `201`.
- **External-service status:**
  - COD requires no external gateway; online payment gateway (`F25`) is unselected/unimplemented.
- **Testing evidence:**
  - `backend/tests/test_orders_payments_concurrency.py` (`10 passed` live-PostgreSQL multi-threaded concurrency tests), `test_orders_payments_persistence.py` (`6 passed` live-PostgreSQL schema tests), `unit/test_order_transitions.py` (`19 passed` including COD creation & quote guard tests), and `integration/test_checkout_api.py:172-185` (mocked-DB `TestClient`), all verified in `BASELINE_TESTS.md`. Missing: live-DB HTTP `POST /orders` test and frontend checkout tests.
- **Security/production gaps:**
  - Arbitrary `payment_method` strings accepted without allowlist; `Idempotency-Key` regeneration on `catch` in `CheckoutPage.tsx` undermines retry safety; unenforced PIN serviceability (`F12`), slot capacity (`F13`), missing `quote.address_id` match check, and no scheduled runner for `expire_stale_reservations`.
- **Blockers or decisions:**
  - Payment gateway selection (`F25`), pricing/coupon/wallet rules (`F14`/`F28`/`F29`), and serviceability/slots (`F12`/`F13`) block full multi-method checkout, though COD checkout core is near-ready.
- **Next implementation step:**
  - Satwik (`backend/**`): Allowlist valid `payment_method` values in `create_order_from_cart`, propagate `result.response_status` (`201` on create), validate `quote.address_id == address_id`, and add live-DB HTTP `POST /orders` test. Santosh (`frontend/**`): Pass `quote_id` in `CheckoutPage.tsx` `createOrder`, and avoid rotating `idempotencyKey` on network/5xx retries.
- **Evidence classification:**
  - `CONFIRMED FACT`: Atomic transactional order creation, `FOR UPDATE` cart & sorted inventory locking, and `idempotency_records` replay/conflict are implemented and concurrency-tested against PostgreSQL.
  - `REPOSITORY EVIDENCE`: `services/checkout.py:333-337` accepts arbitrary `payment_method`; `endpoints/orders.py:97,129-138` returns `200` instead of `201` and drops `slot_id`/`coupon_code`/`wallet_amount_minor`; `CheckoutPage.tsx:236-254` omits `quote_id` and regenerates `idempotencyKey` on error.
  - `MISSING WORK`: Payment method allowlist, quote address/drift checks, pricing/serviceability/slot integration, periodic expiry worker, live-DB HTTP endpoint test, and frontend tests.

---

## F16 — Order confirmation and receipt

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (server-backed order confirmation page and immutable line-item totals work in API mode; receipt fields such as price breakdown, delivery address, slot, unit label, and payment method are missing from `OrderDetail` DTO and API-mode UI).
- **What is implemented:**
  - Backend `POST /api/v1/orders` and `GET /api/v1/orders/{order_id}` (`endpoints/orders.py:40-58,97-177`) return `OrderDetail` with `id`, `number`, `status`, `payment_status`, `total`, `created_at`, and immutable `items[]` (`variant_id`, `name`, `quantity`, `unit_price`, `line_total`).
  - Ownership strictly enforced by `orders_repo.get_user_order_by_id(db, current_user.id, parsed_order_id)` (`repositories/orders.py:36-47`), returning `404` on non-owned or invalid UUIDs.
  - Frontend `OrderSuccessPage.tsx` in API mode (`lines 35-161`) fetches `ordersApi.getOrderById(orderId)` on mount/reload, handles `401`/`404`/error states without fake fallback, and displays server `number`, `status`, `payment_status`, `items`, and `total`.
- **What is incomplete:**
  - **Missing receipt details in `OrderDetail` DTO & `OrderSuccessPage.tsx`:** Although `orders` and `order_items` tables persist `subtotal_minor`, `discount_minor`, `delivery_fee_minor`, `tax_minor`, `wallet_applied_minor`, `amount_due_minor`, `payment_method`, `address_snapshot`, and `unit_snapshot`, `_to_order_detail` (`endpoints/orders.py:40-58`) and `OrderDetail` (`schemas/order.py:49-53`; `orders.ts:72-81`) omit all of them.
  - `OrderSuccessPage.tsx` in API mode (`lines 116-160`) does not display delivery address, payment method label, subtotal/discount/delivery/tax breakdown, or per-item unit/unit-price (unlike demo mode `lines 217-290`).
  - Delivery slot cannot be shown until `F13` exists.
- **What remains to be done:**
  - Extend `OrderDetail` / `OrderLineItem` (coordinated FE/BE schema update) to serialize `subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `amount_due`, `payment_method`, `address_snapshot`, and item `unit`.
  - Render full receipt breakdown, delivery address, and payment method in `OrderSuccessPage.tsx` API mode.
  - Add live-DB HTTP ownership test for `GET /api/v1/orders/{order_id}` and frontend tests for `OrderSuccessPage`.
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:63-81,146-149`, `pages/store/OrderSuccessPage.tsx:27-161` (API mode) vs `163-313` (demo mode).
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/orders.py:40-58,162-177`, `schemas/order.py:28-53`, `repositories/orders.py:36-47`, `models/{order,order_item}.py`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py:211-428`: `orders` and `order_items` store full immutable snapshots (`address_snapshot`, `name_snapshot`, `sku_snapshot`, `unit_snapshot`, `*_minor`).
- **API evidence:**
  - `GET /api/v1/orders/{order_id}` -> `OrderDetail` (`200`/`401`/`404`). Matches `orders.ts:72-81`, but both omit breakdown/address fields already persisted in DB.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/integration/test_checkout_api.py:190-192` (mocked-DB `TestClient` monkeypatching `orders_repo.get_user_order_by_id`). Missing: live-DB HTTP ownership-isolation test and frontend tests.
- **Security/production gaps:**
  - Ownership check is enforced in `orders_repo.get_user_order_by_id`, though untested end-to-end against live DB via HTTP; missing receipt breakdown creates UX parity gap vs demo.
- **Blockers or decisions:**
  - Coordinate `OrderDetail` DTO expansion between Satwik and Santosh.
- **Next implementation step:**
  - Satwik + Santosh: Agree extended `OrderDetail` fixture (adding `subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `amount_due`, `payment_method`, `address_snapshot`, `item.unit`), serialize from `Order` in `_to_order_detail`, and render full receipt in `OrderSuccessPage.tsx` API mode.
- **Evidence classification:**
  - `CONFIRMED FACT`: `OrderSuccessPage.tsx` fetches `GET /api/v1/orders/{orderId}` in API mode with proper loading/404/error handling and no simulated success fallback.
  - `REPOSITORY EVIDENCE`: `orders` and `order_items` tables persist full totals, `address_snapshot`, and `unit_snapshot` (`0005:236-267,375`), while `_to_order_detail` (`endpoints/orders.py:40-58`) omits them.
  - `MISSING WORK`: Receipt breakdown/address fields in `OrderDetail` DTO & UI, live-DB HTTP ownership test, and frontend tests.

---

## F17 — Customer order list, detail, status timeline and cancellation

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial (backend cursor-paginated list, detail, transaction-safe pre-packed cancellation, restock/release, and `OrderStatusEvent` audit trail are implemented; API/UI status timeline, API-mode filters/breakdown/reason input, online-paid refund handling, and live-DB HTTP tests remain incomplete).
- **What is implemented:**
  - Backend `GET /api/v1/orders?cursor=&limit=` (`endpoints/orders.py:141-159`, `repositories/orders.py:12-33`), `GET /api/v1/orders/{order_id}` (`endpoints/orders.py:162-177`, `repositories/orders.py:36-47` scoped to `current_user.id`), and `POST /api/v1/orders/{order_id}/cancel` (`endpoints/orders.py:180-205` -> `orders_service.cancel_order` `services/orders.py:415-444`), locking the order `FOR UPDATE`, enforcing pre-`packed` cutoff (`CANCELLABLE_ORDER_STATUSES = {"pending_payment", "confirmed", "processing"}`), releasing active or restocking captured reservations, recording `cancellation_reason`, and appending an `OrderStatusEvent`.
  - Frontend `ordersApi.getOrders`, `getOrderById`, `cancelOrder` (`orders.ts:140-157`), `OrdersPage.tsx:34-152` (API-mode paginated list with `"Load more orders"`), and `OrderDetailPage.tsx:40-209` (API-mode badges, line items, total, and `Cancel Order` with `ConfirmDialog` for cancellable statuses).
- **What is incomplete:**
  - **Status timeline is missing from both API response and API-mode UI:** `order_status_events` rows are persisted on every transition (`services/checkout.py:561`, `services/orders.py:401`), **but `OrderDetail` (`schemas/order.py`), `orders_repo.get_user_order_by_id` (`repositories/orders.py:45`), and `_to_order_detail` never load or return `status_events`**, and `OrderDetailPage.tsx` API mode (`lines 144-208`) has no timeline.
  - **API-mode `OrderDetailPage.tsx` lacks details & features present in demo mode:** missing price breakdown (`subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `amount_due`), delivery address snapshot, payment method, cancellation reason input (hardcodes `'Customer cancelled'` at `line 105`), Reorder action, and Help action.
  - **`OrdersPage.tsx` API mode lacks filters/search** (demo mode `lines 200-232`) and **`AccountPage.tsx` never loads API orders** (`customerOrders = []` at `line 95`).
  - **Cancelled online-paid order refund gap:** `orders_service.cancel_order` restocks captured inventory, **but leaves `order.payment_status == "captured"` untouched** (no refund initiation—tied to `F27`).
  - **Offset-based cursor pagination:** `orders_repo.list_user_orders` uses offset cursor (`repositories/orders.py:20`) rather than keyset `(created_at, id)` using `ix_orders_user_id_created_at_id`.
- **What remains to be done:**
  - Eager-load `Order.status_events` in `get_user_order_by_id` and expose `status_events` (plus totals breakdown & `address_snapshot`) in `OrderDetail` DTO.
  - Render fulfillment status timeline, address/payment details, breakdown, and optional cancellation reason input in `OrderDetailPage.tsx` API mode; wire `AccountPage.tsx` recent orders to `ordersApi.getOrders`.
  - Integrate refund trigger/reconciliation when cancelling a `captured` order (`F27`); switch `list_user_orders` to keyset pagination; add live-DB HTTP endpoint tests and frontend tests.
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:63-81,140-157`, `pages/store/OrdersPage.tsx:34-152` vs `154-308`, `pages/store/OrderDetailPage.tsx:40,101-114,116-209` vs `211-567`, `pages/store/AccountPage.tsx:93-95`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/orders.py:141-205`, `repositories/orders.py:12-47`, `services/orders.py:27-51,276-444`, `models/{order,order_item,order_event}.py`.
- **Database evidence:**
  - `backend/migrations/versions/20261205_0005_checkout_orders_payments_schema.py`: `orders` (`ix_orders_user_id_created_at_id`, `cancellation_reason`), `order_items`, `order_status_events` (`ix_order_status_events_order_id_created_at_id`, `from_status_valid`, `to_status_valid`).
- **API evidence:**
  - `GET /api/v1/orders` (`200`/`401`), `GET /api/v1/orders/{order_id}` (`200`/`401`/`404`), `POST /api/v1/orders/{order_id}/cancel` (`200`/`401`/`404`/`409`). Backend `PaginatedList` also emits `has_more` and `total_count` (`schemas/common.py:20-21`) absent from FE `PaginatedList<T>` (`types.ts:11-14`).
- **External-service status:**
  - None required for basic order timeline/cancellation (refund gateway belongs to `F27`).
- **Testing evidence:**
  - `backend/tests/unit/test_order_transitions.py` (`19 passed` live PostgreSQL + unit state-machine tests, `BASELINE_TESTS.md`), `backend/tests/test_orders_payments_concurrency.py` (`10 passed` live PostgreSQL cancel/restock/COD-race tests), and `tests/integration/test_checkout_api.py:186-199` (mocked-DB `TestClient`). Missing: live-DB HTTP endpoint tests for `/orders*` and frontend tests.
- **Security/production gaps:**
  - Cancelling a `captured` (online-paid) order does not initiate or record a refund; offset cursor pagination can skip/duplicate rows under concurrent inserts.
- **Blockers or decisions:**
  - Refund policy/gateway (`F27`) for online-paid cancellations; coordinate `OrderDetail` timeline/breakdown schema expansion.
- **Next implementation step:**
  - Satwik (`backend/**`): Eager-load `Order.status_events` in `orders_repo.get_user_order_by_id`, add `status_events` + breakdown/address to `OrderDetail`, switch `list_user_orders` to keyset pagination, and add live-DB HTTP order tests. Santosh (`frontend/**`): Render timeline, breakdown, address, and cancellation reason in `OrderDetailPage.tsx` API mode, and load recent orders in `AccountPage.tsx`.
- **Evidence classification:**
  - `CONFIRMED FACT`: Order list, detail, and pre-`packed` cancellation endpoints, state machine, reservation release/restock, and `OrderStatusEvent` audit writes are implemented and DB-tested.
  - `REPOSITORY EVIDENCE`: `repositories/orders.py:42-46` omits `status_events` and `endpoints/orders.py:40-58` omits `status_events`/breakdowns; `OrderDetailPage.tsx:144-208` renders no timeline in API mode; `AccountPage.tsx:95` hardcodes `[]`.
  - `MISSING WORK`: API/UI status timeline, API-mode order filters/reason input/receipt breakdown, online-paid cancellation refund integration, keyset pagination, live-DB HTTP tests, frontend tests.

---

## F18 — Owner/admin authentication and protected admin area

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (shared session auth, `require_admin` RBAC, and API-mode login/layout guard exist; owner provisioning script, API-mode topbar logout, single-device session enforcement, and admin auth tests are incomplete).
- **What is implemented:**
  - Backend enforces server-side RBAC on all 11 mounted `/api/v1/admin/*` route handlers via `require_admin` (`backend/app/api/dependencies.py:25-31`), resolving the `affo_session` HttpOnly cookie via `get_current_user` -> `auth_service.authenticate_session_token` (`services/auth.py:145-172`) and returning `403 forbidden` when `current_user.role != "admin"`.
  - Shared `POST /api/v1/auth/login` (`endpoints/auth.py:41-50`) authenticates `role="admin"` users via PBKDF2-HMAC-SHA256 (`core/security.py:24-42`) and sets `affo_session` (`HttpOnly`, `SameSite=Lax`, `Secure=(app_env=="production")`).
  - Frontend `AdminLoginPage.tsx:40-56` calls `authApi.login()` in API mode, verifies `user.role === 'admin'` (logging out non-admins), and redirects on success; `AdminLayout.tsx:29-92` verifies `authApi.getMe()` (`me.role === 'admin'`) before rendering `<Outlet />`.
- **What is incomplete:**
  - `backend/scripts/create_owner.py` is **`0 B` (empty)** and `/api/v1/auth/register` hardcodes `role="customer"` (`services/auth.py:82`), leaving no script or CLI to provision an initial owner account without raw SQL.
  - `AdminTopbar.tsx:82-86` `handleLogout` only dispatches demo `{ type: 'SET_ADMIN_AUTH', payload: false }` and **never calls `authApi.logout()` in API mode**, leaving the backend `affo_session` cookie active after clicking Logout.
  - `AdminTopbar.tsx:69,89-96,162-201,222-240` and `AdminSidebar.tsx:23,32,38` read demo `AppStoreContext` (`products`, `orders`, `lowStockProducts`, `pendingOrdersCount`), hardcode `"owner@annapurna.demo"`, and expose `"Reset Demo Data"` / `"Interactive Demo Guide"` even in API mode; `AdminLayout.tsx:173` still renders `"In-Browser State Synchronizer"` in footer.
  - `backend/app/models/admin_session.py` is **`0 B`**; no separate `/api/v1/admin/auth/*` endpoints exist; single-device session revocation (`docs/features_implementation.md:620`) is unimplemented (`_create_user_session` allows unlimited concurrent sessions).
- **What remains to be done:**
  - Implement `backend/scripts/create_owner.py` with idempotent CLI provisioning and strong password validation.
  - Wire `AdminTopbar.tsx` logout to `authApi.logout()` in API mode, hide demo-only controls when `!isDemoMode()`, and remove `AppStoreContext` dependencies from `AdminSidebar` / `AdminTopbar` in API mode.
  - Decide whether single-device admin session revocation is required, add login rate limiting, and add `401`/`403` integration tests against real PostgreSQL sessions + frontend admin auth tests.
- **Frontend evidence:**
  - `frontend/src/App.tsx:88-103`, `pages/admin/AdminLoginPage.tsx:19-57`, `components/admin/AdminLayout.tsx:15-92,173`, `components/admin/AdminTopbar.tsx:82-86,222-240`, `components/admin/AdminSidebar.tsx:23-39`, `store/AppStoreContext.tsx:122,145` (`isAdminLoggedIn: true` default in demo mode).
- **Backend evidence:**
  - `backend/app/api/dependencies.py:15-31`, `endpoints/auth.py:16-67`, `services/auth.py:35-45,94-172`, `models/admin_session.py` (`0 B`), `scripts/create_owner.py` (`0 B`).
- **Database evidence:**
  - `users` (`role IN ('customer', 'admin')`, `status IN ('active', 'suspended', 'pending_deletion', 'deleted')`, `ix_users_role_status`) and `user_sessions` (`token_hash` unique, `expires_at`, `revoked_at`) in `0003_identity_schema.py:21-89,156-187`. No `admin_sessions` table exists.
- **API evidence:**
  - Uses shared `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/me`. No `/api/v1/admin/auth/*` endpoints exist (consistent with `authApi`, though `docs/features_implementation.md:611` proposed dedicated admin auth routes).
- **External-service status:**
  - None required; MFA provider unselected/not configured (`docs/features_implementation.md:616`).
- **Testing evidence:**
  - `backend/tests/integration/test_admin_api.py:54-90` (mocked-DB `TestClient` verifying `403 forbidden` across all 11 admin endpoints for `role="customer"`); `tests/integration/test_auth_api.py:152-213` (mocked `require_admin`). Missing: `401` unauthenticated test on `/api/v1/admin/*`, live-DB `login_user` test for `role="admin"`, single-session tests, and frontend tests.
- **Security/production gaps:**
  - Backend session not revoked on admin logout in API mode (`AdminTopbar.tsx:82-86`); no login rate limiting/lockout; no CSRF token beyond `SameSite=Lax` + CORS allowlist; no single-device session revocation.
- **Blockers or decisions:**
  - Owner provisioning credentials/workflow and single-device session revocation vs multi-device access decision (`docs/features_implementation.md:620-624`).
- **Next implementation step:**
  - Satwik (`backend/**`): Implement `backend/scripts/create_owner.py` + `401`/`403` admin auth live-DB tests. Santosh (`frontend/**`): Wire `AdminTopbar.tsx` `handleLogout` to `authApi.logout()` and guard demo-only topbar/sidebar widgets behind `isDemoMode()`.
- **Evidence classification:**
  - `CONFIRMED FACT`: `require_admin` RBAC protects all mounted `/api/v1/admin/*` routes (`dependencies.py:25-31`).
  - `REPOSITORY EVIDENCE`: `AdminLoginPage.tsx:40-56`, `AdminLayout.tsx:29-92`, `AdminTopbar.tsx:82-86`, `scripts/create_owner.py` (`0 B`), `models/admin_session.py` (`0 B`).
  - `MISSING WORK`: Owner bootstrap script, API-mode logout call in `AdminTopbar.tsx`, single-device session revocation, login rate limiting, `401` admin route tests, frontend tests.

---

## F19 — Product CRUD, duplication and bulk editing

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (single-product create and patch API endpoints exist with basic API-mode pages; duplication, bulk editing, delete/archive, admin read/inactive-product listing, multi-variant editing, and Rules-of-Hooks/form-bug fixes remain incomplete).
- **What is implemented:**
  - Backend `POST /api/v1/admin/products` and `PATCH /api/v1/admin/products/{product_id}` (`endpoints/admin_products.py:32-194`, mounted in `router.py:32`, guarded by `require_admin`) create/update a `Product` + primary `ProductVariant` + primary `ProductMedia`, initializing `InventoryBalance(on_hand=0, reserved=0)` on creation without mutating stock on edit.
  - Frontend `AdminProductsPage.tsx:39-68`, `AdminProductNewPage.tsx`, `AdminProductEditPage.tsx:25-91`, and `ProductForm.tsx:90-113` have API-mode branches calling `catalogueApi.getProducts`, `getProductById`, `createAdminProduct`, and `updateAdminProduct`.
  - Demo mode in `AdminProductsPage.tsx:70-489` and `BulkActionToolbar.tsx:1-333` provides search, filters, sorting, pagination, single delete + undo, and bulk price/stock/category/status/delete mutations in `AppStoreContext`.
- **What is incomplete:**
  - **Duplication is absent everywhere** — neither backend (`admin_products.py`) nor frontend (`AdminProductsPage.tsx`, `BulkActionToolbar.tsx`) implements product duplication, even in demo mode.
  - **Bulk editing is demo-only** — `AdminProductsPage.tsx:39-68` API-mode branch renders a bare list with only `Add Produce` and `Edit` buttons (no `BulkActionToolbar`, search, filters, sorting, pagination, or delete).
  - **Critical API-mode `ProductForm.tsx` bugs:** (1) `ProductForm.tsx:52,221-225` populates Category `<select>` from demo `useAppStore()` IDs (`'cat-fruits'`), guaranteeing `422 Invalid category_id` in API mode; (2) `ProductForm.tsx:81-87,321-330` sets `imagePreview` to `URL.createObjectURL(file)` (`blob:...`) and sends that ephemeral `blob:` URL as `image_url`; (3) `ProductForm.tsx:24-25,92-100` collects `stockQuantity` and `compareAtPrice` in UI then silently drops both in API mode.
  - **React Rules-of-Hooks violation in `AdminProductsPage.tsx`:** `if (!demoMode) { ... return ... }` (`lines 39-68`) appears **before** `useState` (`lines 70-80`) and `useMemo` (`lines 83,116`).
  - **Inactive/draft products cannot be viewed or edited in API mode:** `AdminProductsPage.tsx` uses public `useCatalogueData()` (`GET /api/v1/products`) and `AdminProductEditPage.tsx` calls public `catalogueApi.getProductById()` (`GET /api/v1/products/{id}`), both active-only (`get_active_product_by_id`), so setting `is_active: false` makes the product vanish (`404`) from admin edit; `AdminProductEditPage.tsx:43-44` also hardcodes `stockQuantity: 0` and `isActive: true`.
  - Backend `admin_products.py` has no `GET /admin/products` or `{id}`, no `DELETE /admin/products/{id}`, no multi-variant management, no `AuditEvent` logging, and no `image_url` URL-scheme validation (`integrations/media/base.py` is `0 B`).
- **What remains to be done:**
  - Add `GET /api/v1/admin/products` & `GET /api/v1/admin/products/{id}` (including `draft`/`inactive` products), plus `DELETE`/archive, `duplicate`, and `bulk` endpoints after finalizing bulk atomic/partial-failure rules.
  - Fix `ProductForm.tsx` to load categories via `catalogueApi.getCategories()`, validate/reject `blob:` URLs, and hide demo-only `stockQuantity`/`compareAtPrice` inputs in API mode; move `AdminProductsPage.tsx` hooks above `if (!demoMode)` return and add API-mode search/filter/pagination/bulk UI.
  - Add real-DB integration tests for `admin_products.py` success, `IntegrityError` (`unit` duplicate), validation, and `404` paths, plus frontend tests.
- **Frontend evidence:**
  - `frontend/src/pages/admin/AdminProductsPage.tsx:39-119,121-489`, `AdminProductNewPage.tsx:4-6`, `AdminProductEditPage.tsx:25-91`, `components/admin/ProductForm.tsx:52,81-113,217-226`, `components/admin/BulkActionToolbar.tsx:1-333`, `lib/api/catalogue.ts:19-27,82-96`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/admin_products.py:32-194` (mounted in `router.py:32`), `schemas/admin.py:10-32`, `integrations/media/base.py` (`0 B`).
- **Database evidence:**
  - `categories`, `products` (`status IN ('draft','active','archived')`), `product_variants`, `product_media` (`0002_catalogue_schema`), `inventory_balances` (`0004`). No `audit_events` table.
- **API evidence:**
  - `POST /api/v1/admin/products` & `PATCH /api/v1/admin/products/{id}` match `AdminProductPayload`/`catalogueApi`, except missing `compare_at_price`, bulk, duplicate, delete, and admin list/detail routes.
- **External-service status:**
  - Media/image upload storage provider unselected (`Cloudflare R2` candidate only); `integrations/media/base.py` is `0 B`.
- **Testing evidence:**
  - `backend/tests/integration/test_admin_api.py:61-72` (mocked-DB `403` RBAC checks only). Missing: `201`/`200`/`422`/`404` tests for `admin_products.py`, DB persistence tests for product/variant creation, and frontend form/page tests.
- **Security/production gaps:**
  - Rules-of-Hooks violation in `AdminProductsPage.tsx`; `admin_products.py` accepts arbitrary `image_url` strings (`blob:`/`javascript:`/`data:`) and risks unhandled `IntegrityError` (`500`) on duplicate `unit` in `PATCH`; zero `AuditEvent` logging.
- **Blockers or decisions:**
  - Image storage/upload vendor (R2 vs bundled assets) and bulk operation partial-failure vs atomic semantics (`docs/features_implementation.md:646-650`).
- **Next implementation step:**
  - Santosh (`frontend/**`): Fix `AdminProductsPage.tsx` hook ordering and wire `ProductForm.tsx` categories to `catalogueApi.getCategories()` without `blob:` URLs. Satwik (`backend/**`): Add `GET /api/v1/admin/products` (+ `{id}`), `image_url` validation, `IntegrityError` handling, and real-DB tests.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `admin_products.py:32-194`, `AdminProductsPage.tsx:39-119`, `AdminProductEditPage.tsx:33-47`, `ProductForm.tsx:52,84,90-107`, `BulkActionToolbar.tsx`.
  - `CONFIRMED FACT`: `ProductForm.tsx` sends demo category IDs and `blob:` URLs in API mode; inactive products vanish (`404`) from `AdminProductEditPage`.
  - `MISSING WORK`: Duplicate endpoint/UI, API-mode bulk edit, delete/archive, admin product list/detail endpoints, media adapter, `admin_products` success tests, frontend tests.

---

## F20 — Inventory, stock adjustment, low-stock and availability

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial backend concurrency/ledger (core Postgres `InventoryBalance` / `InventoryMovement` / `InventoryReservation` locking and admin endpoints are implemented and concurrency-tested; API-mode filtering/low-stock alerting, movement history read API, pagination, and `test_inventory_rules.py` remain incomplete).
- **What is implemented:**
  - Backend `GET /api/v1/admin/inventory` and `POST /api/v1/admin/inventory/adjustments` (`endpoints/admin_inventory.py:23-55`, mounted in `router.py:33`, guarded by `require_admin`).
  - `backend/app/services/inventory.py:19-105` lists variants with `on_hand`/`reserved` and performs atomic `FOR UPDATE` stock adjustments (`adjust_inventory`), rejecting `delta == 0`, blank reason, `on_hand < 0`, or `on_hand < reserved`, and writing append-only `InventoryMovement` rows (`movement_type="admin_adjustment"`, `actor_user_id`).
  - Checkout & order services (`services/checkout.py:433-450,517-546`, `services/orders.py:116-592`) lock `InventoryBalance` in ascending `variant_id` order `FOR UPDATE` to reserve, capture, release, restock, and expire reservations safely.
  - Frontend `AdminInventoryPage.tsx:32-119` fetches `adminApi.getInventory()` in API mode and posts `adminApi.adjustInventory({ variant_id, delta, reason })` via modal.
- **What is incomplete:**
  - **React Rules-of-Hooks violation in `AdminInventoryPage.tsx`:** `if (!demoMode) { ... return ... }` (`lines 78-119`) precedes `useState` (`lines 121-129`) and `useMemo` (`line 131`).
  - API-mode `AdminInventoryPage.tsx:78-119` lacks search, category/stock-status filters, low-stock threshold indicators (`LOW_STOCK_THRESHOLD`), and exact-count `set` mode (demo mode only `lines 121-408`).
  - `AdminSidebar.tsx:23,38`, `AdminTopbar.tsx:27,69,179-195`, and `AdminDashboardPage.tsx:33,145-150,358-396` derive low-stock counts/alerts from demo `AppStoreContext`, NOT from `/api/v1/admin/inventory`.
  - Missing backend endpoints: `GET /api/v1/admin/inventory/{variant_id}/movements` and low-stock filtering/pagination on `GET /api/v1/admin/inventory` (currently returns unbounded `list[AdminInventoryItem]`).
  - `backend/app/repositories/inventory.py` is **`0 B`** (logic lives in `services/inventory.py`) and `backend/tests/unit/test_inventory_rules.py` is **`0 B`**.
- **What remains to be done:**
  - Fix Rules-of-Hooks ordering in `AdminInventoryPage.tsx` and add search, low-stock filter/badges, and movement history viewer in API mode.
  - Add paginated `GET /api/v1/admin/inventory` (`low_stock_only` filter) and `GET /api/v1/admin/inventory/{variant_id}/movements`.
  - Confirm owner low-stock threshold policy (currently hardcoded `10` in `frontend/src/types/index.ts:126` only).
  - Implement unit tests in `backend/tests/unit/test_inventory_rules.py` and live-DB integration tests for `inventory_service.adjust_inventory`, plus frontend tests.
- **Frontend evidence:**
  - `frontend/src/pages/admin/AdminInventoryPage.tsx:23-119,121-409`, `lib/api/admin.ts:11-32,84-97`, `types/index.ts:126-132`, `components/admin/{AdminSidebar,AdminTopbar}.tsx`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/admin_inventory.py:23-55`, `schemas/inventory.py:6-32`, `services/inventory.py:19-105`, `models/{inventory,inventory_movement}.py`, `repositories/inventory.py` (`0 B`), `tests/unit/test_inventory_rules.py` (`0 B`).
- **Database evidence:**
  - `inventory_balances` (`on_hand >= 0`, `reserved >= 0`, `reserved <= on_hand`) and `inventory_movements` (`movement_type IN ('admin_adjustment','reserve','release','capture','restock','expire')`, `reason ~ '\S'`) in `0004_cart_inventory_schema.py:86-188`; `inventory_reservations` in `0005_checkout_orders_payments_schema.py:485-551`.
- **API evidence:**
  - `GET /api/v1/admin/inventory` -> `AdminInventoryItem[]` and `POST /api/v1/admin/inventory/adjustments` -> `AdminInventoryAdjustmentResponse` match `admin.ts`. Missing movement history & pagination endpoints.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/test_inventory_concurrency.py` (`4 passed` live-PostgreSQL concurrency tests: zero oversell, concurrent adjustments, deterministic ascending locking, cart `ON CONFLICT`); `test_orders_payments_concurrency.py` (`10 passed`); `tests/integration/test_admin_api.py` (mocked-DB `GET/POST` inventory & `403` RBAC). `tests/unit/test_inventory_rules.py` is `0 B`; `0` frontend tests.
- **Security/production gaps:**
  - Rules-of-Hooks violation in `AdminInventoryPage.tsx`; `GET /api/v1/admin/inventory` is unpaginated; `AdminTopbar`/`AdminSidebar` display fake demo low-stock counts in API mode.
- **Blockers or decisions:**
  - Low-stock alert threshold policy (currently demo constant `10`) and per-variant threshold overrides (`docs/features_implementation.md:683`).
- **Next implementation step:**
  - Santosh (`frontend/**`): Fix `AdminInventoryPage.tsx` hook order and add search/low-stock filtering in API mode. Satwik (`backend/**`): Add `GET /api/v1/admin/inventory/{variant_id}/movements`, pagination, and `test_inventory_rules.py` unit tests.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `admin_inventory.py`, `services/inventory.py`, `models/{inventory,inventory_movement}.py`, `migrations/0004` & `0005`, `test_inventory_concurrency.py`, `AdminInventoryPage.tsx`.
  - `CONFIRMED FACT`: Backend prevents concurrent overselling and enforces `0 <= reserved <= on_hand` via DB check constraints and `FOR UPDATE` locking.
  - `MISSING WORK`: Movement history API/UI, low-stock threshold config & API-mode alerts, pagination, `test_inventory_rules.py`, Rules-of-Hooks fix in `AdminInventoryPage.tsx`.

---

## F21 — Admin dashboard and analytics

- **Status:** `PARTIAL`
- **Completion estimate:** Early-to-moderate (backend summary KPI endpoint and minimal API-mode KPI cards exist; charts, date-range/timezone analytics, top-products/category breakdowns, recent orders & low-stock dashboard panels in API mode, and real-DB report tests are incomplete).
- **What is implemented:**
  - Backend `GET /api/v1/admin/reports/summary` (`endpoints/admin_reports.py:20-26`, mounted in `router.py:36`, guarded by `require_admin`) calls `reports_repo.get_summary_metrics(db)` (`repositories/reports.py:21-49`) returning `total_orders`, `total_revenue` (sum of `Order.total_minor` excluding `cancelled`/`failed`), `pending_orders`, `active_products`, and `total_customers`.
  - Frontend `AdminDashboardPage.tsx:38-92` calls `adminApi.getSummary()` in API mode and renders 4 KPI cards (`Total Revenue`, `Total Orders`, `Pending Orders`, `Active Products`).
  - Frontend `AdminAnalyticsPage.tsx:33-90` calls `adminApi.getSummary()` in API mode and renders 3 KPI cards (`Total Orders`, `Total Revenue`, `Total Customers`) plus CSV export link (`adminApi.exportOrdersCsvUrl()`).
- **What is incomplete:**
  - **API-mode Dashboard & Analytics omit all charts, trends, and drilldowns:** In API mode, `AdminDashboardPage` has no weekly revenue chart, top-selling produce, recent orders table, or low-stock alerts, and omits `total_customers`; `AdminAnalyticsPage` has no date-range selector (`7d/30d/all`), revenue time-series chart, category breakdown, product breakdown, or status distribution.
  - **Demo-mode Analytics uses fabricated multipliers & hardcoded mock series:** `AdminDashboardPage.tsx:97-105` hardcodes `Mon: 1850 .. Sat: 5300`; `AdminAnalyticsPage.tsx:94-125` fabricates data using `multiplier = 2.8 | 4.5` and hardcoded `topProductsBarData`.
  - **React Rules-of-Hooks violation in `AdminAnalyticsPage.tsx`:** `if (!demoMode) { ... return ... }` (`lines 59-90`) precedes `useState` (`line 92`) and `useMemo` (`lines 96,109,117,128`). *(Note: `AdminOrdersPage.tsx:51-121` also exhibits the same Rules-of-Hooks early-return defect in the admin queue.)*
  - Backend `reports.py` (`total_revenue_minor` at `lines 25-29`) counts `cod_pending` and `pending_payment` orders as `total_revenue` without subtracting refunds or filtering collected payments, and lacks date-range / `Asia/Kolkata` parameters and time-series/category/product endpoints.
- **What remains to be done:**
  - Define gross vs net revenue (excluding unpaid COD/pending_payment / subtracting refunds), IST timezone boundaries, and analytics time-series/breakdown DTOs.
  - Add backend endpoints for date-filtered revenue trends, top products, category distribution, and status breakdown.
  - Fix `AdminAnalyticsPage.tsx` (and `AdminOrdersPage.tsx`) hook order and wire charts/recent-orders/low-stock panels on `AdminDashboardPage` & `AdminAnalyticsPage` to real API data.
  - Add live-DB tests for `reports_repo.get_summary_metrics` and frontend tests.
- **Frontend evidence:**
  - `frontend/src/pages/admin/AdminDashboardPage.tsx:38-92,94-400`, `pages/admin/AdminAnalyticsPage.tsx:33-90,92-366`, `lib/api/admin.ts:43-49,104-107`, `pages/admin/AdminOrdersPage.tsx:51-121`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/admin_reports.py:20-26`, `repositories/reports.py:12-49`, `schemas/admin.py:58-65`.
- **Database evidence:**
  - Queries `orders`, `products`, `users` tables (`0002`, `0003`, `0005`). No dedicated reporting/rollup tables or date-range indexes beyond `ix_orders_status_created_at_id`.
- **API evidence:**
  - `GET /api/v1/admin/reports/summary` matches `AdminReportSummary` in `admin.ts:43-49`. (`docs/features_implementation.md:699` proposed `/admin/dashboard/summary`, whereas implementation uses `/admin/reports/summary`.)
- **External-service status:**
  - None required (`recharts` is bundled in frontend).
- **Testing evidence:**
  - `backend/tests/integration/test_admin_api.py:83,164-174,200` (mocked-DB `TestClient` checking `403` RBAC and mocked `200` summary). Missing: live-PostgreSQL query tests for `reports_repo` and frontend tests.
- **Security/production gaps:**
  - Rules-of-Hooks violation in `AdminAnalyticsPage.tsx:59-150` (and `AdminOrdersPage.tsx:51-121`); `total_revenue` overstates collected revenue by counting `cod_pending` and `pending_payment` orders.
- **Blockers or decisions:**
  - Owner definition of gross vs net revenue, unpaid COD vs collected revenue, refunds, and IST date boundaries (`docs/features_implementation.md:707`).
- **Next implementation step:**
  - Santosh (`frontend/**`): Fix `AdminAnalyticsPage.tsx` (and `AdminOrdersPage.tsx`) hook ordering. Satwik (`backend/**`): Confirm revenue/refund/timezone rules and add time-series & top-product analytics endpoints with Postgres tests.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `admin_reports.py:20-26`, `repositories/reports.py:21-49`, `AdminDashboardPage.tsx:64-105`, `AdminAnalyticsPage.tsx:59-150`.
  - `CONFIRMED FACT`: API mode shows only 3–4 summary numbers with zero charts or trend endpoints; demo analytics uses fabricated multipliers.
  - `MISSING WORK`: Time-series/breakdown endpoints, API-mode charts, revenue/refund reconciliation definition, Postgres report tests, Rules-of-Hooks fix.

---

## F22 — Customer administration

- **Status:** `PARTIAL`
- **Completion estimate:** Early-to-moderate (backend paginated customer list endpoint and minimal API-mode directory exist; search, customer detail view, address/order history drilldown, account suspension/deletion handling, and Rules-of-Hooks fix are missing).
- **What is implemented:**
  - Backend `GET /api/v1/admin/customers` (`endpoints/admin_customers.py:18-41`, mounted in `router.py:35`, guarded by `require_admin`) calls `customers_repo.list_customers` (`repositories/customers.py:10-30`) returning cursor-paginated `AdminCustomerSummary` rows (`id`, `name`, `phone`, `email`, `status`, `created_at`) filtered to `User.role == "customer"`, excluding `password_hash` and session tokens.
  - Frontend `AdminCustomersPage.tsx:22-62` calls `adminApi.getCustomers()` in API mode and renders customer name, phone, email, and status.
- **What is incomplete:**
  - **React Rules-of-Hooks violation in `AdminCustomersPage.tsx`:** `if (!demoMode) { ... return ... }` (`lines 43-62`) precedes `useState` (`lines 64-65`) and `useMemo` (`lines 68,81`).
  - API-mode `AdminCustomersPage.tsx:43-62` lacks search input, pagination `"Load more"` button (`adminApi.getCustomers()` in `admin.ts:99-102` omits `cursor` & `limit` params), customer detail drawer, saved addresses, order history, spend stats, and account disable/deletion actions.
  - Backend `admin_customers.py` / `customers.py` lacks `?query=` search filtering, `GET /api/v1/admin/customers/{id}` detail endpoint, account status/suspension endpoint, deletion-request admin review/approval endpoints, and `AuditEvent` logging.
- **What remains to be done:**
  - Fix Rules-of-Hooks ordering in `AdminCustomersPage.tsx`.
  - Add `?query=` search and `GET /api/v1/admin/customers/{id}` (order stats, non-secret profile/addresses, deletion request status) + admin status/deletion actions per approved retention policy, and wire pagination/search/detail drawer in `AdminCustomersPage.tsx`.
  - Add live-DB tests for `customers_repo.list_customers` and detail/search endpoints, plus frontend tests.
- **Frontend evidence:**
  - `frontend/src/pages/admin/AdminCustomersPage.tsx:17-62,64-260`, `lib/api/admin.ts:34-41,99-102`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/admin_customers.py:18-41`, `repositories/customers.py:10-30`, `schemas/admin.py:47-55`.
- **Database evidence:**
  - Queries `users` table (`0003_identity_schema`); `deletion_requests` table also exists in `0003:189-225` without admin customer endpoints.
- **API evidence:**
  - `GET /api/v1/admin/customers` -> `PaginatedList<AdminCustomerSummary>` matches `admin.ts`, though `admin.ts` omits `cursor` & `limit` query params accepted by backend. Missing `?query=` and `{id}` detail/action routes.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/integration/test_admin_api.py:82,159-163,199` (mocked-DB `TestClient` verifying `403` RBAC and mocked `200`). Missing: live-DB `customers_repo` tests, pagination cursor tests, and frontend tests.
- **Security/production gaps:**
  - Rules-of-Hooks violation in `AdminCustomersPage.tsx:43-89`; no admin audit logging when viewing PII or mutating customer status; `admin.ts:99-102` truncates at 50 customers without `cursor` support.
- **Blockers or decisions:**
  - Customer account suspension and `deletion_requests` approval/anonymization policy (`docs/features_implementation.md:735-739`).
- **Next implementation step:**
  - Santosh (`frontend/**`): Fix `AdminCustomersPage.tsx` hook ordering and add `cursor` param to `adminApi.getCustomers`. Satwik (`backend/**`): Add `?query=` search, `GET /api/v1/admin/customers/{id}`, and `customers_repo` Postgres tests.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `admin_customers.py:18-41`, `repositories/customers.py:10-30`, `AdminCustomersPage.tsx:43-89`, `admin.ts:99-102`.
  - `MISSING WORK`: Search, customer detail endpoint/drawer, cursor wiring in `admin.ts`, suspension/deletion management, audit logging, live-DB tests, frontend tests.

---

## F26 — COD order handling and collection

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial (API-mode COD checkout, `cod_pending` lifecycle, admin `POST /cod-capture` endpoint, `capture_cod_payment` service, and Postgres concurrency tests exist; COD refusal/failed-collection flow, eligibility rules, delivery-vs-capture state invariant, and collection metadata display remain incomplete).
- **What is implemented:**
  - Customer checkout in API mode (`CheckoutPage.tsx:236-240,372-389`) submits `payment_method: 'cod'` to `POST /api/v1/orders`.
  - Backend `checkout_service.create_order_from_cart` (`services/checkout.py:452-491,571-582`) sets `status="confirmed"`, `payment_status="cod_pending"`, creates `PaymentAttempt(payment_method="cod", status="cod_pending")`, and reserves inventory (`expire_stale_reservations` preserves `confirmed` COD reservations).
  - Backend `POST /api/v1/admin/orders/{order_id}/cod-capture` (`endpoints/admin_orders.py:125-150`, guarded by `require_admin`) calls `payments_service.capture_cod_payment` (`services/payments.py:84-180`), verifying active admin actor, `payment_method == "cod"`, `payment_status == "cod_pending"`, capturing inventory reservations (`enforce_expiry=False`), setting `order.payment_status = "captured"` and `PaymentAttempt.status = "captured"` with `payment_action` (`captured_by`, `captured_at`, `reason`), and appending `OrderStatusEvent`.
  - Frontend `AdminOrderDetailPage.tsx:112-132` shows `"Capture COD"` when `apiOrder.payment_status === 'cod_pending'` and calls `adminApi.captureCodPayment(apiOrder.id)`.
- **What is incomplete:**
  - **Order delivery vs COD capture invariant gap:** `orders_service.transition_order_status` (`services/orders.py:42-51,353-412`) allows an admin to advance a COD order to `"delivered"` **without** capturing payment or capturing inventory reservations, leaving `InventoryReservation` `active` and `payment_status = "cod_pending"` on a delivered order.
  - **No COD refusal / failed collection endpoint or UI:** `ALLOWED_PAYMENT_TRANSITIONS` (`services/payments.py:45`) allows `cod_pending -> failed`, but no admin endpoint or UI handles customer refusal / non-collection at doorstep.
  - **Admin UI omits collection reason & audit display:** `AdminOrderDetailPage.tsx:120` calls `captureCodPayment(apiOrder.id)` without sending a collection reason (`AdminCodCapturePayload`), and `_to_order_detail` (`endpoints/orders.py:40-58`) does not serialize `payment_action`.
  - **No COD eligibility rules:** No max COD order amount, PIN restriction, or customer COD-block policy exists.
- **What remains to be done:**
  - Enforce/reconcile COD payment capture & inventory reservation capture when transitioning to `"delivered"` (or block `"delivered"` until COD captured/refused).
  - Add COD refusal/failed-collection endpoint + UI, surface `payment_action`/capture reason in `AdminOrderDetailPage.tsx` and `_to_order_detail`, and enforce approved COD eligibility rules at quote/order time.
- **Frontend evidence:**
  - `frontend/src/pages/store/CheckoutPage.tsx:236-240,372-389`, `pages/admin/AdminOrderDetailPage.tsx:112-132`, `lib/api/admin.ts:77-82`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/admin_orders.py:45-58,125-150`, `services/payments.py:84-180`, `services/checkout.py:452-491,571-582`, `services/orders.py:353-412`, `schemas/admin.py:41-44`.
- **Database evidence:**
  - `orders` (`payment_status = 'cod_pending' | 'captured' | 'failed'`), `payment_attempts`, `inventory_reservations`, `order_status_events` in `0005_checkout_orders_payments_schema`.
- **API evidence:**
  - `POST /api/v1/admin/orders/{id}/cod-capture` matches `adminApi.captureCodPayment` (`admin.ts:77-82`). Backend accepts optional `AdminCodCapturePayload {reason?}` omitted by frontend; `_to_order_detail` omits `payment_action`.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `backend/tests/test_orders_payments_concurrency.py:907-929,1108-1172` (part of `10 passed` live-PostgreSQL concurrency tests covering `capture_cod_payment` after TTL and concurrent `capture_cod_payment` vs `cancel_order`); `tests/integration/test_admin_api.py:81,152-156,195-198` (mocked-DB `403` and `200`). Missing: API-level test of `delivered` vs `cod-capture` invariant, COD refusal tests, and frontend tests.
- **Security/production gaps:**
  - Marking a COD order `delivered` before `cod-capture` leaves `InventoryReservation.status == 'active'` and `payment_status == 'cod_pending'`; no max-COD cap or abuse throttling on COD checkout.
- **Blockers or decisions:**
  - Owner decision on COD eligibility caps, PIN rules, and delivery-refusal workflow (`docs/features_implementation.md:855`).
- **Next implementation step:**
  - Satwik (`backend/**`): Enforce COD capture vs `delivered` transition invariant + add COD refusal handling and `payment_action` serialization. Santosh (`frontend/**`): Add optional reason input on `Capture COD` in `AdminOrderDetailPage.tsx` and display collection details.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `admin_orders.py:125-150`, `services/payments.py:84-180`, `services/orders.py:353-412`, `AdminOrderDetailPage.tsx:112-132`, `test_orders_payments_concurrency.py:907-929,1108-1172`.
  - `CONFIRMED FACT`: End-to-end COD checkout and admin `cod-capture` work across frontend API mode, backend endpoint/service, and Postgres schema.
  - `MISSING WORK`: Delivered-vs-captured invariant, COD refusal endpoint/UI, eligibility limits, `payment_action` display, frontend tests.

---

## F32 — WhatsApp and phone contact

- **Status:** `PARTIAL`
- **Completion estimate:** Minimal (client-side phone/email affordances only, with demo placeholder data and missing WhatsApp `wa.me` links).
- **What is implemented:**
  - `frontend/src/config/business.ts` defines `supportPhone`, `whatsappNumber`, and `supportEmail` fields.
  - `HelpDrawer.tsx:65-78` renders clickable `tel:` and `mailto:` links using `businessInfo`; `StoreFooter.tsx:110-117` and `OrderDetailPage.tsx:541-548` display `supportPhone` and `supportEmail` text.
- **What is incomplete:**
  - **Zero WhatsApp (`wa.me`) click-to-chat links exist anywhere in `frontend/src/`** (`businessInfo.whatsappNumber` at `business.ts:39` is never imported or used anywhere; `HelpDrawer.tsx`, `StoreFooter.tsx`, and `AdminOrderDetailPage.tsx` contain no WhatsApp link).
  - `HelpDrawer.tsx:66` interpolates `businessInfo.supportPhone` (`'+91 98765 43210 (Demo Helpline)'`) directly into `href="tel:..."`, producing an invalid `tel:` URI with literal `" (Demo Helpline)"` text.
  - `StoreFooter.tsx:110-117` and `OrderDetailPage.tsx:541-548` render phone/email as non-clickable `<span>` text rather than links.
  - All values in `business.ts` are unapproved demo placeholders (`care@annapurnafarmfresh.demo`, `+91 98765 43210 (Demo Helpline)`).
- **What remains to be done:**
  - Replace demo placeholders in `business.ts` with owner-approved phone/WhatsApp/email values; strip display labels from `tel:`/`wa.me/` URIs; add `wa.me` click-to-chat links in `HelpDrawer.tsx` / `StoreFooter.tsx` (and owner-initiated `wa.me` link in `AdminOrderDetailPage.tsx` if approved); add frontend tests.
- **Frontend evidence:**
  - `frontend/src/config/business.ts:11-13,37-39`, `components/storefront/HelpDrawer.tsx:65-78` (`tel:` and `mailto:` only), `components/storefront/StoreFooter.tsx:110-117`, `pages/store/OrderDetailPage.tsx:541-548`, `pages/admin/AdminOrderDetailPage.tsx` (zero `wa.me`/`tel:` links). Direct inspection across `frontend/src/**/*.{ts,tsx}` confirms `0` `wa.me` occurrences.
- **Backend evidence:**
  - None required for manual click-to-chat/`tel:` URIs (`docs/features_implementation.md` §4 F32).
- **Database evidence:**
  - None required.
- **API evidence:**
  - None required (automated WhatsApp Business API messaging is out of scope unless approved).
- **External-service status:**
  - Manual browser `tel:` / `https://wa.me/...` deep links require no paid vendor; automated WhatsApp Business API is unapproved/unselected.
- **Testing evidence:**
  - `npx tsc` + `npx vite build` pass (`BASELINE_TESTS.md`), but `0` frontend unit/E2E tests exist (`frontend/package.json` has no test suite).
- **Security/production gaps:**
  - Shipping demo phone/email (`care@annapurna...demo`, `+91 98765 43210 (Demo Helpline)`) to production misleads customers; future owner-to-customer `wa.me` links on admin screens must remain behind `require_admin` so customer phone numbers are not exposed.
- **Blockers or decisions:**
  - Unresolved owner approval of real support phone number, WhatsApp number, email, and optional message templates.
- **Next implementation step:**
  - Satwik/owner supplies approved contact details for `business.ts`; Santosh fixes `tel:` URI formatting in `HelpDrawer.tsx` and adds `wa.me` click-to-chat links.
- **Evidence classification:**
  - `CONFIRMED FACT`: `0` `wa.me` links exist in `frontend/src/`.
  - `REPOSITORY EVIDENCE`: `HelpDrawer.tsx:65-78`, `StoreFooter.tsx:110-117`, `business.ts:37-39`.
  - `CONTRADICTION`: `COMPLETE_FEATURE_STATUS.md:573` and `FEATURE_STATUS_MATRIX.md:42` falsely claimed `HelpDrawer` and `StoreFooter` already render WhatsApp click-to-chat links.
  - `MISSING WORK`: `wa.me` UI links, clean `tel:` URI formatting, frontend tests.
  - `DEFERRED DECISION`: Owner-approved phone/WhatsApp values.

---

## F36 — Admin reports, CSV/Excel exports and full data export

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (summary KPI and raw orders CSV endpoints exist, with UI hook-order, revenue-accounting, memory, and CSV-injection gaps; Excel/full export absent).
- **What is implemented:**
  - Backend `backend/app/api/v1/endpoints/admin_reports.py` mounts `GET /api/v1/admin/reports/summary` and `GET /api/v1/admin/reports/orders.csv`, both guarded by `Depends(require_admin)`. `backend/app/repositories/reports.py` implements `get_summary_metrics` and `list_orders_for_csv`.
  - Frontend `frontend/src/lib/api/admin.ts` implements `adminApi.getSummary()` (`line 104`) and `adminApi.exportOrdersCsvUrl()` (`line 109`). `AdminAnalyticsPage.tsx` calls `adminApi.getSummary()` (`line 45`) and renders `<a href={adminApi.exportOrdersCsvUrl()}>` (`lines 67-72`) in API mode.
- **What is incomplete:**
  - **React Rules-of-Hooks Violation (`AdminAnalyticsPage.tsx`):** Early `return` inside `if (!demoMode)` (`lines 59-90`) executes **before** `useState` (`line 92`) and 4 `useMemo` hooks (`lines 96-150`).
  - **Revenue Accounting Bug (`repositories/reports.py:25-29`):** `total_revenue` sums `Order.total_minor` where `Order.status.notin_(("cancelled", "failed"))` — falsely counting unpaid `pending_payment` and uncollected `cod_pending` orders as recognized revenue.
  - **CSV Formula Injection & Unbounded Memory (`endpoints/admin_reports.py:35-58`):** `export_orders_csv` loads **all** orders into memory (`list(...all())` + `io.StringIO`) with no date range/pagination/streaming, and writes strings directly with `csv.writer` without neutralizing spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`).
  - **Missing Features & Empty Modules:** `services/reports.py` (`0 B`) and `workers/exports.py` (`0 B`) are empty; Excel (`.xlsx`) export, full data export (`POST /admin/exports`, `GET /admin/exports/{id}`), and date-range/time-series report APIs do not exist; `<a href={exportOrdersCsvUrl()}>` gives no error feedback on `401`/`403`/`500` and relies on top-level GET cookie behavior (`SameSite=Lax` vs cross-site).
- **What remains to be done:**
  - Fix Rules-of-Hooks ordering in `AdminAnalyticsPage.tsx`; switch FE CSV export to credentialed `fetch` + Blob download with error handling; sanitize CSV formula cells and stream bounded/date-filtered rows in `admin_reports.py`; fix `total_revenue` metric definition; build async full-data export (`workers/exports.py`) and Excel/time-series endpoints if launch-required.
- **Frontend evidence:**
  - `frontend/src/pages/admin/AdminAnalyticsPage.tsx:45,59-90,67-72,92-150`, `lib/api/admin.ts:43-49,104-111`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/admin_reports.py:20-58`, `repositories/reports.py:21-55`, `schemas/admin.py:58-65`, `services/reports.py` (`0 B`), `workers/exports.py` (`0 B`).
- **Database evidence:**
  - Queries `orders`, `products`, `users` (`0002`, `0003`, `0005`).
- **API evidence:**
  - Mounted: `GET /api/v1/admin/reports/summary`, `GET /api/v1/admin/reports/orders.csv`. Missing: `POST /api/v1/admin/exports`, `GET /api/v1/admin/exports/{id}`, time-series/Excel export routes.
- **External-service status:**
  - None required (object storage only if async export retention is adopted).
- **Testing evidence:**
  - `backend/tests/integration/test_admin_api.py:83-84,164-175,200-205` (mocked-DB `TestClient` tests checking `403` RBAC and mocked summary/CSV responses; zero live-DB report query tests, zero CSV-escaping tests). `0` frontend tests.
- **Security/production gaps:**
  - Unescaped CSV cells risk Excel/Sheets formula injection; unbounded `StringIO` risks OOM at scale; unpaid orders inflate `total_revenue`; full data export requires PII redaction and audit logging (`F24`).
- **Blockers or decisions:**
  - Unresolved accounting/metric definition (recognized vs pending revenue, `Asia/Kolkata` boundaries) and full-export PII/retention rules.
- **Next implementation step:**
  - Santosh (`frontend/**`): Fix `AdminAnalyticsPage.tsx` Rules-of-Hooks violation and switch CSV download to credentialed `fetch` Blob. Satwik (`backend/**`): Add CSV formula neutralization, streaming/date bounds, and separate collected vs pending revenue in `reports.py`.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `AdminAnalyticsPage.tsx:59-150`, `admin_reports.py:29-58`, `reports.py:25-29`.
  - `CONTRADICTION`: `COMPLETE_FEATURE_STATUS.md:637` falsely claimed `AdminAnalyticsPage.tsx` never wires `exportOrdersCsvUrl()` in API mode, whereas `line 68` does wire `<a href={adminApi.exportOrdersCsvUrl()}>`.
  - `MISSING WORK`: Excel/full export, `services/reports.py`, `workers/exports.py`, live-DB tests, frontend tests.
  - `PROPOSAL`: CSV escaping, streaming, credentialed Blob download.

---

## F38 — Secure application configuration and secrets

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (dev configuration and `.gitignore` hygiene present; production fail-closed checks and integration secret config missing).
- **What is implemented:**
  - `.gitignore` excludes `.env` and `.env.*` while preserving `!.env.example` (`backend/.env` is gitignored and intentionally unread).
  - `backend/.env.example` (`15` lines) and `frontend/.env.example` (`5` lines) contain only safe placeholders (`CHANGE_ME`, `demo`, `http://localhost:8000/api/v1`).
  - `backend/app/core/config.py` implements typed `pydantic-settings` `Settings` (`app_env`, `log_level`, `cors_origins`, `session_cookie_name`, `session_ttl_days`, `database_url`, `test_database_url`, pool settings, TTLs, and `require_database_url()`).
  - `frontend/src/lib/api/config.ts` separates `VITE_DATA_MODE` (`demo` default) and `VITE_API_BASE_URL` with zero backend secrets in `VITE_*`.
- **What is incomplete:**
  - `Settings` (`core/config.py:22-25`) has **no fail-closed startup validation** when `app_env == "production"`: defaults `cors_origins=["http://localhost:5173", "http://127.0.0.1:5173"]` remain valid in production, `require_database_url()` is not checked at startup (`create_app()`), and FastAPI `/docs`, `/redoc`, `/openapi.json` remain enabled in production.
  - No config fields exist yet for external integration secrets (payment gateway key/webhook secret, OTP/SMS key, R2/S3 credentials, SMTP/monitoring DSN).
  - No secret-scanning gate (`gitleaks`/`trufflehog`) or key-rotation runbook exists.
- **What remains to be done:**
  - Add a Pydantic `@model_validator` (and startup check) enforcing fail-closed production invariants when `app_env == "production"`; disable `/docs`/`/redoc` in production unless explicitly enabled; add provider secret fields when integrations are approved; document host secret store and rotation in `infra/README.md`.
- **Frontend evidence:**
  - `frontend/.env.example`, `frontend/src/lib/api/config.ts`, `frontend/vite.config.ts`.
- **Backend evidence:**
  - `backend/app/core/config.py:13-73`, `backend/.env.example`, `backend/app/main.py:52-63`, `.gitignore:1-4`. *(Note: `backend/.env` exists locally and is gitignored; contents intentionally unread.)*
- **Database evidence:**
  - `Settings.require_database_url()` and `Settings.test_database_url` (tested against isolated PG in `test_migrations.py` / `test_db_foundation.py`).
- **API evidence:**
  - Cross-cutting across FastAPI startup, CORS (`settings.cors_origins`), and session cookie `secure=(settings.app_env == "production")` (`endpoints/auth.py:23`).
- **External-service status:**
  - Hosting secret manager / environment storage unselected (`F41`).
- **Testing evidence:**
  - `backend/tests/db/test_db_foundation.py:13-19,53-67` (`6 passed`, `BASELINE_TESTS.md`) tests `require_database_url()` error; `backend/tests/test_migrations.py:100-133` (`5 passed`) tests `TEST_DATABASE_URL` parsing & target separation. No production fail-closed startup test exists.
- **Security/production gaps:**
  - Production deployment could accidentally boot with localhost `CORS_ORIGINS`, public OpenAPI docs, or delayed `DATABASE_URL` failure until first DB request.
- **Blockers or decisions:**
  - Production origins (`F41`), cookie domain topology (`F07`/`F39`), and hosting secret manager selection.
- **Next implementation step:**
  - Satwik (`backend/**`): Add fail-closed `app_env == "production"` validation in `backend/app/core/config.py` and `main.py` (`docs_url=None` in prod).
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `core/config.py:13-73`, `.gitignore:1-4`, `.env.example`.
  - `MISSING WORK`: Production fail-closed validator, integration secret config, secret-scan CI.
  - `DEFERRED DECISION`: Production origins & secret store.

---

## F39 — Security controls, privacy and authorization

- **Status:** `PARTIAL`
- **Completion estimate:** Moderate (strong DB constraints, password hashing, HttpOnly cookie sessions, and RBAC dependencies implemented; critical HTTP hardening, CSRF, rate limiting, and error/audit/logout gaps remain).
- **What is implemented:**
  - **Password & Token Security (`backend/app/core/security.py`):** PBKDF2-HMAC-SHA256 (`600_000` iterations, 16-byte random salt, `hmac.compare_digest`), 32-byte `secrets.token_urlsafe(32)` opaque tokens stored only as SHA-256 hashes in `user_sessions`.
  - **Session & RBAC Dependencies (`dependencies.py`, `endpoints/auth.py`):** `HttpOnly`, `SameSite=Lax`, `Secure=(app_env=="production")` `affo_session` cookie; `get_current_user` checks non-revoked/unexpired session and `User.status == "active"`; `require_admin` checks `current_user.role == "admin"` across all 11 `/admin/*` endpoints.
  - **Customer Isolation & SQL Safety:** Parameterized SQLAlchemy 2.0 ORM queries throughout (only raw SQL is `SELECT 1`); customer `/me`, `/addresses/*`, `/cart/*`, `/orders/*` scoped to `current_user.id`; `deletion_requests` table (`0003`); `CORSMiddleware` with explicit `allow_origins` and `allow_credentials=True`; `X-Request-Id` context propagation (`core/request_context.py`).
- **What is incomplete:**
  - **Zero rate limiting** on `/auth/login`, `/auth/register`, `/checkout/quote`, `/orders`, or future `/contact-requests` / webhooks.
  - **Zero CSRF protection** (no CSRF token or `Origin`/`Referer` check for cookie-authenticated mutations; `CORSMiddleware` sets `allow_methods=["*"]`, `allow_headers=["*"]`; `SameSite=Lax` breaks cross-site FE/BE hosting).
  - **Admin Logout Cookie Leak (`AdminTopbar.tsx:82-86`):** Logout button only clears demo `AppStoreContext` state and **never calls `authApi.logout()`**, leaving `affo_session` active on the server; `endpoints/auth.py:63-67` `delete_cookie` omits `secure` and `httponly` attributes.
  - **Missing Global Error Handlers & Unhandled 500 `IntegrityError` Crashes:** `app/main.py` handles only `DomainError` and `RequestValidationError` — unhandled `StarletteHTTPException` (`404`/`405`), `IntegrityError` (whitespace strings in `Address`/`Product`, duplicate `unit` on `PATCH /admin/products/{id}`, concurrent `is_default=True`, `DELETE /addresses/{id}` on quoted address, `carts_repo.get_or_create_cart` race, concurrent duplicate `register_user` / `update_profile` / `request_account_deletion`), and unhandled `Exception`s leak raw FastAPI `{"detail": ...}` or `500`s instead of `ApiErrorResponse`.
  - **Validation & Authorization Gaps:** `UpdateProfileRequest` (`schemas/profile.py:8`) omits `extra="forbid"`; `RegisterRequest` allows whitespace-only passwords; `services/orders.py:43` allows admin `pending_payment -> confirmed` bypassing payment; `repositories/catalogue.py:99` `ilike` wildcards are unescaped; `schemas/admin.py` allows arbitrary `image_url` schemes (`blob:`, `javascript:`, `data:`); `admin_reports.py` `orders.csv` lacks CSV formula escaping; `ProfilePage` / `AccountPage` never call `authApi.requestDeletion()` and no admin deletion/anonymization workflow exists.
  - **Missing Audit, Logging Redaction, Headers & Webhooks:** `models/audit_event.py` (`0 B`), `endpoints/payments.py` (`0 B` — no webhook HMAC verification), `core/logging.py` uses plain-text formatting without PII/secret redaction, and neither FastAPI nor `infra/nginx/` emits security headers (`HSTS`, `CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`).
- **What remains to be done:**
  - Fix `AdminTopbar.tsx` logout and `delete_cookie` flags; add global `StarletteHTTPException`/`IntegrityError`/`Exception` handlers in `main.py`; add rate limiting, `Origin`/CSRF protection, security headers, `extra="forbid"` on `UpdateProfileRequest`, blank-string/`image_url`/`ilike`/CSV-formula validation, `audit_events` (`F24`), PII-redacted JSON logging, and live-DB negative authorization tests.
- **Frontend evidence:**
  - `frontend/src/lib/api/client.ts:49,96` (`credentials: 'include'`), `components/admin/AdminTopbar.tsx:82-86` (skips `authApi.logout()`), `lib/api/auth.ts:59` (`requestDeletion` uncalled in UI).
- **Backend evidence:**
  - `backend/app/main.py:57-106`, `core/{security,logging,request_context,errors}.py`, `api/dependencies.py`, `endpoints/{auth,admin_reports}.py`, `schemas/{profile,admin}.py`, `services/orders.py:43`, `repositories/{catalogue,carts}.py`, `models/audit_event.py` (`0 B`).
- **Database evidence:**
  - `users`, `user_sessions`, `deletion_requests` (`0003`), `payment_events` (`0005`); `audit_events` unmigrated.
- **API evidence:**
  - Cross-cutting across all 34 mounted route handlers; `404`/`405`/DB `500` break `ApiErrorResponse` contract.
- **External-service status:**
  - None mandatory (MFA, WAF/CDN, and webhook HMAC depend on provider/hosting decisions).
- **Testing evidence:**
  - `backend/tests/integration/test_admin_api.py:54-90` (mocked `403` RBAC checks across 11 admin routes); `tests/contract/test_api_fixtures.py:44-73` (`3 passed` error envelope tests); `test_identity_persistence.py` (`24 passed` live-DB user/session/address tests). Missing: live-DB negative auth/IDOR HTTP E2E matrix, CSRF/rate-limit tests, `test_payment_webhooks.py` (`0 B`), SAST (`bandit`/`pip-audit`/`npm audit`).
- **Security/production gaps:**
  - All gaps itemized under "What is incomplete" above.
- **Blockers or decisions:**
  - Production domain topology (same-site vs cross-site cookie + CSRF strategy) and `deletion_requests` legal retention SLA.
- **Next implementation step:**
  - Santosh (`frontend/**`): Call `await authApi.logout()` in `AdminTopbar.tsx`. Satwik (`backend/**`): Add global error handlers in `main.py`, `IntegrityError`/validation fixes, rate limiting, CSRF/Origin checks, CSV escaping, and `delete_cookie` attributes.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `core/security.py`, `dependencies.py`, `main.py`, `AdminTopbar.tsx:82-86`, `schemas/profile.py:8`, `services/orders.py:43`.
  - `MISSING WORK`: Rate limiting, CSRF, security headers, global error handlers, `audit_events`, webhook HMAC, SAST.
  - `DEFERRED DECISION`: Cookie/CSRF domain topology, deletion SLA.

---

## F42 — CI, tests, release and client acceptance

- **Status:** `PARTIAL`
- **Completion estimate:** Substantial backend foundation/CI; incomplete E2E, frontend testing, and release governance.
- **What is implemented:**
  - `.github/workflows/backend-ci.yml` (`62` lines): runs on `backend/**` / workflow changes with `postgres:16-alpine`, Python 3.12, `ruff check app tests migrations`, `python -m alembic heads`, and `python -W error::SyntaxWarning -m pytest -v`. Directly verified via GitHub REST API: **Backend CI Run `#28`** (`id=47698477932`, `sha=f494948138a083094d1bc36f0436c206baa00c0e`, PR `#23`, `2026-12-06T20:34:29Z`) `conclusion=success` across all steps.
  - `.github/workflows/frontend-ci.yml` (`42` lines): runs on `frontend/**` / workflow changes with Node 20, `npm ci`, `npm run build` (`tsc && vite build`). Directly verified via GitHub REST API: **Frontend CI Run `#28`** (`id=47690600125`, `sha=0e83bec01ed5122331380766a329b82834d5e84f`, PR `#15`, `2026-12-06T19:18:14Z`) `conclusion=success`. *(PR `#24` `a02a522` touched only `docs/satwik_prompts.md`, so path-filtered workflows did not re-run on `a02a522`.)*
  - Read-only local verification (`BASELINE_TESTS.md`) confirmed `python -m alembic heads` -> `0005_checkout_orders_payments_schema (head)`, `python -W error::SyntaxWarning -m pytest -v` -> **`119 passed, 0 failed, 0 skipped`** (`16.46s`, 1 deprecation warning) across `14` active test files (including real PostgreSQL migration, persistence, and concurrency tests), and `npx tsc` + `npx vite build` -> **PASS** (`2632 modules`, `18.98s`).
- **What is incomplete:**
  - **Mocked-DB `tests/integration/` caveat & `4` empty test files:** All 4 non-empty `tests/integration/test_*_api.py` files (`10` tests total) override `get_db` with a dummy/fake session and monkeypatch repos/services/endpoint helpers (zero real PostgreSQL HTTP E2E tests). `backend/tests/conftest.py`, `tests/integration/test_payment_webhooks.py`, `tests/unit/test_inventory_rules.py`, and `tests/unit/test_pricing.py` are **`0 B`** empty placeholders.
  - **Local `ruff` gap:** `ruff` is not installed in the local Python 3.12 environment (`No module named ruff`), though `Backend CI` Run `#28` passed `ruff check app tests migrations`.
  - **Zero frontend automated tests or linting:** `frontend/package.json` defines only `dev`, `build`, `preview` — zero ESLint/Prettier `lint`, zero Vitest/Jest unit tests, zero Playwright/Cypress E2E tests, and zero `axe` accessibility tests (`0` `*test*`/`*spec*` files in `frontend/src/**`).
  - **Missing release & security gates:** `.github/pull_request_template.md`, root `README.md`, and `.editorconfig` are `0 B`; `backend/scripts/{create_owner,seed_demo_data}.py` are `0 B`; no `mypy`, `bandit`, `pip-audit`, `npm audit`, or `k6`/`Locust` load test exists; GitHub `main` branch protection is disabled (`protected=False`).
- **What remains to be done:**
  - Populate `tests/conftest.py`, `test_inventory_rules.py`, and live-DB FastAPI HTTP E2E tests (no monkeypatching); implement `scripts/{create_owner,seed_demo_data}.py` (`S-P7`); add ESLint, Vitest, and Playwright smoke tests to `frontend/` and `frontend-ci.yml`; add dependency/SAST scans and PR template; enable GitHub branch protection on `main`; execute full-stack staging UAT and client acceptance.
- **Frontend evidence:**
  - `.github/workflows/frontend-ci.yml:1-42`, `frontend/package.json:6-10` (`dev`/`build`/`preview` only; zero test/lint deps).
- **Backend evidence:**
  - `.github/workflows/backend-ci.yml:1-62`, `backend/pyproject.toml`, `tests/conftest.py` (`0 B`), `tests/test_migrations.py` (`1,159` lines), `tests/contract/test_api_fixtures.py` (`73` lines), `tests/db/test_db_foundation.py` (`90` lines), `tests/integration/test_{auth,catalogue,checkout,admin}_api.py` (all monkeypatched), `tests/integration/test_payment_webhooks.py` (`0 B`), `tests/unit/test_{inventory_rules,pricing}.py` (`0 B`), `scripts/{create_owner,seed_demo_data}.py` (`0 B`), `.github/pull_request_template.md` (`0 B`).
- **Database evidence:**
  - CI uses `postgres:16-alpine` (`annapurna_test`); `test_migrations.py` verifies `0001`–`0005` upgrade/downgrade and schema constraints against isolated PostgreSQL (`TEST_DATABASE_URL`).
- **API evidence:**
  - `tests/contract/test_api_fixtures.py` (`3 passed`) verifies `/health`, `/api/v1/health`, and `DomainError`/`RequestValidationError` envelopes; `tests/integration/test_*_api.py` (`10 passed`) verify routes with monkeypatched services/repos.
- **External-service status:**
  - GitHub Actions (active); no external SaaS CI required.
- **Testing evidence:**
  - Local read-only verification (`BASELINE_TESTS.md`): `119 passed` backend pytest (`14` active files; `4` `0 B` files; `ruff` not installed locally), `alembic heads` -> `0005_checkout_orders_payments_schema`, `tsc` + `vite build` pass, `0` frontend tests. GitHub REST API: `Backend CI` Run `#28` (`f494948`) `success` (including `ruff`), `Frontend CI` Run `#28` (`0e83bec`) `success`, `main` `protected=False`.
- **Security/production gaps:**
  - Unprotected `main` branch (`protected=False`), monkeypatched integration tests hiding real DB/HTTP bugs (`500` `IntegrityError`s and `POST /orders` `200` vs `201`), zero frontend tests/linting, and zero SAST/CVE scans.
- **Blockers or decisions:**
  - Client acceptance walkthrough (`F41`/MVP completion) and owner enabling `main` branch protection.
- **Next implementation step:**
  - Satwik (`backend/**`): Implement `S-P7` (`create_owner.py`, `seed_demo_data.py`, live-DB E2E HTTP tests). Santosh (`frontend/**`): Add ESLint + Vitest + Playwright smoke tests to `frontend/` and `frontend-ci.yml`.
- **Evidence classification:**
  - `CONFIRMED FACT`: `119 passed` backend pytest, `tsc`/`vite build` pass, GitHub REST API Run `#28` conclusions, `main` `protected=False`, `4` `0 B` backend test files, `0` frontend test deps.
  - `REPOSITORY EVIDENCE`: `backend-ci.yml`, `frontend-ci.yml`, `tests/integration/test_*_api.py` monkeypatching.
  - `MISSING WORK`: Live-DB HTTP E2E, FE lint/tests, SAST, PR template, branch protection, client UAT.

---

# NOT STARTED FEATURES

## F24 — Audit log and internal admin notifications

- **Status:** `NOT_STARTED`
- **Completion estimate:** Not started (assigned models `audit_event.py` and `notification.py` are `0 B` empty placeholders; no audit or notification tables, services, or endpoints are mounted; `AdminTopbar` notification bell is purely client-side demo state).
- **What is implemented:**
  - Domain-specific append-only event tables exist for stock (`InventoryMovement` in `0004`) and order statuses (`OrderStatusEvent` in `0005`) recording `actor_user_id` and `reason`, but no general `AuditEvent` or `Notification` system exists.
  - `AdminTopbar.tsx:69,140-205` renders a bell popover (`Fulfillment Alerts`) computed client-side from demo `AppStoreContext` (`lowStockProducts`, `pendingOrdersCount`).
- **What is incomplete:**
  - Cross-cutting `AuditEvent` model, migration, service, and `GET /api/v1/admin/audit-events` endpoint.
  - Persistent internal `Notification` model, migration, service, `GET /api/v1/admin/notifications`, and mark-read endpoints.
  - API-mode wiring in `AdminTopbar.tsx` (currently displays demo `AppStoreContext` counts even in API mode) and an admin audit/notifications view.
- **What remains to be done:**
  - Define audited event taxonomy, retention rules, and notification read/unread semantics (`docs/features_implementation.md:795`).
  - Implement `audit_events` and `notifications` models + Alembic migration (`0006` in `S-P6`), audit/notification service hooks across critical admin mutations, API endpoints mounted in `router.py`, frontend API-mode `AdminTopbar`/audit view, and integration tests.
- **Frontend evidence:**
  - `frontend/src/components/admin/AdminTopbar.tsx:69,140-205` (bell derives purely from `useAppStore()`; no `isDemoMode()` check and no API calls); no audit log route in `App.tsx` or `AdminSidebar.tsx`.
- **Backend evidence:**
  - `backend/app/models/audit_event.py` (`0 B`), `backend/app/models/notification.py` (`0 B`); `backend/app/api/v1/router.py` mounts no `audit` or `notifications` router.
- **Database evidence:**
  - No `audit_events` or `notifications` tables in `0001`–`0005`; explicitly asserted absent in `backend/tests/test_orders_payments_persistence.py:178` (`"audit_events" not in Base.metadata.tables`).
- **API evidence:**
  - None declared in `admin.ts` or mounted in `router.py`.
- **External-service status:**
  - None required for internal in-app admin notifications (`docs/features_implementation.md:787`).
- **Testing evidence:**
  - `0` tests for `F24` (note `test_orders_payments_persistence.py:178` explicitly verifies `audit_events` is absent).
- **Security/production gaps:**
  - Critical admin mutations (`admin_products.py`, `admin_orders.py` status changes, future customer/promotion actions) emit no centralized `AuditEvent` trail; `AdminTopbar.tsx` displays stale/demo `localStorage` alerts in API mode.
- **Blockers or decisions:**
  - Audit retention policy, event types, and read/unread semantics (`docs/features_implementation.md:795`), plus reconciling `satwik_prompts.md:175` (which mistakenly listed `F24` under already-merged `S-P5`).
- **Next implementation step:**
  - Satwik (`backend/**`): Design & migrate `audit_events` and `notifications` tables in `S-P6` and add audit emission service. Santosh (`frontend/**`): Remove demo-state bell fallback in API mode from `AdminTopbar.tsx` and wire to `/api/v1/admin/notifications` once contracted.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `audit_event.py` (`0 B`), `notification.py` (`0 B`), `AdminTopbar.tsx:69,140-205`, `test_orders_payments_persistence.py:178`.
  - `CONTRADICTION`: `docs/satwik_prompts.md:175` (PR `#24` at `a02a522`) assigns `F24` to `S-P5`, whereas `S-P5` (`admin_api`, PR `#23`) shipped without `F24` (`0 B`).
  - `MISSING WORK`: Models, migrations, services, admin endpoints, frontend API-mode notifications & audit UI, tests.

---

## F33 — Browser GPS, order coordinates and Maps directions

- **Status:** `NOT_STARTED`
- **Completion estimate:** Not started.
- **What is implemented:**
  - Nothing across frontend, backend, or database (`addresses` and `orders` store manual street/PIN fields only).
- **What is incomplete:**
  - No `navigator.geolocation` capture in `CheckoutPage.tsx` or `ProfilePage.tsx`, no Google Maps directions link in `AdminOrderDetailPage.tsx`, no `latitude`/`longitude` fields in `frontend/src/lib/api/addresses.ts` or `backend/app/schemas/address.py`, and no `latitude`/`longitude` columns in `addresses` or `orders.address_snapshot`.
- **What remains to be done:**
  - Approve privacy consent copy and coordinate precision/retention policy; add nullable `latitude`/`longitude` columns on `addresses` (`0006` migration in `S-P6`) and include them in `orders.address_snapshot`; add optional browser GPS capture in `ProfilePage.tsx` / `CheckoutPage.tsx` (`F-P5`) and a Google Maps directions URL (`https://www.google.com/maps/dir/?api=1&destination=...`) in `AdminOrderDetailPage.tsx`.
- **Frontend evidence:**
  - `frontend/src/pages/store/CheckoutPage.tsx`, `pages/admin/AdminOrderDetailPage.tsx:1-406`, and direct inspection across `frontend/src/**/*.{ts,tsx}` confirm `0` references to `geolocation`, `maps.google`, or `google.com/maps`.
- **Backend evidence:**
  - `backend/app/api/v1/endpoints/{orders,admin_orders,addresses}.py` and `models/order.py` have no coordinate fields.
- **Database evidence:**
  - `addresses` (`0003_identity_schema`) and `orders.address_snapshot` (`0005_checkout_orders_payments_schema`) contain no `latitude`/`longitude` columns.
- **API evidence:**
  - `AddressDto` / `CreateAddressPayload` (`lib/api/addresses.ts` and `schemas/address.py`) omit `latitude`/`longitude`.
- **External-service status:**
  - Built-in Browser Geolocation API (no vendor key); Google Maps directions link needs no paid Maps API key unless interactive Maps SDK/geocoding is later chosen.
- **Testing evidence:**
  - `0` tests.
- **Security/production gaps:**
  - Coordinates are sensitive location PII; must be optional (manual address must still work when permission is denied), range-validated (`[-90, 90]`, `[-180, 180]`), excluded from logs, and never extended to live driver tracking (PRD non-goal).
- **Blockers or decisions:**
  - Privacy consent copy, retention policy, and `S-P6` / `F-P5` scheduling.
- **Next implementation step:**
  - Satwik (`backend/**`): Add nullable `latitude`/`longitude` to `Address` and `0006` in `S-P6`. Santosh (`frontend/**`): Add optional geolocation capture and admin Maps link in `F-P5`.
- **Evidence classification:**
  - `CONFIRMED FACT`: `0` geolocation or Maps URL occurrences exist in `frontend/src/` and `backend/`.
  - `MISSING WORK`: DB columns, schemas, UI capture, Maps link, tests.
  - `DEFERRED DECISION`: Privacy consent & retention policy.

---

## F35 — Invoices and downloadable receipts

- **Status:** `NOT_STARTED`
- **Completion estimate:** Not started (demo-only toast stub in frontend; `0 B` backend service).
- **What is implemented:**
  - Database tables `orders` and `order_items` (`0005`) already persist immutable purchase-time snapshots (`order_number`, `address_snapshot`, `name_snapshot`, `sku_snapshot`, `unit_snapshot`, `unit_price_minor`, `line_total_minor`, `subtotal_minor`, `discount_minor`, `delivery_fee_minor`, `tax_minor`, `total_minor`, `wallet_applied_minor`, `amount_due_minor`).
- **What is incomplete:**
  - `backend/app/services/invoices.py` is **`0 B`** empty; no `GET /api/v1/orders/{id}/invoice` endpoint exists.
  - `OrderDetailPage.tsx` in API mode (`lines 144-208`) renders **no Invoice button at all**, and in demo mode (`lines 238-240,287-294`) `handleDownloadInvoice` only triggers a fake `toast.info('Invoice generated', ...)` without generating or downloading any file.
  - `OrderDetail` schema (`schemas/order.py` & `orders.ts`) omits `address_snapshot` and itemized totals needed for customer receipts.
- **What remains to be done:**
  - Confirm legal/tax wording (non-tax Order Receipt vs GST Tax Invoice with GSTIN/HSN fields) and invoice numbering policy; implement `services/invoices.py` and `GET /api/v1/orders/{order_id}/invoice` (`S-P6`) rendering immutable order snapshot safely (HTML/formula-escaped); add authenticated download button on `OrderDetailPage.tsx` (`F-P5`) and ownership tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/OrderDetailPage.tsx:144-208` (no invoice button in API mode), `lines 238-240,287-294` (demo-only `toast.info` stub).
- **Backend evidence:**
  - `backend/app/services/invoices.py` (`0 B`); no invoice route in `endpoints/orders.py` or `admin_orders.py`.
- **Database evidence:**
  - `orders` and `order_items` (`0005`) store immutable price/item/address snapshots; no separate `invoices` table or `invoice_number` column exists.
- **API evidence:**
  - Proposed `GET /api/v1/orders/{id}/invoice` (`docs/features_implementation.md` §4 F35, `satwik_prompts.md:227`) is unimplemented (`404`).
- **External-service status:**
  - None required (server-side HTML/PDF generation).
- **Testing evidence:**
  - `0` invoice tests.
- **Security/production gaps:**
  - Must enforce order ownership (`user_id == current_user.id` or `require_admin`) and HTML/PDF injection escaping on customer names/addresses; must not label documents "Tax Invoice" until GST details are owner-approved.
- **Blockers or decisions:**
  - Unresolved owner/accounting decision on GST/tax invoice fields vs order receipt wording and PDF vs HTML format; scheduled in `S-P6` / `F-P5`.
- **Next implementation step:**
  - Satwik (`backend/**`): Confirm receipt-vs-GST wording and implement `services/invoices.py` + `GET /orders/{order_id}/invoice` in `S-P6`. Santosh (`frontend/**`): Wire download in `OrderDetailPage.tsx` (`F-P5`).
- **Evidence classification:**
  - `CONFIRMED FACT`: `services/invoices.py` is `0 B` and API-mode `OrderDetailPage.tsx` has no invoice control.
  - `REPOSITORY EVIDENCE`: `OrderDetailPage.tsx:144-208,238-240`.
  - `MISSING WORK`: Invoice renderer, endpoint, FE download, ownership tests.
  - `DEFERRED DECISION`: GST/tax wording & format.

---

## F40 — Database backup, restore and retention

- **Status:** `NOT_STARTED`
- **Completion estimate:** Not started.
- **What is implemented:**
  - Nothing (`infra/scripts/backup_postgres.sh` and `infra/README.md` are `0 B` empty placeholders; no retention/cleanup jobs exist for `user_sessions`, `checkout_quotes`, `idempotency_records`, or `deletion_requests`).
- **What is incomplete:**
  - Automated `pg_dump` / WAL archiving, backup encryption, off-server storage upload, failure alerting, periodic isolated restore drills, RPO/RTO targets, and data-retention purge jobs.
- **What remains to be done:**
  - Select off-server backup storage provider and define RPO/RTO and retention policy; implement encrypted daily backups in `infra/scripts/backup_postgres.sh`; wire backup failure alerting (`F34`); execute and document an isolated restore drill; add retention cleanup jobs where required.
- **Frontend evidence:**
  - None (backend/operations feature).
- **Backend evidence:**
  - `infra/scripts/backup_postgres.sh` (`0 B`), `infra/README.md` (`0 B`), `backend/app/workers/` (no retention/cleanup worker).
- **Database evidence:**
  - 21 PostgreSQL tables across `0001_baseline`–`0005_checkout_orders_payments_schema` (`deletion_requests`, `user_sessions`, `idempotency_records`, `checkout_quotes` accumulate without purge).
- **API evidence:**
  - None.
- **External-service status:**
  - Off-server backup storage vendor (e.g., R2/S3-compatible or managed PG snapshots) unselected and unpurchased.
- **Testing evidence:**
  - `0` restore drills or backup tests.
- **Security/production gaps:**
  - Permanent data loss risk on VPS disk/DB corruption; unencrypted or on-host-only backups violate `docs/Production Project.md` §4.5; stale `user_sessions`/`deletion_requests` lack automated retention enforcement.
- **Blockers or decisions:**
  - Hosting/DB topology (`F41`), off-server backup provider, RPO/RTO targets, and legal data-retention periods.
- **Next implementation step:**
  - Satwik/owner selects hosting and backup storage (`F41`), then implements `infra/scripts/backup_postgres.sh` and performs an isolated restore rehearsal.
- **Evidence classification:**
  - `CONFIRMED FACT`: `infra/scripts/backup_postgres.sh` and `infra/README.md` are `0 B`.
  - `MISSING WORK`: Backup script, off-server storage, restore drill, retention jobs.
  - `DEFERRED DECISION`: Backup vendor, RPO/RTO, retention SLA.

---

## F41 — Hosting, domain, DNS, TLS and deployment

- **Status:** `NOT_STARTED`
- **Completion estimate:** Not started (all `infra/` artifacts are empty/`0 B`; `uvicorn` is declared in `pyproject.toml`, but no production server/proxy/deployment exists).
- **What is implemented:**
  - `frontend/vite.config.ts` and `frontend/package.json` (`npm run build` produces static `dist/`).
  - `backend/pyproject.toml:13` declares `uvicorn>=0.30.0` (so ASGI runner is declared, contrary to `COMPLETE_FEATURE_STATUS.md:729` and `FINAL_AUDIT_SUMMARY.md:116` which falsely claimed `uvicorn` was absent).
  - `backend/app/api/v1/endpoints/health.py` exposes `GET /health` and `GET /api/v1/health`.
- **What is incomplete:**
  - `infra/README.md` (`0 B`), `infra/scripts/deploy.sh` (`0 B`), `infra/scripts/backup_postgres.sh` (`0 B`), `infra/nginx/` (empty dir), `infra/systemd/` (empty dir). No `Dockerfile` or `docker-compose.yml` exists anywhere in the repo.
  - `backend/pyproject.toml` lacks a multi-worker process manager (`gunicorn`); `GET /health` does not call `db/session.py:check_database_readiness()`.
  - No hosting, domain, DNS, TLS certificates, PgBouncer connection pooling, or CDN/R2 offloading for the `51` files (`117.96 MiB`, including `15` `.mp4` videos = `92.71 MiB`) in `frontend/public/` are provisioned.
  - No `k6`/`Locust` load test exists for the documented `2,000` concurrent user target (`docs/Production Project.md`).
- **What remains to be done:**
  - Confirm and provision hosting/domain/DNS/TLS/DB topology; add `gunicorn` (or container entrypoint) to `pyproject.toml`; wire `check_database_readiness()` into `/health`; author `infra/nginx/` (TLS, security headers, SPA fallback, rate limits), `infra/systemd/`, and `infra/scripts/deploy.sh` (running `alembic upgrade head` once before worker start); offload `92.71 MiB` `.mp4` videos to CDN/object storage; size connection pools/PgBouncer and run 2,000-user staging load tests.
- **Frontend evidence:**
  - `frontend/package.json` (`vite build`), `frontend/vite.config.ts`, `frontend/public/` (`51` files, `117.96 MiB`, `15` `.mp4` = `92.71 MiB`).
- **Backend evidence:**
  - `backend/pyproject.toml:13` (`uvicorn>=0.30.0`; no `gunicorn`), `endpoints/health.py` (static response), `core/config.py` (`db_pool_size=5`, `db_max_overflow=10`), `infra/README.md` (`0 B`), `infra/scripts/deploy.sh` (`0 B`), `infra/nginx/` (empty), `infra/systemd/` (empty).
- **Database evidence:**
  - Alembic linear chain `0001`–`0005`; `alembic.ini` defers `sqlalchemy.url` to `Settings.require_database_url()`.
- **API evidence:**
  - `GET /health` returns static `{"status": "ok", "mode": "api"}` without DB readiness probe.
- **External-service status:**
  - Cloudflare Pages (FE), Host IT Smart VPS SM 2 (BE/DB), Cloudflare DNS, Let's Encrypt TLS, and Cloudflare R2 (media) are all unconfirmed/unpurchased candidates in `docs/`.
- **Testing evidence:**
  - `0` deployment smoke tests or load tests (local `vite build` passes per `BASELINE_TESTS.md`).
- **Security/production gaps:**
  - Serving `92.71 MiB` of `.mp4` videos from a small VPS origin under 2,000 concurrent users will saturate bandwidth; `15` sync DB connections per worker without PgBouncer risks connection exhaustion; PostgreSQL firewall/private-network rules and TLS are unconfigured; `main` branch protection is `False`.
- **Blockers or decisions:**
  - Unresolved owner purchase/selection of VPS/managed DB, domain, Cloudflare Pages/R2, and cookie domain topology.
- **Next implementation step:**
  - Satwik/owner confirms hosting, domain, and media offloading decisions, then implements `infra/nginx/`, `infra/systemd/`, `infra/scripts/deploy.sh`, and DB-aware `/health`.
- **Evidence classification:**
  - `CONFIRMED FACT`: `infra/` has `3` `0 B` files and `2` empty dirs; `frontend/public/` holds `92.71 MiB` of `.mp4` files; `uvicorn>=0.30.0` is in `pyproject.toml:13`.
  - `CONTRADICTION`: `COMPLETE_FEATURE_STATUS.md:729` and `FINAL_AUDIT_SUMMARY.md:116` falsely stated `uvicorn` is absent from `pyproject.toml`.
  - `MISSING WORK`: Deployment configs, `gunicorn`, DB readiness check, load tests.
  - `DEFERRED DECISION`: Hosting/domain/CDN vendors.

---

# BLOCKED FEATURES

## F08 — OTP account recovery

- **Status:** `BLOCKED`
- **Completion estimate:** Not started (zero implementation; `0 B` OTP adapter placeholder and nullable `phone_verified_at`/`email_verified_at` columns on `users` only).
- **What is implemented:**
  - `users.phone_verified_at` and `users.email_verified_at` nullable timestamp columns exist in `backend/app/models/user.py:69-78` and `0003_identity_schema.py:40-41`.
  - Empty placeholder file `backend/app/integrations/otp/base.py` (`0 B`).
- **What is incomplete:**
  - No `otp_challenges` DB table or Alembic migration (`backend/tests/test_identity_persistence.py:151` explicitly asserts `otp_challenges` is absent).
  - No backend recovery endpoints (`/api/v1/auth/recovery/request`, `/verify`), schemas, services, or OTP hashing/throttling logic.
  - No OTP provider adapter implementation (`integrations/otp/base.py` is `0 B`).
  - No frontend recovery UI (no "Forgot password?" flow on `LoginPage.tsx`), no route in `App.tsx`, and no methods in `frontend/src/lib/api/auth.ts`.
- **What remains to be done:**
  - Select and onboard an SMS/OTP provider (with DLT registration if India SMS).
  - Design and migrate `otp_challenges` table (hashed OTP, purpose binding, expiry, attempt counter, single-use flag).
  - Implement OTP provider adapter, rate-limited recovery endpoints/service, and frontend recovery flow + tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/LoginPage.tsx` (no forgot-password/OTP recovery link or form), `lib/api/auth.ts` (no recovery methods), `App.tsx` (no recovery route).
- **Backend evidence:**
  - `backend/app/integrations/otp/base.py` (`0 B`), `endpoints/auth.py` and `services/auth.py` (no recovery logic), `models/user.py:69-78` (`phone_verified_at`, `email_verified_at`).
- **Database evidence:**
  - `backend/migrations/versions/20261205_0003_identity_schema.py`: only `users.phone_verified_at` and `users.email_verified_at`; no `otp_challenges` table.
- **API evidence:**
  - None implemented; proposed `POST /api/v1/auth/recovery/request` and `/verify` do not exist.
- **External-service status:**
  - SMS/OTP provider is **unselected and un-onboarded** (no SDK, no credentials, no DLT sender/template approval).
- **Testing evidence:**
  - `backend/tests/test_identity_persistence.py:151` asserts `otp_challenges` is not in `Base.metadata.tables`. `0` recovery unit/integration/frontend tests.
- **Security/production gaps:**
  - Cannot ship self-service password reset without hashed expiring single-use OTPs, anti-enumeration generic responses, IP/phone/account throttling, and OTP log redaction.
- **Blockers or decisions:**
  - **External vendor blocker:** SMS/OTP vendor selection, DLT/sender registration, and credential provisioning, plus owner policy on OTP expiry, attempt/resend limits, and recovery rules.
- **Next implementation step:**
  - Owner/product decision to select and onboard SMS/OTP provider; once selected, Satwik defines `otp_challenges` migration + `integrations/otp/base.py` interface + recovery API fixtures for Santosh.
- **Evidence classification:**
  - `CONFIRMED FACT`: `backend/app/integrations/otp/base.py` is `0 B` and no OTP endpoints, tables, or UI screens exist.
  - `BLOCKED WORK`: External SMS/OTP vendor selection, onboarding, and DLT/credential setup block implementation.
  - `MISSING WORK`: `otp_challenges` migration, OTP adapter, recovery endpoints, frontend recovery flow, tests.

---

## F12 — PIN-code serviceability

- **Status:** `BLOCKED`
- **Completion estimate:** Early scaffold (frontend API adapter stub and demo-only header modal exist; backend endpoint, service, model, migration, and checkout validation are completely unimplemented / `0 B`).
- **What is implemented:**
  - `ordersApi.checkServiceability(pincode)` declared in `frontend/src/lib/api/orders.ts:84-97`, returning 2 mock slots in demo mode or `POST /serviceability/check` in API mode.
  - `StoreHeader.tsx:32-34,86-92,367-399` has a cosmetic PIN-code modal updating local state (`currentPincode`) with `"${inputPincode} (NCR Service Hub)"` for any 6 digits without calling any API.
  - `frontend/src/config/pricing.ts:42` lists demo PINs (`defaultPincodeList`).
- **What is incomplete:**
  - `backend/app/api/v1/endpoints/serviceability.py`, `services/serviceability.py`, and `models/delivery_zone.py` are all **`0 B`** empty files.
  - `serviceability` is not mounted in `backend/app/api/v1/router.py` (`POST /api/v1/serviceability/check` returns `404`).
  - No `delivery_zones` table exists in migrations `0001`–`0005` (`test_orders_payments_persistence.py:173` explicitly asserts `"delivery_zones"` is excluded).
  - `checkout_service.create_checkout_quote` and `create_order_from_cart` (`services/checkout.py`) perform zero PIN-code serviceability checks, and `CheckoutPage.tsx` never invokes `ordersApi.checkServiceability`.
- **What remains to be done:**
  - Obtain owner-approved served PIN-code / delivery-zone list, delivery fee per zone, and cutoff rules.
  - Implement `delivery_zones` model/migration, `serviceability` service/endpoint (`POST /api/v1/serviceability/check`), and mount in `api_v1_router`.
  - Enforce server-side address serviceability in both `create_checkout_quote` and `create_order_from_cart`; wire `StoreHeader.tsx` and `CheckoutPage.tsx` to `ordersApi.checkServiceability` in API mode.
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:5-13,84-97`, `components/storefront/StoreHeader.tsx:86-92,367-399`, `pages/store/CheckoutPage.tsx` (does not call `checkServiceability`), `config/pricing.ts:42`.
- **Backend evidence:**
  - `0 B` empty placeholders: `endpoints/serviceability.py`, `services/serviceability.py`, `models/delivery_zone.py`; not mounted in `api/v1/router.py`.
- **Database evidence:**
  - No `delivery_zones` table in migrations `0001`–`0005` (`test_orders_payments_persistence.py:173`).
- **API evidence:**
  - Frontend adapter declares `POST /api/v1/serviceability/check`, **which is unmounted (`404 Not Found`) on the backend**, though no active UI screen currently invokes it in API mode.
- **External-service status:**
  - No external PIN-code lookup vendor selected (owner-managed zones planned).
- **Testing evidence:**
  - `test_orders_payments_persistence.py:173` & `test_cart_inventory_persistence.py:141` assert `delivery_zones` is excluded; `0` serviceability unit/integration/frontend tests.
- **Security/production gaps:**
  - Any customer address with any valid 6-digit PIN (`000000`–`999999`) passes checkout quote and order placement in API mode with zero geographic restriction.
- **Blockers or decisions:**
  - **Owner business decision blocker:** confirmed list of served PIN codes/zones, delivery fee rules per zone, and cutoff times (`docs/features_implementation.md:447`).
- **Next implementation step:**
  - Obtain owner-approved served PIN-code/zone matrix; then Satwik adds `delivery_zones` migration/service/endpoint + checkout validation, and Santosh wires `CheckoutPage.tsx` and `StoreHeader.tsx` in API mode.
- **Evidence classification:**
  - `CONFIRMED FACT`: `ordersApi.checkServiceability` exists in `orders.ts`, while `serviceability.py` (endpoint/service), `delivery_zone.py`, and `delivery_zones` DB table do not exist (`0 B`).
  - `BLOCKED WORK`: Unresolved owner decision on served PIN codes, zones, and zone pricing blocks backend/DB implementation.
  - `CONTRADICTION`: `docs/features_implementation.md:434` lists `POST /api/v1/serviceability/check` as "Existing", whereas the backend route is unmounted (`404`) and `serviceability.py` is `0 B`.
  - `MISSING WORK`: Backend zone schema/migration, endpoint, checkout revalidation, frontend API wiring, tests.

---

## F13 — Delivery slots

- **Status:** `BLOCKED`
- **Completion estimate:** Early scaffold (demo-only hardcoded slot selector and optional `slot_id` DTO field exist; backend model, migration, slot APIs, capacity reservation, and API-mode UI are unimplemented).
- **What is implemented:**
  - Frontend `ordersApi.checkServiceability` response type (`orders.ts:7-12`) defines `available_slots`, `QuoteRequest.slot_id` (`line 30`), and `CreateOrderRequest.slot_id` (`line 57`).
  - `CheckoutPage.tsx` demo mode (`lines 407-424,834-883`) provides 2 hardcoded slots (`Morning (6 AM - 9 AM)`, `Evening (5 PM - 8 PM)`) persisted in `AppStoreContext.selectedDeliverySlot` (`lines 42,233-234,310`).
  - Backend schemas `QuoteRequest.slot_id` (`schemas/checkout.py:14`) and `CreateOrderRequest.slot_id` (`schemas/order.py:15`) accept optional `slot_id`.
- **What is incomplete:**
  - `backend/app/models/delivery_slot.py` and `endpoints/serviceability.py` are **`0 B`**.
  - No `delivery_slots` table in migrations `0001`–`0005` and no `slot_snapshot` column on `orders` or `checkout_quotes` (`test_orders_payments_persistence.py:174,185-186` explicitly assert both are excluded).
  - **Silent parameter drop:** `endpoints/checkout.py:55-75` and `endpoints/orders.py:129-136` ignore `payload.slot_id`, and `checkout_service` never validates, reserves capacity for, or records a slot.
  - `CheckoutPage.tsx` in API mode (`lines 190-396`) renders no delivery slot selection step and never sends `slot_id`; `OrderSuccessPage.tsx` and `OrderDetailPage.tsx` in API mode show no delivery slot; no admin delivery-slot CRUD/capacity management exists.
- **What remains to be done:**
  - Confirm owner rules on slot windows, daily capacity limits, cutoff times, timezone (`Asia/Kolkata`), and admin management.
  - Create `delivery_slots` (and slot capacity/order snapshot) schema & migration, slot retrieval/admin CRUD endpoints, and atomic slot-capacity reservation in `create_order_from_cart`.
  - Add slot selection to `CheckoutPage.tsx` API mode and display slot snapshots in `OrderSuccessPage.tsx` / `OrderDetailPage.tsx`.
- **Frontend evidence:**
  - `frontend/src/lib/api/orders.ts:7-12,30,57`, `pages/store/CheckoutPage.tsx:190-396` (absent in API mode) vs `407-424,834-883` (demo mode), `store/AppStoreContext.tsx:42,233-234,310`.
- **Backend evidence:**
  - `backend/app/models/delivery_slot.py` (`0 B`), `schemas/checkout.py:14`, `schemas/order.py:15` (ignored by `endpoints/checkout.py`, `endpoints/orders.py`, `services/checkout.py`).
- **Database evidence:**
  - No `delivery_slots` table and no `slot_snapshot` column on `orders` or `checkout_quotes` in migrations `0001`–`0005` (`test_orders_payments_persistence.py:174,185-186`).
- **API evidence:**
  - `QuoteRequest.slot_id` and `CreateOrderRequest.slot_id` are accepted and silently discarded; no slot listing or admin slot configuration endpoints exist.
- **External-service status:**
  - None required.
- **Testing evidence:**
  - `test_orders_payments_persistence.py:174,185-186` asserts `delivery_slots` and `slot_snapshot` are absent; `0` delivery-slot tests exist.
- **Security/production gaps:**
  - Sending `slot_id` to `/checkout/quote` or `/orders` returns success while silently dropping the customer's slot choice; without atomic slot capacity locking, concurrent orders cannot enforce slot limits.
- **Blockers or decisions:**
  - **Owner business decision blocker:** delivery windows, per-slot order caps, cutoff lead times, and timezone rules (`docs/features_implementation.md:476`).
- **Next implementation step:**
  - Obtain owner-approved slot schedule, capacity, and cutoff rules; then Satwik designs `delivery_slots` + `orders.slot_snapshot` migration and atomic reservation logic, and Santosh wires slot selection into API-mode `CheckoutPage.tsx`.
- **Evidence classification:**
  - `CONFIRMED FACT`: `delivery_slot.py` is `0 B`, `delivery_slots` table and `slot_snapshot` columns do not exist, and API-mode `CheckoutPage.tsx` has no slot selector.
  - `CONTRADICTION`: `QuoteRequest.slot_id` (`schemas/checkout.py:14`) and `CreateOrderRequest.slot_id` (`schemas/order.py:15`) accept `slot_id` while endpoints/services silently discard it.
  - `BLOCKED WORK`: Unresolved owner schedule, cutoff, and capacity decisions block schema and checkout slot reservation.
  - `MISSING WORK`: `delivery_slots` schema/migration, slot APIs, atomic capacity locking, API-mode checkout slot UI, tests.

---

## F23 — Delivery personnel, assignment and owner reassignment

- **Status:** `BLOCKED`
- **Completion estimate:** Not started (all 6 assigned backend files are `0 B` empty placeholders; no DB tables, API routes, or dedicated frontend pages exist).
- **What is implemented:**
  - Only `0 B` empty placeholder files exist in the backend tree (`admin_delivery.py`, `schemas/delivery.py`, `services/delivery.py`, `repositories/delivery.py`, `models/delivery_person.py`, `models/delivery_assignment.py`).
  - Demo-only `AdminOrderDetailPage.tsx:375-389` includes a free-text `Internal Dispatch Notes` textarea (`placeholder="Driver name, crate ID..."`) stored in `localStorage`.
- **What is incomplete:**
  - Everything: delivery personnel model/CRUD, delivery assignment & history model, auto-assignment & manual override/reassignment service, admin endpoints & router mounting, frontend admin delivery UI / order assignment panel, and tests.
- **What remains to be done:**
  - Obtain owner decisions on personnel fields, zone/PIN coverage, capacity rules, auto-assignment trigger timing, and reassignment rules (`docs/features_implementation.md:763-768`).
  - Create Alembic migration and models (`delivery_persons`, `delivery_assignments`), schemas, repository, assignment service, `admin_delivery.py` endpoints (mounted in `router.py`), frontend admin UI, and integration tests.
- **Frontend evidence:**
  - No route in `App.tsx` or nav item in `AdminSidebar.tsx`; no methods in `lib/api/admin.ts`; `pages/admin/AdminOrderDetailPage.tsx:375-389` (demo-only free-text dispatch note).
- **Backend evidence:**
  - `0 B` empty placeholders: `endpoints/admin_delivery.py`, `schemas/delivery.py`, `services/delivery.py`, `repositories/delivery.py`, `models/delivery_person.py`, `models/delivery_assignment.py`. Not imported in `api/v1/router.py`.
- **Database evidence:**
  - No `delivery_personnel` or `delivery_assignments` tables in `0001`–`0005`.
- **API evidence:**
  - None declared in `admin.ts` or mounted in `router.py`.
- **External-service status:**
  - No delivery aggregator selected; no driver login/app or live tracking per scope (`docs/features_implementation.md:746,759`).
- **Testing evidence:**
  - `0` tests.
- **Security/production gaps:**
  - Future implementation must ensure invalid/inactive personnel cannot be assigned, order state is validated, reassignment is audited, and no unintended driver auth surface is added.
- **Blockers or decisions:**
  - **Owner operational/business policy blocker** (`docs/features_implementation.md:763-768`): delivery personnel schema, zone-to-personnel mapping, capacity limits, auto-assignment timing & algorithm, and customer visibility rules.
- **Next implementation step:**
  - Obtain owner sign-off on delivery personnel, zones, capacity, and auto-assignment rules before Satwik authors the schema/migration and API contract.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: All 6 `delivery*` backend files verified as `0 B`; `App.tsx` & `router.py` have no delivery routes.
  - `BLOCKED WORK`: Blocked on unresolved owner zone/capacity/auto-assignment business rules (`docs/features_implementation.md:763-768`).
  - `MISSING WORK`: Full stack (DB migration, models, services, endpoints, frontend UI, tests).

---

## F25 — Payment method selection and gateway payment

- **Status:** `BLOCKED`
- **Completion estimate:** Early-to-moderate domain scaffold (provider-neutral `PaymentAttempt`/`PaymentEvent` DB tables, `create_order_from_cart` `pending_payment` flow, and `process_payment_webhook` domain deduplication/transition service exist and are Postgres-tested, but gateway vendor selection/onboarding, `endpoints/payments.py`, `integrations/payments/base.py`, signature verification, and API-mode online payment UI are blocked/unimplemented).
- **What is implemented:**
  - Database tables `payment_attempts` and `payment_events` (`models/payment.py`, `models/payment_event.py`, migration `0005_checkout_orders_payments_schema`).
  - `services/checkout.py:452-491,571-582` creates `status="pending_payment"`, `payment_status="pending"` orders, `PaymentAttempt` rows, and expiring `InventoryReservation` rows for non-COD `payment_method` values.
  - `services/payments.py:183-386` implements `process_payment_webhook` with atomic `PaymentEvent` deduplication (`UniqueConstraint("provider", "provider_event_id")`), `FOR UPDATE` locking, amount/currency conflict checks (`ConflictError`), and `payment.authorized` / `payment.captured` / `payment.failed` state transitions + reservation capture.
  - `CheckoutPage.tsx:998-1169` provides demo-mode UI for UPI, Card/NetBanking, and COD (`"Demo sandbox: no actual card charge is processed"`).
- **What is incomplete:**
  - **External gateway unselected/unonboarded:** Cashfree remains an unconfirmed candidate (`docs/features_implementation.md:818,1357`); no Cashfree/gateway SDK, credentials, or webhook secrets exist in `backend/pyproject.toml`, `core/config.py`, or `backend/.env.example`.
  - `endpoints/payments.py`, `schemas/payment.py`, `repositories/payments.py`, `integrations/payments/base.py`, and `tests/integration/test_payment_webhooks.py` are all **`0 B`** empty placeholders.
  - `CheckoutPage.tsx:236-240,372-374` **hardcodes `payment_method: 'cod'` in API mode** and states `"Online gateway payments are not yet enabled."`
  - `endpoints/orders.py:40-58` `_to_order_detail` never populates `payment_action` from `PaymentAttempt`, even though `OrderDetail` (`schemas/order.py:53`, `orders.ts:80`) defines `payment_action`.
  - `CreateOrderRequest.payment_method` (`schemas/order.py:17`, `orders.ts:59`) is an unvalidated `str` rather than an allowlisted enum.
  - No HTTP webhook signature verification (HMAC/headers) exists anywhere.
- **What remains to be done:**
  - Owner confirms payment gateway provider (e.g., Cashfree), completes KYC/onboarding, and provisions sandbox credentials.
  - Implement provider adapter in `integrations/payments/`, payment initiation + signature-verified `POST /api/v1/payments/webhooks/{provider}` in `endpoints/payments.py`, populate `payment_action` in `orders.py`, narrow `payment_method` validation, wire online payment selection & gateway redirect/checkout flow in `CheckoutPage.tsx`, and populate `test_payment_webhooks.py`.
- **Frontend evidence:**
  - `frontend/src/pages/store/CheckoutPage.tsx:236-240,372-374` (API mode hardcodes `'cod'`), `lines 998-1169` (demo-only UPI/Card/COD UI); `lib/api/orders.ts:59,80`; `types/index.ts:73`.
- **Backend evidence:**
  - `backend/app/services/payments.py:183-386`, `services/checkout.py:452-582`, `models/{payment,payment_event}.py`; `0 B` empty placeholders: `endpoints/payments.py`, `schemas/payment.py`, `repositories/payments.py`, `integrations/payments/base.py`, `tests/integration/test_payment_webhooks.py`.
- **Database evidence:**
  - `payment_attempts` (partial unique `(provider, provider_order_id)` where non-null, `status IN ('pending','authorized','captured','failed','cod_pending','refunded','partially_refunded')`) and `payment_events` (unique `(provider, provider_event_id)`) in `0005_checkout_orders_payments_schema.py:553-694`.
- **API evidence:**
  - `POST /api/v1/orders` accepts `payment_method: str`, but no payment intent/initiation or webhook HTTP routes are mounted in `router.py`; `_to_order_detail` omits `payment_action`.
- **External-service status:**
  - **Cashfree candidate unconfirmed/unonboarded** — no merchant account, KYC, sandbox credentials, or SDK integrated (`docs/features_implementation.md:818,1357`).
- **Testing evidence:**
  - `test_orders_payments_persistence.py` (`6 passed`) and `test_orders_payments_concurrency.py` (`10 passed`, `BASELINE_TESTS.md`) test `PaymentAttempt`, `PaymentEvent`, `process_payment_webhook` concurrent dedup, and expiry races directly against PostgreSQL. `tests/integration/test_payment_webhooks.py` is `0 B` (no HTTP/signature webhook tests).
- **Security/production gaps:**
  - No webhook signature verification implemented yet; `CreateOrderRequest.payment_method` accepts any non-empty string up to 32 chars.
- **Blockers or decisions:**
  - **External vendor blocker** — payment gateway selection, KYC/merchant onboarding, fee approval, and sandbox credentials (`docs/features_implementation.md:818,826,1357`).
- **Next implementation step:**
  - Owner confirms payment gateway selection and provides sandbox credentials; then Satwik implements `integrations/payments/` + signature-verified `endpoints/payments.py` + `payment_action`, and Santosh enables online payment selection in API-mode `CheckoutPage.tsx`.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `models/{payment,payment_event}.py`, `services/payments.py:183-386`, `CheckoutPage.tsx:236-240,372-374`, `0 B` files (`endpoints/payments.py`, `integrations/payments/base.py`, `test_payment_webhooks.py`).
  - `BLOCKED WORK`: Gateway provider (Cashfree candidate) unselected/unonboarded; cannot build vendor-specific initiation/webhook signature verification.
  - `MISSING WORK`: Provider adapter, HTTP webhook/intent endpoints, `payment_action` serialization, API-mode online payment UI, `test_payment_webhooks.py`.

---

## F27 — Refunds and payment reconciliation

- **Status:** `BLOCKED`
- **Completion estimate:** Early scaffold (only `refunded` / `partially_refunded` enum values and `ALLOWED_PAYMENT_TRANSITIONS` map exist; no `refunds` table, refund endpoints/services, reconciliation worker, payment adapter, or admin refund UI exist).
- **What is implemented:**
  - `Order.payment_status` and `PaymentAttempt.status` constraints (`models/payment.py:46-50`, `order.py:47-51`, `0005`) permit `'refunded'` and `'partially_refunded'`.
  - `services/payments.py:46-47` defines `ALLOWED_PAYMENT_TRANSITIONS["captured"] = {"refunded", "partially_refunded"}` and `"partially_refunded" -> {"refunded", "partially_refunded"}`.
  - Demo-only `AppStoreContext.tsx:389-421` auto-credits demo wallet balance and sets `paymentStatus: 'Refunded'` on cancelling `'Paid (simulated)'` orders.
- **What is incomplete:**
  - No `refunds` table exists (`test_orders_payments_persistence.py:172` explicitly verifies `"refunds" not in Base.metadata.tables`).
  - `workers/payment_reconciliation.py`, `endpoints/payments.py`, `integrations/payments/base.py`, `schemas/payment.py`, and `repositories/payments.py` are all **`0 B`** empty placeholders.
  - `process_payment_webhook` (`services/payments.py:291-382`) does **not** handle refund webhooks (raises `Unsupported webhook event type`).
  - No admin refund initiation/recording endpoint, refundable-balance guard, or reconciliation job exists; `AdminOrderDetailPage.tsx` has no refund or reconciliation panel in either mode.
- **What remains to be done:**
  - Select and onboard payment gateway (Cashfree candidate) and finalize owner refund/cancellation/COD-return policies.
  - Create `refunds` table + Alembic migration, provider refund adapter, refund initiation & webhook handling with over-refund prevention, `payment_reconciliation.py` worker, admin refund endpoints, and `AdminOrderDetailPage.tsx` refund panel.
- **Frontend evidence:**
  - `frontend/src/pages/admin/AdminOrderDetailPage.tsx` (no refund UI), `lib/api/admin.ts` (no refund methods), `store/AppStoreContext.tsx:389-421` (demo-only simulated refund to wallet).
- **Backend evidence:**
  - `backend/app/services/payments.py:46-47`, `models/{order,payment}.py`; `0 B` empty placeholders: `workers/payment_reconciliation.py`, `endpoints/payments.py`, `integrations/payments/base.py`, `schemas/payment.py`, `repositories/payments.py`.
- **Database evidence:**
  - `payment_attempts` & `orders` have `refunded`/`partially_refunded` check constraints in `0005`; **no `refunds` table** exists (`test_orders_payments_persistence.py:172`).
- **API evidence:**
  - None declared in `admin.ts` or mounted in `router.py`.
- **External-service status:**
  - **Blocked on payment gateway selection/onboarding** (Cashfree candidate unverified, `docs/features_implementation.md:875`).
- **Testing evidence:**
  - `0` tests for refunds or reconciliation (`test_payment_webhooks.py` is `0 B`).
- **Security/production gaps:**
  - Cancelling a captured online order (`services/orders.py:376-388`) restocks inventory but does **not** trigger or record any refund, risking unrefunded captured charges once online payments are enabled.
- **Blockers or decisions:**
  - **External gateway blocker + owner refund/reconciliation policy** (`docs/features_implementation.md:875,883`).
- **Next implementation step:**
  - Confirm gateway selection & refund policy; then Satwik designs `refunds` schema/migration, refund service, and `payment_reconciliation.py` worker.
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `services/payments.py:46-47`, `0005` status constraints, `workers/payment_reconciliation.py` (`0 B`), `test_orders_payments_persistence.py:172`.
  - `BLOCKED WORK`: Gateway provider unselected (`docs/features_implementation.md:875,883`).
  - `MISSING WORK`: `refunds` table, refund service/endpoints, `payment.refunded` webhook handling, reconciliation worker, admin UI.

---

## F34 — External email/SMS/WhatsApp notifications and downtime alerts

- **Status:** `BLOCKED`
- **Completion estimate:** Not started (blocked on external provider selection, credentials, and monitoring setup).
- **What is implemented:**
  - `backend/app/db/session.py:64-69` implements `check_database_readiness()`, and `endpoints/health.py:10-13` exposes `GET /health` and `GET /api/v1/health`, **but `/health` returns static `{"status": "ok", "mode": "api"}` without calling `check_database_readiness()`**. All notification/alert workers and OTP/SMS integrations are `0 B`.
- **What is incomplete:**
  - No external uptime monitor or downtime alert webhook/email, no SMTP/transactional email adapter, no SMS/OTP adapter (DLT sender ID), no durable outbox table or `workers/notifications.py` worker, and `/health` does not verify PostgreSQL connectivity.
- **What remains to be done:**
  - Select and onboard monitoring/alerting vendor, transactional email/SMTP provider, and SMS provider (if approved); wire `check_database_readiness()` into `/health` (or `/ready` returning `503` on DB failure); implement outbox/worker (`workers/notifications.py`) and alert thresholds/escalation runbooks.
- **Frontend evidence:**
  - None required for backend downtime alerts (`docs/features_implementation.md` §4 F34).
- **Backend evidence:**
  - `backend/app/workers/notifications.py` (`0 B`), `integrations/otp/base.py` (`0 B`), `endpoints/notifications.py` (`0 B`), `endpoints/health.py:10-13` (static return), `db/session.py:64-69` (unused `check_database_readiness`).
- **Database evidence:**
  - No outbox, notification delivery log, or alert state tables exist in `0001`–`0005`.
- **API evidence:**
  - `GET /health` and `GET /api/v1/health` return `200 {"status": "ok", "mode": "api"}` unconditionally (even if PostgreSQL is down).
- **External-service status:**
  - Email/SMTP, SMS/OTP (India DLT), uptime monitor/alerting, and automated WhatsApp Business (excluded unless approved) are all unselected and unconfigured.
- **Testing evidence:**
  - `backend/tests/contract/test_api_fixtures.py:31-42` (`3 passed`, tests static `/health` response); `tests/db/test_db_foundation.py:84-90` (`6 passed`, unit-tests `check_database_readiness` with a `MagicMock` engine). `0` alerting/worker tests.
- **Security/production gaps:**
  - Production outages or DB pool exhaustion are invisible to operators (`/health` always returns `200`); future alert payloads must redact secrets and customer PII.
- **Blockers or decisions:**
  - Blocked on owner selection of uptime monitor, alert recipients/thresholds, email/SMS providers, and hosting (`F41`).
- **Next implementation step:**
  - Satwik (`backend/**`): Wire `check_database_readiness()` into readiness health check and select an uptime monitoring target once `F41` hosting is chosen.
- **Evidence classification:**
  - `CONFIRMED FACT`: `workers/notifications.py` and `integrations/otp/base.py` are `0 B`; `/health` does not call `check_database_readiness()`.
  - `REPOSITORY EVIDENCE`: `health.py:10-13`, `session.py:64-69`.
  - `BLOCKED WORK`: Unselected monitoring, email, and SMS vendors.
  - `MISSING WORK`: Durable outbox/worker, readiness probe, alert runbook.

---

# DEFERRED FEATURES

## F28 — Coupons, manual discounts and delivery thresholds

- **Status:** `DEFERRED`
- **Completion estimate:** Deferred / Demo-only (API-mode storefront cleanly defers totals to server quote without displaying fake coupons; backend `coupon.py`, `promotions.py`, `pricing.py`, `admin_promotions.py` are `0 B` placeholders, and `QuoteRequest`/`CreateOrderRequest` `coupon_code` field is currently ignored).
- **What is implemented:**
  - Demo-only `frontend/src/config/pricing.ts:21-58` defines `deliveryFee: 40`, `freeDeliveryThreshold: 499`, `sampleCoupons` (`ANNA10`, `ORGANIC20`), and helper functions, explicitly commented `"sample demo pricing"` with `"TODO: confirm with client"`.
  - `CartPage.tsx:204-235,436-490` and `AppStoreContext.tsx:144,227-232,263-265` implement demo-mode coupon & free-delivery bar behavior.
  - In **API mode**, `CartPage.tsx:108-202` and `CheckoutPage.tsx:190-396` intentionally hide demo coupon/threshold UI and display server-computed `discount` and `delivery_fee` from `POST /api/v1/checkout/quote`.
  - Backend schemas `QuoteRequest` (`schemas/checkout.py:15`) and `CreateOrderRequest` (`schemas/order.py:16`) include `coupon_code: str | None = None`, and `checkout_quotes` / `orders` tables have `discount_minor` and `delivery_fee_minor` columns (`0005`).
- **What is incomplete:**
  - All promotion/pricing backend files are **`0 B`** empty placeholders: `models/coupon.py`, `services/pricing.py`, `services/promotions.py`, `repositories/promotions.py`, `schemas/promotion.py`, `endpoints/admin_promotions.py`.
  - `endpoints/checkout.py:55-76` and `endpoints/orders.py:97-138` ignore `payload.coupon_code`, and `services/checkout.py:301-303,482-484` hardcodes `discount_minor=0` and `delivery_fee_minor=0`.
  - No `coupons` / `coupon_redemptions` tables exist (`test_orders_payments_persistence.py:175` asserts `"coupons" not in Base.metadata.tables`); no admin promotions UI exists in `App.tsx` or `AdminSidebar.tsx`.
- **What remains to be done:**
  - Confirm owner rules on delivery fee, free-delivery threshold, tax/GST, coupon types/eligibility/stacking, usage limits, and manual discounts (`docs/features_implementation.md:912`).
  - Implement `coupons` + redemption tracking migration, `services/pricing.py` & `services/promotions.py`, wire `coupon_code` + delivery thresholds into `checkout.py` & `orders.py`, add `admin_promotions.py` CRUD endpoints, add API-mode coupon UI in `CartPage`/`CheckoutPage` and admin promotions UI, and write race-safe usage-limit tests.
- **Frontend evidence:**
  - `frontend/src/config/pricing.ts:1-59`, `pages/store/CartPage.tsx:108-202` (API mode defers to server) vs `204-518` (demo mode), `pages/store/CheckoutPage.tsx:166,190-396`.
- **Backend evidence:**
  - `backend/app/schemas/{checkout.py:15,order.py:16}` (`coupon_code` ignored by `endpoints/{checkout,orders}.py` and `services/checkout.py:301-303,482-484`); `0 B` empty placeholders: `models/coupon.py`, `services/pricing.py`, `services/promotions.py`, `repositories/promotions.py`, `schemas/promotion.py`, `endpoints/admin_promotions.py`.
- **Database evidence:**
  - `checkout_quotes` and `orders` have `discount_minor >= 0` and `delivery_fee_minor >= 0` columns in `0005`; no `coupons` table exists (`test_orders_payments_persistence.py:175`).
- **API evidence:**
  - `QuoteRequest` & `CreateOrderRequest` declare `coupon_code`, creating silent-ignore drift if an external client passes `coupon_code`, though API-mode frontend currently omits it. No admin coupon endpoints mounted.
- **External-service status:**
  - None required (`docs/features_implementation.md:904`).
- **Testing evidence:**
  - `0` promotion/coupon/threshold tests (`tests/unit/test_pricing.py` and `services/pricing.py` are `0 B`).
- **Security/production gaps:**
  - If an external API client passes `coupon_code` to `/checkout/quote` or `/orders`, the backend silently accepts `200` with `discount: 0` instead of rejecting or applying it.
- **Blockers or decisions:**
  - Deferred pending post-core-MVP phase and owner pricing/GST/coupon/threshold policy confirmation (`docs/features_implementation.md:506,912`).
- **Next implementation step:**
  - Keep `F28` deferred until owner finalizes pricing/delivery-threshold/coupon rules (and reject non-empty `coupon_code` cleanly in `/checkout/quote` & `/orders` until implemented).
- **Evidence classification:**
  - `REPOSITORY EVIDENCE`: `pricing.ts:1-59`, `CartPage.tsx:108-202`, `endpoints/{checkout,orders}.py`, `services/checkout.py:301-303,482-484`, `0 B` files (`coupon.py`, `pricing.py`, `promotions.py`, `admin_promotions.py`).
  - `DEFERRED DECISION`: Coupons, delivery thresholds, and manual discounts deferred pending later phase & owner pricing policy; API-mode UI does not call broken promotion routes.
  - `CONTRADICTION`: `QuoteRequest`/`CreateOrderRequest` accept `coupon_code` while endpoints silently ignore it and set `discount_minor=0`.

---

## F31 — Website customer notifications

- **Status:** `DEFERRED`
- **Completion estimate:** Not started (deferred to `S-P6` / `F-P5`).
- **What is implemented:**
  - Nothing across frontend, backend API, or database (`AdminTopbar.tsx` has an admin-only demo-store alert bell belonging to `F24`, not customer notifications).
- **What is incomplete:**
  - All customer notification layers are absent: no UI bell/drawer or API adapter methods in `frontend/`, and all 5 backend notification modules (`models/notification.py`, `schemas/notification.py`, `services/notifications.py`, `api/v1/endpoints/notifications.py`, `workers/notifications.py`) are **`0 B`** empty placeholders.
- **What remains to be done:**
  - Define triggering events, retention, and unread/read semantics; create `notifications` ORM model and Alembic migration (`0006` in `S-P6`); implement owner-scoped `GET` / `POST .../read` endpoints; add customer notification UI in `StoreHeader.tsx` / `AccountPage.tsx` (`F-P5`) and tests.
- **Frontend evidence:**
  - `frontend/src/components/storefront/StoreHeader.tsx:174-330` (search, location, wallet, account, cart only — no notification bell); `lib/api/engagement.ts:1-78` (no notification methods).
- **Backend evidence:**
  - `0 B` empty placeholders: `models/notification.py`, `schemas/notification.py`, `services/notifications.py`, `api/v1/endpoints/notifications.py` (not imported in `api/v1/router.py`), `workers/notifications.py`.
- **Database evidence:**
  - No `notifications` table exists in `backend/migrations/versions/20261205_0001`–`0005` or `models/__init__.py`.
- **API evidence:**
  - No routes declared in `frontend/src/lib/api/*.ts` or mounted in `backend/app/api/v1/router.py`. Note path variance in docs: `docs/features_implementation.md` §4 F31 proposes `/api/v1/me/notifications`, while `docs/satwik_prompts.md:226` proposes `/api/v1/notifications`.
- **External-service status:**
  - None required (website-only notifications per PRD / `docs/features_implementation.md` §4 F31).
- **Testing evidence:**
  - `0` backend or frontend tests.
- **Security/production gaps:**
  - Future implementation must enforce strict `user_id` ownership scoping and ensure notification dispatch failures never roll back committed orders.
- **Blockers or decisions:**
  - Intentionally deferred to `S-P6` (`feat/engagement-ops-api`) / `F-P5` (`feat/engagement-polish-ui`); event list and retention policy need confirmation.
- **Next implementation step:**
  - Satwik (`backend/**`) locks `/notifications` vs `/me/notifications` DTO with Santosh and builds `notifications` table + endpoints in `S-P6`; Santosh (`frontend/**`) adds bell UI in `F-P5`.
- **Evidence classification:**
  - `CONFIRMED FACT`: All 5 backend notification files are `0 B` and no customer notification UI exists.
  - `REPOSITORY EVIDENCE`: `StoreHeader.tsx`, `api/v1/router.py`.
  - `MISSING WORK`: Model, migration, endpoints, FE UI, tests.
  - `DEFERRED DECISION`: Deferred to `S-P6`/`F-P5`; event catalog, retention, and route path pending.

---

# CONTRADICTED FEATURES

## F06 — Product reviews and ratings

- **Status:** `CONTRADICTED`
- **Completion estimate:** Not started in backend/DB/API (`0 B` stub files), while actively contradicted by hardcoded fake 5-star reviews, ratings, and testimonials in the frontend UI.
- **What is implemented:**
  - Only empty placeholder files exist in the backend (`models/review.py`, `schemas/review.py`, `services/reviews.py` — all **`0 B`**).
  - Frontend `ProductDetailPage.tsx:517-541` renders a `"Customer Notes"` accordion tab, `HomePage.tsx:532-590` renders a `"Community feedback"` testimonials marquee, and `HarvestBeltSection.tsx:12-81` (`DishOrbitCarousel`) renders star badges and `"loved"` counts.
  - `frontend/src/lib/api/engagement.ts:28-34,58-72` declares `getProductReviews` and `createProductReview` (unused and omitted from `lib/api/index.ts`).
- **What is incomplete:**
  - **Everything real is missing:** No `reviews` DB table or migration (`0001`–`0005`), no ORM model/schema/service/repository/API endpoints (`GET/POST /api/v1/products/{id}/reviews`), no review submission form, no verified-purchase check, no moderation workflow, and no tests.
  - **Active UI contradiction:** `ProductDetailPage.tsx:527-538` renders a **hardcoded 5-star rating** and fabricated quote (`"Crisp, clean taste with noticeable farm freshness. Arrived in the 7 AM morning slot."`) labeled **`"Verified household review"`** on **every single product**; `HomePage.tsx:132-184` renders 8 hardcoded 5-star testimonials; `HarvestBeltSection.tsx:12-80` displays hardcoded `4.8`–`5.0` star ratings and `164`–`520` likes (`dish-orbit-carousel.tsx:604-650`).
- **What remains to be done:**
  - Obtain owner policy decisions (verified-purchase requirement, 1-review-per-customer rule, moderation flow, edit/delete rules, rating bounds); immediately remove fabricated `"Verified household review"` / fake ratings from `ProductDetailPage.tsx` and `HarvestBeltSection.tsx`; then design/implement `reviews` table & migration, endpoints, frontend adapter/UI, and tests.
- **Frontend evidence:**
  - `frontend/src/pages/store/ProductDetailPage.tsx:517-541`, `pages/store/HomePage.tsx:132-184,532-590`, `components/storefront/HarvestBeltSection.tsx:12-81`, `components/ui/dish-orbit-carousel.tsx:604-650`, `lib/api/engagement.ts:28-34,58-72` (uncalled, not exported in `lib/api/index.ts`).
- **Backend evidence:**
  - `backend/app/models/review.py` (`0 B`), `schemas/review.py` (`0 B`), `services/reviews.py` (`0 B`). No `reviews` endpoint or router entry in `api/v1/router.py`.
- **Database evidence:**
  - No `reviews` table or columns in `backend/migrations/versions/20261205_0001`–`0005`.
- **API evidence:**
  - None implemented. `GET/POST /api/v1/products/{id}/reviews` declared in `engagement.ts:58-72` do not exist (`404`).
- **External-service status:**
  - None required (`docs/features_implementation.md:255`).
- **Testing evidence:**
  - `0` unit, integration, persistence, or frontend tests exist.
- **Security/production gaps:**
  - **Deceptive consumer UX:** Presenting hardcoded `"Verified household review"` and 5-star ratings on every product without real customer reviews or order verification creates false social proof / compliance risk. Future implementation needs rate limiting, XSS-safe rendering, PII hiding, and server-side purchase eligibility verification.
- **Blockers or decisions:**
  - Requires owner policy decisions on review eligibility, moderation, edit/delete rules, and whether reviews are in launch scope or deferred.
- **Next implementation step:**
  - Santosh (`frontend/**`): Remove the fabricated 5-star `"Verified household review"` block from `ProductDetailPage.tsx:527-538` and hardcoded star ratings from `HarvestBeltSection.tsx`. Satwik (`backend/**`) + Owner: Confirm review policy before creating `reviews` migration and endpoints.
- **Evidence classification:**
  - `CONFIRMED FACT`: Backend review files are `0 B` and no review DB schema or API route exists.
  - `REPOSITORY EVIDENCE`: `models/review.py` (`0 B`), `schemas/review.py` (`0 B`), `services/reviews.py` (`0 B`); `ProductDetailPage.tsx:517-541`; `HomePage.tsx:132-184`; `HarvestBeltSection.tsx:12-80`; `engagement.ts:58-72`.
  - `MISSING WORK`: Review DB migration, ORM model, schemas, service, endpoints, moderation, frontend submission UI, tests.
  - `CONTRADICTION`: `ProductDetailPage.tsx:537` displays hardcoded 5-star `"Verified household review"` on every product despite zero backend/DB review support, and `docs/features_implementation.md:241` claims no review UI exists in the frontend.

---

## F29 — Wallet balance and transactions

- **Status:** `CONTRADICTED`
- **Completion estimate:** Contradicted across layers (API-mode `WalletPage` actively calls non-existent `404` endpoints, `AdminWalletPage` mutates `localStorage` demo state without an API-mode guard, and `wallet_amount_minor` is accepted in checkout DTOs yet silently ignored by backend).
- **What is implemented:**
  - Demo-only state in `AppStoreContext.tsx:271-286,389-405,608-632` and `seedData.ts:683-751`.
  - Frontend `engagementApi` (`lib/api/engagement.ts:5-15,42-51`) declares `GET /wallet` and `GET /wallet/transactions` (not re-exported from `lib/api/index.ts`), and `WalletPage.tsx:44-101` actively calls both in API mode.
  - `AdminWalletPage.tsx:10-255` implements a ledger table and `"Add Manual Wallet Adjustment"` modal wired solely to `AppStoreContext`.
  - `orders` and `checkout_quotes` tables include `wallet_applied_minor` (`0005`), and `QuoteRequest` / `CreateOrderRequest` schemas include `wallet_amount_minor`.
- **What is incomplete:**
  - **Active `404` calls in API mode:** `WalletPage.tsx:51-54` calls `GET /api/v1/wallet` and `GET /api/v1/wallet/transactions` when `VITE_DATA_MODE=api`, both of which return **`404 Not Found`** because `api/v1/router.py` mounts no wallet routes.
  - **Unguarded demo mutation in `AdminWalletPage.tsx`:** `AdminWalletPage.tsx` has **no `isDemoMode()` branch**; in API mode `/admin/wallet` displays fake `seedData.ts` customers (`Demo Customer`, `Priya Sharma`) and posts fake `ADD_WALLET_ADJUSTMENT` mutations into browser `localStorage` under `"Immediate synchronization"`.
  - **All wallet backend files are `0 B`:** `models/wallet.py`, `schemas/wallet.py`, `services/wallet.py`, `repositories/wallet.py` are **`0 B`**, and no `wallets` / `wallet_transactions` tables exist (`test_orders_payments_persistence.py:176`).
  - **Silent `wallet_amount_minor` ignore & path/type drift:** `endpoints/checkout.py` & `endpoints/orders.py` accept `wallet_amount_minor` then ignore it (`wallet_applied_minor=0`); `docs/features_implementation.md:929` specifies `GET /api/v1/me/wallet` vs `engagement.ts:45` `/wallet`; `engagement.ts:11` restricts `type` to `'credit' | 'debit'` while `WalletPage.tsx:170` & `AdminWalletPage.tsx:104` use `'reward' | 'refund'`.
- **What remains to be done:**
  - Agree canonical wallet API contract (`/api/v1/me/wallet` vs `/api/v1/wallet` and transaction types `credit|debit|reward|refund`) and wallet accounting/expiry/partial-payment rules (`docs/features_implementation.md:941`).
  - Implement append-only `wallets` & `wallet_transactions` tables/migration, idempotent transactional wallet service/repository, customer & admin wallet endpoints, atomic `wallet_amount_minor` integration in `checkout.py` & `orders.py`, and API-mode guard/integration in `AdminWalletPage.tsx` & `CheckoutPage.tsx`.
- **Frontend evidence:**
  - `frontend/src/App.tsx:81,100`, `components/admin/AdminSidebar.tsx:41`, `lib/api/engagement.ts:5-15,42-51`, `pages/store/WalletPage.tsx:44-101`, `pages/admin/AdminWalletPage.tsx:10-255` (no `isDemoMode()` guard).
- **Backend evidence:**
  - `0 B` empty placeholders: `models/wallet.py`, `schemas/wallet.py`, `services/wallet.py`, `repositories/wallet.py`; `api/v1/router.py` (no wallet router mounted); `schemas/{checkout.py:16,order.py:18}` vs `services/checkout.py:305,486`.
- **Database evidence:**
  - `checkout_quotes` and `orders` have `wallet_applied_minor >= 0` (`0005`), but no `wallets` or `wallet_transactions` tables exist (`test_orders_payments_persistence.py:176`).
- **API evidence:**
  - `GET /api/v1/wallet` and `GET /api/v1/wallet/transactions` called by `WalletPage.tsx` -> **`404 Not Found`**. Route path contradicts `docs/features_implementation.md:929` (`/me/wallet`).
- **External-service status:**
  - None required (`docs/features_implementation.md:933`).
- **Testing evidence:**
  - `0` wallet tests (`test_orders_payments_persistence.py:176` only verifies `"wallet"` is excluded from S5).
- **Security/production gaps:**
  - `AdminWalletPage.tsx` misleads operators in API mode by displaying and mutating browser `localStorage` demo balances as if synced with the server; `WalletPage.tsx` fails with `404` ErrorState in API mode.
- **Blockers or decisions:**
  - Owner rules on wallet expiry, refund-to-wallet vs original-method, and partial wallet + COD/online combination (`docs/features_implementation.md:941`), plus resolving `/wallet` vs `/me/wallet` route contradiction.
- **Next implementation step:**
  - Gate `/wallet` and `/admin/wallet` cleanly until implemented, OR agree `/me/wallet` vs `/wallet` contract and implement `wallets`/`wallet_transactions` backend + API-mode `AdminWalletPage.tsx`.
- **Evidence classification:**
  - `CONTRADICTION`: Active API-mode `WalletPage` calls `404` `/wallet` endpoints; `AdminWalletPage` has zero `isDemoMode()` guard and mutates `localStorage` demo balances in API mode; `wallet_amount_minor` is accepted by checkout schemas then silently zeroed; `/wallet` vs `/me/wallet` path conflict.
  - `REPOSITORY EVIDENCE`: `WalletPage.tsx:44-101`, `AdminWalletPage.tsx:10-255`, `engagement.ts:42-51`, `0 B` wallet backend files, `router.py`.
  - `MISSING WORK`: Wallet tables, ledger service, endpoints, `AdminWalletPage` API integration, tests.

---

## F30 — Referral program and rewards

- **Status:** `CONTRADICTED`
- **Completion estimate:** Contradicted across layers (API-mode `ReferralsPage` actively calls a non-existent `404` endpoint, `AdminReferralsPage` displays hardcoded demo referrals in API mode without any guard, and demo behavior contradicts delayed post-return-period reward rules).
- **What is implemented:**
  - Demo-only state in `AppStoreContext.tsx:634-672` (`SIMULATE_FRIEND_REFERRAL`) and `seedData.ts:753-810` (`initialReferrals`).
  - Frontend `engagementApi.getReferrals()` (`lib/api/engagement.ts:17-26,53-56`) declares `GET /referrals` (not exported from `lib/api/index.ts`), and `ReferralsPage.tsx:35-82` actively calls it in API mode.
  - `AdminReferralsPage.tsx:11-206` renders summary cards, filterable table, and detail drawer purely from `AppStoreContext` `referrals` and `pricingConfig.referralRewardAmount`.
- **What is incomplete:**
  - **Active `404` call in API mode:** `ReferralsPage.tsx:42` calls `GET /api/v1/referrals` when `VITE_DATA_MODE=api`, returning **`404 Not Found`** because `api/v1/router.py` mounts no referral routes.
  - **Unguarded demo display in `AdminReferralsPage.tsx`:** `AdminReferralsPage.tsx` has **no `isDemoMode()` branch**; in API mode `/admin/referrals` silently displays fake `seedData.ts` referrals (`ANNA-DEMO88`, `Priya Sharma`, `Kunal Kapoor`) as live performance.
  - **All referral backend files are `0 B`:** `models/referral.py` and `services/referrals.py` are **`0 B`**; no referral schema, repository, endpoint, or registration referral-code field (`RegisterRequest` in `schemas/auth.py` / `auth.ts`) exists (`test_orders_payments_persistence.py:177`).
  - **Business-rule contradiction:** `docs/features_implementation.md:948,965` specifies reward credit only after first qualifying order **and return period** with anti-self-referral checks, whereas `ReferralsPage.tsx:230` claims `"credited instantly ... upon delivery"` and demo `SIMULATE_FRIEND_REFERRAL` credits immediately.
- **What remains to be done:**
  - Finalize owner rules on reward amounts, qualifying order minimum, return-period delay, cancellation/refund reversal, and anti-fraud checks (`docs/features_implementation.md:969`).
  - Create `referrals` table/migration, referral attribution at registration, qualification job/service crediting wallet idempotently, `GET /api/v1/referrals` & admin referral endpoints, and API-mode `AdminReferralsPage.tsx` + share/attribution UI.
- **Frontend evidence:**
  - `frontend/src/App.tsx:82,101`, `components/admin/AdminSidebar.tsx:42`, `lib/api/engagement.ts:17-26,53-56`, `pages/store/ReferralsPage.tsx:35-82,114-125,230`, `pages/admin/AdminReferralsPage.tsx:11-206` (no `isDemoMode()` guard).
- **Backend evidence:**
  - `backend/app/models/referral.py` (`0 B`), `services/referrals.py` (`0 B`), `api/v1/router.py` (no referral router mounted).
- **Database evidence:**
  - No `referrals` table in `0001`–`0005` (`test_orders_payments_persistence.py:177`).
- **API evidence:**
  - `GET /api/v1/referrals` called by `ReferralsPage.tsx` -> **`404 Not Found`**. No admin referral API exists.
- **External-service status:**
  - Native share / WhatsApp click-to-share only; no automated messaging service required (`docs/features_implementation.md:961`).
- **Testing evidence:**
  - `0` tests.
- **Security/production gaps:**
  - `AdminReferralsPage.tsx` presents fabricated demo referrals as live operational metrics in API mode; `ReferralsPage.tsx` fails with `404` ErrorState in API mode.
- **Blockers or decisions:**
  - Owner decision on reward amounts, qualification criteria, return-period delay, reversal, and anti-self-referral rules (`docs/features_implementation.md:969`); depends on `F29` Wallet implementation.
- **Next implementation step:**
  - Gate `/referrals` & `/admin/referrals` cleanly until `F29` wallet ledger & referral backend are built, then implement `referrals` schema/service/endpoints and wire `AdminReferralsPage.tsx`.
- **Evidence classification:**
  - `CONTRADICTION`: Active API-mode `ReferralsPage` calls `404` `/referrals`; `AdminReferralsPage` lacks `isDemoMode()` guard and displays fake `localStorage` referrals in API mode; instant-credit copy contradicts delayed post-return-period rule.
  - `REPOSITORY EVIDENCE`: `ReferralsPage.tsx:35-82`, `AdminReferralsPage.tsx:11-206`, `engagement.ts:53-56`, `models/referral.py` (`0 B`), `services/referrals.py` (`0 B`), `router.py`.
  - `MISSING WORK`: Referral schema/migration, attribution at signup, qualification worker, customer & admin API endpoints, `AdminReferralsPage` API wiring, tests.

---

## F37 — Contact form and customer support request

- **Status:** `CONTRADICTED`
- **Completion estimate:** Broken across boundary (frontend submits live API form to a missing `404` backend endpoint).
- **What is implemented:**
  - `frontend/src/components/storefront/HelpDrawer.tsx:18-40,106-142` renders a `"Send a Support Message"` form and in API mode (`!isDemoMode()`) calls `engagementApi.submitContactRequest({ name, contact, message })` (`lib/api/engagement.ts:74-77`), which issues `POST /api/v1/contact-requests`.
- **What is incomplete:**
  - Zero backend support exists: no `contact_requests` table, model, schema, service, or endpoint exists anywhere in `backend/`, so `POST /api/v1/contact-requests` returns **`404 Not Found`** in API mode.
  - `engagementApi` is omitted from the barrel export in `frontend/src/lib/api/index.ts`.
  - `docs/features_implementation.md` §4 F37 explicitly instructs *"do not build unless the team decides how requests are received/handled"*, yet `HelpDrawer.tsx` already invokes `/contact-requests` in API mode.
- **What remains to be done:**
  - Decide support triage workflow (admin inbox table vs email forwarding), rate limiting, and retention; either implement `contact_requests` table + throttled `POST /api/v1/contact-requests` + admin triage view in `S-P6`, OR disable/hide the API-mode contact form in `HelpDrawer.tsx` until backend support lands.
- **Frontend evidence:**
  - `frontend/src/components/storefront/HelpDrawer.tsx:7,18-40,106-142`, `lib/api/engagement.ts:36-40,74-77`, `lib/api/index.ts:1-18` (omits `engagementApi`).
- **Backend evidence:**
  - Zero files exist for contact requests (`api/v1/router.py` mounts no contact route; `models/__init__.py` has no contact model).
- **Database evidence:**
  - No `contact_requests` table in `0001`–`0005`.
- **API evidence:**
  - `POST /api/v1/contact-requests` called by `engagementApi.submitContactRequest` -> **`404 Not Found`** on backend.
- **External-service status:**
  - Email/helpdesk vendor unselected.
- **Testing evidence:**
  - `0` backend or frontend tests.
- **Security/production gaps:**
  - Customer support submissions fail with `404` in live API mode; future endpoint requires anti-spam rate limiting, input bounds, HTML/XSS sanitization on admin view, and privacy/retention rules.
- **Blockers or decisions:**
  - Unresolved triage destination (admin queue vs external helpdesk/email) and `S-P6` implementation.
- **Next implementation step:**
  - Satwik (`backend/**`) confirms triage workflow and adds `contact_requests` + `POST /api/v1/contact-requests` in `S-P6` (or Santosh gates the form behind `tel:`/`mailto:`/`wa.me` until `S-P6` merges).
- **Evidence classification:**
  - `CONTRADICTION`: `HelpDrawer.tsx` submits to `POST /api/v1/contact-requests` in API mode despite `0` backend implementation and `features_implementation.md` §4 F37 warning not to build without a triage decision; also `FULL_REPOSITORY_AUDIT.md:333` mis-cited `F33` instead of `F37` for `contact_requests`.
  - `REPOSITORY EVIDENCE`: `HelpDrawer.tsx:28`, `engagement.ts:74-77`.
  - `MISSING WORK`: Model, migration, endpoint, admin triage UI, tests.

---

## 5. Feature Dependency Overview Table

| Feature | Current Status | Can Start Now? | Requires Satwik | Requires Santosh | External Decision | Main Blocker |
| --- | --- | --- | --- | --- | --- | --- |
| `F01` — Home page, brand content and navigation | PARTIAL | Yes | No (optional CMS/newsletter) | Yes | Owner copy/claims approval (`brandClaims`, `businessInfo`) | Unapproved claims/placeholders, demo-coupled header/belt/recipes, `92.71 MiB` unreferenced videos |
| `F02` — Product catalogue list | PARTIAL | Yes | Yes (`seed_demo_data.py`, active-variant check) | Yes (`ShopPage` pagination, `ProductCard` cart fix) | Decide `compare_at_price_minor` / `onOffer` scope | Empty `seed_demo_data.py` (`0 B`), unpaged `ShopPage`, `ProductCard` PUT overwrite bug |
| `F03` — Categories, subcategories and category navigation | PARTIAL | Yes | Optional (`categories/{slug}`, descendant filter) | Yes (`CategoryPage` loading guard, `juices-beverages` fix) | Confirm subcategory depth for MVP | `CategoryPage` `!category` before loading flash, `/category/juices` 404 link, no subcategory UI |
| `F04` — Product search, filters, sorting and pagination | PARTIAL | Yes | Yes (`q` length/escaping, live-DB tests) | Yes (wire params + `nextCursor` + header search) | Agree `max_price_minor` / `offers` scope | `ShopPage`/`CategoryPage` call `useCatalogueData()` with no args; sort key hyphen vs underscore drift |
| `F05` — Product details, pack/variant selection, images and video | PARTIAL | Yes | Optional (multi-variant/video admin CRUD) | Yes (gallery, safe video player, `relatedProducts`, remove fake review) | Confirm video host (YouTube allowlist vs MP4) | Single-image duplicated gallery, ignored `media_video_url`, fake review, `0` FE tests |
| `F06` — Product reviews and ratings | CONTRADICTED | Partial (FE cleanup now; BE after policy) | Yes (`reviews` schema/API in `S-P6`) | Yes (remove fake review now; wire real UI in `F-P5`) | Owner review eligibility & moderation policy | Hardcoded 5-star `"Verified household review"` on every product while backend is `0 B` |
| `F07` — Customer registration and login | PARTIAL | Yes | Yes (`IntegrityError` -> `409`, phone norm, live-DB tests) | Yes (`AccountPage`/`StoreHeader` API decoupling) | Canonical phone format & verification requirement | Demo `currentCustomer` leakage in `AccountPage`/`StoreHeader`; unthrottled auth; registration race |
| `F08` — OTP account recovery | BLOCKED | No | Yes (`otp_challenges`, OTP adapter, endpoints) | Yes (recovery UI flow) | Select & onboard SMS/OTP provider + DLT + expiry rules | Unselected SMS/OTP vendor, missing DLT/credentials, `0 B` OTP adapter |
| `F09` — Customer profile and deletion request | PARTIAL | Yes | Yes (`IntegrityError` guards, `extra="forbid"`, admin resolution) | Yes (deletion UI, null email clearing) | Legal retention SLA & anonymization scope | Missing deletion UI (`authApi.requestDeletion` uncalled), no retention/anonymization workflow |
| `F10` — Saved addresses and default address | PARTIAL | Yes | Yes (fix `checkout_quotes` `ON DELETE RESTRICT`, lock default) | Yes (fix `ProfilePage` demo prefill, inline checkout add) | Quoted address delete policy & default fallback | `DELETE /addresses/{id}` 500 `IntegrityError` after any checkout quote; demo prefill in `ProfilePage` |
| `F11` — Persistent shopping cart | PARTIAL | Yes | Yes (enrich `CartLine` DTO, `get_or_create_cart` `ON CONFLICT`) | Yes (shared API cart state, stop `ProductCard` overwrite) | Guest-cart vs login-only policy | Raw `variant_id` UUIDs in `CartDrawer`/`CartPage`, `ProductCard` qty overwrite to `1` |
| `F12` — PIN-code serviceability | BLOCKED | No (FE mock only) | Yes (`delivery_zones`, `serviceability.py`, checkout check) | Yes (`StoreHeader`/`CheckoutPage` wiring) | Owner list of served PINs/zones, fees, cutoffs | Unresolved owner zone/PIN-code matrix; `serviceability.py` & `delivery_zone.py` are `0 B` |
| `F13` — Delivery slots | BLOCKED | No | Yes (`delivery_slots`, `slot_snapshot`, capacity locking) | Yes (API-mode slot selector & receipt display) | Owner slot windows, caps, cutoffs, IST rules | Unresolved owner slot schedule/caps; `delivery_slot.py` is `0 B`; `slot_id` silently dropped |
| `F14` — Cart totals, coupon and checkout quote | PARTIAL | Yes | Yes (wire/validate `coupon_code`/fees/tax, `test_pricing.py`) | Yes (`CartPage` summary, empty-cart UX, expiry timer) | Owner delivery fee, threshold, GST/tax rules | Hardcoded `0` fees/discounts/tax/wallet; `QuoteRequest` fields silently ignored; `test_pricing.py` `0 B` |
| `F15` — Checkout and order creation | PARTIAL | Yes (COD core) | Yes (allowlist `payment_method`, `201` status, `quote.address_id` check) | Yes (pass `quote_id`, preserve `Idempotency-Key` on retry) | Gateway (`F25`), zones (`F12`), slots (`F13`), pricing (`F14`) | Unallowlisted `payment_method`, `200` vs `201`, FE rotates `Idempotency-Key` in `catch`, no expiry scheduler |
| `F16` — Order confirmation and receipt | PARTIAL | Yes | Yes (expand `OrderDetail` DTO with breakdown/address/unit) | Yes (render full receipt in `OrderSuccessPage` API mode) | Coordinate `OrderDetail` DTO expansion | `_to_order_detail` omits persisted `address_snapshot`, breakdown totals, payment method, and `unit` |
| `F17` — Customer order list, detail, status timeline and cancellation | PARTIAL | Yes | Yes (eager-load `status_events`, keyset cursor, live-DB tests) | Yes (render timeline/breakdown/reason, `AccountPage` orders) | Online-paid cancellation refund rule (`F27`) | `status_events` omitted from `OrderDetail` API & UI; no refund trigger on cancelling `captured` order |
| `F18` — Owner/admin authentication and protected admin area | PARTIAL | Yes | Yes (`create_owner.py`, rate limit, `401`/live-DB tests) | Yes (`AdminTopbar` `authApi.logout()`, hide demo controls) | Owner credentials & single-device session policy | `create_owner.py` `0 B`, `AdminTopbar` logout skips `authApi.logout()`, demo badges in API mode |
| `F19` — Product CRUD, duplication and bulk editing | PARTIAL | Yes | Yes (`GET /admin/products/{id}`, delete/duplicate/bulk, `image_url` check) | Yes (`AdminProductsPage` hook fix, `ProductForm` UUIDs, no `blob:`) | Image storage vendor (R2 vs assets) & bulk semantics | `ProductForm` sends demo category IDs (`422`) & `blob:` URLs; inactive products 404 on edit; hook bug |
| `F20` — Inventory, stock adjustment, low-stock and availability | PARTIAL | Yes | Yes (movement history API, pagination, `test_inventory_rules.py`) | Yes (`AdminInventoryPage` hook fix, low-stock filter/UI) | Owner low-stock threshold policy | Rules-of-Hooks bug in `AdminInventoryPage`, unpaginated list, missing movement history API, `0 B` unit tests |
| `F21` — Admin dashboard and analytics | PARTIAL | Yes | Yes (fix `total_revenue`, time-series/breakdown APIs) | Yes (`AdminAnalyticsPage`/`AdminOrdersPage` hook fix, API charts) | Gross vs net revenue, COD/refund accounting, IST rules | API mode shows 3–4 KPIs only; `total_revenue` counts unpaid COD; Rules-of-Hooks bugs |
| `F22` — Customer administration | PARTIAL | Yes | Yes (`?query=`, `GET /admin/customers/{id}`, status/deletion APIs) | Yes (`AdminCustomersPage` hook fix, cursor/search/drawer) | Customer suspension & deletion approval policy | Rules-of-Hooks bug in `AdminCustomersPage`, no `?query=`/detail endpoint, `admin.ts` omits `cursor` |
| `F23` — Delivery personnel, assignment and owner reassignment | BLOCKED | No | Yes (models, migration, assignment service, `admin_delivery.py`) | Yes (delivery staff & assignment UI) | Owner personnel fields, zone mapping, capacity, assignment rules | Unresolved owner operational assignment policy; all 6 backend delivery files are `0 B` |
| `F24` — Audit log and internal admin notifications | NOT_STARTED | Yes (`S-P6`) | Yes (`audit_events` & `notifications` in `S-P6`) | Yes (remove demo `AdminTopbar` alerts, wire API bell/audit view) | Audit event taxonomy & retention policy | `audit_event.py` & `notification.py` are `0 B`; `AdminTopbar` bell shows demo `localStorage` counts |
| `F25` — Payment method selection and gateway payment | BLOCKED | No (vendor gate) | Yes (gateway adapter, webhook HMAC, `endpoints/payments.py`, `payment_action`) | Yes (API-mode online payment UI in `CheckoutPage`) | Select & onboard payment gateway (Cashfree candidate) + KYC | Unselected/un-onboarded gateway; `endpoints/payments.py` & `integrations/payments/base.py` are `0 B` |
| `F26` — COD order handling and collection | PARTIAL | Yes | Yes (enforce `delivered` vs capture invariant, COD refusal API) | Yes (capture reason input, `payment_action` display) | Owner COD order caps, PIN rules, refusal workflow | `transition_order_status` allows `delivered` with `cod_pending` & active reservation; no COD refusal flow |
| `F27` — Refunds and payment reconciliation | BLOCKED | No | Yes (`refunds` table, refund API, `payment_reconciliation.py`) | Yes (admin refund/reconciliation panel) | Gateway selection (`F25`) & owner refund/return policy | Blocked on payment gateway selection & refund policy; `payment_reconciliation.py` is `0 B` |
| `F28` — Coupons, manual discounts and delivery thresholds | DEFERRED | No (deferred; cleanup optional) | Yes (`coupons`, `pricing.py`, `promotions.py`, `admin_promotions.py`) | Yes (API-mode coupon & admin promo UI) | Owner pricing, fee, threshold, GST, coupon stacking rules | Intentionally deferred; `0 B` backend modules; `QuoteRequest`/`CreateOrderRequest` silently drop `coupon_code` |
| `F29` — Wallet balance and transactions | CONTRADICTED | Partial (FE guard now; BE in `S-P6`) | Yes (`wallets`/`wallet_transactions`, `/me/wallet` vs `/wallet`) | Yes (guard `AdminWalletPage`, fix `/wallet` contract) | Wallet expiry, refund-to-wallet, partial-pay rules | `WalletPage` hits `404` `/wallet` in API mode; `AdminWalletPage` mutates demo `localStorage` unguarded |
| `F30` — Referral program and rewards | CONTRADICTED | Partial (FE guard now; BE in `S-P6`) | Yes (`referrals` schema, signup attribution, qualification job) | Yes (guard `AdminReferralsPage`, fix instant-credit copy) | Reward amounts, qualifying criteria, return delay, anti-fraud | `ReferralsPage` hits `404` `/referrals` in API mode; `AdminReferralsPage` displays fake demo data unguarded |
| `F31` — Website customer notifications | DEFERRED | Yes (`S-P6`/`F-P5`) | Yes (`notifications` schema & API in `S-P6`) | Yes (customer notification bell/list in `F-P5`) | Event catalog, retention, `/notifications` vs `/me/notifications` | Intentionally deferred to `S-P6`/`F-P5`; all 5 notification modules are `0 B` |
| `F32` — WhatsApp and phone contact | PARTIAL | Yes | No (unless automated WABA approved) | Yes (fix `tel:` URI, add `wa.me` click-to-chat links) | Owner-approved support phone, WhatsApp number, email | Zero `wa.me` links exist in `frontend/src/`; `HelpDrawer` `tel:` URI includes `" (Demo Helpline)"` |
| `F33` — Browser GPS, order coordinates and Maps directions | NOT_STARTED | Yes (`S-P6`/`F-P5`) | Yes (`lat`/`lng` on `addresses` & `address_snapshot`) | Yes (geolocation capture & admin Maps directions link) | Privacy consent copy & coordinate retention policy | Zero geolocation/Maps code across FE/BE/DB (`S-P6` / `F-P5`) |
| `F34` — External email/SMS/WhatsApp notifications and downtime alerts | BLOCKED | No | Yes (DB-aware `/health`, outbox/`workers/notifications.py`) | No | Select uptime monitor, email/SMTP, SMS/DLT vendors & hosting | Unselected monitoring, email, and SMS vendors; `/health` ignores `check_database_readiness()` |
| `F35` — Invoices and downloadable receipts | NOT_STARTED | Yes (`S-P6`/`F-P5`) | Yes (`services/invoices.py`, `GET /orders/{id}/invoice`) | Yes (download button in `OrderDetailPage` API mode) | Legal GST Tax Invoice vs Order Receipt wording & format | `services/invoices.py` is `0 B`; API-mode `OrderDetailPage` has no invoice button |
| `F36` — Admin reports, CSV/Excel exports and full data export | PARTIAL | Yes | Yes (fix `total_revenue`, CSV escaping/streaming, `workers/exports.py`) | Yes (fix `AdminAnalyticsPage` hooks, Blob CSV download) | Revenue accounting, IST boundaries, full-export PII rules | `AdminAnalyticsPage` hook bug; `orders.csv` unescaped/unbounded; `total_revenue` counts unpaid orders |
| `F37` — Contact form and customer support request | CONTRADICTED | Partial (FE gate now; BE in `S-P6`) | Yes (`contact_requests` table + throttled endpoint in `S-P6`) | Yes (gate API form or wire admin triage in `F-P5`) | Support triage destination (admin queue vs email) & retention | `HelpDrawer` submits `POST /api/v1/contact-requests` in API mode -> `404 Not Found` |
| `F38` — Secure application configuration and secrets | PARTIAL | Yes | Yes (prod `@model_validator`, disable `/docs` in prod) | No | Production origins, cookie topology, secret manager | `Settings` lacks fail-closed production checks; integration secret fields absent |
| `F39` — Security controls, privacy and authorization | PARTIAL | Yes | Yes (global error handlers, rate limit, CSRF, CSV/URL validation) | Yes (`AdminTopbar` `authApi.logout()`, deletion UI) | Cookie domain topology (same-site vs cross-site CSRF) | No rate limiting, no CSRF, unhandled `500 IntegrityError`s, `AdminTopbar` logout cookie leak, `0 B` `audit_event.py` |
| `F40` — Database backup, restore and retention | NOT_STARTED | Partial (after `F41` choice) | Yes (`backup_postgres.sh`, retention jobs, restore drill) | No | Hosting (`F41`), off-server backup vendor, RPO/RTO, retention SLA | `backup_postgres.sh` & `infra/README.md` are `0 B`; off-server backup vendor unselected |
| `F41` — Hosting, domain, DNS, TLS and deployment | NOT_STARTED | Partial (after purchase) | Yes (`infra/nginx/`, `systemd/`, `deploy.sh`, `gunicorn`, DB `/health`) | Yes (offload `92.71 MiB` `.mp4`s to CDN/R2) | Owner selection/purchase of VPS, DB, domain, Cloudflare/R2 | `infra/` is 100% empty (`0 B` scripts, empty dirs); hosting/domain/R2 unselected |
| `F42` — CI, tests, release and client acceptance | PARTIAL | Yes | Yes (`conftest.py`, `test_inventory_rules.py`, live-DB HTTP E2E) | Yes (ESLint, Vitest, Playwright smoke tests + CI) | Enable `main` branch protection & client UAT | Monkeypatched `tests/integration/` (no live-DB HTTP E2E), `0` frontend tests/lint, `main` unprotected |

---

## 6. Contradiction Register

| Contradiction ID / Area | Source A | Source B | Actual Repository Evidence (`a02a522`) | Status Category | Recommended Resolution |
| --- | --- | --- | --- | --- | --- |
| **C01 — `F06` Fake Review & Missing API** | `frontend/src/pages/store/ProductDetailPage.tsx:526-538` renders hardcoded 5-star `"Verified household review"`; `HomePage.tsx:132-184` & `HarvestBeltSection.tsx:12-80` show fake 5-star ratings/likes; `engagement.ts:58-72` defines `/products/{id}/reviews` | `docs/features_implementation.md` §4 F06, `docs/santosh_rules.md:193` ("Never expose ... fake reviews"), `backend/app/` (`review.py` `0 B`) | `ProductDetailPage` displays fabricated review on every product; `engagementApi` review methods are uncalled, omitted from `api/index.ts`, and backend has no `reviews` model/route (`404`). | `F06` (`CONTRADICTED`) | Remove hardcoded review/ratings immediately; build `reviews` in `S-P6` (`0006`) after owner policy and wire `ProductDetailPage` in `F-P5`. |
| **C02 — `F29` Wallet `404`, Demo Admin Leak & Path Drift** | `WalletPage.tsx:51-54` calls `GET /wallet` & `/wallet/transactions`; `AdminWalletPage.tsx` mutates `AppStoreContext` unconditionally; `QuoteRequest`/`CreateOrderRequest` accept `wallet_amount_minor` | `models/wallet.py` (`0 B`), `services/wallet.py` (`0 B`), `docs/features_implementation.md:929` (`/me/wallet`), `services/checkout.py:305,486` (`wallet_applied_minor=0`) | Backend has `0` wallet routes (`404` in API mode); `engagementApi` omitted from `api/index.ts`; `AdminWalletPage` has no `isDemoMode()` guard and mutates `localStorage` in API mode; `/wallet` vs `/me/wallet` conflict; `type` enum omits `'reward'|'refund'`. | `F29` (`CONTRADICTED`) | Lock `/wallet` vs `/me/wallet` contract, implement `S-P6` wallet ledger + admin APIs, export `engagementApi`, guard `AdminWalletPage`. |
| **C03 — `F30` Referrals `404`, Demo Admin Leak & Rule Drift** | `ReferralsPage.tsx:42` calls `GET /referrals`; `AdminReferralsPage.tsx` reads `AppStoreContext` unconditionally; `ReferralsPage.tsx:230` claims `"credited instantly ... upon delivery"` | `models/referral.py` (`0 B`), `services/referrals.py` (`0 B`), `api/v1/router.py`, `docs/features_implementation.md:948,965` (delayed post-return credit) | Backend returns `404` on `/referrals` in API mode; `AdminReferralsPage` lacks `isDemoMode()` guard and shows fake referrals (`ANNA-DEMO88`) in API mode; demo copy contradicts post-return-period qualification rule. | `F30` (`CONTRADICTED`) | Implement `referrals` in `S-P6` (or feature-flag `/referrals` in API mode), guard/wire `AdminReferralsPage` in `F-P5`, align copy with delayed rule. |
| **C04 — `F37` Contact Form `404`** | `HelpDrawer.tsx:28-32` submits `POST /api/v1/contact-requests` via `engagementApi.submitContactRequest` in API mode | `docs/features_implementation.md` §4 F37 ("do not build unless team decides"), `backend/app/` (no contact model/route) | Backend returns `404 Not Found` on `POST /api/v1/contact-requests` in API mode. | `F37` (`CONTRADICTED`) | Confirm support triage workflow and build `contact_requests` in `S-P6`, or gate the API-mode form behind `tel:`/`mailto:`/`wa.me` until `S-P6` merges. |
| **C05 — `F32` False WhatsApp Claim in Prior Reports** | `COMPLETE_FEATURE_STATUS.md:573` & `FEATURE_STATUS_MATRIX.md:42` claim "`HelpDrawer.tsx` and `StoreFooter.tsx` render click-to-chat/tel links" | Actual `HelpDrawer.tsx:65-78`, `StoreFooter.tsx:110-117`, `AdminOrderDetailPage.tsx`, `business.ts:39` | **Zero `wa.me` links exist anywhere in `frontend/src/`** (`whatsappNumber` is unused); `StoreFooter` renders plain `<span>` text; `HelpDrawer` `tel:` href embeds literal `" (Demo Helpline)"`. | `F32` (`PARTIAL`) + Prior Report Error | Correct audit record; sanitize `tel:` URI in `HelpDrawer` and add real `wa.me` links once owner approves phone/WhatsApp number. |
| **C06 — `F36` False CSV-Wiring Claim in Prior Report** | `COMPLETE_FEATURE_STATUS.md:637` claims "`AdminAnalyticsPage.tsx` never wires `exportOrdersCsvUrl()` in API mode" | Actual `AdminAnalyticsPage.tsx:67-72` & `admin.ts:109-111` | `AdminAnalyticsPage.tsx:68` **does** wire `<a href={adminApi.exportOrdersCsvUrl()}>` in API mode (while exhibiting a Rules-of-Hooks violation at `line 59` and lacking fetch/Blob error handling). | `F36` (`PARTIAL`) + Prior Report Error | Correct audit record; fix Rules-of-Hooks in `AdminAnalyticsPage.tsx` and switch CSV link to credentialed `fetch` Blob download. |
| **C07 — `F41` False `uvicorn` Claim in Prior Reports** | `COMPLETE_FEATURE_STATUS.md:729` & `FINAL_AUDIT_SUMMARY.md:116` claim "`backend/pyproject.toml` lacks `uvicorn`/`gunicorn`" | Actual `backend/pyproject.toml:13` (`"uvicorn>=0.30.0"`) & `FULL_REPOSITORY_AUDIT.md:233` | `uvicorn>=0.30.0` **is** declared in `backend/pyproject.toml`; only `gunicorn` (multi-worker supervisor) and `infra/` deployment configs are absent. | `F41` (`NOT_STARTED`) + Prior Report Error | Correct audit record to state `uvicorn` is present while `gunicorn` and `infra/` are missing. |
| **C08 — `LOCAL_CONSOLIDATION_INVENTORY.md` Tracked vs Untracked** | `SPEC.md:43`, `FULL_REPOSITORY_AUDIT.md:39,58`, `FINAL_AUDIT_SUMMARY.md:26` claim `LOCAL_CONSOLIDATION_INVENTORY.md` is untracked; `LOCAL_CONSOLIDATION_INVENTORY.md:3` says "do not commit" | Actual `git ls-files LOCAL_CONSOLIDATION_INVENTORY.md` & `git status --short` | `LOCAL_CONSOLIDATION_INVENTORY.md` **is tracked** in git at `a02a522` (appears in `git ls-files`, absent from `git status ??`). | Governance / Repo Hygiene (`F42`) | Record tracked status accurately; remove from git tracking in a future cleanup PR if undesired. |
| **C09 — Stale Baseline in `features_implementation.md`, `coordination_guide.md`, `database.md`, `architecture.md`** | `features_implementation.md:5-6,71`, `coordination_guide.md:6,20`, `database.md:818,825`, `architecture.md` §7.2 claim backend files are `0 B`, `client.ts` omits `credentials: 'include'`, no `/login`/`/register`, no `addresses.ts`/`engagement.ts`, and password hash is `Argon2id` | Actual `a02a522` codebase (`main.py`, 14 endpoint modules / 34 handlers, `client.ts:49,96`, `LoginPage`/`RegisterPage`, `addresses.ts`, `engagement.ts`, `core/security.py:7-42`) | Backend HTTP layer (`S-P1`–`S-P5`) is merged; `client.ts` sends `credentials: 'include'`; `security.py` uses `PBKDF2-HMAC-SHA256` (`600_000` iterations), not `Argon2id`. | Cross-cutting (`F01`–`F42`) | Reconcile `coordination_guide.md` and `database.md` with actual `a02a522` contracts and `PBKDF2-SHA256` implementation. |
| **C10 — Legacy Rules vs Active Playbooks & `F24` Scope** | `satwik_rules.md` / `santosh_rules.md` bar Satwik from `endpoints/` & `schemas/`; `satwik_prompts.md:15-20,175` (PR `#24`) says `S-P1`–`S-P5` are unmerged and assigns `F24` to `S-P5` | Actual PR history (`#19`–`#23` merged) and `models/{audit_event,notification}.py` (`0 B`) | Satwik authored 100% of `backend/**` (`S-P1`–`S-P5` merged on `main`); Santosh owns 100% of `frontend/**`; `F24` was NOT implemented in `S-P5` (`0 B`). | Governance / `F24` (`NOT_STARTED`) | Update `satwik_prompts.md` / `santosh_prompts.md` to mark `S-P1`–`S-P5` merged, move `F24` to `S-P6`, and retire split-backend rules. |
| **C11 — Legacy `cd684d0` Audits (`5` files)** | `CURRENT_IMPLEMENTATION_AUDIT.md`, `FEATURE_STATUS_MATRIX.md`, `API_ALIGNMENT_AUDIT.md`, `PRODUCTION_READINESS_AUDIT.md`, `AUDIT_EXECUTIVE_SUMMARY.md` | Actual `a02a522` codebase (post PRs `#11`–`#24`) | Pinned to `cd684d0`; report `0%` backend HTTP, missing `LoadingSkeleton.tsx` (now deleted), `0` `/login` routes, and miss `F06`/`F29`/`F30`/`F37` contradictions and 5 Admin Rules-of-Hooks bugs. | Superseded Prior Audits | Archive or remove stale `cd684d0` reports once `docs/Current Feature Status.md` is reviewed. |
| **C12 — `F33` Mis-citation in `FULL_REPOSITORY_AUDIT.md`** | `FULL_REPOSITORY_AUDIT.md:333` attributes `contact_requests` to `F33` | `docs/features_implementation.md` (`F33` = Browser GPS/Maps, `F37` = Contact form) & `COMPLETE_FEATURE_STATUS.md:650` | `contact_requests` belongs to `F37`, not `F33`. | Prior Report Typo (`F33`/`F37`) | Use exact `F37` mapping (done in this audit). |
| **C13 — `POST /orders` Status `200` vs `201` & Ignored Checkout Fields** | `services/checkout.py:600` records `response_status=201` in `IdempotencyRecord`; `QuoteRequest` / `CreateOrderRequest` accept `slot_id`/`coupon_code`/`wallet_amount_minor`; `CheckoutPage.tsx:250-254` rotates `idempotencyKey` in `catch` | `endpoints/orders.py:97` returns HTTP `200`; `endpoints/checkout.py:70-74` & `orders.py:129-136` ignore optional fields; `CheckoutPage.tsx:236` omits `quote_id` | Status mismatch (`200` vs `201`), silent field drops (`compute_request_hash` omits them), `quote.address_id` unchecked, and broken FE retry idempotency. | `F13`, `F14`, `F15`, `F28`, `F29`, `F39` | Propagate `201` on order creation, preserve `idempotencyKey` on transient retry, pass/validate `quote_id`, reject/wire optional fields. |
| **C14 — Cross-Cutting Missing Spec Docs** | `ORIGINAL_REQUEST.md`, `database.md:30-35`, `architecture.md:122-132` reference `creative_development_phases.md`, `FEATURE_OWNERSHIP_AND_PARALLEL_IMPLEMENTATION_PLAN.md`, `API contracts.md`, `securitypatches.md`, `operations_runbook.md`, `FEATURES_SOURCE_OF_TRUTH.md` | `d:\annapurna\docs\` directory listing | None of these 6 files exist in `d:\annapurna\docs\`. | Documentation Gap | Document absent referenced files clearly (Section 7 Limitations). |
| **C15 — `F01`/`F02`/`F04`/`F05` Demo-Image Unsplash Override** | `seedData.ts` sets local `/images/products/*.jpg` and `/images/categories/*.jpg` | `frontend/src/lib/images.ts:4-46` (`getProductImageUrl` checks `defaultProductImages[productId]` before returning `localPath`) | In demo mode, local bundled `/images/products/*.jpg` paths are bypassed in favor of external `images.unsplash.com` URLs; `public/` also carries `15` MP4s (`92.71 MiB`), 13 of which are unreferenced. | `F01`, `F02`, `F05`, `F41` | Prefer local bundled/R2 assets over Unsplash in `lib/images.ts` and offload unreferenced MP4s. |
| **C16 — `CategorySpotlightSection` Broken Link & `Category.image` Key Drift** | `CategorySpotlightSection.tsx:72-73,83-84` links Juices to `/category/juices` and calls `getCategoryImageUrl('juices'|'salads')`; `HomePage`/`ShopPage`/`CategoryPage` set `imageUrl` | `seedData.ts`/`StoreHeader`/`StoreFooter`/`lib/images.ts` use `juices-beverages` & `salads-dips`; `types/index.ts:20` defines `Category.image` | Clicking Juices spotlight renders `"Category not found"`; `CategoryPage.tsx:215` receives `category.image === undefined`. | `F01`, `F03` (`PARTIAL`) | Fix slug to `juices-beverages` and image keys to `juices-beverages`/`salads-dips`; align `Category.image` vs `imageUrl`. |
| **C17 — `HarvestBeltSection` Prices & `SeasonalRecipesSection` Inactive Product** | `HarvestBeltSection.tsx:34,49,64,79` prices Ghee `₹350`, Mustard Oil `₹65`, Avocado `₹180`, Lettuce `₹85`; `SeasonalRecipesSection.tsx:61` bundles `prod-jaggery` | `seedData.ts:200,214,232,244,258` prices Ghee `₹920`, Oil `₹240`, Avocado `₹165`, Lettuce `₹89`, and sets `prod-jaggery` `isActive: false` | Harvest Belt displays prices contradicting `seedData.ts`; `recipe-apple-oats` attempts to add inactive `prod-jaggery` (silently skipped by `AppStoreContext`). | `F01` (`PARTIAL`) | Derive Harvest Belt / recipe bundles from live catalogue API and remove inactive items. |
| **C18 — Unapproved `brandClaims` & Demo `businessInfo` Displayed as Live Copy** | `config/brandClaims.ts:15-48` marks all 4 claims `approved: false` (`"Do NOT invent certifications"`); `config/business.ts:36-40` marks FSSAI/email/phone `(Demo Placeholder)` | `HeroSection`, `ProcessTimelineSection`, `ProductCard`, `ProductDetailPage`, `ShopPage`, `HomePage`, `StoreFooter` render them unconditionally | Storefront publicly displays unapproved ozone/nitrate claims and fake `FSSAI Lic. 10023000000000` / `.demo` contacts. | `F01`, `F32` (`PARTIAL`) | Gate unapproved `brandClaims` behind `approved` flag and replace `businessInfo` before launch. |
| **C19 — Storefront `onOffer` / `compareAtPrice` & Sort-Key Drift** | `StoreHeader.tsx:102` (`/shop?onOffer=true`), `HomePage.tsx:107-112`, `ShopPage.tsx:157-184`, `CategoryPage.tsx:154-181` filter/sort on `compareAtPrice` and `price-asc` / `price-desc` / `offers` | `schemas/catalogue.py`, `demoAdapter.ts`, `test_catalogue_persistence.py:160-161` explicitly exclude `compare_at_price_minor`; `endpoints/products.py` expects `price_asc` / `price_desc` | `?onOffer=true` and `"Biggest Discount"` yield `0` items in both demo and API modes; `ShopPage`/`CategoryPage` call `useCatalogueData()` with zero args. | `F02`, `F04` (`PARTIAL`) | Decide `compare_at_price_minor` scope or remove `"Offers"` UI; wire `useCatalogueData(params)` with `price_asc`/`price_desc`. |
| **C20 — Active-Variant Visibility Rule & `PaginatedList` Envelope Drift** | `test_catalogue_persistence.py:389-458` asserts active products require `variants.any(is_active=True)`; `schemas/common.py:15-21` emits `{items, next_cursor, has_more, total_count}` | `repositories/catalogue.py:87-186` omits active-variant filter; `lib/api/types.ts:11-14` omits `has_more` & `total_count` | Active product with 0 active variants appears as `"Unavailable"` in `/products`; FE ignores `has_more`/`total_count`. | `F02`, `F03`, `F17` (`PARTIAL`) | Align `catalogue_repo` active-variant filter and add `has_more`/`total_count` to FE `PaginatedList<T>`. |
| **C21 — `ProductCard` Cart Overwrite & Raw `variant_id` UUID Display in API Mode** | `ProductCard.tsx:61,104` sets `cartQty = 0` in API mode and calls `upsertCartItem(singleVariantId, 1)`; `CartDrawer.tsx:136` & `CartPage.tsx:164` render `item.variant_id` | `orders.ts` & `services/cart.py` (`PUT` sets exact quantity); `schemas/cart.py:14-25` omits product name/unit/image | Clicking `Add` in API mode resets an existing cart line back to `1`; cart UI displays raw UUIDs instead of product titles/images. | `F02`, `F11` (`PARTIAL`) | Share live API cart state across storefront and enrich `CartLine` DTO with product/variant display fields. |
| **C22 — API-Mode Storefront/Admin Leakage of `AppStoreContext` & `AdminTopbar` Logout Bug** | `VITE_DATA_MODE=api` (`lib/api/config.ts`) intends live backend mode; `AdminTopbar.tsx:82-86` provides Logout button | `StoreHeader.tsx:26`, `AccountPage.tsx:93-124`, `ProfilePage.tsx:176-177`, `AdminSidebar.tsx`, `AdminTopbar.tsx:82-86` read/mutate demo `AppStoreContext` | `StoreHeader` shows `"Demo Customer"` & demo cart; `AccountPage` shows demo wallet/addresses & `[]` orders; `AdminTopbar` logout never calls `authApi.logout()`, leaving backend session cookie valid. | `F07`, `F10`, `F11`, `F17`, `F18`, `F24`, `F39` | Decouple all shared header/sidebar/account/profile components from `AppStoreContext` when `!isDemoMode()` and call `authApi.logout()` in `AdminTopbar`. |
| **C23 — `5` Admin React Rules-of-Hooks Violations** | React Rules of Hooks (`hooks` must execute unconditionally on every render) | `AdminProductsPage.tsx:39-119`, `AdminInventoryPage.tsx:78-151`, `AdminOrdersPage.tsx:51-121`, `AdminCustomersPage.tsx:43-89`, `AdminAnalyticsPage.tsx:59-150` | All 5 admin pages execute an early `return` inside `if (!demoMode)` **before** demo-mode `useState` and `useMemo` calls. | `F19`, `F20`, `F21`, `F22`, `F36` (`PARTIAL`) | Move all `useState`/`useMemo`/`useEffect` hooks above conditional `if (!demoMode)` returns across all 5 admin pages. |
| **C24 — `AdminProductEditPage` Active-Only Lookup & `ProductForm` `422`/`blob:` Bugs** | `AdminProductEditPage.tsx:33-47` & `ProductForm.tsx:52,84,90-107` edit/create products in API mode | `GET /api/v1/products/{id}` filters `status == 'active'`; `POST /admin/products` expects category UUIDs and valid image URLs | Deactivating a product makes it return `404` on admin edit; `ProductForm` populates demo `'cat-fruits'` IDs (`422`) and sends ephemeral `blob:` URLs as `image_url`. | `F19` (`PARTIAL`) | Add `GET /api/v1/admin/products/{id}` for all statuses, load `catalogueApi.getCategories()` in `ProductForm`, and validate/forbid `blob:` URLs. |
| **C25 — `Address` Hard Delete vs `checkout_quotes` `ON DELETE RESTRICT` & Phone/Route Drift** | `services/profile.py:196` hard-deletes `Address`; `RegisterPage.tsx:37` (`/^[0-9]{10}$/`) vs `ProfilePage.tsx:30` (`/^[6-9]\d{9}$/`); `features_implementation.md:372` (`PUT /addresses/{id}/default`) | `0005_checkout_orders_payments_schema.py:92` (`ON DELETE RESTRICT` proven by `test_orders_payments_persistence.py:517-520`); `schemas/auth.py` (6–20 chars); `addresses.py` (`PATCH /addresses/{id}`) | Deleting an address after requesting a checkout quote crashes with `500 IntegrityError`; unnormalized phone formats allow duplicate accounts. | `F07`, `F09`, `F10`, `F39` (`PARTIAL`) | Soft-delete addresses or make `checkout_quotes.address_id` nullable `ON DELETE SET NULL`; normalize phones across FE/BE. |
| **C26 — `POST /api/v1/serviceability/check` Declared in `orders.ts` & Docs vs `0 B` Unmounted Backend & COD `delivered` Invariant** | `orders.ts:84-97` & `features_implementation.md:434` list `/serviceability/check` as existing; `services/orders.py:42-51,353-412` transitions COD orders to `delivered` | `serviceability.py` & `delivery_zone.py` are `0 B` (unmounted `404`); `services/payments.py:84-180` requires `cod-capture` to capture `InventoryReservation` | Calling `/serviceability/check` returns `404`; marking a COD order `delivered` before `cod-capture` leaves `payment_status="cod_pending"` and `InventoryReservation.status="active"`. | `F12`, `F13` (`BLOCKED`), `F26` (`PARTIAL`) | Keep `F12`/`F13` blocked on owner rules; enforce COD capture/refusal invariant before `delivered` transition. |

---

## 7. Status Methodology and Limitations

1. **Direct Source-First Inspection Methodology:**
   - Every inspectable file in `d:\annapurna` (`333` non-cache files: `282` source/config/doc files + `51` binary assets under `frontend/public/`) was inventoried and verified directly at commit `a02a5225321f31491c51da3c7a32a3dcd6160db1` across four parallel inspection shards (`F01`–`F06`, `F07`–`F17`, `F18`–`F30`, `F31`–`F42`) prior to synthesis.
   - All `54` zero-byte placeholder files in `backend/` (`48` in `backend/app/`, `2` in `backend/scripts/`, `4` in `backend/tests/`) and all empty `infra/` artifacts (`3` `0 B` files, `2` empty directories) were verified directly by size and content, preventing filename-based over-claiming.
   - Prior audit reports in `docs/` (`FULL_REPOSITORY_AUDIT.md`, `COMPLETE_FEATURE_STATUS.md`, `COMPLETE_API_ALIGNMENT.md`, `SECURITY_AND_PRODUCTION_GAP_REPORT.md`, `FINAL_AUDIT_SUMMARY.md`, `PARALLEL_WORK_READINESS.md`, plus legacy `cd684d0` audits) were treated solely as cross-check targets and never trusted without direct source verification.
2. **Read-Only Local Test & Build Verification (`BASELINE_TESTS.md`):**
   - `python -m alembic heads` -> **PASS** (`0005_checkout_orders_payments_schema (head)`).
   - `python -W error::SyntaxWarning -m pytest -v` (with `PYTHONDONTWRITEBYTECODE=1` and external scratch `cache_dir`) -> **PASS**: **`119 passed, 0 failed, 0 skipped`** (`16.46s`, `1` `StarletteDeprecationWarning`) across `14` active test files, including live PostgreSQL migration lifecycle (`0001`–`0005`), persistence, and multi-threaded concurrency tests against `TEST_DATABASE_URL`.
   - `npx tsc` -> **PASS** (exit `0`; note `frontend/tsconfig.json` sets `"noUnusedLocals": false`, `"noUnusedParameters": false`).
   - `npx vite build --outDir <scratch_temp_dir> --emptyOutDir` -> **PASS** (exit `0`, `2632 modules transformed`, `18.98s`).
3. **Read-Only GitHub Actions CI & Repository State Verification:**
   - Queried directly via GitHub REST API (`Satwik0212/affo`):
     - **Backend CI Run `#28`** (`id=47698477932`, `sha=f494948138a083094d1bc36f0436c206baa00c0e`, PR `#23`, `2026-12-06T20:34:29Z`): `conclusion=success` across all steps (`ruff check app tests migrations`, `alembic heads`, `pytest -v` against `postgres:16-alpine`).
     - **Frontend CI Run `#28`** (`id=47690600125`, `sha=0e83bec01ed5122331380766a329b82834d5e84f`, PR `#15`, `2026-12-06T19:18:14Z`): `conclusion=success` (`npm ci`, `npm run build`).
     - Branch `main` protection check: `protected=False`. *(PR `#24` `a02a522` touched only `docs/satwik_prompts.md`, so path-filtered CI workflows did not re-run on `a02a522`.)*
4. **Strict `COMPLETE` Gate Criteria:**
   - Under Requirement R1, `COMPLETE` requires full alignment across UI, backend endpoint/service, DB migration, API contract, auth/ownership, tests, external integrations, and production-safe behavior. **Zero features (`0/42`) met that bar** because every implemented backend vertical still exhibits at least one verified blocker: missing live-DB HTTP integration tests, `0` frontend tests, API-mode `AppStoreContext` leakage, Rules-of-Hooks violations, `500 IntegrityError` risks, or unconfigured production hardening.
5. **Explicit Audit Limitations:**
   - `backend/.env` was intentionally **not** read in compliance with secret-protection rules (`R4`).
   - `ruff` (`ruff>=0.8.0` in `backend/pyproject.toml`) is not installed in the local Python 3.12 environment (`No module named ruff`), so lint was verified via GitHub `Backend CI` Run `#28` rather than local execution.
   - All `4` non-empty files in `backend/tests/integration/` (`10` tests) use dummy/fake DB overrides and monkeypatched services/repos; `4` backend test files (`conftest.py`, `test_inventory_rules.py`, `test_pricing.py`, `test_payment_webhooks.py`) are `0 B`, and `0` frontend unit/component/E2E tests exist.
   - Verification was static + build + backend pytest; live headless browser E2E execution against a running FastAPI+Vite stack was not performed.
   - `6` external spec documents referenced inside existing docs (`creative_development_phases.md`, `FEATURE_OWNERSHIP_AND_PARALLEL_IMPLEMENTATION_PLAN.md`, `API contracts.md`, `securitypatches.md`, `operations_runbook.md`, `FEATURES_SOURCE_OF_TRUTH.md`) do not exist in `d:\annapurna\docs\`.

---

## 8. Final Summary

### 8.1 Exact Verified Counts and Feature IDs (`42` Confirmed Features)

- **`COMPLETE`: `0`** — *(None)*
- **`PARTIAL`: `24`** — `F01, F02, F03, F04, F05, F07, F09, F10, F11, F14, F15, F16, F17, F18, F19, F20, F21, F22, F26, F32, F36, F38, F39, F42`
- **`NOT_STARTED`: `5`** — `F24, F33, F35, F40, F41`
- **`BLOCKED`: `7`** — `F08, F12, F13, F23, F25, F27, F34`
- **`DEFERRED`: `2`** — `F28, F31`
- **`CONTRADICTED`: `4`** — `F06, F29, F30, F37`
- **TOTAL: `42`** (`F01`–`F42`; confirmed 42 features, correcting any "40" count reference).

### 8.2 Reconciliation vs Prior Classification (`0 / 24 / 5 / 7 / 2 / 4`)

Direct source verification across all 42 features at `a02a522` confirms **exact bucket parity (`0 COMPLETE / 24 PARTIAL / 5 NOT_STARTED / 7 BLOCKED / 2 DEFERRED / 4 CONTRADICTED`)** with zero status-label changes required under R1 rules — **while uncovering significant factual, line-level, and evidence corrections** against the prior `a02a522` and `cd684d0` reports:

1. **Why Every Bucket Holds Independently Under R1:**
   - All `24` `PARTIAL` features have real code in one or more layers (`F01`–`F05`, `F07`, `F09`–`F11`, `F14`–`F22`, `F26`, `F32`, `F36`, `F38`, `F39`, `F42`) yet fail `COMPLETE` due to missing pagination/DTO fields, `0` frontend tests, mocked HTTP integration tests, demo-state leakage, Rules-of-Hooks bugs, `IntegrityError` gaps, or missing security hardening.
   - All `7` `BLOCKED` features (`F08`, `F12`, `F13`, `F23`, `F25`, `F27`, `F34`) are genuinely gated on unselected/un-onboarded external vendors (OTP/SMS, payment gateway, monitoring/SMTP) or unresolved owner operational rules (served PIN zones, delivery slot schedule/capacity, delivery personnel assignment rules, refund policy).
   - Both `DEFERRED` features (`F28`, `F31`) sit outside current launch/MVP endpoints (`S-P6` / `F-P5` / post-core pricing) without active API-mode `404` UI calls (`CartPage`/`CheckoutPage` intentionally defer to server totals in API mode; `StoreHeader` has no customer notification bell).
   - All `5` `NOT_STARTED` features (`F24`, `F33`, `F35`, `F40`, `F41`) have `0 B` implementation across DB/API/infra without active `404` API calls. *(Nuance noted: `F24` and `F31` both target `S-P6` with `0 B` backend; `F24` retains `NOT_STARTED` rather than `DEFERRED` because `satwik_prompts.md:175` assigned it to already-merged `S-P5` and `AdminTopbar.tsx` already renders a demo-store alert bell.)*
   - All `4` `CONTRADICTED` features (`F06`, `F29`, `F30`, `F37`) actively contradict reality in live API mode (`ProductDetailPage` fake `"Verified household review"`; `WalletPage`/`ReferralsPage`/`HelpDrawer` calling `404` endpoints; `AdminWalletPage`/`AdminReferralsPage` mutating/displaying demo `localStorage` without `isDemoMode()` guards).
2. **Substantive Evidence Corrections Uncovered Against Prior Audit Reports:**
   - **`F32` False WhatsApp Claim (`C05`):** `COMPLETE_FEATURE_STATUS.md:573` and `FEATURE_STATUS_MATRIX.md:42` falsely claimed `HelpDrawer` and `StoreFooter` render WhatsApp click-to-chat links. Direct inspection confirms **`0` `wa.me` links exist in `frontend/src/`** (`businessInfo.whatsappNumber` is unused, and `HelpDrawer`'s `tel:` href embeds `" (Demo Helpline)"`).
   - **`F36` False CSV-Wiring Claim (`C06`):** `COMPLETE_FEATURE_STATUS.md:637` falsely claimed `AdminAnalyticsPage.tsx` never wires `exportOrdersCsvUrl()` in API mode. Line `68` **does** wire `<a href={adminApi.exportOrdersCsvUrl()}>` (with a Rules-of-Hooks bug at line `59` and no Blob error handling).
   - **`F41` False `uvicorn` Claim (`C07`):** `COMPLETE_FEATURE_STATUS.md:729` and `FINAL_AUDIT_SUMMARY.md:116` falsely claimed `backend/pyproject.toml` lacks `uvicorn`. Line `13` declares `"uvicorn>=0.30.0"` (only `gunicorn` is missing).
   - **`LOCAL_CONSOLIDATION_INVENTORY.md` Tracked Status (`C08`):** `SPEC.md:43`, `FULL_REPOSITORY_AUDIT.md`, and `FINAL_AUDIT_SUMMARY.md` described it as untracked, whereas `git ls-files` and `git status` prove it is **tracked** at `a02a522`.
   - **`F33` Mis-citation (`C12`):** `FULL_REPOSITORY_AUDIT.md:333` misattributed `contact_requests` to `F33` instead of `F37`.
   - **`AdminOrdersPage.tsx` 5th Rules-of-Hooks Violation (`C23`):** Direct inspection confirmed `AdminOrdersPage.tsx:51-121` shares the exact same early-return-before-hooks violation as `AdminProductsPage`, `AdminInventoryPage`, `AdminCustomersPage`, and `AdminAnalyticsPage`.
   - **Additional Direct-Code Findings:** `lib/images.ts` overrides local product image paths with Unsplash URLs in demo mode (`C15`); `ProductCard.tsx:61,104` overwrites cart quantity to `1` in API mode (`C21`); `checkout_quotes.address_id` `ON DELETE RESTRICT` crashes `DELETE /addresses/{id}` with `500 IntegrityError` (`C25`); `frontend/public/` holds `117.96 MiB` (`51` files, including `15` `.mp4` videos = `92.71 MiB`); `backend/` contains exactly `54` `0 B` files; local `ruff` is absent while `119 passed` backend pytest + `Backend CI`/`Frontend CI` Run `#28` + `main` `protected=False` are directly verified.

### 8.3 Highest-Risk `PARTIAL` and `CONTRADICTED` Features

- **Highest-Risk `CONTRADICTED`:**
  1. **`F29` (Wallet)** & **`F30` (Referrals):** Active `404` API calls on `/wallet` and `/referrals` plus **unguarded** `AdminWalletPage` / `AdminReferralsPage` silently reading/mutating fake `localStorage` balances in production/API mode.
  2. **`F06` (Product reviews):** Fabricated 5-star `"Verified household review"` displayed on every product detail page.
  3. **`F37` (Contact form):** `HelpDrawer` submits `POST /api/v1/contact-requests` to a `404` backend in API mode.
- **Highest-Risk `PARTIAL`:**
  1. **`F39` (Security controls)** & **`F18` (Admin auth):** `AdminTopbar` logout leaves backend `affo_session` cookie active; missing rate limiting, CSRF protection, global `StarletteHTTPException`/`IntegrityError`/`Exception` handlers, and `audit_events`.
  2. **`F19` / `F20` / `F21` / `F22` / `F36` (Admin suite):** 5 React Rules-of-Hooks violations, `ProductForm` sending demo category IDs (`422`) and `blob:` URLs, `AdminProductEditPage` hiding inactive products (`404`), `total_revenue` counting unpaid orders, and unescaped/unbounded `orders.csv`.
  3. **`F10` / `F11` / `F15` / `F26` (Checkout & Orders):** `DELETE /addresses/{id}` `500` crash on quoted addresses, `ProductCard` `PUT` overwrite to `1` + raw `variant_id` UUIDs in cart UI, arbitrary `payment_method` accepted (`200` vs `201`), `CheckoutPage` rotating `Idempotency-Key` in `catch`, and COD `delivered` transition leaving reservations/payment `cod_pending`.

### 8.4 Blocked External & Owner Decisions

1. **Payment Gateway (`F25`, `F27`):** Confirm Cashfree (or alternative), complete KYC/merchant onboarding, and supply sandbox/prod credentials + refund policy.
2. **SMS/OTP & Comms Providers (`F08`, `F34`):** Select SMS/OTP vendor + India DLT registration, email/SMTP provider, and uptime monitoring/alerting stack.
3. **Hosting, Domain & Media Offloading (`F41`, `F40`, `F38`):** Confirm VPS/managed DB/domain/Cloudflare Pages & R2 (to offload `92.71 MiB` `.mp4` videos) and off-server encrypted backup vendor + RPO/RTO.
4. **Operational & Pricing Rules (`F12`, `F13`, `F23`, `F28`, `F14`, `F26`):** Approved served PIN-code/zone matrix, delivery slot windows/caps/cutoffs, delivery personnel assignment rules, delivery fees/thresholds/GST/coupon rules, and COD caps/refusal policy.
5. **Brand, Legal & Policy Copy (`F01`, `F06`, `F09`, `F32`, `F35`):** Approve `brandClaims.ts` (`approved: false`), real FSSAI/helpline/WhatsApp details (`business.ts`), GST Tax Invoice vs Order Receipt wording, deletion anonymization SLA, and review moderation rules.

### 8.5 Closest-to-Complete vs Furthest-from-Complete Features

- **Closest to `COMPLETE` (`PARTIAL` with strong Postgres/concurrency core):** `F15` (Checkout & order creation — needs `payment_method` allowlist, `201` status, `quote.address_id` check, FE retry key fix, live HTTP test), `F16` / `F17` (Order receipt/detail/cancel — needs DTO expansion for `status_events`/breakdown/address and UI timeline), `F26` (COD collection — needs `delivered`-vs-capture invariant and refusal path), `F07` (Customer auth — needs `AccountPage`/`StoreHeader` decoupling, `IntegrityError` `409`, rate limiting), `F10` (Addresses — needs quote-FK delete fix and default lock), `F20` (Inventory — needs hook fix, movement history API, `test_inventory_rules.py`).
- **Furthest from `COMPLETE`:** `F08`, `F23`, `F33`, `F34`, `F40`, `F41` (`0 B` implementation across DB/API/infra and dependent on external vendors/hosting or owner operational rules).

### 8.6 Recommended Conversion Order to Production-Safe MVP

1. **Phase 1 — Immediate Stabilization & Contradiction Cleanup (Can Start Immediately):**
   - Fix all `5` Admin Rules-of-Hooks violations, `AdminTopbar` `authApi.logout()`, `ProductForm` categories/`blob:` bug, `CategorySpotlightSection` `/category/juices-beverages` link, `CategoryPage` loading order, `ProductCard` cart overwrite, and `CheckoutPage` `Idempotency-Key` retry bug; remove fake `"Verified household review"` (`F06`) and gate unapproved `brandClaims`/`businessInfo` (`F01`/`F32`) and unbacked `/wallet`/`/referrals`/contact form (`F29`/`F30`/`F37`) in API mode.
   - Add global FastAPI `StarletteHTTPException`/`IntegrityError`/`Exception` handlers (`F39`), `checkout_quotes` address-delete fix (`F10`), `register_user`/`get_or_create_cart` conflict handling (`F07`/`F11`), `POST /orders` `201` + `payment_method` allowlist + `delivered`/COD-capture invariant (`F15`/`F26`), `AdminProducts` read endpoints (`F19`), `orders.csv` escaping & `total_revenue` fix (`F21`/`F36`), `scripts/{create_owner,seed_demo_data}.py` (`F18`/`F02`), and live-DB HTTP E2E + baseline frontend Vitest/ESLint tests (`F42`).
2. **Phase 2 — Core Launch Gates (Owner Decisions Required):**
   - Lock PIN-code serviceability (`F12`), delivery slots (`F13`), pricing/delivery thresholds/tax (`F14`/`F28`), and real contact/brand/receipt details (`F32`/`F35`).
   - Onboard payment gateway (`F25`/`F27`) and SMS/OTP + email/monitoring (`F08`/`F34`) behind adapters with webhook HMAC and rate limiting.
3. **Phase 3 — `S-P6` / `F-P5` Engagement & Operational Polish:**
   - Implement `audit_events` & internal admin notifications (`F24`), invoices (`F35`), contact triage (`F37`), optional GPS/Maps (`F33`), and (if launch-scoped) reviews (`F06`), wallet (`F29`), referrals (`F30`), customer notifications (`F31`), and delivery assignment (`F23`).
4. **Phase 4 — Infrastructure, Security Hardening & Release (`F38`, `F39`, `F40`, `F41`, `F42`):**
   - Provision hosting/DNS/TLS, offload `92.71 MiB` `.mp4` videos to R2/CDN, configure `infra/nginx/`, `systemd/`, `deploy.sh`, `backup_postgres.sh` + restore drill, DB-aware `/health`, CSRF/rate-limit/prod-config validators, `main` branch protection, load testing, and client acceptance.
