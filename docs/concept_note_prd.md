# Annapurna Farm Fresh & Organics — Concept Note and Product Requirements Document

**Document purpose:** Define the overall product concept, purpose, experience, brand feeling and product boundaries for Annapurna Farm Fresh & Organics. This is the north-star brief for product, design and engineering. Feature-by-feature API/file contracts belong in `backend_frontend_coordination_guide.md` and `features_implementation.md`.

**Repository basis:** `Satwik0212/affo`, `main` commit `ef10e7413dc4e2181ff667268873277c8340f369`, inspected 5 December 2026. The frontend design and assets are present; backend and docs files are currently placeholders in the inspected GitHub tree.  
**Audience:** Project owner, client, Santosh, Satwik, designers, developers and AI coding tools.  
**Status:** Product concept and feature direction; some commercial, legal, operational and provider decisions are still open. This document does not claim those decisions are complete.

---

## 1. Executive concept

Annapurna Farm Fresh & Organics is a web-first grocery shopping experience for people who want to choose fresh food and household groceries with greater confidence and convenience. The product brings a curated catalogue, a clear shopping journey, delivery availability and order management together in one approachable storefront. Behind the customer experience, an owner-operated admin system manages products, inventory, orders, delivery operations and business activity.

The product should feel like a thoughtful fresh-food brand expressed through a dependable modern ecommerce service. It should combine:

- **The warmth of a food and farm brand:** natural imagery, human language, fresh seasonal cues and an inviting visual rhythm.
- **The clarity of a useful shopping tool:** understandable pack sizes, prices, availability, delivery choices, totals and order status.
- **The confidence of a reliable service:** accurate data, secure account handling, transparent failures and consistent order follow-through.

“Farm fresh” and “organics” describe the brand direction, but they must not be used to make unverified certification, sourcing, health, pesticide, testing, packaging or delivery-time claims. The current frontend’s claim configuration explicitly marks its claims unapproved and the business profile includes demo placeholders. Production copy must use facts supplied and approved by the project owner/client.

---

## 2. Why the product is being made

The project is intended to give Annapurna a direct online channel where customers can discover and order its grocery products, while the business can operate catalogue, stock, orders and delivery through a single owner-facing system.

The product addresses two connected needs:

1. **Customer need:** Find appropriate grocery products, understand the pack and price, confirm that delivery is available for the address, place an order and know what happens next.
2. **Business need:** Keep product information, prices, availability, customer orders and fulfillment operations organized in one system instead of relying on disconnected manual records and a demo-only storefront.

The software is not intended to prove the quality or provenance of a product by design alone. Trust comes from accurate product information, approved claims, consistent fulfillment and honest communication.

---

## 3. Product vision

**Vision:** Make ordering Annapurna groceries feel as considered and dependable as choosing them in person: easy to browse, clear to understand, convenient to order and trustworthy to follow through.

### Product promise

The site should help a customer answer these questions without confusion:

1. What is this product?
2. What exact pack or quantity am I buying?
3. What is its current price and availability?
4. Can Annapurna deliver to my address, and what delivery options are actually available?
5. What will my order cost, and what payment choices are available?
6. Has my order been accepted, and what is its current status?

The owner should be able to answer:

1. Which products are active, correctly described and available?
2. What stock changes have occurred and why?
3. Which orders require attention, and what valid action can be taken?
4. Which delivery person/assignment is responsible where delivery assignment is enabled?
5. Which customer, financial or operational actions need an audit trail?

---

## 4. What the project is building

The intended product consists of four connected parts:

### 4.1 Customer storefront

A responsive web application for browsing products, searching/filtering the catalogue, selecting product packs, managing a cart, checking delivery serviceability, submitting orders, tracking status and accessing account-related features.

### 4.2 Owner administration

A protected dashboard for the business owner to manage products, catalogue visibility, inventory, orders, customers, delivery operations, approved promotions, wallet/referral programs and reports. Administrative controls must be protected by the backend, not only hidden in the frontend.

### 4.3 Backend application

A Python/FastAPI application that owns account access, product and order APIs, business rules, authorization, calculations, external-service adapters and operational endpoints. It is one modular backend to start; individual domains are kept separate in code without premature microservices.

### 4.4 Persistent business database

