# Complete Feature Status Audit (`F01`–`F42`) — Annapurna (`Satwik0212/affo`)

> **SUPERSEDED HISTORICAL SNAPSHOT (`a02a522`, `2026-12-06`):** This document is preserved as an historical point-in-time audit taken before PRs `#25`–`#91` landed. Do **not** rely on the `"0 COMPLETE"` totals below for current project state.
>
> **For current verified `F01`–`F42` feature status at `main` @ `2d4626e` (`20` Complete, `10` Partial, `11` Blocked, `1` Not Started; `87.7%` COD MVP code score / `66.9%` Full F01–F42 score), see:**
> - [COMPLETE_PROJECT_AUDIT_REPORT.md](COMPLETE_PROJECT_AUDIT_REPORT.md)
> - [PROJECT_COMPLETION_TRACKER.md](PROJECT_COMPLETION_TRACKER.md)
> - [PRODUCTION_LAUNCH_CHECKLIST.md](PRODUCTION_LAUNCH_CHECKLIST.md)

- **Repository & Branch:** `D:\annapurna` (`https://github.com/Satwik0212/affo`), `main` @ `a02a5225321f31491c51da3c7a32a3dcd6160db1` (**[CONFIRMED FACT]**)
- **Audit Timestamp:** `2026-12-06T22:22Z` (`2026-12-07 03:52 IST`) (**[CONFIRMED FACT]**)
- **Feature Count Note:** **[CONFIRMED FACT]** While the audit request referenced "40 features", direct inspection of `D:\annapurna\docs\features_implementation.md` (`### F01.` through `### F42.`) confirms **42 distinct features (`F01`–`F42`)**. All 42 features are audited exhaustively below.
- **Allowed Status Vocabulary (Exactly One per Feature):** `COMPLETE` | `PARTIAL` | `NOT_STARTED` | `BLOCKED` | `DEFERRED` | `CONTRADICTED`

---

## Evidence Classification Legend

Every finding in this document is explicitly tagged with one of the following classifications:
- **[CONFIRMED FACT]**: Directly observed via git, GitHub REST API, CLI execution (`GATE_RESULT.md`), or direct file inspection.
- **[REPO EVIDENCE]**: Verified directly in `D:\annapurna` source, config, migration, or test files.
- **[PREVIOUS REPORT]**: Claims from prior audit/planning docs (`FEATURE_STATUS_MATRIX.md`, `CURRENT_IMPLEMENTATION_AUDIT.md`, `API_ALIGNMENT_AUDIT.md`, `PRODUCTION_READINESS_AUDIT.md`, `AUDIT_EXECUTIVE_SUMMARY.md`, `satwik_rules.md`, `santosh_rules.md`, `satwik_prompts.md`, `santosh_prompts.md`), explicitly contrasted with current code where stale or inaccurate.
- **[ASSUMPTION]**: Operational, scale, or provider assumptions documented in project specs (e.g., 2,000-user load target, single-VPS deployment).
- **[PROPOSAL]**: Recommended next actions, schema/API fixes, or `S-P6`/`S-P7`/`F-P5` implementation steps.
- **[UNRESOLVED DECISION]**: Items awaiting Satwik / owner sign-off (e.g., payment gateway, OTP/SMS, PIN zones/slots, hosting, legal claims, cross-origin cookie/CSRF policy).
- **[BLOCKED WORK]**: Work blocked on external vendor onboarding, credentials, or owner business decisions.
- **[MISSING WORK]**: Zero-byte (`0 B`) files or unimplemented endpoints, tables, workers, infra, or tests.

---

## Summary Counts Table (`F01`–`F42`)

**[CONFIRMED FACT]** Totals across all 42 features defined in `docs/features_implementation.md`:

| Status | Count | Feature IDs |
|---|---:|---|
| `COMPLETE` | **0** | *(none)* |
| `PARTIAL` | **24** | `F01`, `F02`, `F03`, `F04`, `F05`, `F07`, `F09`, `F10`, `F11`, `F14`, `F15`, `F16`, `F17`, `F18`, `F19`, `F20`, `F21`, `F22`, `F26`, `F32`, `F36`, `F38`, `F39`, `F42` |
| `NOT_STARTED` | **5** | `F24`, `F33`, `F35`, `F40`, `F41` |
| `BLOCKED` | **7** | `F08`, `F12`, `F13`, `F23`, `F25`, `F27`, `F34` |
| `DEFERRED` | **2** | `F28`, `F31` |
| `CONTRADICTED` | **4** | `F06`, `F29`, `F30`, `F37` |
| **Total** | **42** | **`F01`–`F42`** |

---

## Exhaustive Per-Feature Entries (`F01`–`F42`)

> Feature IDs and exact names below match `docs/features_implementation.md` verbatim.

### A. Storefront and catalogue

#### F01. Home page, brand content and navigation
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can browse the Annapurna landing page, hero/harvest/process/recipe sections, category spotlight, navigation bar, and mobile bottom bar.
- **Current verified evidence:** **[REPO EVIDENCE]** `HomePage.tsx` consumes `useCatalogueData()` (`frontend/src/lib/api/useCatalogueData.ts`) with `GridSkeleton` and `ErrorState`. Backend `GET /api/v1/categories` (`backend/app/api/v1/endpoints/categories.py:16`) and `GET /api/v1/products` (`backend/app/api/v1/endpoints/products.py:16`) are implemented and mounted. However, **[REPO EVIDENCE]** `StoreHeader.tsx`, `MobileBottomTabBar.tsx`, `HarvestBeltSection.tsx`, and `SeasonalRecipesSection.tsx` remain bound to demo `AppStoreContext` (`ANNAPURNA_STORE_V1`) in API mode; `frontend/src/lib/images.ts:36-56` overrides local `/images/...` paths with hardcoded Unsplash URLs; `frontend/src/config/brandClaims.ts` and `business.ts` hold unverified claims; `frontend/public/videos/` ships 15 `.mp4` files totaling `92.71 MB` (**[CONFIRMED FACT]**).
- **Frontend files:** `frontend/src/pages/store/HomePage.tsx`, `frontend/src/components/storefront/{StorefrontLayout,StoreHeader,StoreFooter,MobileBottomTabBar,HeroSection,CategorySpotlightSection,HarvestBeltSection,ProcessTimelineSection,SeasonalRecipesSection,HelpDrawer}.tsx`, `frontend/src/config/{brandClaims,business}.ts`, `frontend/src/lib/images.ts`, `frontend/src/lib/api/useCatalogueData.ts`
- **Backend files:** `backend/app/api/v1/endpoints/{categories,products}.py`, `backend/app/services/catalogue.py`, `backend/app/repositories/catalogue.py`, `backend/app/schemas/catalogue.py`
- **Database tables:** `categories`, `products`, `product_variants`, `product_media`, `inventory_balances`
- **APIs:** Existing: `GET /api/v1/categories`, `GET /api/v1/products`. Missing/Proposed: None for static brand content (`docs/features_implementation.md` §4 F01).
- **External services:** **[REPO EVIDENCE]** Hardcoded Unsplash URLs (`images.ts`) and Google Fonts; 15 local `.mp4` videos (`92.71 MB`). **[UNRESOLVED DECISION]** Cloudflare R2 media offloading.
- **Tests:** Backend: `backend/tests/test_catalogue_persistence.py` (23 live-DB tests), `backend/tests/integration/test_catalogue_api.py` (3 mocked-DB `TestClient` tests). Frontend: **[MISSING WORK]** 0 unit/E2E/a11y tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (BE). Reviewer: Satwik.
- **Dependencies:** `F02`, `F03`, owner approval of `brandClaims.ts`/`business.ts` and media CDN policy.
- **Non-blocking workaround:** Demo mode (`VITE_DATA_MODE=demo`) renders bundled seed data; API mode renders live catalogue products/categories on `HomePage`.
- **Remaining implementation:** **[PROPOSAL]** Decouple `StoreHeader`, `MobileBottomTabBar`, `HarvestBeltSection`, and `SeasonalRecipesSection` from `AppStoreContext` in API mode; fix `images.ts` to preserve `/images/` local assets; verify `brandClaims.ts`/`business.ts`; offload `.mp4` videos or stream via CDN; add FE tests.
- **Acceptance criteria:** All navigation/cart badges reflect live API session/cart in API mode; zero hardcoded demo leaks; media loads without external fallback breakage; owner-approved brand claims; FE build + tests pass.