PostgreSQL stores durable customer, catalogue, inventory, cart/order, payment, delivery and operational records as features are implemented. The browser must never connect directly to PostgreSQL. The server is authoritative for prices, availability, identity, stock, order status and payment state.

### 4.5 Current code reality

The existing frontend is a valuable design and interaction baseline. It currently uses demo/local browser state. The new GitHub repository contains frontend source/assets and backend structure placeholders; the inspected backend source files are empty. Therefore, a visible screen or a declared TypeScript adapter must not be described as an operational live feature until it is connected to a real endpoint and persistent data.

---

## 5. Intended audience and users

The final customer segments and marketing geography should be confirmed with the client. The product concept currently supports these user needs without inventing demographic claims:

### 5.1 Grocery customer

A person or household looking for produce, pantry items, beverages, ready-to-eat items or other products listed by Annapurna. They need clear product/pack information, reliable availability, a usable checkout and accurate order status.

### 5.2 Returning customer

A customer who has previously ordered and wants account access, saved addresses, a persistent cross-device cart, order history, wallet/referral information if approved, and a straightforward repeat shopping journey.

### 5.3 Business owner / administrator

The owner is the primary operational user. They need to manage catalogue and product details, stock, orders, customers, delivery operations, promotions, wallet/referral programs and reports through protected admin tools.

### 5.4 Delivery personnel

The supplied project summary describes owner-managed delivery personnel and assignment, but no delivery-person login, separate application or live driver tracking. Delivery personnel are operational records/assignees unless a later approved decision expands that scope.

---

## 6. Product principles

These principles govern design and implementation decisions:

### 6.1 Preserve the design investment

The existing frontend has been worked on extensively. Backend implementation should fit the current layout, page hierarchy and interaction patterns. Do not redesign or replace the storefront as a side effect of connecting APIs.

### 6.2 Make the shopping decision clear

Show exact product identity, unit/pack, price, availability and purchase action together. Avoid ambiguity between product and variant, displayed price and final total, or unavailable and temporarily failed data.

### 6.3 Use warmth without sacrificing clarity

The brand can feel natural, human and editorial while forms, prices, delivery details and errors remain direct and precise.

### 6.4 Earn trust with verifiable information

Use only approved product and business claims. Mark missing or uncertain information honestly. Do not fill empty states with invented farms, certifications, customer counts, service areas, metrics or guarantees.

### 6.5 Be honest about fulfillment

Delivery dates, slots, PIN coverage, fees and order status must reflect backend facts. Do not promise availability based solely on frontend demo data.

### 6.6 Protect customer and business data

Customers may access only their own accounts, addresses and orders. Owner operations require server authorization. Payment, password, OTP, location and personal data must be minimized and protected.

### 6.7 Keep financial and inventory truth on the server

The frontend can display price/quote information, but server code recalculates totals and validates stock/payment/order transitions. Browser redirects never prove a payment is complete.

### 6.8 Keep the operating model manageable

Use a modular monolith and a single shared repository initially. Add external services only where they support an approved feature and the owner accepts the onboarding, operational and cost implications.

### 6.9 Build in complete vertical slices

Each delivered slice connects customer/admin UI, API contract, backend behavior and persistent data. Santosh can work against shared fixtures while Satwik builds persistence so work hours do not create unnecessary blocking.

---

## 7. Overall experience and brand feeling

### 7.1 Desired emotional response

The experience should feel:

- **Fresh:** products and imagery feel close to food, harvest and everyday cooking.
- **Grounded:** clear and credible rather than exaggerated or luxury for its own sake.
- **Warm:** approachable language, useful service, and visual softness.
- **Premium but practical:** carefully composed, quick to use, suitable for regular grocery shopping.
- **Dependable:** prices, stock, delivery and order states behave consistently.
- **Calm:** the interface guides the customer without overwhelming them with banners, popups or unsupported claims.

### 7.2 Existing visual direction observed in frontend code

The existing design establishes a useful visual baseline:

- Deep and forest greens with leaf/lime accents.
- Warm cream and mint surfaces, white product cards and dark readable ink.
- A restrained red accent and marigold highlight.
- Fraunces serif headings paired with DM Sans body text; Devanagari-capable font stack is configured.
- Soft card corners, subtle green shadows, editorial spacing and natural imagery.
- Motion/animated marquee elements exist, with a reduced-motion rule in global CSS.

These are implementation observations from `frontend/tailwind.config.js` and `frontend/src/index.css`, not a request to add new visual effects. Preserve the established theme and ensure accessible contrast, readable product prices and mobile touch targets.

### 7.3 Content and voice

Use plain, warm, useful language. Product descriptions should explain the product and pack without unsupported health outcomes. Keep Hindi/English content intentional and proofread; language availability should be consistent across interface, emails/messages and legal copy before claiming full bilingual support.

Do not use fabricated testimonials, customer metrics, farm names, laboratory claims, FSSAI/certification numbers, delivery rates or placeholder contact details in production. The current `business.ts` marks its business contacts/metrics as demo placeholders. `brandClaims.ts` marks all listed claims unapproved.

---

## 8. Core customer journey

The experience should support this end-to-end path:

1. **Arrive:** Customer sees Annapurna identity, clear navigation and an understandable way to begin shopping.
2. **Discover:** Customer browses home sections, categories, search and filters.
3. **Evaluate:** Customer opens a product, reviews description, pack, price, images, availability and any approved rating/review information.
4. **Select:** Customer chooses a sellable pack/variant and adds it to the cart.
5. **Review:** Customer can change quantities/remove items and see provisional cart amounts.
6. **Identify:** Customer signs in/registers according to the approved identity flow. OTP recovery is in intended scope; provider and specifics remain to be finalized.
7. **Deliver:** Customer chooses/saves address, enters PIN, checks serviceability and selects a valid slot if offered.
8. **Quote:** Server recalculates item price, discount, delivery, tax and wallet application; customer sees payable amount/issues.
9. **Pay/place:** Customer chooses an allowed method (UPI/card/netbanking or COD as intended); server creates one durable order. Payment is verified separately.
10. **Follow:** Customer sees confirmation, receipt/order details, status and cancellation option while allowed.
11. **Return:** Customer reviews order history, profile, wallet/referrals and notifications where each feature is approved and live.

Each journey step must have loading, empty, validation, unavailable, unauthorized, conflict and recoverable-error handling where applicable. A live-mode failure must not silently use demo state or display false order success.

---

## 9. Core owner journey

1. **Sign in securely:** Owner accesses admin using approved secure session policy; no public admin registration.
2. **Maintain catalogue:** Create/edit/duplicate products, manage categories, pack/variant data, images and active state.
3. **Maintain stock:** See availability and low-stock state, make a reasoned stock adjustment, review stock movement history.
4. **Operate orders:** Search/review orders, transition status only through allowed states, process cancellation/refund policy and see audit history.
5. **Manage fulfillment:** Maintain delivery zones/slots and delivery personnel/assignments if those policies are enabled.
6. **Support customers:** View only necessary customer information, manage approved wallet/referral/coupon operations and contact customer through approved manual/automated channels.
7. **Understand operations:** Review correctly defined order/revenue metrics and export permitted business data.

All owner actions are authorized server-side. High-risk changes are auditable. Dashboard metrics must have defined formula/timezone and never use demo placeholders as production values.

---

## 10. Overall scope

The detailed implementation catalog is maintained in `features_implementation.md`. This concept PRD groups the intended scope into product domains.

### 10.1 Customer commerce

- Storefront/home, navigation, categories/subcategories, catalogue, search/filter/sort.
- Product details, fixed pack sizes/variants, multiple images and YouTube embeds.
- Ratings/reviews.
- Account registration/login, phone OTP recovery, profile and deletion requests.
- Multiple addresses, PIN serviceability, preferred delivery slots, optional GPS.
- Persistent cross-device cart, coupons/manual discounts, checkout and quotes.
- Online payments and COD, confirmation/receipts, order history/status, cancellation.
- Wallet, partial wallet payments, referrals, website notifications, invoices.

### 10.2 Owner operations

- Owner-only admin access, single-device behavior and strong password authentication.
- Dashboard revenue/order statistics.
- Product create/edit/duplicate/bulk edit.
- Inventory adjustment/history/low-stock/availability.
- Orders/customers/wallet/referrals/coupons/delivery operations.
- Automatic/manual delivery assignment, admin notifications and activity audit log.
- CSV/Excel exports, daily/weekly/monthly reports.

### 10.3 Integrations and operations