#### F02. Product catalogue list
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can view active products in `/shop` with images, pack units, prices, availability state, and add-to-cart buttons.
- **Current verified evidence:** **[REPO EVIDENCE]** `ShopPage.tsx` and `ProductCard.tsx` use `useCatalogueData()` and `ordersApi.upsertCartItem` in API mode. Backend `GET /api/v1/products` (`endpoints/products.py:16-35`), `catalogue_service.list_products` (`services/catalogue.py`), `catalogue_repo` (`repositories/catalogue.py`), and `CatalogueProduct` schema (`schemas/catalogue.py`) are implemented. However, **[REPO EVIDENCE]** `ShopPage.tsx` ignores server pagination (`next_cursor`) and server query parameters, fetching default page and filtering client-side; `ProductCard.tsx` uses `images.ts` which overrides local `/images/` paths; `backend/tests/integration/test_catalogue_api.py` uses mocked DB.
- **Frontend files:** `frontend/src/pages/store/ShopPage.tsx`, `frontend/src/components/storefront/ProductCard.tsx`, `frontend/src/lib/api/{catalogue,useCatalogueData,types}.ts`, `frontend/src/lib/images.ts`
- **Backend files:** `backend/app/api/v1/endpoints/products.py`, `backend/app/schemas/catalogue.py`, `backend/app/services/catalogue.py`, `backend/app/repositories/catalogue.py`, `backend/app/models/{category,product,product_variant,product_media,inventory}.py`
- **Database tables:** `categories`, `products`, `product_variants`, `product_media`, `inventory_balances`
- **APIs:** Existing: `GET /api/v1/products?q=&category_id=&available_only=&sort=&cursor=&limit=` -> `PaginatedList<CatalogueProduct>`, `GET /api/v1/categories`.
- **External services:** **[REPO EVIDENCE]** PostgreSQL only (no external search); Unsplash fallbacks in `images.ts`.
- **Tests:** Backend: `tests/test_catalogue_persistence.py` (23 live-DB), `tests/integration/test_catalogue_api.py` (3 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (BE). Reviewer: Satwik.
- **Dependencies:** `F03`, `F04`, `F11` (for live cart add).
- **Non-blocking workaround:** Current default page (`limit=20`) loads active catalogue items in API mode if <=20 products exist.
- **Remaining implementation:** **[PROPOSAL]** Wire `ShopPage` pagination (`next_cursor`) and server query parameters (`F04`), fix `images.ts` prefix handling, add live-DB HTTP integration test and FE tests.
- **Acceptance criteria:** Multi-page catalogues (>20 items) paginate cleanly via server `cursor`; `available_only` reflects `(on_hand - reserved) > 0`; zero fallback to demo data on API failure.

#### F03. Categories, subcategories and category navigation
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can browse category cards and open `/category/:slug` to view products within that category.
- **Current verified evidence:** **[REPO EVIDENCE]** `categories` table supports `parent_id` (`ON DELETE RESTRICT`) and `slug`; `GET /api/v1/categories` (`endpoints/categories.py:16-21`) returns active `CatalogueCategory` rows. However, **[REPO EVIDENCE]** `CategoryPage.tsx:202-213` checks `if (!category)` BEFORE checking `if (catalogueLoading)` (line 419), causing a false "Category not found" flash during API loading in API mode; subcategory hierarchy UI is not rendered; no dedicated slug lookup endpoint exists (`CategoryPage` resolves slug from loaded `categories` page).
- **Frontend files:** `frontend/src/pages/store/CategoryPage.tsx`, `frontend/src/components/storefront/CategorySpotlightSection.tsx`, `frontend/src/lib/api/{catalogue,useCatalogueData,types}.ts`
- **Backend files:** `backend/app/api/v1/endpoints/categories.py`, `backend/app/schemas/catalogue.py`, `backend/app/services/catalogue.py`, `backend/app/repositories/catalogue.py`, `backend/app/models/category.py`
- **Database tables:** `categories`
- **APIs:** Existing: `GET /api/v1/categories`. Missing/Proposed: Optional `GET /api/v1/categories/{slug}` or `category_slug` filter on `GET /api/v1/products` if category count exceeds single page.
- **External services:** None required (Unsplash category fallbacks in `images.ts`).
- **Tests:** Backend: `tests/test_catalogue_persistence.py` (23 live-DB), `tests/integration/test_catalogue_api.py` (3 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (BE). Reviewer: Satwik.
- **Dependencies:** `F02`, **[UNRESOLVED DECISION]** maximum category nesting depth and slug-change redirect behavior.
- **Non-blocking workaround:** Demo mode resolves synchronous categories without loading flash.
- **Remaining implementation:** **[PROPOSAL]** Move `if (catalogueLoading)` / `if (catalogueError)` guards above `if (!category)` in `CategoryPage.tsx`; wire `category_id` server query to `GET /api/v1/products`; clarify subcategory depth with owner.
- **Acceptance criteria:** Direct refresh on `/category/:slug` shows skeleton then category products (never false 404 flash); inactive categories are excluded.

#### F04. Product search, filters, sorting and pagination
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can search products, toggle availability/price filters, sort by featured or price, and paginate through results.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend `GET /api/v1/products` (`endpoints/products.py:16-35`) and `repositories/catalogue.py` already implement `q`, `category_id`, `available_only`, `sort` (`featured|price_asc|price_desc`), `cursor`, and `limit` (`1..100`). However, **[REPO EVIDENCE]** `ShopPage.tsx` and `CategoryPage.tsx` still filter and sort the initial fetched array client-side instead of passing `q`, `category_id`, `available_only`, `sort`, and `cursor` to `catalogueApi.getProducts()`, and `useCatalogueData.ts` does not pass query params/cursors or support "Load More" pagination. `ShopPage` also lacks `aria-live` announcement on filter counts.
- **Frontend files:** `frontend/src/pages/store/{ShopPage,CategoryPage}.tsx`, `frontend/src/lib/api/{useCatalogueData,catalogue}.ts`
- **Backend files:** `backend/app/api/v1/endpoints/products.py`, `backend/app/repositories/catalogue.py`, `backend/app/services/catalogue.py`
- **Database tables:** `products`, `product_variants`, `inventory_balances`, `categories`
- **APIs:** Existing: `GET /api/v1/products?q=&category_id=&available_only=&sort=&cursor=&limit=`.
- **External services:** None (PostgreSQL query).
- **Tests:** Backend: `tests/integration/test_catalogue_api.py` (3 mocked-DB tests), `tests/test_catalogue_persistence.py` (23 live-DB tests). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (BE). Reviewer: Satwik.
- **Dependencies:** `F02`, `F03`, **[UNRESOLVED DECISION]** max query length (`q` currently unbounded string on endpoint) and default/max page size confirmation.
- **Non-blocking workaround:** Works client-side for <=20 products.
- **Remaining implementation:** **[PROPOSAL]** Wire `ShopPage` & `CategoryPage` filter/sort/search state to URL search params + `catalogueApi.getProducts()`, add cursor pagination UI ("Load More"), bound `q` length (e.g., `max_length=100`) on `endpoints/products.py`, and add `aria-live="polite"` result counts.
- **Acceptance criteria:** Changing search/filter/sort resets `cursor`, queries backend, preserves filter state across refresh/back navigation, and loads subsequent pages via `next_cursor`.

#### F05. Product details, pack/variant selection, images and video
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can view `/product/:productId`, select a pack variant, see price/availability, view image gallery and optional video, and add the selected `variant.id` to cart.
- **Current verified evidence:** **[REPO EVIDENCE]** `GET /api/v1/products/{product_id}` (`endpoints/products.py:38-44`) returns `CatalogueProduct` with `variants[]`, `images[]`, and `media_video_url`. `ProductDetailPage.tsx` fetches `catalogueApi.getProductById` and dispatches `ordersApi.upsertCartItem(selectedVariant.id, qty)` in API mode. However, **[REPO EVIDENCE]** `ProductDetailPage.tsx` duplicates the primary image 3x into a synthetic gallery instead of using `images[]`, ignores `media_video_url` (no allowlisted YouTube embed), and hardcodes a fake 5-star review (`lines 526-545`). Also `StoreHeader` demo cart badge does not update when `ordersApi.upsertCartItem` succeeds in API mode.
- **Frontend files:** `frontend/src/pages/store/ProductDetailPage.tsx`, `frontend/src/components/storefront/ProductCard.tsx`, `frontend/src/lib/api/{catalogue,types}.ts`, `frontend/src/lib/images.ts`
- **Backend files:** `backend/app/api/v1/endpoints/products.py`, `backend/app/services/catalogue.py`, `backend/app/repositories/catalogue.py`, `backend/app/models/{product,product_variant,product_media}.py`
- **Database tables:** `products`, `product_variants`, `product_media`, `inventory_balances`
- **APIs:** Existing: `GET /api/v1/products/{product_id}`.
- **External services:** **[UNRESOLVED DECISION]** YouTube embed URL allowlist/sanitization; Cloudflare R2 media storage unselected.
- **Tests:** Backend: `tests/test_catalogue_persistence.py` (23 live-DB), `tests/integration/test_catalogue_api.py` (3 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (BE). Reviewer: Satwik.
- **Dependencies:** `F02`, `F11`.
- **Non-blocking workaround:** Single-image display and variant add-to-cart work in API mode via `ProductDetailPage`.
- **Remaining implementation:** **[PROPOSAL]** Render real `product.images[]` gallery (with single-image fallback), add strict YouTube video ID allowlist embed for `media_video_url`, remove hardcoded fake review (`F06`), and update shared cart state/count on add-to-cart.
- **Acceptance criteria:** Multi-variant switching updates price/availability and sends exact `variant_id`; real `images[]` and allowlisted video render safely; zero fake reviews.

#### F06. Product reviews and ratings
- **Status:** `CONTRADICTED`
- **User-visible outcome:** Customers should only see authentic, moderated reviews/ratings and submit eligible reviews if approved.
- **Current verified evidence:** **[REPO EVIDENCE]** `ProductDetailPage.tsx:526-545` hardcodes a fake 5-star review (`"Verified household review"`) directly in JSX, violating `docs/features_implementation.md` ("must be approved") and `docs/santosh_rules.md` ("Never expose ... fake reviews"). Simultaneously, `frontend/src/lib/api/engagement.ts:58-72` defines `getProductReviews` (`GET /products/{id}/reviews`) and `createProductReview` (`POST /products/{id}/reviews`), which are unimported anywhere in UI and omitted from `lib/api/index.ts`. On the backend, `models/review.py`, `schemas/review.py`, and `services/reviews.py` are all **0 B** (**[MISSING WORK]**), and no review table or endpoint exists.
- **Frontend files:** `frontend/src/pages/store/ProductDetailPage.tsx` (lines 38, 517-545), `frontend/src/lib/api/engagement.ts` (lines 28-34, 58-72)
- **Backend files:** `backend/app/models/review.py` (`0 B`), `backend/app/schemas/review.py` (`0 B`), `backend/app/services/reviews.py` (`0 B`)
- **Database tables:** None migrated (`0001`–`0005` have no `reviews` table).
- **APIs:** FE adapter declares `GET /api/v1/products/{id}/reviews`, `POST /api/v1/products/{id}/reviews`; Backend has 0 endpoints (`404`).
- **External services:** None required.
- **Tests:** None (`0 B` / absent).
- **Owner & Reviewer:** Owner: Satwik (BE/DB `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** **[UNRESOLVED DECISION]** Review eligibility (verified purchase vs any customer), moderation policy, rating aggregation rules.
- **Non-blocking workaround:** Remove the fake review block from `ProductDetailPage.tsx` immediately so customers are not misled while backend `S-P6` is built.
- **Remaining implementation:** **[PROPOSAL]** Remove hardcoded review in `ProductDetailPage.tsx`; implement `reviews` table (`0006` in `S-P6`), endpoints matching `engagement.ts` (with verified-purchase & moderation policy), export `engagementApi` in `lib/api/index.ts`, and wire `ProductDetailPage.tsx` (`F-P5`).
- **Acceptance criteria:** Zero fabricated reviews in UI; server enforces eligibility/bounds/one-review-per-order-or-product; hidden reviews excluded from average.

---

### B. Account, profile and address

#### F07. Customer registration and login
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can register at `/register`, log in at `/login`, log out, and remain authenticated across page reloads.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements PBKDF2-SHA256 (`600_000` iter) + SHA-256 opaque `affo_session` HttpOnly cookie (`SameSite=Lax`, `Secure` in prod) in `core/security.py`, `api/dependencies.py:get_current_user`, `services/auth.py`, `schemas/auth.py`, and `endpoints/auth.py` (`POST /auth/register`, `POST /auth/login`, `POST /auth/logout`). Frontend implements `LoginPage.tsx`, `RegisterPage.tsx`, `authApi` (`lib/api/auth.ts`), and `credentials: 'include'` (`lib/api/client.ts:49,96`). However, **[REPO EVIDENCE]** `StoreHeader.tsx` and `MobileBottomTabBar.tsx` still read demo `currentCustomer` from `AppStoreContext` instead of live `/me`; `AccountPage.tsx` only shows demo state in API mode or ignores session state; `auth.py:63-67` `delete_cookie` omits `secure`/`httponly`; no rate limiting (`F39`) or CSRF defense exists on `/auth/*`; `tests/integration/test_auth_api.py` uses mocked DB.
- **Frontend files:** `frontend/src/pages/store/{LoginPage,RegisterPage,AccountPage}.tsx`, `frontend/src/components/storefront/{StoreHeader,MobileBottomTabBar}.tsx`, `frontend/src/lib/api/{auth,client}.ts`
- **Backend files:** `backend/app/api/v1/endpoints/auth.py`, `backend/app/api/dependencies.py`, `backend/app/core/security.py`, `backend/app/services/auth.py`, `backend/app/schemas/auth.py`, `backend/app/models/{user,user_session}.py`
- **Database tables:** `users`, `user_sessions`
- **APIs:** Existing: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/me`.
- **External services:** None.
- **Tests:** Backend: `tests/test_identity_persistence.py` (24 live-DB), `tests/integration/test_auth_api.py` (3 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** **[UNRESOLVED DECISION]** Cross-origin cookie policy (`SameSite=Lax` vs `SameSite=None; Secure` if `Cloudflare Pages` and API are on different eTLD+1 sites) + CSRF/Origin enforcement.
- **Non-blocking workaround:** Same-site local dev (`localhost:5173` -> `localhost:8000` is same-site on localhost) works with `SameSite=Lax`.
- **Remaining implementation:** **[PROPOSAL]** Decouple `StoreHeader`, `MobileBottomTabBar`, and `AccountPage` from demo `AppStoreContext` via live auth context/hook; fix `delete_cookie` flags; add auth rate limiting & CSRF/Origin check; add live-DB E2E auth tests.
- **Acceptance criteria:** Reloading protected routes preserves authenticated customer; logout revokes DB session and clears cookie; `StoreHeader` reflects real customer state; cross-site cookie topology verified.

#### F08. OTP account recovery
- **Status:** `BLOCKED`
- **User-visible outcome:** Customers can recover forgotten account access via phone OTP.
- **Current verified evidence:** **[MISSING WORK]** No frontend recovery screen or adapter exists; `backend/app/integrations/otp/base.py` is **0 B**; no `otp_challenges` model, migration, or `/auth/recovery/*` endpoint exists.
- **Frontend files:** None (proposed recovery flow in `LoginPage.tsx` / `AccountPage.tsx` + `auth.ts`).
- **Backend files:** `backend/app/integrations/otp/base.py` (`0 B`)
- **Database tables:** None (`otp_challenges` not created).
- **APIs:** Missing/Proposed: `POST /api/v1/auth/recovery/request`, `POST /api/v1/auth/recovery/verify`.
- **External services:** **[BLOCKED WORK]** SMS/OTP provider & India DLT sender registration not selected.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F07`, **[UNRESOLVED DECISION]** SMS/OTP vendor onboarding, DLT sender ID, rate-limit/lockout rules.
- **Non-blocking workaround:** Password auth (`F07`) works for accounts whose passwords are known; owner manual reset is not yet exposed.
- **Remaining implementation:** Select/onboard OTP provider, add `otp_challenges` table + hashed single-use challenge service + throttled endpoints + FE UI.
- **Acceptance criteria:** OTP hashed at rest, expiring, single-use, throttled by phone/IP, generic anti-enumeration responses, no OTP in logs.

#### F09. Customer profile and deletion request
- **Status:** `PARTIAL`
- **User-visible outcome:** Authenticated customers can view/update their name, email, and phone on `/profile` and submit an account deletion request.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/me`, `PATCH /api/v1/me`, and `POST /api/v1/me/deletion-requests` (`endpoints/profile.py:18-42`, `services/profile.py`, `schemas/profile.py`, `models/deletion_request.py`). Frontend `ProfilePage.tsx` wires `authApi.getMe` and `authApi.updateMe` in API mode. However, **[REPO EVIDENCE]** `ProfilePage.tsx` never calls `authApi.requestDeletion()` (no deletion button/modal wired); `ProfilePage.tsx:176-177` leaks demo `currentCustomer.name`/`mobile` into the "Add Address" modal defaults; `AccountPage.tsx` ignores live `/me` and shows demo data; `services/profile.py` raises unhandled `IntegrityError` (500) on duplicate email/phone or whitespace-only updates.
- **Frontend files:** `frontend/src/pages/store/{ProfilePage,AccountPage}.tsx`, `frontend/src/lib/api/auth.ts`
- **Backend files:** `backend/app/api/v1/endpoints/profile.py`, `backend/app/services/profile.py`, `backend/app/schemas/profile.py`, `backend/app/models/{user,deletion_request}.py`
- **Database tables:** `users`, `deletion_requests`
- **APIs:** Existing: `GET /api/v1/me`, `PATCH /api/v1/me`, `POST /api/v1/me/deletion-requests`.
- **External services:** None.
- **Tests:** Backend: `tests/test_identity_persistence.py` (24 live-DB), `tests/integration/test_auth_api.py` (3 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (BE). Reviewer: Satwik.
- **Dependencies:** `F07`, **[UNRESOLVED DECISION]** legal retention/anonymization fulfillment SLA for `deletion_requests`.
- **Non-blocking workaround:** Customers can view and edit profile fields via `/profile` in API mode.
- **Remaining implementation:** **[PROPOSAL]** Wire `authApi.requestDeletion()` confirmation UI in `ProfilePage.tsx`; fix `ProfilePage.tsx:176` demo fallback; wire `AccountPage.tsx` to live `/me`; map duplicate phone/email/whitespace `IntegrityError` to `409`/`422` in `services/profile.py`.
- **Acceptance criteria:** Deletion request creates persistent `deletion_requests` row from UI without cascading financial/order history; duplicate phone/email returns clean `409` envelope; zero demo leaks on `/account` or `/profile`.

#### F10. Saved addresses and default address
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can create, edit, delete, and set a default delivery address on `/profile` and choose an address during checkout.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/addresses`, `POST /api/v1/addresses`, `PATCH /api/v1/addresses/{id}`, `DELETE /api/v1/addresses/{id}` (`endpoints/addresses.py`, `repositories/addresses.py`, `schemas/address.py`, `models/address.py` with partial unique `is_default`). Frontend implements `addressesApi` (`lib/api/addresses.ts`) and wires `ProfilePage.tsx` and `CheckoutPage.tsx` in API mode. However, **[REPO EVIDENCE]** `DELETE /addresses/{id}` fails with unhandled 500 `IntegrityError` if any `checkout_quotes` row references that `address_id` (`ON DELETE RESTRICT`); concurrent `is_default=true` requests can hit 500 unique-index race; whitespace-only fields pass Pydantic `min_length=1` and hit DB `CHECK` constraint 500; `AddressDto` lacks optional `latitude`/`longitude` (`F33`); `ProfilePage.tsx:178-179` hardcodes `'Gurugram'`/`'122002'` defaults.
- **Frontend files:** `frontend/src/pages/store/{ProfilePage,CheckoutPage}.tsx`, `frontend/src/lib/api/addresses.ts`
- **Backend files:** `backend/app/api/v1/endpoints/addresses.py`, `backend/app/repositories/addresses.py`, `backend/app/services/profile.py`, `backend/app/schemas/address.py`, `backend/app/models/address.py`
- **Database tables:** `addresses`
- **APIs:** Existing: `GET/POST /api/v1/addresses`, `PATCH/DELETE /api/v1/addresses/{id}`. Missing/Proposed: Optional `latitude`/`longitude` fields (`F33`).
- **External services:** None required.
- **Tests:** Backend: `tests/test_identity_persistence.py` (24 live-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F07`, `F12` (for PIN validation against served zones), `F33` (optional coordinates).
- **Non-blocking workaround:** CRUD works for unquoted addresses with non-whitespace input.
- **Remaining implementation:** **[PROPOSAL]** Strip/validate non-blank strings in `schemas/address.py`; handle `DELETE` of quoted address safely (409 or soft-delete/nullable quote FK); lock user row on `is_default` swap; remove hardcoded `'Gurugram'`/`'122002'` defaults in `ProfilePage.tsx`.
- **Acceptance criteria:** Cross-customer access denied; at most one default address; whitespace/quoted-delete never return 500; FE address form maps cleanly to `AddressDto`.

---

### C. Cart, checkout and orders

#### F11. Persistent shopping cart
- **Status:** `PARTIAL`
- **User-visible outcome:** Signed-in customers can add, update, and remove pack variants in a server-persisted cart across sessions/devices.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/cart`, `PUT /api/v1/cart/items/{variant_id}`, `DELETE /api/v1/cart/items/{variant_id}` (`endpoints/cart.py`, `services/cart.py`, `repositories/carts.py`, `schemas/cart.py`, `models/cart.py`). Frontend `CartPage.tsx`, `CartDrawer.tsx`, `ProductCard.tsx`, and `ProductDetailPage.tsx` wire `ordersApi.getCart`/`upsertCartItem`/`removeCartItem` in API mode. However, **[REPO EVIDENCE]** `CartPage.tsx` and `CartDrawer.tsx` render raw `item.variant_id` UUIDs without product name, image, unit label, or line total in API mode (because `CartResponse` only returns `{variant_id, quantity, display_price}`); `StoreHeader.tsx` & `MobileBottomTabBar.tsx` badge counts read demo `AppStoreContext` instead of live cart; `repositories/carts.py:23-31` `get_or_create_cart` uses `SELECT` then `INSERT` (concurrent first-add 500 `UniqueViolation`); `schemas/cart.py:11` allows `le=100` vs doc `<=99` and 50-item cart cap is not enforced.
- **Frontend files:** `frontend/src/pages/store/CartPage.tsx`, `frontend/src/components/storefront/{CartDrawer,ProductCard,QuantityStepper,StoreHeader,MobileBottomTabBar}.tsx`, `frontend/src/pages/store/ProductDetailPage.tsx`, `frontend/src/lib/api/orders.ts`
- **Backend files:** `backend/app/api/v1/endpoints/cart.py`, `backend/app/services/cart.py`, `backend/app/repositories/carts.py`, `backend/app/schemas/cart.py`, `backend/app/models/cart.py`
- **Database tables:** `carts`, `cart_items`
- **APIs:** Existing: `GET /api/v1/cart`, `PUT /api/v1/cart/items/{variant_id}`, `DELETE /api/v1/cart/items/{variant_id}`. Missing/Proposed: Enrich `CartLine` DTO (or resolve via catalogue) with `product_id`, `product_name`, `unit`, `image_url`, `available`.
- **External services:** None.
- **Tests:** Backend: `tests/test_cart_inventory_persistence.py` (9 live-DB), `tests/test_inventory_concurrency.py` (4 live-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F02`, `F05`, `F07`, **[UNRESOLVED DECISION]** guest-cart merge on login.
- **Non-blocking workaround:** Cart operations persist in PostgreSQL for authenticated users, though cart UI displays UUIDs.
- **Remaining implementation:** **[PROPOSAL]** Add product/variant display metadata to `CartLine` (or hydrate from catalogue in FE); fix `get_or_create_cart` race with `INSERT ... ON CONFLICT DO NOTHING`; enforce `le=99` and max 50 lines per cart; sync `StoreHeader` & `MobileBottomTabBar` badge to live cart.
- **Acceptance criteria:** Cart displays product name/image/unit/price/availability in API mode; concurrent first-add never 500s; `StoreHeader` badge updates live.

#### F12. PIN-code serviceability
- **Status:** `BLOCKED`
- **User-visible outcome:** Checkout validates whether the selected address PIN code is in a serviceable delivery zone and blocks unsupported PINs.
- **Current verified evidence:** **[REPO EVIDENCE]** `frontend/src/lib/api/orders.ts:84-97` defines `ordersApi.checkServiceability(pincode)` (`POST /api/v1/serviceability/check`), unused by `CheckoutPage.tsx` in API mode. On backend, `backend/app/models/delivery_zone.py`, `backend/app/services/serviceability.py`, `backend/app/api/v1/endpoints/serviceability.py`, and `backend/app/schemas/delivery.py` are all **0 B** (**[MISSING WORK]**).
- **Frontend files:** `frontend/src/lib/api/orders.ts`, `frontend/src/pages/store/CheckoutPage.tsx`
- **Backend files:** `backend/app/models/delivery_zone.py` (`0 B`), `backend/app/services/serviceability.py` (`0 B`), `backend/app/api/v1/endpoints/serviceability.py` (`0 B`), `backend/app/schemas/delivery.py` (`0 B`)
- **Database tables:** None (`delivery_zones` unmigrated).
- **APIs:** FE adapter declares `POST /api/v1/serviceability/check`; Backend returns `404`.
- **External services:** None required (owner-managed PIN list).
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** **[UNRESOLVED DECISION]** Owner must supply served PIN codes, zone boundaries, minimum order, and delivery fee rules.
- **Non-blocking workaround:** COD checkout currently proceeds without PIN restriction in local dev/testing.
- **Remaining implementation:** Define `delivery_zones` table + migration, implement `POST /api/v1/serviceability/check` and revalidation in `create_checkout_quote` / `create_order_from_cart`, wire `CheckoutPage.tsx`.
- **Acceptance criteria:** Unsupported PIN codes block quote/order submission server-side; served zones return deterministic fee/slot eligibility.

#### F13. Delivery slots
- **Status:** `BLOCKED`
- **User-visible outcome:** Customers pick an eligible delivery time window at checkout, and owner configures slot schedules and capacities.
- **Current verified evidence:** **[REPO EVIDENCE]** `demoAdapter.ts` and `ordersApi.checkServiceability` demo branch (`orders.ts:88-91`) return hardcoded `'morning'`/`'evening'` slots. `QuoteRequest` and `CreateOrderRequest` declare optional `slot_id`, which `endpoints/{checkout,orders}.py` silently ignore. Backend `models/delivery_slot.py`, `schemas/delivery.py`, `services/delivery.py`, and `repositories/delivery.py` are **0 B** (**[MISSING WORK]**).
- **Frontend files:** `frontend/src/pages/store/CheckoutPage.tsx`, `frontend/src/lib/api/{orders,demoAdapter}.ts`
- **Backend files:** `backend/app/models/delivery_slot.py` (`0 B`), `backend/app/schemas/delivery.py` (`0 B`), `backend/app/services/delivery.py` (`0 B`), `backend/app/repositories/delivery.py` (`0 B`)
- **Database tables:** None (`delivery_slots` unmigrated).
- **APIs:** Nested in `POST /api/v1/serviceability/check` response; no admin slot CRUD declared yet.
- **External services:** None.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F12`, **[UNRESOLVED DECISION]** Slot windows, capacity limits, cutoffs, and timezone (`Asia/Kolkata` vs UTC).
- **Non-blocking workaround:** Checkout functions without `slot_id` in API mode (`slot_id` optional).
- **Remaining implementation:** Add `delivery_slots` schema/migration, atomic slot capacity reservation in `create_order_from_cart`, admin slot CRUD, and `CheckoutPage` slot selector.
- **Acceptance criteria:** Full or expired slots cannot be selected or ordered under concurrency; order stores chosen slot snapshot.

#### F14. Cart totals, coupon and checkout quote
- **Status:** `PARTIAL`
- **User-visible outcome:** Checkout displays server-computed items, subtotal, discount, delivery fee, tax, wallet deduction, amount due, and validation issues.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `checkout_quotes` and `checkout_quote_items` tables (`0005`), `services/checkout.py:create_checkout_quote`, `schemas/checkout.py`, and `endpoints/checkout.py` (`POST /api/v1/checkout/quote`). Frontend `CheckoutPage.tsx` calls `ordersApi.getCheckoutQuote({ address_id })` in API mode. However, **[REPO EVIDENCE]** `endpoints/checkout.py:20-30` silently drops `QuoteRequest.slot_id`, `coupon_code`, and `wallet_amount_minor` (`discount`, `delivery_fee`, `tax`, and `wallet_applied` are hardcoded to `0`); `CheckoutPage.tsx:236-241` never passes the returned `quote_id` when submitting `createOrder`.
- **Frontend files:** `frontend/src/pages/store/{CheckoutPage,CartPage}.tsx`, `frontend/src/lib/api/orders.ts`, `frontend/src/config/pricing.ts` (demo only)
- **Backend files:** `backend/app/api/v1/endpoints/checkout.py`, `backend/app/schemas/checkout.py`, `backend/app/services/checkout.py`, `backend/app/services/pricing.py` (`0 B`), `backend/app/models/checkout_quote.py`
- **Database tables:** `checkout_quotes`, `checkout_quote_items`
- **APIs:** Existing: `POST /api/v1/checkout/quote`.
- **External services:** None.
- **Tests:** Backend: `tests/test_orders_payments_persistence.py` (6 live-DB), `tests/integration/test_checkout_api.py` (2 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F11`, `F12`, `F13`, `F28`, `F29`, **[UNRESOLVED DECISION]** GST/tax rate, delivery fee threshold, and currency rounding policy.
- **Non-blocking workaround:** Server quote works for base item subtotals and stock issue reporting (`issues[]`).
- **Remaining implementation:** **[PROPOSAL]** Wire `slot_id`, `coupon_code`, `wallet_amount_minor` when those domains land (or reject explicitly if unsupported instead of silent ignore); align `quote_id` usage in `CheckoutPage.tsx`; add GST/delivery fee rules once approved.
- **Acceptance criteria:** Server quote totals reconcile to `total = subtotal - discount + delivery_fee + tax` and `amount_due = total - wallet_applied`; client cannot alter payable amount.

#### F15. Checkout and order creation
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers submit checkout once using an `Idempotency-Key` and reach order confirmation only on durable server success.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `orders`, `order_items`, `order_status_events`, `inventory_reservations`, `idempotency_records` (`0005`), `services/checkout.py:create_order_from_cart` (with `FOR UPDATE` deterministic `variant_id` locking and `execute_idempotent`), and `POST /api/v1/orders` (`endpoints/orders.py:97-138`). Frontend `CheckoutPage.tsx:231-243` calls `ordersApi.createOrder` with `Idempotency-Key`. However, **[REPO EVIDENCE]** 4 concrete bugs exist:
  1. `endpoints/orders.py:97` returns HTTP **200** instead of **201** (even though `IdempotencyRecord` persists 201);
  2. `CheckoutPage.tsx:250` rotates `idempotencyKey` inside `catch` on any error—breaking retry idempotency on transient network/5xx errors;
  3. `CreateOrderRequest` (`orders.py` / `orders.ts`) has contract drift: FE `CreateOrderRequest` omits `quote_id` (`endpoints/orders.py:120` supports it), while `endpoints/orders.py:61-78` silently drops `slot_id`, `coupon_code`, `wallet_amount_minor` and `compute_request_hash` omits them;
  4. `payment_method` is an unvalidated string (`min_length=1, max_length=32`): non-`cod` strings create `pending_payment` orders stuck forever with locked inventory because `endpoints/payments.py` is `0 B` and `expire_stale_reservations` has no worker caller.
- **Frontend files:** `frontend/src/pages/store/CheckoutPage.tsx`, `frontend/src/lib/api/orders.ts`
- **Backend files:** `backend/app/api/v1/endpoints/orders.py`, `backend/app/schemas/order.py`, `backend/app/services/checkout.py`, `backend/app/models/{order,order_item,inventory_reservation,idempotency}.py`
- **Database tables:** `orders`, `order_items`, `order_status_events`, `inventory_reservations`, `idempotency_records`, `inventory_balances`, `inventory_movements`, `payment_attempts`
- **APIs:** Existing: `POST /api/v1/orders`.
- **External services:** None for COD; gateway deferred to `F25`.
- **Tests:** Backend: `tests/test_orders_payments_concurrency.py` (10 live-DB), `tests/test_orders_payments_persistence.py` (6 live-DB), `tests/integration/test_checkout_api.py` (2 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F10`, `F11`, `F14`, `F25`, `F26`.
- **Non-blocking workaround:** COD orders (`payment_method="cod"`) work end-to-end transactionally.
- **Remaining implementation:** **[PROPOSAL]** Change `POST /orders` to `status_code=201`; align `quote_id` & optional fields in `CreateOrderRequest` and `compute_request_hash`; restrict `payment_method` to supported methods (`cod` until gateway approved); keep `idempotencyKey` stable on network/5xx retry in `CheckoutPage.tsx` (rotate only on 4xx validation/cart change); schedule `expire_stale_reservations` job.
- **Acceptance criteria:** Retried `POST /orders` with same `Idempotency-Key` returns 1 order; mismatched payload returns 409; concurrent checkouts never oversell.

#### F16. Order confirmation and receipt
- **Status:** `PARTIAL`
- **User-visible outcome:** After placing an order, customers view the server-assigned order number, status, items, totals, and payment state on `/order-success/:orderId`.
- **Current verified evidence:** **[REPO EVIDENCE]** `OrderSuccessPage.tsx` calls `ordersApi.getOrderById(orderId)` in API mode, backed by `GET /api/v1/orders/{order_id}` (`endpoints/orders.py:162-177`) returning immutable `OrderItem` snapshots. However, **[REPO EVIDENCE]** `OrderDetail` DTO (`schemas/order.py:49-53`) omits itemized breakdown (`subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`), `address_snapshot`, `slot_label`, and `status_events` timeline; `OrderSuccessPage` shows minimal confirmation without full receipt breakdown.
- **Frontend files:** `frontend/src/pages/store/OrderSuccessPage.tsx`, `frontend/src/lib/api/orders.ts`
- **Backend files:** `backend/app/api/v1/endpoints/orders.py`, `backend/app/schemas/order.py`, `backend/app/models/{order,order_item}.py`
- **Database tables:** `orders`, `order_items`
- **APIs:** Existing: `GET /api/v1/orders/{order_id}`.
- **External services:** None.
- **Tests:** Backend: `tests/integration/test_checkout_api.py` (2 mocked-DB), `tests/test_orders_payments_persistence.py` (6 live-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F15`, `F35` (for formal downloadable receipt/invoice).
- **Non-blocking workaround:** `OrderSuccessPage` renders order number, status, total, and line items from server response.
- **Remaining implementation:** **[PROPOSAL]** Expand `OrderDetail` schema with `subtotal`, `discount`, `delivery_fee`, `tax`, `wallet_applied`, `address_snapshot`, and `status_events` (coordinating `orders.ts` + `schemas/order.py`) and render them on `OrderSuccessPage`.
- **Acceptance criteria:** Reloading `/order-success/:orderId` fetches server snapshot with ownership check; unauthorized user gets 404/403; totals match immutable DB snapshot.

#### F17. Customer order list, detail, status timeline and cancellation
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers view paginated order history (`/orders`), inspect order detail (`/orders/:orderId`), track status timeline, and cancel eligible orders before packing.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/orders` (cursor-paginated), `GET /api/v1/orders/{order_id}`, and `POST /api/v1/orders/{order_id}/cancel` (`endpoints/orders.py:141-205`, `services/orders.py:cancel_order` + `transition_order_status`, `repositories/orders.py`, `models/order_event.py`). Frontend `OrdersPage.tsx` and `OrderDetailPage.tsx` wire `getOrders`, `getOrderById`, and `cancelOrder` in API mode. However, **[REPO EVIDENCE]** `OrderDetail` (`schemas/order.py` & `orders.ts`) omits `status_events[]` so the live timeline cannot be rendered from server events; `OrdersPage.tsx` needs pagination verification with `next_cursor`; `services/orders.py` lacks an automated test for `cancel_order` via live-DB HTTP route (`tests/integration/test_checkout_api.py` is mocked).
- **Frontend files:** `frontend/src/pages/store/{OrdersPage,OrderDetailPage}.tsx`, `frontend/src/lib/api/orders.ts`
- **Backend files:** `backend/app/api/v1/endpoints/orders.py`, `backend/app/services/orders.py`, `backend/app/repositories/orders.py`, `backend/app/schemas/order.py`, `backend/app/models/{order,order_event}.py`
- **Database tables:** `orders`, `order_items`, `order_status_events`, `inventory_reservations`, `inventory_balances`, `inventory_movements`
- **APIs:** Existing: `GET /api/v1/orders`, `GET /api/v1/orders/{id}`, `POST /api/v1/orders/{id}/cancel`.
- **External services:** None.
- **Tests:** Backend: `tests/unit/test_order_transitions.py` (19 tests), `tests/test_orders_payments_persistence.py` (6 live-DB), `tests/test_orders_payments_concurrency.py` (10 live-DB), `tests/integration/test_checkout_api.py` (2 mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F15`, `F16`, `F26`.
- **Non-blocking workaround:** Order listing, detail lookup, and pre-packed cancellation work in API mode without timeline event list.
- **Remaining implementation:** **[PROPOSAL]** Add `status_events: list[OrderStatusEventDto]` to `OrderDetail` in `schemas/order.py` and `orders.ts`; render server timeline in `OrderDetailPage.tsx`; add live-DB HTTP integration test for cancel + restock.
- **Acceptance criteria:** Cross-customer order read/cancel denied; packed+ orders cannot be cancelled by customer; cancelled order restores stock exactly once; timeline displays `order_status_events`.

---

### D. Admin, catalogue operations and inventory

#### F18. Owner/admin authentication and protected admin area
- **Status:** `PARTIAL`
- **User-visible outcome:** Owner signs in at `/admin/login` using real credentials; `/admin/*` pages and endpoints deny unauthenticated or customer users.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend enforces `require_admin` (`api/dependencies.py:25-31`, checking `current_user.role == "admin"`) across all 11 `/api/v1/admin/*` routes (`admin_products`, `admin_inventory`, `admin_orders`, `admin_customers`, `admin_reports`), verified by 403 RBAC checks in `tests/integration/test_admin_api.py`. Frontend `AdminLoginPage.tsx` calls `authApi.login` and checks `role === 'admin'`, and `AdminLayout.tsx` calls `authApi.getMe()` in API mode. However, **[REPO EVIDENCE]** `backend/scripts/create_owner.py` is **0 B** (**[MISSING WORK]** — no CLI/bootstrap script to provision an `admin` user in Postgres); `backend/app/models/admin_session.py` is **0 B** (single-device admin session locking from PRD is not implemented); `AdminTopbar.tsx:82-86` `handleLogout` only dispatches demo `SET_ADMIN_AUTH` without calling `authApi.logout()`; `AdminSidebar.tsx` & `AdminTopbar.tsx` still read demo counts/email from `AppStoreContext`.
- **Frontend files:** `frontend/src/pages/admin/AdminLoginPage.tsx`, `frontend/src/components/admin/{AdminLayout,AdminSidebar,AdminTopbar}.tsx`, `frontend/src/lib/api/auth.ts`
- **Backend files:** `backend/app/api/dependencies.py`, `backend/app/api/v1/endpoints/auth.py`, `backend/app/models/user.py`, `backend/app/models/admin_session.py` (`0 B`), `backend/scripts/create_owner.py` (`0 B`)
- **Database tables:** `users`, `user_sessions` (`admin_sessions` not created)
- **APIs:** Existing: `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/me`.
- **External services:** None (MFA unselected).
- **Tests:** Backend: `tests/integration/test_admin_api.py` (2 mocked-DB RBAC checks). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P7`) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F07`, **[UNRESOLVED DECISION]** single-device admin session locking policy (`admin_sessions`) vs standard `user_sessions`.
- **Non-blocking workaround:** Manually inserting/promoting a `role='admin'` row in Postgres allows `/admin/login` in dev.
- **Remaining implementation:** **[PROPOSAL]** Implement `backend/scripts/create_owner.py` (`S-P7`); fix `AdminTopbar.tsx:82` to call `await authApi.logout()` in API mode; decouple `AdminSidebar`/`AdminTopbar` from `AppStoreContext`; decide and implement single-device session revocation if required.
- **Acceptance criteria:** Owner seeded without hardcoded repo secrets; customer token gets `403` on all `/admin/*` endpoints; admin logout revokes server session cookie; zero demo state in API-mode admin chrome.

#### F19. Product CRUD, duplication and bulk editing
- **Status:** `PARTIAL`
- **User-visible outcome:** Owner can list, create, edit, duplicate, and bulk-edit products without mutating inventory stock.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `POST /api/v1/admin/products` and `PATCH /api/v1/admin/products/{id}` (`endpoints/admin_products.py`, `schemas/admin.py`). However, **[REPO EVIDENCE]** critical regressions and gaps exist:
  1. `AdminProductsPage.tsx:39` violates **React Rules of Hooks** (returns early `if (!demoMode)` BEFORE `useState`/`useMemo` hooks);
  2. `ProductForm.tsx:52,70,84,99` still reads categories from demo `AppStoreContext` (`'cat-fruits'`), causing **422 Invalid category_id** when creating/editing in API mode against UUID categories, AND sends `URL.createObjectURL` **`blob:` URLs** as `image_url`, AND drops `stockQuantity`/`compareAtPrice` silently;
  3. `AdminProductEditPage.tsx:33,43-44` calls public `catalogueApi.getProductById` (so `draft`/`is_active=false` products return **404**!) and hardcodes `stockQuantity: 0, isActive: true`;
  4. Backend has no `GET /api/v1/admin/products` or `GET /api/v1/admin/products/{id}` (admin cannot view/edit drafts in API mode), no duplicate or bulk endpoints (`POST /admin/products/{id}/duplicate`, `POST /admin/products/bulk`), no multi-variant admin support, and `PATCH /admin/products/{id}` raises unhandled 500 `IntegrityError` if `unit` collides or `name`/`unit` is whitespace-only.
- **Frontend files:** `frontend/src/pages/admin/{AdminProductsPage,AdminProductNewPage,AdminProductEditPage}.tsx`, `frontend/src/components/admin/{ProductForm,BulkActionToolbar}.tsx`, `frontend/src/lib/api/catalogue.ts`
- **Backend files:** `backend/app/api/v1/endpoints/admin_products.py`, `backend/app/schemas/admin.py`
- **Database tables:** `products`, `product_variants`, `product_media`, `inventory_balances`
- **APIs:** Existing: `POST /api/v1/admin/products`, `PATCH /api/v1/admin/products/{id}`. Missing/Proposed: `GET /api/v1/admin/products`, `GET /api/v1/admin/products/{id}`, `POST /api/v1/admin/products/{id}/duplicate`, `POST /api/v1/admin/products/bulk`.
- **External services:** **[UNRESOLVED DECISION]** Image upload/hosting (Cloudflare R2 candidate unselected).
- **Tests:** Backend: `tests/integration/test_admin_api.py` (partial mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F02`, `F18`, `F20`, **[UNRESOLVED DECISION]** 1-variant vs multi-variant admin contract and bulk atomic vs per-row partial outcome.
- **Non-blocking workaround:** Demo mode supports full product CRUD/bulk actions in browser localStorage.
- **Remaining implementation:** **[PROPOSAL]** Fix Rules of Hooks in `AdminProductsPage.tsx`; wire `ProductForm.tsx` to `catalogueApi.getCategories()` and valid URL/asset input (reject `blob:` in API mode); add `GET /admin/products` & `GET /admin/products/{id}` on backend for draft visibility; validate non-blank `name`/`unit` and duplicate `unit` cleanly; define & build duplicate/bulk contracts.
- **Acceptance criteria:** Creating/editing active or draft products works end-to-end with UUID categories and persistent image URLs; zero Rules of Hooks errors; stock never mutated by product edit.

#### F20. Inventory, stock adjustment, low-stock and availability
- **Status:** `PARTIAL`
- **User-visible outcome:** Owner inspects variant stock (`on_hand`, `reserved`), submits auditable stock adjustments, and sees low/out-of-stock indicators; checkout reserves/captures/restocks atomically.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/admin/inventory`, `POST /api/v1/admin/inventory/adjustments` (`endpoints/admin_inventory.py`), `services/inventory.py:adjust_inventory` (with `FOR UPDATE` + `InventoryMovement`), `schemas/inventory.py`, and checkout/order reservation+restock in `services/{checkout,orders}.py`. Frontend `AdminInventoryPage.tsx` calls `adminApi.getInventory` and `adminApi.adjustInventory` in API mode. However, **[REPO EVIDENCE]** `AdminInventoryPage.tsx:78` violates **React Rules of Hooks** (early return in `if (!demoMode)` before demo `useState`/`useMemo`), lacks adjustment history (`GET /admin/inventory/{variant_id}/movements`) and low-stock filtering in API mode; `repositories/inventory.py` is **0 B**; `tests/unit/test_inventory_rules.py` is **0 B**.
- **Frontend files:** `frontend/src/pages/admin/AdminInventoryPage.tsx`, `frontend/src/lib/api/admin.ts`
- **Backend files:** `backend/app/api/v1/endpoints/admin_inventory.py`, `backend/app/services/inventory.py`, `backend/app/schemas/inventory.py`, `backend/app/repositories/inventory.py` (`0 B`), `backend/app/models/{inventory,inventory_movement,inventory_reservation}.py`
- **Database tables:** `inventory_balances`, `inventory_movements`, `inventory_reservations`
- **APIs:** Existing: `GET /api/v1/admin/inventory`, `POST /api/v1/admin/inventory/adjustments`. Missing/Proposed: `GET /api/v1/admin/inventory/{variant_id}/movements`.
- **External services:** None.
- **Tests:** Backend: `tests/test_cart_inventory_persistence.py` (9 live-DB), `tests/test_inventory_concurrency.py` (4 live-DB), `tests/unit/test_inventory_rules.py` (`0 B`). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F02`, `F15`, `F18`, **[UNRESOLVED DECISION]** approved low-stock threshold (currently demo code uses `10`).
- **Non-blocking workaround:** Variant stock read & adjustment APIs work in backend/FE API branch (once hook order fixed).
- **Remaining implementation:** **[PROPOSAL]** Fix Rules of Hooks in `AdminInventoryPage.tsx`; add movement history endpoint (`GET /admin/inventory/{variant_id}/movements`) and UI drawer; populate `tests/unit/test_inventory_rules.py` and live-DB API tests.
- **Acceptance criteria:** Atomic adjustments log `InventoryMovement` with actor/reason; negative `on_hand` or `< reserved` rejected cleanly; zero Rules of Hooks crashes.

#### F21. Admin dashboard and analytics
- **Status:** `PARTIAL`
- **User-visible outcome:** Owner views operational KPIs (`total_orders`, `total_revenue`, `pending_orders`, `active_products`, `total_customers`) and analytics charts on `/admin` and `/admin/analytics`.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/admin/reports/summary` (`endpoints/admin_reports.py:20-26`, `repositories/reports.py:21-49`, `schemas/admin.py`). Frontend `AdminDashboardPage.tsx` and `AdminAnalyticsPage.tsx` call `adminApi.getSummary()` in API mode. However, **[REPO EVIDENCE]** `AdminAnalyticsPage.tsx:59` violates **React Rules of Hooks** (early `if (!demoMode)` return before `useMemo`); `repositories/reports.py:25-29` computes `total_revenue` across all orders `notin_(("cancelled", "failed"))`—incorrectly counting unpaid `pending_payment` and uncollected `cod_pending` orders as revenue; `AdminDashboardPage` and `AdminAnalyticsPage` show summary KPIs only in API mode with no time-series chart endpoints (`daily`/`weekly`/`monthly`).
- **Frontend files:** `frontend/src/pages/admin/{AdminDashboardPage,AdminAnalyticsPage}.tsx`, `frontend/src/lib/api/admin.ts`
- **Backend files:** `backend/app/api/v1/endpoints/admin_reports.py`, `backend/app/repositories/reports.py`, `backend/app/services/reports.py` (`0 B`), `backend/app/schemas/admin.py`
- **Database tables:** `orders`, `products`, `users`
- **APIs:** Existing: `GET /api/v1/admin/reports/summary`. Missing/Proposed: `GET /api/v1/admin/reports/timeseries?period=daily|weekly|monthly`.
- **External services:** None (frontend uses Recharts).
- **Tests:** Backend: `tests/integration/test_admin_api.py` (mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F15`, `F18`, `F26`, **[UNRESOLVED DECISION]** gross vs collected/paid revenue definition and `Asia/Kolkata` timezone boundary.
- **Non-blocking workaround:** Summary KPI cards render from server in API mode.
- **Remaining implementation:** **[PROPOSAL]** Fix Rules of Hooks in `AdminAnalyticsPage.tsx`; clarify and fix `total_revenue` filter (`payment_status == 'paid'` or separate `pending_cod` KPI); add time-series report endpoint and wire Recharts in API mode.
- **Acceptance criteria:** Revenue KPIs exclude unpaid/failed orders or label collected vs pending explicitly; all charts render live server series in API mode; zero hook errors.

#### F22. Customer administration
- **Status:** `PARTIAL`
- **User-visible outcome:** Owner searches and inspects paginated registered customers at `/admin/customers` without seeing passwords/tokens.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/admin/customers` (`endpoints/admin_customers.py:18-41`, `repositories/customers.py`, `schemas/admin.py:AdminCustomerSummary`, `PaginatedList`). Frontend `AdminCustomersPage.tsx` calls `adminApi.getCustomers()` in API mode. However, **[REPO EVIDENCE]** `AdminCustomersPage.tsx:43` violates **React Rules of Hooks** (early `if (!demoMode)` return before `useState`/`useMemo`); UI lacks search query (`?q=`), pagination (`cursor`), customer detail view, and order count/spend columns; `backend/app/models/customer.py` is **0 B** (intentionally superseded by `users.role='customer'`); `GET /admin/customers` lacks `q` filter on backend.
- **Frontend files:** `frontend/src/pages/admin/AdminCustomersPage.tsx`, `frontend/src/lib/api/admin.ts`
- **Backend files:** `backend/app/api/v1/endpoints/admin_customers.py`, `backend/app/repositories/customers.py`, `backend/app/schemas/admin.py`, `backend/app/models/user.py`, `backend/app/models/customer.py` (`0 B`)
- **Database tables:** `users`
- **APIs:** Existing: `GET /api/v1/admin/customers?cursor=&limit=`. Missing/Proposed: `?q=` search param, `GET /api/v1/admin/customers/{id}` (detail/support actions if approved).
- **External services:** None.
- **Tests:** Backend: `tests/integration/test_admin_api.py` (mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F07`, `F18`, **[UNRESOLVED DECISION]** customer disable/support action policy.
- **Non-blocking workaround:** Admin can view the first page (up to 50) of registered customers in API mode once hook order is fixed.
- **Remaining implementation:** **[PROPOSAL]** Fix Rules of Hooks in `AdminCustomersPage.tsx`; add `q` search + cursor pagination on backend and wire FE controls; clean up unused `0 B` `models/customer.py` placeholder.
- **Acceptance criteria:** Only `admin` can read directory; passwords/tokens never serialized; search and pagination work smoothly.

#### F23. Delivery personnel, assignment and owner reassignment
- **Status:** `BLOCKED`
- **User-visible outcome:** Owner maintains delivery personnel list; eligible orders auto-assign and owner can manually reassign (with no driver app/login or live GPS tracking).
- **Current verified evidence:** **[MISSING WORK]** Zero UI pages (`AdminDeliveryPage` absent) or API adapters exist in `frontend/`. On backend, `models/delivery_person.py`, `models/delivery_assignment.py`, `repositories/delivery.py`, `services/delivery.py`, `schemas/delivery.py`, and `endpoints/admin_delivery.py` are all **0 B**.
- **Frontend files:** None (proposed `AdminDeliveryPage.tsx` + `AdminOrderDetailPage.tsx` panel).
- **Backend files:** `backend/app/models/{delivery_person,delivery_assignment}.py` (`0 B`), `backend/app/repositories/delivery.py` (`0 B`), `backend/app/services/delivery.py` (`0 B`), `backend/app/schemas/delivery.py` (`0 B`), `backend/app/api/v1/endpoints/admin_delivery.py` (`0 B`)
- **Database tables:** None (`delivery_people`, `delivery_assignments` unmigrated).
- **APIs:** Missing/Proposed: `GET/POST/PATCH /api/v1/admin/delivery-personnel`, `POST /api/v1/admin/orders/{id}/assignment`.
- **External services:** None (Google Maps directions URL only in `F33`).
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F12`, `F13`, `F15`, `F18`, **[UNRESOLVED DECISION]** auto-assignment algorithm, zone/capacity limits, active/inactive personnel rules.
- **Non-blocking workaround:** Owner manages fulfillment manually via `/admin/orders` status updates.
- **Remaining implementation:** Confirm assignment policy, create models/migration, services/endpoints, and admin UI.
- **Acceptance criteria:** Inactive/invalid assignees rejected; manual reassignment audited; zero driver login/tracking scope creep.

#### F24. Audit log and internal admin notifications
- **Status:** `NOT_STARTED`
- **User-visible outcome:** Critical admin mutations record immutable audit trails, and owner sees internal operational notifications (e.g., new orders, low stock) in `/admin`.
- **Current verified evidence:** **[MISSING WORK]** `backend/app/models/audit_event.py`, `backend/app/models/notification.py`, `backend/app/services/notifications.py`, `backend/app/schemas/notification.py`, and `backend/app/api/v1/endpoints/notifications.py` are all **0 B**. No `audit_events` or `notifications` table exists in migrations `0001`–`0005`. On frontend, `AdminTopbar.tsx:69` calculates notifications purely from demo `AppStoreContext` (`lowStockProducts`, `pendingOrdersCount`). *(Note: `satwik_prompts.md` falsely lists `F24` under `S-P5`, even though PR #23 `feat/admin-api` implemented zero audit/notification files.)*
- **Frontend files:** `frontend/src/components/admin/AdminTopbar.tsx` (demo-only notification bell)
- **Backend files:** `backend/app/models/{audit_event,notification}.py` (`0 B`), `backend/app/services/notifications.py` (`0 B`), `backend/app/schemas/notification.py` (`0 B`), `backend/app/api/v1/endpoints/notifications.py` (`0 B`)
- **Database tables:** None (`audit_events`, `notifications` unmigrated).
- **APIs:** Missing/Proposed: `GET /api/v1/admin/audit-events`, `GET /api/v1/admin/notifications`, `POST /api/v1/admin/notifications/{id}/read`.
- **External services:** None.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F18`, **[UNRESOLVED DECISION]** audit retention window & event taxonomy.
- **Non-blocking workaround:** Domain-level `order_status_events` and `inventory_movements` already log order/stock actor IDs and reasons.
- **Remaining implementation:** **[PROPOSAL]** Add `audit_events` + `notifications` tables in `0006` (`S-P6`), emit audit records from all `/admin/*` mutations without logging secrets, expose admin read endpoints, and wire `AdminTopbar.tsx`.
- **Acceptance criteria:** Every critical admin mutation produces 1 `audit_events` row with `actor_user_id` & `request_id`; `AdminTopbar` notifications persist in DB.

---

### E. Payments, promotions and loyalty

#### F25. Payment method selection and gateway payment
- **Status:** `BLOCKED`
- **User-visible outcome:** Customers can pay online via UPI/card/netbanking through an approved payment gateway with verified webhook confirmation.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend has provider-neutral `payment_attempts` & `payment_events` tables (`0005`) and `services/payments.py:process_payment_webhook` (idempotent event dedup + amount/currency check, live-DB concurrency tested). However, **[MISSING WORK]** `backend/app/integrations/payments/base.py`, `backend/app/repositories/payments.py`, `backend/app/schemas/payment.py`, and `backend/app/api/v1/endpoints/payments.py` are all **0 B**; `tests/integration/test_payment_webhooks.py` is **0 B**; `CheckoutPage.tsx:239` hardcodes `payment_method: 'cod'` in API mode; `OrderDetail.payment_action` is always `null`; and no gateway provider is confirmed.
- **Frontend files:** `frontend/src/pages/store/CheckoutPage.tsx`, `frontend/src/lib/api/orders.ts`
- **Backend files:** `backend/app/services/payments.py`, `backend/app/models/{payment,payment_event}.py`, `backend/app/integrations/payments/base.py` (`0 B`), `backend/app/repositories/payments.py` (`0 B`), `backend/app/schemas/payment.py` (`0 B`), `backend/app/api/v1/endpoints/payments.py` (`0 B`)
- **Database tables:** `payment_attempts`, `payment_events`
- **APIs:** Existing: `POST /api/v1/orders` returns `payment_action: null`. Missing/Proposed: Payment session initiation + `POST /api/v1/payments/webhooks/{provider}`.
- **External services:** **[BLOCKED WORK]** Cashfree shortlisted/candidate only (Razorpay mentioned as alternative); onboarding, merchant KYC, API keys, and webhook secret unverified.
- **Tests:** Backend: `tests/test_orders_payments_persistence.py` (6 live-DB), `tests/test_orders_payments_concurrency.py` (10 live-DB), `tests/integration/test_payment_webhooks.py` (`0 B`). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F15`, **[UNRESOLVED DECISION]** Gateway selection & KYC onboarding.
- **Non-blocking workaround:** Launch initial MVP with COD only (`F26`) while restricting `payment_method` to `"cod"`.
- **Remaining implementation:** Select gateway, build provider adapter + HMAC webhook signature verification endpoint, populate `payment_action` on `POST /orders`, wire FE gateway checkout/status polling, test sandbox end-to-end.
- **Acceptance criteria:** Raw-body HMAC signature verified; duplicate/out-of-order webhooks idempotent; browser redirect never marks paid.

#### F26. COD order handling and collection
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers place COD orders (`cod_pending`) and owner records cash collection (`POST /admin/orders/{id}/cod-capture`) on `/admin/orders/:orderId`.
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements COD creation (`services/checkout.py`, setting `payment_status="cod_pending"`), COD capture (`services/payments.py:capture_cod_payment`), `PATCH /api/v1/admin/orders/{id}/status`, and `POST /api/v1/admin/orders/{id}/cod-capture` (`endpoints/admin_orders.py`). Frontend `CheckoutPage.tsx`, `AdminOrdersPage.tsx`, and `AdminOrderDetailPage.tsx` wire COD submission and capture in API mode. However, **[REPO EVIDENCE]** `AdminOrdersPage.tsx:51` violates **React Rules of Hooks** (early `if (!demoMode)` return before `useState`/`useMemo`); `services/orders.py:43` `ALLOWED_ORDER_TRANSITIONS` permits admin transition `pending_payment -> confirmed` without payment/capture; `pending_payment -> failed` leaves `payment_status="pending"`; COD eligibility caps/rules are not enforced.
- **Frontend files:** `frontend/src/pages/store/CheckoutPage.tsx`, `frontend/src/pages/admin/{AdminOrdersPage,AdminOrderDetailPage}.tsx`, `frontend/src/lib/api/{orders,admin}.ts`
- **Backend files:** `backend/app/api/v1/endpoints/admin_orders.py`, `backend/app/services/{checkout,orders,payments}.py`
- **Database tables:** `orders`, `order_status_events`, `payment_attempts`
- **APIs:** Existing: `POST /api/v1/orders`, `GET /api/v1/admin/orders`, `GET /api/v1/admin/orders/{id}`, `PATCH /api/v1/admin/orders/{id}/status`, `POST /api/v1/admin/orders/{id}/cod-capture`.
- **External services:** None.
- **Tests:** Backend: `tests/unit/test_order_transitions.py` (19 tests), `tests/test_orders_payments_concurrency.py` (10 live-DB), `tests/integration/test_admin_api.py` (mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F15`, `F18`, **[UNRESOLVED DECISION]** COD max order threshold or PIN restrictions.
- **Non-blocking workaround:** COD order lifecycle works end-to-end once `AdminOrdersPage.tsx` hook order is fixed.
- **Remaining implementation:** **[PROPOSAL]** Fix Rules of Hooks in `AdminOrdersPage.tsx`; guard `pending_payment -> confirmed` in `services/orders.py` to prevent bypassing payment/COD capture; add live-DB HTTP integration test for COD capture.
- **Acceptance criteria:** COD orders stay `cod_pending` until admin records capture; state transitions audited; zero Rules of Hooks errors.

#### F27. Refunds and payment reconciliation
- **Status:** `BLOCKED`
- **User-visible outcome:** Owner issues full/partial original-method refunds and system reconciles async gateway settlement/refund states.
- **Current verified evidence:** **[MISSING WORK]** `backend/app/workers/payment_reconciliation.py` is **0 B**; no `refunds` model, migration, service, endpoint, or admin UI refund panel exists (`AdminOrderDetailPage.tsx` has no refund controls).
- **Frontend files:** None (proposed panel in `AdminOrderDetailPage.tsx`).
- **Backend files:** `backend/app/workers/payment_reconciliation.py` (`0 B`), `backend/app/integrations/payments/base.py` (`0 B`)
- **Database tables:** None (`refunds` table unmigrated).
- **APIs:** Missing/Proposed: `POST /api/v1/admin/orders/{id}/refunds`, gateway refund webhook handling.
- **External services:** **[BLOCKED WORK]** Payment gateway provider (`F25`) unconfirmed.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F25`, `F26`, **[UNRESOLVED DECISION]** Refund eligibility, partial refund rules, and COD refund channel (cash/bank/wallet).
- **Non-blocking workaround:** None for online refunds (online gateway not live).
- **Remaining implementation:** Select gateway (`F25`), design `refunds` ledger table, implement idempotent refund API + reconciliation worker + admin UI.
- **Acceptance criteria:** Duplicate refund requests cannot over-refund; async gateway results reconcile deterministically.

#### F28. Coupons, manual discounts and delivery thresholds
- **Status:** `DEFERRED`
- **User-visible outcome:** Customers apply coupon codes at checkout and receive threshold-based free delivery; owner manages coupons in admin.
- **Current verified evidence:** **[REPO EVIDENCE]** `CheckoutPage.tsx` supports demo coupon `'ANNA10'` in `AppStoreContext` (`frontend/src/config/pricing.ts` demo only). `ordersApi.getCheckoutQuote` & `CreateOrderRequest` declare `coupon_code?: string`, which backend `endpoints/{checkout,orders}.py` silently ignore. Backend `models/coupon.py`, `repositories/promotions.py`, `schemas/promotion.py`, `services/promotions.py`, and `endpoints/admin_promotions.py` are all **0 B** (**[MISSING WORK]**). No `coupons` table exists in `0001`–`0005`.
- **Frontend files:** `frontend/src/pages/store/{CheckoutPage,CartPage}.tsx`, `frontend/src/config/pricing.ts`, `frontend/src/lib/api/orders.ts`
- **Backend files:** `backend/app/models/coupon.py` (`0 B`), `backend/app/repositories/promotions.py` (`0 B`), `backend/app/schemas/promotion.py` (`0 B`), `backend/app/services/promotions.py` (`0 B`), `backend/app/api/v1/endpoints/admin_promotions.py` (`0 B`)
- **Database tables:** None (`coupons`, `coupon_redemptions` unmigrated).
- **APIs:** Existing DTO fields `coupon_code` (unprocessed); Missing/Proposed: `POST /api/v1/coupons/validate`, admin coupon CRUD.
- **External services:** None.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F14`, `F15`, **[UNRESOLVED DECISION]** Discount stacking, usage limits, expiry timezone, free-delivery threshold amount.
- **Non-blocking workaround:** Launch without coupons (or set `discount = 0`) while `S-P6`/`F-P5` implement `0006` + endpoints.
- **Remaining implementation:** **[PROPOSAL]** Add `coupons` & `coupon_redemptions` in `0006` (`S-P6`), wire `POST /coupons/validate` and `create_checkout_quote`/`create_order_from_cart`, build admin CRUD & checkout coupon box (`F-P5`).
- **Acceptance criteria:** Expired/exhausted coupons rejected server-side; idempotent order retry redeems coupon once; free delivery threshold enforced in backend.

#### F29. Wallet balance and transactions
- **Status:** `CONTRADICTED`
- **User-visible outcome:** Customers view their real wallet balance and transaction ledger on `/wallet` and apply wallet credit at checkout; owner adjusts wallets on `/admin/wallet`.
- **Current verified evidence:** **[REPO EVIDENCE]** `WalletPage.tsx:52-53` calls `engagementApi.getWallet()` (`GET /api/v1/wallet`) and `engagementApi.getWalletTransactions()` (`GET /api/v1/wallet/transactions`) in API mode, whereas `docs/features_implementation.md` §4 F29 proposed `/api/v1/me/wallet` and `engagementApi` is omitted from `frontend/src/lib/api/index.ts`. Simultaneously, `AdminWalletPage.tsx:11` uses `useAppStore()` unconditionally with zero `isDemoMode()` check (silently mutating demo state even in API mode), and `AccountPage.tsx` / `ProfilePage.tsx` expose demo wallet balances. On the backend, `models/wallet.py`, `repositories/wallet.py`, `schemas/wallet.py`, and `services/wallet.py` are **0 B** (**[MISSING WORK]**), causing **404 Not Found** whenever `/wallet` opens in API mode.
- **Frontend files:** `frontend/src/pages/store/WalletPage.tsx`, `frontend/src/pages/admin/AdminWalletPage.tsx`, `frontend/src/lib/api/engagement.ts` (lines 5-15, 43-51)
- **Backend files:** `backend/app/models/wallet.py` (`0 B`), `backend/app/repositories/wallet.py` (`0 B`), `backend/app/schemas/wallet.py` (`0 B`), `backend/app/services/wallet.py` (`0 B`)
- **Database tables:** None (`wallets`, `wallet_transactions` unmigrated).
- **APIs:** FE calls `GET /api/v1/wallet`, `GET /api/v1/wallet/transactions` -> Backend returns `404`. Missing: admin wallet adjustment endpoint.
- **External services:** None.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F07`, `F14`, `F15`, **[UNRESOLVED DECISION]** Wallet expiry, partial-payment cap, refund-to-wallet rules.
- **Non-blocking workaround:** Hide/gate `/wallet` behind feature flag in API mode until `S-P6` merges, or return honest empty/coming-soon state without fake demo balance.
- **Remaining implementation:** **[PROPOSAL]** Lock `/wallet` + `/wallet/transactions` contract in `S-P6` (`0006` append-only ledger + admin adjustment route), export `engagementApi` in `lib/api/index.ts`, wire `AdminWalletPage.tsx` with `isDemoMode()` guard + real API (`F-P5`).
- **Acceptance criteria:** Append-only ledger reconciles to balance transactionally; duplicate events post once; `AdminWalletPage` works in API mode without demo leaks.

#### F30. Referral program and rewards
- **Status:** `CONTRADICTED`
- **User-visible outcome:** Customers share a referral code on `/referrals`, track referred orders, and earn rewards after qualification; owner monitors referrals on `/admin/referrals`.
- **Current verified evidence:** **[REPO EVIDENCE]** `ReferralsPage.tsx:42` calls `engagementApi.getReferrals()` (`GET /api/v1/referrals`) in API mode, while `AdminReferralsPage.tsx:12` unconditionally reads demo `AppStoreContext` (`referrals`) with zero `isDemoMode()` guard, and `AccountPage.tsx` leaks demo referral data. On backend, `models/referral.py` and `services/referrals.py` are **0 B** (**[MISSING WORK]**), causing **404 Not Found** on `/referrals` in API mode.
- **Frontend files:** `frontend/src/pages/store/ReferralsPage.tsx`, `frontend/src/pages/admin/AdminReferralsPage.tsx`, `frontend/src/lib/api/engagement.ts` (lines 17-26, 53-56)
- **Backend files:** `backend/app/models/referral.py` (`0 B`), `backend/app/services/referrals.py` (`0 B`)
- **Database tables:** None (`referrals` unmigrated).
- **APIs:** FE calls `GET /api/v1/referrals` -> Backend returns `404`. Missing: admin referral read/management endpoint, referral code attribution at `/auth/register`.
- **External services:** Native browser share / manual WhatsApp click-to-chat only.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F07`, `F29`, **[UNRESOLVED DECISION]** Reward amount, minimum qualifying order, return-window delay, anti-self-referral checks.
- **Non-blocking workaround:** Gate `/referrals` behind feature flag until `S-P6` merges.
- **Remaining implementation:** **[PROPOSAL]** Implement `referrals` table + `GET /referrals` + admin referral endpoints in `S-P6` (`0006`); wire `AdminReferralsPage.tsx` & `RegisterPage` referral code input in `F-P5`.
- **Acceptance criteria:** Self-referral blocked; reward credited idempotently to wallet ledger after qualifying order return window.

---

### F. Communication, location and operational features

#### F31. Website customer notifications
- **Status:** `DEFERRED`
- **User-visible outcome:** Authenticated customers view in-website order/account notifications and mark them as read.
- **Current verified evidence:** **[MISSING WORK]** No frontend notification bell/drawer or adapter exists; backend `models/notification.py`, `schemas/notification.py`, `services/notifications.py`, `endpoints/notifications.py`, and `workers/notifications.py` are all **0 B**.
- **Frontend files:** None (proposed bell/list in `StoreHeader.tsx` / `AccountPage.tsx`).
- **Backend files:** `backend/app/models/notification.py` (`0 B`), `backend/app/schemas/notification.py` (`0 B`), `backend/app/services/notifications.py` (`0 B`), `backend/app/api/v1/endpoints/notifications.py` (`0 B`), `backend/app/workers/notifications.py` (`0 B`)
- **Database tables:** None (`notifications` unmigrated).
- **APIs:** Missing/Proposed: `GET /api/v1/notifications` (or `/me/notifications`), `POST /api/v1/notifications/{id}/read`.
- **External services:** None (website-only per PRD).
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F07`, `F15`, `F17`.
- **Non-blocking workaround:** Customers check `/orders/:orderId` for live order status.
- **Remaining implementation:** **[PROPOSAL]** Add `notifications` table + endpoints in `S-P6` (`0006`), wire bell UI in `F-P5`.
- **Acceptance criteria:** Owner-scoped read/unread state; notification failure never rolls back order commit.

#### F32. WhatsApp and phone contact
- **Status:** `PARTIAL`
- **User-visible outcome:** Customers can initiate manual WhatsApp (`wa.me`) or phone (`tel:`) contact from storefront footer/help drawer, and owner can message customers manually.
- **Current verified evidence:** **[REPO EVIDENCE]** `HelpDrawer.tsx` and `StoreFooter.tsx` render click-to-chat/tel links using `frontend/src/config/business.ts`. However, **[UNRESOLVED DECISION]** the business phone/WhatsApp number in `business.ts` is unconfirmed placeholder copy pending owner sign-off, and `AdminOrderDetailPage.tsx` does not yet render an owner-initiated `wa.me` link to customer phone.
- **Frontend files:** `frontend/src/components/storefront/{HelpDrawer,StoreFooter}.tsx`, `frontend/src/config/business.ts`, `frontend/src/pages/admin/AdminOrderDetailPage.tsx`
- **Backend files:** None required.
- **Database tables:** None required.
- **APIs:** None required (`wa.me` / `tel:` URIs).
- **External services:** User-initiated WhatsApp web/app link (free; automated WhatsApp Business API out of scope).
- **Tests:** **[MISSING WORK]** 0 FE tests.
- **Owner & Reviewer:** Owner: Santosh (FE) / Satwik (owner number approval). Reviewer: Satwik.
- **Dependencies:** **[UNRESOLVED DECISION]** Approved production support phone & WhatsApp number.
- **Non-blocking workaround:** Links render with current placeholder values in `business.ts`.
- **Remaining implementation:** Replace placeholder contact numbers in `business.ts` with owner-approved values; optionally add safe owner `wa.me` button on `AdminOrderDetailPage.tsx`.
- **Acceptance criteria:** Links open exact approved business number with URL-encoded message and zero automated messaging.

#### F33. Browser GPS, order coordinates and Maps directions
- **Status:** `NOT_STARTED`
- **User-visible outcome:** Customers optionally share browser geolocation when saving an address/checking out, and owner opens a Google Maps directions link on `/admin/orders/:orderId`.
- **Current verified evidence:** **[MISSING WORK]** Neither `addresses` (`models/address.py`, `schemas/address.py`, `addresses.ts`) nor `orders.address_snapshot` stores `latitude`/`longitude`. `ProfilePage.tsx`, `CheckoutPage.tsx`, and `AdminOrderDetailPage.tsx` contain zero `navigator.geolocation` or Maps URL code.
- **Frontend files:** None implemented (target: `ProfilePage.tsx`, `CheckoutPage.tsx`, `AdminOrderDetailPage.tsx`, `addresses.ts`).
- **Backend files:** None implemented (target: `models/address.py`, `schemas/address.py`, `0006` migration).
- **Database tables:** `addresses` (missing `latitude`, `longitude`), `orders.address_snapshot` (JSONB).
- **APIs:** Missing/Proposed: Optional `latitude?: number | null`, `longitude?: number | null` on `AddressDto` / `CreateAddressPayload`.
- **External services:** Browser Geolocation API (built-in) + Google Maps directions URL (`https://www.google.com/maps/dir/?api=1&destination=...`, no paid SDK required for simple URL).
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F10`, `F15`, **[UNRESOLVED DECISION]** privacy consent text & coordinate precision/retention.
- **Non-blocking workaround:** Manual text address works without coordinates.
- **Remaining implementation:** **[PROPOSAL]** Add nullable `latitude`/`longitude` to `addresses` in `0006` (`S-P6`) + snapshot in `orders`, wire optional browser GPS button and admin Maps directions link (`F-P5`).
- **Acceptance criteria:** Permission denial gracefully falls back to manual address; valid lat/lng bounds enforced; no live driver tracking added.

#### F34. External email/SMS/WhatsApp notifications and downtime alerts
- **Status:** `BLOCKED`
- **User-visible outcome:** Automated downtime alerts notify the owner, and approved external SMS/email alerts dispatch reliably.
- **Current verified evidence:** **[MISSING WORK]** `backend/app/workers/notifications.py` is **0 B**; no monitoring/alerting webhook, SMTP/email client, or SMS adapter exists; no health alerting rules exist.
- **Frontend files:** None.
- **Backend files:** `backend/app/workers/notifications.py` (`0 B`), `backend/app/integrations/otp/base.py` (`0 B`)
- **Database tables:** None.
- **APIs:** Internal worker/monitoring interfaces only.
- **External services:** **[BLOCKED WORK]** Monitoring/uptime alert service, email/SMTP provider, and SMS provider unselected.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik / Ops. Reviewer: Satwik.
- **Dependencies:** `F08`, `F41`, **[UNRESOLVED DECISION]** Alert provider, recipient address/phone, thresholds.
- **Non-blocking workaround:** None (manual check of `/health` only).
- **Remaining implementation:** Select free/low-cost uptime monitor pointing to DB-aware `/health`, configure owner alert target, and build email/SMS workers only for approved providers.
- **Acceptance criteria:** Test downtime & recovery alerts deliver without leaking secrets or customer PII.

#### F35. Invoices and downloadable receipts
- **Status:** `NOT_STARTED`
- **User-visible outcome:** Customers download or print an immutable order receipt/invoice from `/orders/:orderId`, and owner reviews invoice records.
- **Current verified evidence:** **[MISSING WORK]** `backend/app/services/invoices.py` is **0 B**; no `GET /api/v1/orders/{id}/invoice` endpoint exists. Frontend `OrderDetailPage.tsx` has only demo print UI and no API download call.
- **Frontend files:** `frontend/src/pages/store/OrderDetailPage.tsx` (target for download button).
- **Backend files:** `backend/app/services/invoices.py` (`0 B`)
- **Database tables:** `orders`, `order_items` (immutable snapshots already exist).
- **APIs:** Missing/Proposed: `GET /api/v1/orders/{order_id}/invoice`.
- **External services:** None required (server-side HTML/PDF rendering).
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** `F15`, `F16`, **[UNRESOLVED DECISION]** GST/HSN/legal tax-invoice fields vs non-tax order receipt wording.
- **Non-blocking workaround:** Customers view on-screen summary on `OrderDetailPage.tsx`.
- **Remaining implementation:** **[PROPOSAL]** Implement `services/invoices.py` + `GET /api/v1/orders/{order_id}/invoice` in `S-P6` (using immutable snapshots + HTML/formula escaping), wire download/view button in `OrderDetailPage.tsx` (`F-P5`).
- **Acceptance criteria:** Ownership enforced; totals match order snapshot; never labeled "Tax Invoice" unless GST fields are owner-confirmed.

#### F36. Admin reports, CSV/Excel exports and full data export
- **Status:** `PARTIAL`
- **User-visible outcome:** Owner views operational summary reports and exports orders CSV (and future full data export).
- **Current verified evidence:** **[REPO EVIDENCE]** Backend implements `GET /api/v1/admin/reports/summary` and `GET /api/v1/admin/reports/orders.csv` (`endpoints/admin_reports.py`, `repositories/reports.py`). Frontend `adminApi.exportOrdersCsvUrl()` (`admin.ts:109-111`) constructs the URL. However, **[REPO EVIDENCE]** `AdminAnalyticsPage.tsx` never wires `exportOrdersCsvUrl()` in API mode and has a Rules of Hooks early return (`line 59`); `admin_reports.py:35-58` loads all orders into memory (`StringIO`) without date-range bounds or **CSV formula-injection escaping** (`=`, `+`, `-`, `@`); `services/reports.py` and `workers/exports.py` are **0 B**; full data export (`POST /admin/exports`) is not implemented; `exportOrdersCsvUrl()` opened in new tab relies on cross-origin cookie behavior (`SameSite=Lax` breaks cross-site `GET` or needs fetch+Blob).
- **Frontend files:** `frontend/src/pages/admin/AdminAnalyticsPage.tsx`, `frontend/src/lib/api/admin.ts`
- **Backend files:** `backend/app/api/v1/endpoints/admin_reports.py`, `backend/app/repositories/reports.py`, `backend/app/services/reports.py` (`0 B`), `backend/app/workers/exports.py` (`0 B`)
- **Database tables:** `orders`, `products`, `users`
- **APIs:** Existing: `GET /api/v1/admin/reports/summary`, `GET /api/v1/admin/reports/orders.csv`. Missing/Proposed: `POST /api/v1/admin/exports`, `GET /api/v1/admin/exports/{id}`.
- **External services:** None required (object storage only if async large-export retention is chosen).
- **Tests:** Backend: `tests/integration/test_admin_api.py` (mocked-DB). Frontend: **[MISSING WORK]** 0 tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F18`, `F21`, **[UNRESOLVED DECISION]** full-data export scope & PII redaction rules.
- **Non-blocking workaround:** Direct authenticated GET to `/api/v1/admin/reports/orders.csv` returns CSV in same-site dev.
- **Remaining implementation:** **[PROPOSAL]** Add CSV formula-injection neutralization (`'=` etc.) and streaming/bounded date-range query in `admin_reports.py`; fix `AdminAnalyticsPage.tsx` hooks and wire authenticated CSV download (`fetch` with `credentials: 'include'` + Blob); implement full export job (`workers/exports.py`) if required for launch.
- **Acceptance criteria:** Non-admins get 403; formula cells escaped; large exports stream/paginate safely without OOM.

#### F37. Contact form and customer support request
- **Status:** `CONTRADICTED`
- **User-visible outcome:** Customers submit a support message from `HelpDrawer` and receive confirmation only after durable backend persistence.
- **Current verified evidence:** **[REPO EVIDENCE]** `frontend/src/components/storefront/HelpDrawer.tsx:28` calls `engagementApi.submitContactRequest()` (`POST /api/v1/contact-requests`) in API mode, while `engagementApi` is omitted from `lib/api/index.ts`, `docs/features_implementation.md` §4 F37 explicitly instructs *"do not build unless the team decides how requests are received/handled"*, and the backend has **zero** `contact_requests` table, model, schema, or endpoint (**404 Not Found** in API mode).
- **Frontend files:** `frontend/src/components/storefront/HelpDrawer.tsx` (lines 7, 28), `frontend/src/lib/api/engagement.ts` (lines 36-40, 74-77)
- **Backend files:** None (no `contact.py` endpoint, model, or schema exists).
- **Database tables:** None (`contact_requests` unmigrated).
- **APIs:** FE calls `POST /api/v1/contact-requests` -> Backend returns `404`.
- **External services:** Email/helpdesk vendor unselected.
- **Tests:** None.
- **Owner & Reviewer:** Owner: Satwik (BE `S-P6`) / Santosh (FE `F-P5`). Reviewer: Satwik.
- **Dependencies:** **[UNRESOLVED DECISION]** Triage workflow (admin inbox vs email forward), spam throttling, retention.
- **Non-blocking workaround:** `HelpDrawer` WhatsApp/phone links (`F32`) work without backend contact submission.
- **Remaining implementation:** **[PROPOSAL]** Confirm support request triage destination; implement `contact_requests` table + throttled `POST /api/v1/contact-requests` (plus admin read view) in `S-P6`, or hide form in API mode until backend merges.
- **Acceptance criteria:** Submission persists durably with anti-spam throttling; admin can triage; no fake success on 404/error.

---

### G. Deployment, security and operations

#### F38. Secure application configuration & secrets
- **Status:** `PARTIAL`
- **User-visible outcome:** Frontend and backend operate cleanly across dev/staging/prod environments with zero secrets in git/bundles and fail-closed production settings.
- **Current verified evidence:** **[REPO EVIDENCE]** `backend/app/core/config.py` (`Settings` via `pydantic-settings`), `backend/.env.example`, `frontend/.env.example`, and `.gitignore` (excluding `.env` and dumps) exist. However, **[REPO EVIDENCE]** `Settings` (`config.py:22-40`) defaults `app_env="development"` and `cors_origins=["http://localhost:5173", "http://127.0.0.1:5173"]` with **no fail-closed validator** in `production` (prod could boot with localhost CORS, Swagger `/docs` enabled, and missing `DATABASE_URL` until first request or unchecked secrets); `alembic current` failed locally on runtime `DATABASE_URL` auth (**[CONFIRMED FACT]** in `GATE_RESULT.md`).
- **Frontend files:** `frontend/.env.example`, `frontend/src/lib/api/config.ts`
- **Backend files:** `backend/app/core/config.py`, `backend/.env.example`, `.gitignore`
- **Database tables:** None.
- **APIs:** None (cross-cutting).
- **External services:** **[UNRESOLVED DECISION]** Hosting secret store (VPS env file / Cloudflare Pages env).
- **Tests:** Backend: `tests/db/test_db_foundation.py` (6 tests, checks settings defaults).
- **Owner & Reviewer:** Owner: Satwik (BE/Ops). Reviewer: Satwik.
- **Dependencies:** `F41`, **[UNRESOLVED DECISION]** Production origin URLs and secret rotation runbook.
- **Non-blocking workaround:** `.env` is properly gitignored and dev config loads cleanly via `pydantic-settings`.
- **Remaining implementation:** **[PROPOSAL]** Add `@model_validator` in `Settings` enforcing non-localhost `cors_origins`, `require_database_url()`, disabled `/docs`/`/redoc` when `app_env == "production"`, and secret inventory verification.
- **Acceptance criteria:** App refuses to start in `production` with dev/missing config; zero secrets in git history, built JS, or logs.

#### F39. Security controls, privacy and authorization
- **Status:** `PARTIAL`
- **User-visible outcome:** Customer and admin sessions, mutations, webhooks, and PII are protected against unauthorized access, brute force, CSRF, and injection.
- **Current verified evidence:** **[REPO EVIDENCE]** Implemented controls: PBKDF2-SHA256 (`600_000` iter), opaque `affo_session` HttpOnly cookie (`SameSite=Lax`, `Secure` in prod), `require_admin` RBAC on all 11 `/admin/*` routes, owner-scoped customer queries, parameterized SQLAlchemy ORM queries, `Idempotency-Key`, `X-Request-Id` middleware (`core/request_context.py`), `deletion_requests` table, and `CORSMiddleware`. **[MISSING WORK]** / Gaps:
  - Zero rate limiting on `/auth/*`, `/checkout/quote`, `/orders`, `/contact-requests`
  - Zero CSRF token or `Origin`/`Referer` check for cookie-authenticated mutations
  - Zero global `Exception` / `StarletteHTTPException` / `IntegrityError` envelope handlers in `app/main.py` (unhandled DB errors leak 500 tracebacks or break JSON envelope)
  - `logout` `delete_cookie` omits `secure`/`httponly`
  - Zero security response headers (`HSTS`, `X-Content-Type-Options`, `X-Frame-Options`, `CSP`)
  - `core/logging.py` lacks structured JSON PII/secret redaction
  - `endpoints/payments.py` (webhook signature verification) and `models/audit_event.py` are `0 B`
  - No SAST/dependency audit (`bandit`/`pip-audit`/`npm audit`) in CI.
- **Frontend files:** `frontend/src/lib/api/client.ts`, `frontend/src/components/admin/{AdminLayout,AdminTopbar}.tsx`
- **Backend files:** `backend/app/main.py`, `backend/app/core/{security,logging,request_context,errors}.py`, `backend/app/api/dependencies.py`, `backend/app/api/v1/endpoints/*`
- **Database tables:** `users`, `user_sessions`, `deletion_requests`, `idempotency_records`, `payment_events`
- **APIs:** Cross-cutting across all 34 mounted handlers.
- **External services:** None mandatory.
- **Tests:** Backend: `tests/integration/test_admin_api.py` (2 mocked RBAC tests), `tests/contract/test_api_fixtures.py` (3 error envelope tests), `tests/unit/test_order_transitions.py` (19 tests). Missing: negative auth matrix across all live-DB endpoints, CSRF/rate-limit tests, `test_payment_webhooks.py` (`0 B`).
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** `F07`, `F18`, `F24`, `F25`, `F38`, **[UNRESOLVED DECISION]** SameSite cookie vs cross-origin CSRF strategy.
- **Non-blocking workaround:** Local same-origin dev works with `SameSite=Lax`.
- **Remaining implementation:** **[PROPOSAL]** Add rate limiting, Origin/CSRF protection, global `Exception`/`IntegrityError` handlers in `main.py`, security headers, PII-safe structured JSON logging, and full live-DB negative authorization test matrix.
- **Acceptance criteria:** All negative auth/IDOR/CSRF/rate-limit/webhook-signature tests pass; zero raw 500 stack traces or PII in logs.

#### F40. Database backup, restore and retention
- **Status:** `NOT_STARTED`
- **User-visible outcome:** Automated daily encrypted PostgreSQL backups store off-server, alert on failure, and pass periodic isolated restore drills.
- **Current verified evidence:** **[MISSING WORK]** `infra/scripts/backup_postgres.sh` is **0 B**; no off-server storage provider, cron/systemd timer, encryption script, or restore test documentation exists.
- **Frontend files:** None.
- **Backend files:** None (`infra/`).
- **Database tables:** All PostgreSQL tables (21 tables in `0001`–`0005`).
- **APIs:** None.
- **External services:** **[UNRESOLVED DECISION]** Off-server backup storage provider (e.g., R2/S3-compatible) unselected.
- **Tests:** None (no restore rehearsal recorded).
- **Owner & Reviewer:** Owner: Satwik / Ops. Reviewer: Satwik.
- **Dependencies:** `F41`, **[UNRESOLVED DECISION]** RPO/RTO targets, backup bucket/credentials, retention policy.
- **Non-blocking workaround:** None for production (local test DB only).
- **Remaining implementation:** Implement encrypted `pg_dump` + off-server upload in `infra/scripts/backup_postgres.sh`, add failure alerting (`F34`), and record an isolated restore verification.
- **Acceptance criteria:** Automated daily backup succeeds and isolated restore drill restores usable schema + data.

#### F41. Hosting, domain, DNS, TLS and deployment
- **Status:** `NOT_STARTED`
- **User-visible outcome:** Frontend, FastAPI backend, and PostgreSQL run reliably in production over HTTPS on an approved domain for ~2,000 concurrent users.
- **Current verified evidence:** **[MISSING WORK]** `infra/README.md`, `infra/scripts/deploy.sh`, and `infra/scripts/backup_postgres.sh` are **0 B**; `infra/nginx/`, `infra/systemd/`, `Dockerfile`, and `docker-compose.yml` do not exist. `backend/pyproject.toml` lacks `uvicorn`/`gunicorn`; `GET /health` (`endpoints/health.py:10-13`) returns static `{"status": "ok", "mode": "api"}` without calling `check_database_readiness()`. **[ASSUMPTION]** Target 2,000 concurrent users has zero pooling/PgBouncer sizing, caching, or load testing (`sync` pool `5 + 10 = 15` conns/worker).
- **Frontend files:** `frontend/vite.config.ts`, `frontend/package.json`
- **Backend files:** `backend/pyproject.toml`, `backend/app/api/v1/endpoints/health.py`, `backend/app/db/session.py`, `infra/**` (`0 B`)
- **Database tables:** All.
- **APIs:** `GET /health` (needs readiness check or `/ready`).
- **External services:** **[UNRESOLVED DECISION]** Cloudflare Pages (FE), Host IT Smart VPS SM 2 (BE/DB shortlisted, unpurchased), Cloudflare DNS, Let's Encrypt TLS, Cloudflare R2 (media/video).
- **Tests:** None (no deployment smoke or `k6`/`Locust` load test).
- **Owner & Reviewer:** Owner: Satwik / Ops. Reviewer: Satwik.
- **Dependencies:** `F34`, `F38`, `F39`, `F40`, **[UNRESOLVED DECISION]** Domain, VPS purchase, CDN/R2 topology, cookie same-site vs cross-site domain setup.
- **Non-blocking workaround:** Local dev runs via `vite` + `uvicorn` (if installed manually).
- **Remaining implementation:** Confirm hosting/domain, add `uvicorn`/`gunicorn` to `pyproject.toml`, wire DB readiness into `/health`, write `infra/nginx/`, `infra/systemd/`, `infra/scripts/deploy.sh`, configure PgBouncer/workers, offload 92.71 MB videos, and execute 2,000-user load test.
- **Acceptance criteria:** Live HTTPS domain serves frontend + API; controlled single-run `alembic upgrade head`; `/health` verifies DB; load test meets p95 <=500 ms reads / <=1,000 ms writes, <1% error rate.

#### F42. CI, tests, release and client acceptance
- **Status:** `PARTIAL`
- **User-visible outcome:** Automated CI validates every PR across backend, frontend, API contracts, security, and end-to-end flows before release.
- **Current verified evidence:** **[CONFIRMED FACT]** (`GATE_RESULT.md`):
  - Backend CI Run `#28` (`f494948`, PR `#23`) passed (`postgres:16-alpine`, `ruff check app tests migrations`, `python -m alembic heads`, `python -W error::SyntaxWarning -m pytest -v`).
  - Frontend CI Run `#28` (`0e83bec`, PR `#15`) passed (`npm ci`, `npm run build`).
  - Local `pytest` passed **119/119** (`19` unit, `3` contract, `6` db foundation, `10` mocked HTTP integration, `62` live PG persistence, `14` live PG concurrency repeated cleanly, `5` migrations).
  - Local `npx tsc --noEmit` and `npm run build` passed (`0` errors, `2632 modules`).
  However, **[MISSING WORK]** / Gaps:
  - Backend has 4 empty **0 B** test files (`tests/conftest.py`, `tests/integration/test_payment_webhooks.py`, `tests/unit/test_inventory_rules.py`, `tests/unit/test_pricing.py`), zero live-DB E2E HTTP integration tests (all 4 `tests/integration/test_*_api.py` monkeypatch services/repos), and no `mypy` configured;
  - Frontend has **zero** unit tests, **zero** E2E tests (Playwright/Cypress), **zero** ESLint/Prettier `lint` script, and **zero** automated a11y (`axe`) tests;
  - No SAST/dependency scan (`bandit`, `pip-audit`, `npm audit`) or load test (`k6`/`Locust`) in CI;
  - GitHub `main` branch has `protected: false` (no required status checks enforced).
- **Frontend files:** `.github/workflows/frontend-ci.yml`, `frontend/package.json`
- **Backend files:** `.github/workflows/backend-ci.yml`, `backend/tests/**`, `backend/pyproject.toml`
- **Database tables:** Isolated `TEST_DATABASE_URL` test DB.
- **APIs:** Contract fixtures (`tests/contract/test_api_fixtures.py` tests `/health` & error envelopes only).
- **External services:** GitHub Actions (free tier).
- **Tests:** 119 executed BE tests (10 mocked HTTP, 81 live-DB persistence/concurrency/migration, 28 unit/contract/db) + 4 `0 B` BE files; 0 FE tests.
- **Owner & Reviewer:** Owner: Satwik (BE) / Santosh (FE). Reviewer: Satwik.
- **Dependencies:** All launch-scoped features.
- **Non-blocking workaround:** Existing Backend CI & Frontend CI run cleanly on PRs touching `backend/**` or `frontend/**`.
- **Remaining implementation:** **[PROPOSAL]** Add live-DB E2E FastAPI HTTP integration tests (`S-P7`), populate `test_inventory_rules.py`, add Vitest + Playwright smoke + ESLint to `frontend/` and `frontend-ci.yml`, add `pip-audit`/`npm audit`, enable GitHub branch protection on `main`, and execute staging UAT checklist.
- **Acceptance criteria:** Live-DB E2E API tests + FE unit/E2E/lint pass in CI; branch protection blocks unreviewed/failing merges; UAT sign-off recorded.

---

## Reconciliation Against Prior Docs & Playbooks

### 1. `docs/FEATURE_STATUS_MATRIX.md` (Stale `cd684d0` Baseline)
**[PREVIOUS REPORT]** `FEATURE_STATUS_MATRIX.md` was written against commit `cd684d054410743e10a78ce6372ffcb32cad79ab` (before PRs `#11`–`#24`) and is now **severely stale** across 25+ features:
- **Under-reported Backend APIs (`S-P1`–`S-P5`):** Claimed `app/main.py`, all 19 endpoints, and all 16 schemas were `0 B` (`0%` HTTP API). **[CONFIRMED FACT]** PRs `#19`–`#23` landed FastAPI core, 34 mounted route handlers across 33 endpoint definitions, 10 non-zero schema files, `core/security.py`, `api/dependencies.py`, and 119 passing pytest tests.
- **Under-reported Frontend Integrations (`F-P1`–`F-P4`):** Claimed `/login` and `/register` didn't exist and `authApi`, `ordersApi`, `adminApi`, `addressesApi` were completely unused. **[CONFIRMED FACT]** PRs `#12`–`#18` added `/login`, `/register`, `credentials: 'include'`, `addresses.ts`, `engagement.ts`, and wired API branches across `ProfilePage`, `CartPage`, `CartDrawer`, `CheckoutPage`, `OrdersPage`, `OrderDetailPage`, `OrderSuccessPage`, and `Admin*Page`s.
- **Missed `CONTRADICTED` Features (`F06`, `F29`, `F30`, `F37`):** Marked `F06`, `F29`, `F30` as `DEFERRED` and `F37` as `NOT STARTED`. Current code calls non-existent backend routes (`engagementApi` -> 404), hardcodes a fake review (`ProductDetailPage.tsx`), and leaves `AdminWalletPage`/`AdminReferralsPage` unconditionally on demo state.
- **Missed Live Regressions:** Did not catch `F19` `ProductForm.tsx` sending demo string category IDs & `blob:` URLs, `AdminProductEditPage` hiding drafts via public endpoint, `CheckoutPage` rotating `idempotencyKey` on error, `CategoryPage` loading-race flash, or the 5 admin Rules of Hooks violations.
- **Outdated Status Labels:** Marked `F07`, `F18` as `BLOCKED` (now `PARTIAL` with cookie auth implemented), `F21`, `F22`, `F36`, `F39` as `NOT STARTED` (now `PARTIAL` with implemented routes/handlers), and `F24` as `NOT STARTED` (still `NOT_STARTED`).

### 2. `docs/FEATURE_OWNERSHIP_AND_PARALLEL_IMPLEMENTATION_PLAN.md` & `docs/creative_development_phases.md`
- **[MISSING WORK]** Both `docs/FEATURE_OWNERSHIP_AND_PARALLEL_IMPLEMENTATION_PLAN.md` and `docs/creative_development_phases.md` are **MISSING from `D:\annapurna\docs\`** (verified by directory listing). Ownership and phase planning must reconcile `satwik_rules.md`, `santosh_rules.md`, `satwik_prompts.md`, and `santosh_prompts.md` directly (see `docs/PARALLEL_WORK_READINESS.md`).

### 3. `docs/satwik_rules.md` & `docs/santosh_rules.md`
- **[PREVIOUS REPORT]** Legacy governance rules assigned `backend/app/api/v1/endpoints/**` and `backend/app/schemas/**` to Santosh (or shared coordination) and barred Satwik from touching `endpoints/` and `schemas/` without reassignment.
- **[CONFIRMED FACT]** In actual execution (PRs `#19`–`#23` and playbooks `satwik_prompts.md` / `santosh_prompts.md`), Satwik owns **100% of `backend/**`** and Santosh owns **100% of `frontend/**`**. Continuing to follow the legacy split in `satwik_rules.md` §2 would conflict with the active zero-conflict lane model.

### 4. `docs/satwik_prompts.md` (PR `#24`, `a02a522`)
- **[PREVIOUS REPORT]** `satwik_prompts.md` states on lines 15–20 that `S-P1` (`feat/fastapi-core`), `S-P2` (`feat/catalogue-api`), `S-P3` (`feat/identity-api`), `S-P4` (`feat/cart-orders-api`), and `S-P5` (`feat/admin-api`) are *"Pushed on PR Branches (Ready to Review & Merge in Order)"* and tells Satwik to merge them first.
- **[CONFIRMED FACT]** All 5 PRs are **already merged into `main`** (`#19` `260587b`, `#20` `e4e449b`, `#21` `b5daf13`, `#22` `9760e78`, `#23` `f494948`).
- **[PREVIOUS REPORT]** `satwik_prompts.md` line 175 also lists `F24` (Audit log and internal admin notifications) as part of `S-P5`.
- **[CONFIRMED FACT]** `F24` is still `NOT_STARTED` (`models/audit_event.py` and `models/notification.py` are `0 B`, and no audit/notification endpoints exist).

### 5. `docs/santosh_prompts.md`
- **[PREVIOUS REPORT]** `santosh_prompts.md` presents `F-P1` through `F-P5` as sequential future prompts and lists `F24` under `F-P4`.
- **[CONFIRMED FACT]** PRs `#12`–`#18` already landed the bulk of `F-P1`–`F-P4` (`LoginPage`, `RegisterPage`, `addresses.ts`, `engagement.ts`, API branches in `ProfilePage`, `CartPage`, `CartDrawer`, `CheckoutPage`, `OrdersPage`, `OrderDetailPage`, `OrderSuccessPage`, `Admin*Page`s), leaving behind concrete regressions (`ProductForm.tsx` UUID/blob bugs, `CheckoutPage` idempotency bug, 5 Rules of Hooks crashes, `AdminTopbar` logout, `CategoryPage` loading race, `AppStoreContext` leaks) plus `F-P5` (`F06`, `F28`–`F33`, `F35`, `F37`, `F42`) and `F24`.