- Payment gateway candidate: Cashfree; selection and onboarding not verified.
- OTP provider: not selected.
- WhatsApp manual click-to-chat is intended; automated sending is not confirmed.
- Browser GPS and Google Maps directions links are intended; Maps API use/billing is not established.
- Cloudflare Pages, Cloudflare DNS, R2, Host IT Smart SM 2 VPS, Ubuntu, Nginx and Let's Encrypt appear in the supplied project summary as proposed/shortlisted architecture items; purchase and production configuration are not verified.
- External automated off-server backups and downtime alerts are intended operational requirements; provider and recovery objectives remain open.

---

## 11. Product boundaries and non-goals

Unless separately approved, do not treat these as in-scope requirements:

- Native iOS/Android app.
- Marketplace or multi-seller catalog.
- Multiple fulfillment warehouses; current plan describes one centralized warehouse.
- Delivery-person login, dedicated driver app or live driver tracking; current summary explicitly excludes them.
- Automated WhatsApp Business messaging; current intended behavior is owner-initiated click-to-chat unless changed.
- ERP/accounting integration or automatic supplier procurement.
- Microservices or independent service deployments.
- Content management system for homepage copy.
- Unverified organic, health, pesticide, laboratory, packaging, sourcing or freshness guarantees.
- Automatic customer behavior tracking/marketing without consent and approved policy.
- Production data seeded from demo fixtures.

---

## 12. Business and service model assumptions

These are product context from the supplied summary, not all final operational details:

- Web-first direct-to-consumer grocery service.
- One centralized warehouse/fulfillment operation.
- Multiple PIN-code service areas.
- Owner-operated admin account.
- Delivery personnel are managed by the owner.
- Preferred delivery slots are part of intended shopping experience.
- Customers may use online payment or COD as allowed by final operational policy.

The project still needs owner/client confirmation for actual service PINs, slot capacity/cutoffs, delivery pricing, minimum order, free-delivery threshold, returns/refunds, taxes and the operational team responsible for daily order handling.

---

## 13. Trust, safety and compliance requirements

Trust is part of the product concept, not a marketing decoration.

### 13.1 Claims and business identity

- Validate legal entity, registered address, customer helpline, FSSAI/license details and active contact channels before production.
- Use only documented product claims approved by the client and supported by evidence.
- Keep placeholder metrics, testimonials, farm partner names and demo contacts out of production.
- Keep price, pack, availability, delivery fee, refund and cancellation copy aligned with implemented behavior.

### 13.2 Customer data

- Collect only data needed for account, delivery and service.
- Protect addresses, phone numbers and optional GPS coordinates.
- Ensure customer access is owner-scoped; admin access is restricted and audited.
- Define retention/deletion behavior before launch; historical order/financial records may need retention while personal profile data is treated according to policy.

### 13.3 Money and orders

- Backend recalculates quote and order total.
- Use exact decimal/integer money representation; do not use floating-point calculations.
- Persist order-time item and address snapshots.
- Payment redirect is not proof of payment; use verified gateway events.
- Inventory updates and refunds must be idempotent and auditable.

---

## 14. Experience quality requirements

### 14.1 Usability

- Preserve clear browse-to-cart-to-checkout progression.
- Keep product pack/price visible before adding to cart.
- Provide obvious feedback for add/update/remove actions.
- Use useful loading, empty, unavailable, validation, conflict and error states.
- Ensure product images have fallbacks and meaningful alt text.
- Make forms understandable on small screens and with keyboard navigation.

### 14.2 Accessibility and motion

- Maintain readable contrast for text, prices, badges and action buttons.
- Keep focus visible and order logical.
- Provide labels and error associations for form fields.
- Honor reduced-motion preferences; existing CSS already disables marquee animation for reduced-motion users.
- Do not make critical information available only through color, hover or animation.

### 14.3 Performance and reliability

- Optimize large image/video assets and avoid loading unnecessary video on mobile.
- Use route-level loading and skeletons without blocking essential shopping actions.
- API failure must not corrupt or falsely confirm cart/order state.
- Backend provider timeouts must have explicit pending/reconciliation behavior.
- Monitor database/API readiness; a health response must not expose credentials.

### 14.4 Language and localization

- Hindi name/tagline fields exist in business config; actual localized experience and approved translations need confirmation.
- Keep price/date/time formatting consistent with the operating locale and selected currency.
- Never translate legal or food-safety claims without review.

---

## 15. Success measures

The product owner/client should choose target values. Until targets are approved, these are measurement categories, not promises:

### Customer outcome measures

- Product discovery success: search/category result interaction and product-detail progression.
- Shopping completion: cart-to-quote and quote-to-order completion rates.
- Checkout reliability: order submission success, duplicate order rate and payment reconciliation rate.
- Fulfillment clarity: customer support contacts caused by unclear serviceability, delivery slot or order status.
- Customer trust: complaint/return reasons, product-information accuracy and verified claim issues.

### Business operation measures

- Catalogue completeness and update turnaround.
- Inventory adjustment accuracy and stockout/oversell events.
- Order processing and assignment turnaround.
- Cancellation/refund reconciliation time.
- Admin action audit coverage.
- Backup success and restore test success.

### Technical health measures

- Frontend availability and page performance.
- API availability and error rates.
- Database availability, query latency and connection saturation.
- Payment webhook processing/deduplication lag where online payments are enabled.
- Backup freshness, recovery point and recovery time against agreed targets.

Do not insert invented percentages, household counts, delivery rates or acreage into dashboards or marketing as targets or achieved results.

---

## 16. Product decision register

Record answer, approver and date in the project decision log before dependent behavior is finalized.

1. Which exact products and service locations are in the launch catalogue?
2. What does “organic” mean for this business, and which claims/certificates can be shown per product?
3. Which product attributes are mandatory; how are variants, units and pack sizes represented?
4. Which currency, tax/GST rules and invoice wording apply?
5. What is the exact PIN-code list, delivery fee, minimum order, free-delivery threshold, cutoff and slot capacity?
6. Which login method is required? Is OTP strictly for account recovery? What session and single-device behavior is expected?
7. Is guest checkout allowed? How should anonymous cart merge with account cart?
8. When is stock deducted/reserved, and what happens on cancellation, payment failure, expiry, return or damage?
9. What are order/payment/refund states and the exact cancellation cutoff?
10. Is Cashfree selected? Which payment methods, merchant account, sandbox/prod onboarding and refund policy apply?
11. Which OTP/SMS provider is selected and what is its cost/registration timeline?
12. Is WhatsApp only manual click-to-chat, or is automated messaging required? What consent/templates/provider apply?
13. Are customer GPS coordinates stored? For how long, at what precision and for which authorized roles?
14. What are wallet/referral/coupon eligibility, amounts, expiry, stacking and refund rules?
15. Which hosting/domain/media/backup/monitoring providers are approved and what are actual renewal/usage costs?
16. What are the legal/privacy/retention requirements and who operates daily support/order fulfillment?

---

## 17. How this PRD guides implementation

1. Read this document for the product purpose and experience principles.
2. Read `features_implementation.md` for feature-specific behavior, code locations, APIs, services and logic.
3. Read `backend_frontend_coordination_guide.md` for exact current frontend route/payload/DTO compatibility.
4. For a feature, record unresolved decisions, create a fixture, and assign independent UI/API versus persistence work.
5. Implement only agreed behavior; do not convert a candidate vendor, demo value, placeholder or proposed flow into a product decision.
6. Update status and feature contracts in the same feature PR when code or an approved decision changes.

### Antigravity instruction

When given an implementation task, Antigravity must preserve existing frontend design and browser routes, inspect actual source files before claiming functionality, follow the exact API DTOs where defined, use fixtures for new APIs, avoid secrets and Git operations, and report unresolved conflicts instead of guessing.

---

## 18. Documented evidence and caution

This concept note uses the supplied project summary and roadmap plus the current frontend configuration. In particular:

- Visual palette/fonts are observed in `frontend/tailwind.config.js` and `frontend/src/index.css`.
- Business details and compliance fields in `frontend/src/config/business.ts` explicitly include demo placeholders.
- `frontend/src/config/brandClaims.ts` marks the listed claims as unapproved pending client confirmation.
- Home sections and customer stories in `frontend/src/pages/store/HomePage.tsx` include demo/placeholder content and must not be assumed to be verified production testimonials or partner facts.
- Repository structure, API adapters and routes are described in the coordination guide and feature implementation catalogue; this PRD intentionally focuses on product purpose and experience rather than restating every payload.

**Core principle:** Annapurna should feel fresh and distinctive because its real products, service and operations support that promise—not because the site states claims that have not been verified.
