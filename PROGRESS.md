# ApnaSlot — Implementation Progress

Tracks phase-by-phase build status. Specs live in [`specs/`](specs/README.md); the shared data
model / mechanisms are in [`specs/00-architecture.md`](specs/00-architecture.md).

**Legend:** ⬜ not started · 🔄 in progress · ✅ done · ⏸ blocked

## Status at a glance

| Phase | Slice | Status |
|---|---|---|
| **0** | [Tracer bullet](specs/phase-0-tracer-bullet.md) — end-to-end thread + slot lock | ✅ |
| **1** | [Publisher venue management](specs/phase-1-publisher-venue-management.md) | ✅ |
| **2** | [Public venue page & availability](specs/phase-2-public-venue-availability.md) | ✅ |
| **3** | [Booking, locking & mock payment](specs/phase-3-booking-locking-payment.md) | ✅ |
| **4** | [Notifications, reviews & dashboard](specs/phase-4-notifications-reviews-dashboard.md) — MVP complete | ✅ |
| **5** | [Post-MVP roadmap](specs/phase-5-roadmap-deferred.md) — sequenced into 5.1–5.8 | 🔄 |

### Phase 5 sub-phases (ready for implementation)

| Sub-phase | Slice | Depends on | Status |
|---|---|---|---|
| **5.1** | Marketplace browse & search | MVP | ✅ |
| **5.2** | Customer account area — "My Bookings" | MVP | ✅ |
| **5.3** | Additional notification channels | Phase 4 email trigger | ✅ |
| **5.4** | Real payment gateway | MVP | 🔄 |
| **5.5** | Customer self-cancellation & refunds | 5.4 | 🔄 |
| **5.6** | Platform monetization / commission | 5.4 | 🔄 |
| **5.7** | Per-resource custom schedules | MVP | 🔄 |
| **5.8** | Operational hardening | as needed | ⬜ |

---

## Phase 0 — Tracer bullet ✅

Thinnest thread; validates the spine (slot-lock + server pricing) before widening.

- [x] DocTypes (minimal): Venue (+ Weekly Availability child), Venue Resource, Booking Order, Booking, Payment Transaction
- [x] `slot_key` unique index on Booking
- [x] `engine/pricing.py::compute_price` (base only) · `engine/slots.py::get_slots_for` (weekly template only)
- [x] Public APIs: `get_public_venue`, `get_slots`, `hold_slots`, `confirm_payment`
- [x] Public route `/v/:slug` (single page, first resource + today)
- [x] Tests: slot-gen unit, hold→confirm integration, slots_taken race, agent-browser e2e
- [x] Acceptance: seeded venue books one slot → Confirmed → slot shows unavailable

## Phase 1 — Publisher venue management ✅

- [x] Full Venue + Venue Resource + all child tables (gallery, exceptions, pricing rules); tab/column breaks
- [x] Venue Publisher role (pre-model-sync patch) + `become_publisher` self-service onboarding
- [x] `venue.py`: slug de-dupe, publish/unpublish state machine, seed 7 weekday rows
- [x] `permissions.py` + hooks: `venue_query`, `venue_resource_query`, `has_permission`
- [x] Publisher SPA: `/manage` (My Venues), `/manage/venues/:name` (editor, 6 tabs)
- [x] Tests: slug uniqueness, publish guards, cross-publisher isolation (11 new, 17 total green)
- [x] Acceptance: website user → publisher → create → edit → add resource → publish → public page shows it (agent-browser e2e)

## Phase 2 — Public venue page & availability ✅

- [x] `compute_price` full surcharge rules · `get_slots_for` exceptions + midnight-cross + past-filter
- [x] `get_public_venue` full payload · `get_slots` venue-Published/resource-Active guards
- [x] Public `/v/:slug`: hero, gallery, rules, resource + date pickers, multi-select slot cart
- [x] Tests: pricing math, closed/special-hours, past-slot exclusion, unpublished 404 (13 new, 30 total green)
- [x] Acceptance: weekend-evening price stacking, Closed day msg, Special Hours override, unpublished "not available" (agent-browser e2e)

## Phase 3 — Booking, locking & mock payment ✅

- [x] `booking.py` (validate derives end_time + amount via pricing + slot_key) / `booking_order.py`
      (`recompute_total`, `sync_status` keeps lines in lockstep with the order)
- [x] `hold_slots` multi-slot all-or-nothing (+ `taken` list) · `confirm_payment` (guards) ·
      `create_account_from_order` · `get_order` (confirmation payload)
- [x] `tasks.py::expire_holds` scheduler (cron `* * * * *`) wired in `hooks.py`
- [x] Checkout `/v/:slug/book`, mock gateway + 10-min countdown, confirmation `/v/:slug/confirmed/:order`
- [x] Tests: single + multi happy path, all-or-nothing (no partial order), held-slot lock, duplicate
      reject, expiry frees slots, confirm-after-expiry reject, account linking (7 new, 37 total green)
- [x] Acceptance: multi-slot select → hold → mock pay → Confirmed; both slots lock, third stays free;
      account links `customer` (agent-browser e2e green)

## Phase 4 — Notifications, reviews & dashboard ✅

- [x] Confirmation emails (one per order) via `doc_events` Booking Order `on_update` + `enqueue`,
      guarded to the real → Confirmed transition (best-effort send)
- [x] Venue Review DocType + `create_review` (gated) + `avg_rating`/`review_count`/`reviews` in `get_public_venue`
- [x] `get_publisher_dashboard` + `/manage/dashboard` + `/manage/bookings`; Booking/Booking Order/
      Venue Review permission scoping (`*_query` + `has_*_permission`) + Venue Publisher read perms
- [x] Tests: one-review-per-booking, dashboard scoping, email-on-confirm-only (12 new, 49 total green)
- [x] Acceptance: venue page shows avg/reviews; confirmation review form posts once; dashboard +
      bookings scoped to the logged-in publisher (agent-browser e2e green) → **MVP complete**

---

## Log

_Newest first. One line per meaningful step (spec committed, phase started/shipped, decisions)._

- **2026-07-10** — Phase 5.7 started (thinnest slice) — **per-resource weekly-hours override**.
  Venue Resource gains an `override_schedule` (Check, default 0 → inherit) + its own
  `weekly_availability` table (reuses the `Venue Weekly Availability` child), revealed only when
  the override is on. `VenueResource.validate` seeds 7 inheriting weekday rows the first time the
  override is switched on (mirrors the venue seed), so an operator gets an editable starting point.
  `engine/slots.get_slots_for` now loads the resource doc and picks the schedule source —
  `resource_doc if resource_doc.override_schedule else venue` — threading it through `_hours_for`
  /`_weekday_row`; **exceptions and pricing stay venue-level for this slice** (only the weekly
  window overrides). Backward-compatible: with the default off every resource inherits the venue,
  so existing venues are byte-for-byte unchanged. 3 new tests in `test_slots.py` (inherits by
  default, override uses its own hours, sibling resources resolve independently) — full app
  **82/82** green. **Deferred to the next widening:** per-resource exceptions + pricing override,
  and the publisher-SPA resource-editor "Override venue schedule" toggle (the field is
  Desk-editable today; the Vue resource editor still edits venue-level only).
- **2026-07-09** — Phase 5.6 started (thinnest slice) — **commission split on confirmed payment**.
  New `ApnaSlot Settings` single holds a `commission_rate` (Percent, default 0 → publisher keeps
  everything, i.e. MVP behaviour until an operator opts in). `engine/commission.py::split(amount,
  rate=None)` returns `(platform_fee, publisher_net)` — fee rounded to currency minor units, net is
  always `gross − fee` (no rounding drift). Payment Transaction gains read-only `platform_fee` /
  `publisher_net` fields; `PaymentTransaction.apply_commission()` records the split. `confirm_payment`
  calls it right before saving the Success payment, so every confirmed booking persists its fee/net.
  Gateway-agnostic (splits `pay.amount`), so the mock confirm thread carries it today — no dependency
  on the live 5.4 cutover for the math. 4 new tests in `test_commission.py` (split takes the rate,
  net == gross − fee, zero rate → full publisher credit, confirm persists the split) — full app
  **79/79** green. **Deferred to the next widening:** the per-venue rate override, the publisher-net
  **payout ledger** DocType, and surfacing gross/fee/net on the publisher dashboard.
- **2026-07-09** — Phase 5.5 started (thinnest slice) — **customer self-cancellation (no refund)**.
  `api/customer.py::cancel_booking(order)` (auth-gated, owner-scoped via the Booking Order
  `customer` link — same scope as `get_my_bookings`) drives an upcoming Confirmed order through
  `BookingOrder.sync_status("Cancelled")`, so every line's `slot_key` is rewritten to the inactive
  form and the slots free immediately (re-bookable). Guards reject a non-owner (`PermissionError`),
  a guest, a non-Confirmed order, and an already-started booking. The Held→Confirmed notification
  guard means the Cancelled re-save fires no email/SMS. Frontend: `MyBookings.vue` upcoming cards
  gain an inline **Cancel booking** action ("Cancel this booking? The slot will be released." →
  Keep / Yes, cancel), reloading the list on success; `customer.js` adds `cancelBooking`. 4 new
  tests in `test_customer_api.py` (cancel marks Cancelled + frees the slot, non-owner rejected,
  guest rejected, past booking rejected) — full app **75/75** green. **Deferred to the next
  widening** (needs the live 5.4 gateway): the refund path (Venue cancellation-policy fields,
  Booking `cancelled_on`/`refund_status`, gateway refund + policy math), the cancellation
  notification, and the policy-outcome preview before confirming.
- **2026-07-08** — Phase 5.4 widened (thinnest slice) — **gateway create-order seam** (symmetric
  to the verify seam; closes the prior review's NIT #2). `_create_payment` now allocates a
  `gateway_order_id` at hold time via `gateway_for(payment).create_order(payment)`:
  `MockGateway.create_order` returns `MOCK-ORDER-<name>` (the live hold→confirm thread now carries a
  real order id); `RazorpayGateway.create_order` calls the standard Razorpay Orders API
  (`razorpay.Client(auth=(key_id, key_secret)).order.create({amount_paise, currency, receipt})`) and
  stores the returned `order.id`. Because `gateway_order_id` is now always set, flipping the default
  to Razorpay later signs over `<real_order_id>|<payment_id>` instead of `None|…` (NIT #2 gone).
  `razorpay_key_id` joins `razorpay_key_secret` in site config; the `razorpay` client is imported
  lazily so the Mock-default path takes no dependency. 3 new tests in `test_payment_gateway.py` (mock
  order id set at hold, Razorpay `create_order` binds amount-in-paise + receipt via a mocked client,
  unconfigured → rejected) — full app **71/71** green. **Still deferred** (need real keys / sandbox):
  flipping the default gateway to Razorpay, the Checkout SDK launch on the frontend, and the sandbox
  agent-browser e2e.
- **2026-07-08** — Phase 5.4 started (thinnest slice) — **gateway verify seam**. `confirm_payment`
  is no longer a trusting pass-through: it dispatches on the Payment Transaction's `gateway` to a
  new `engine/payments.py` strategy (`gateway_for` → `MockGateway` | `RazorpayGateway`).
  `RazorpayGateway.verify` recomputes Razorpay's HMAC-SHA256 signature over
  `f"{gateway_order_id}|{payment_id}"` with the `razorpay_key_secret` from site config and rejects a
  tampered/missing signature before the order can reach Confirmed; the verified `razorpay_payment_id`
  is stored as `gateway_ref`. Payment Transaction gains a `gateway_order_id` (Data) field. Mock stays
  the default (`verify` always accepts → `MOCK-<name>` ref), so the existing hold→pay→confirm flow,
  frontend mock button, and all prior tests are unchanged. `_assert_confirmable` already blocks
  duplicate/expired callbacks. 6 new tests in `test_payment_gateway.py` (mock confirms; Razorpay
  valid→Confirmed, tampered→rejected+stays Held, missing params rejected, duplicate rejected,
  unconfigured secret rejected) — full app **68/68** green. Deviations / **deferred to the next
  widening** (need a real Razorpay app + sandbox keys, unavailable in this env): the Orders-API
  `create_order` call at hold time, flipping the default gateway to Razorpay, the Checkout SDK launch
  (frontend still uses the mock button), and the sandbox agent-browser e2e. Secret lives in site
  config (`razorpay_key_secret`) — no bespoke Settings DocType and no external app install for this
  slice.
- **2026-07-08** — Phase 5.3 fix-commit QA NIT resolved. `send_confirmation_sms` builds messages
  **before** probing `_sms_configured()` (`if not messages or not _sms_configured(): return`), so a
  guest/phone-less order short-circuits on the empty list and never flags a dark gateway — the signal
  fires only when a real SMS would drop, killing the one-Error-Log-per-confirmation churn on the
  default unconfigured install. New `test_no_phone_never_touches_gateway_gate` (8/8 `test_notifications`,
  62/62 app green).
- **2026-07-08** — Phase 5.3 QA review resolved (all 4 findings). `send_confirmation_sms` now
  short-circuits through `_sms_configured()` — an unconfigured SMS gateway logs once and skips
  instead of `send_sms` silently no-op'ing (#1). `send_confirmations` builds `_slot_lines` once and
  passes it into both channel builders (optional `lines=` arg), killing the double fetch + wasted
  `resource_name` N+1 on the SMS path (#2). SMS payload sets `success_msg=False` (#3); the phone is
  stripped before the empty-guard so a whitespace phone yields `[]` not a spurious error (#4). Added
  `test_sms_skipped_when_gateway_unconfigured`; `test_sms_outage_never_raises` patches
  `_sms_configured→True` to stay non-vacuous. 7/7 `test_notifications`, full app 61/61 green.
- **2026-07-08** — Phase 5.3 shipped (thinnest slice) — **SMS confirmation channel**.
  `notifications.py` now fans confirmations out over channels: `on_update` enqueues
  `send_confirmations(order)` → `send_confirmation_emails` (unchanged) + `send_confirmation_sms`,
  each routed through one best-effort `_deliver(send, payload, order, channel)` (a gateway outage
  is caught + logged, never fails a paid booking — same guarantee as Phase 4 email). New pure
  `build_confirmation_messages(order_doc)` mirrors `build_confirmation_emails`: one customer SMS per
  order (empty when no `customer_phone`), delivered via Frappe's standard
  `frappe.core.doctype.sms_settings.sms_settings.send_sms`. 3 new tests (60 total green): SMS built
  for a customer with a phone, none without, outage never raises. Deviations: (1) reused the
  built-in **SMS Settings** as provider config — **no** bespoke Settings DocType (send_sms already
  gates on it; unconfigured → caught by `_deliver`). (2) SMS goes to the **customer** only for now
  (publisher keeps email). (3) **Deferred** to the next widening: WhatsApp renderer, the pre-slot
  **reminder** task (idempotent `reminder_sent` flag), the daily **publisher digest**, and the
  per-venue channel toggle. (4) enqueued function renamed `send_confirmation_emails` →
  `send_confirmations`; the `test_notifications` confirm/expire spies patch the new name.
- **2026-07-08** — Phase 5.2 shipped (thinnest slice) — **customer "My Bookings"**. Backend:
  `api/customer.py::get_my_bookings()` (auth-gated, scoped to `frappe.session.user` via the
  Booking Order `customer` link, Confirmed orders only) returns `{upcoming, past}` split by slot
  datetime, each order carrying its venue card + slot lines. Frontend: `MyBookings.vue`
  (upcoming/past tabs, order cards → `/v/:slug`) + `MyShell.vue` customer nav + `customer.js`
  (`ensureCustomer` login gate, reuses the publisher `loadSession`); vue-router `/my/bookings`
  behind `customerGuard`; `website_route_rules` gains `/my/<path>`. 4 new tests (57 total green):
  own upcoming/past, cross-customer isolation, lines carry venue+resource, guest rejected.
  agent-browser e2e green (ravi.e2e logs in → 1 upcoming order "Sunrise Sports Club" ₹1,000 with
  2 slots; Past tab empty). Deviations: (1) `get_my_bookings` scopes by the `customer` link with
  explicit filter + `ignore_permissions` — **did not** widen the generic
  `permission_query_conditions`/`has_permission` customer read path (the dedicated API is
  self-scoped; generic list reads stay publisher-only, which is already safe). (2) Confirmed-only
  for now (Held is transient, Cancelled arrives with 5.5). (3) **Deferred** to the next widening:
  the `/my/bookings/:order` detail route, "Re-book", and profile edit (the list already shows each
  order's full slot lines inline as the detail). (4) rebuilt SPA is gitignored — run
  `yarn --cwd frontend build`.
- **2026-07-08** — Phase 5.1 QA review resolved (all 4 findings). `search_venues` caps
  `page_length` at 50 and computes avg/count via one grouped `_review_summaries` query
  (`Avg`/`Count` `GROUP BY venue`) instead of a per-venue N+1; `get_all` uses `limit=` (drops the
  deprecated `page_length=`); card payload no longer carries the unused `currency`. `Browse.vue`
  debounces the search query (300ms), loads city immediately, and drops stale responses via a
  monotonic token. 9/9 `test_public_api` green; grouped avg verified live; frontend rebuilt.
- **2026-07-08** — Phase 5.1 shipped (thinnest slice) — **marketplace browse**. Backend:
  `search_venues(city, q, start, page_length)` + `list_cities()` in `api/public.py`
  (`allow_guest`, Published-only, card payload via `_venue_card`; `or_filters` text search over
  name/city; reuses `_review_summary` for avg/count — no `publisher`/draft leak). `home_page = "v"`
  now serves the SPA at the site root. Frontend: `Browse.vue` (card grid + city dropdown + search)
  + `browse/VenueCard.vue`; vue-router `/` → Browse. 4 new tests (53 total green); agent-browser
  e2e green (`/` lists 6 Published venues → Mumbai filter → 1 card → opens `/v/sunrise-sports-club`;
  drafts never surface). Deviations: (1) `category`/`date` filters + pagination UI + separate
  `/search` route **deferred** to the next widening — the single `/` page does browse+search+city
  (tracer bullet was "one filter live"); no venue-level `category` field exists (it's on Venue
  Resource). (2) frappe-ui `FormControl type="select"` renders a **button-combobox** (not native
  `<select>`) in this build — drive it by click, not CDP `select`. (3) rebuilt SPA is gitignored —
  run `yarn --cwd frontend build`.
- **2026-07-08** — Phase 5 marked **ready for implementation**. Rewrote
  `phase-5-roadmap-deferred.md`: the 8 deferred items are now sequenced into tracer-bullet
  sub-phases **5.1–5.8**, each with goal / tracer bullet / backend / frontend / tests /
  acceptance. Ordering: marketplace (5.1), My Bookings (5.2), notification channels (5.3) go
  first (highest value, no payment work); real payments (5.4) then unblocks cancellation/refunds
  (5.5) and monetization (5.6); per-resource schedules (5.7) and operational hardening (5.8)
  last. No code yet — status ⬜ ready.
- **2026-07-08** — Phase 4 shipped → **MVP complete**. (A) `notifications.py`: Booking Order
  `on_update` doc_event fires only on the real Held→Confirmed transition (`get_doc_before_save`
  guard, never on insert), enqueues one customer + one publisher email listing every slot
  (`build_confirmation_emails` is pure/testable); send is best-effort (mail outage never fails a
  paid booking). (B) `Venue Review` DocType (Rating stored 0–1; `booking` unique); `create_review`
  (guest-allowed, gated on Confirmed + owner + one-per-booking, stars→fraction); `get_public_venue`
  now returns `avg_rating` (stars)/`review_count`/latest `reviews`; frontend `StarRating` widget +
  `ReviewList` on the venue page + `ReviewForm` on the confirmation page. (C)
  `get_publisher_dashboard` (own-venue-scoped totals: today/week bookings, week/month revenue via
  qb `Sum`, upcoming list, per-venue breakdown); Booking/Booking Order/Venue Review get
  `permission_query_conditions` + `has_permission` (shared `_venue_scoped_query`) and Venue
  Publisher **read** perms; SPA `/manage/dashboard` (stat tiles + upcoming + breakdown) +
  `/manage/bookings` (grouped-by-order, venue/status filters) + nav in `ManageShell`. 12 new tests
  (49 total green); agent-browser e2e green (venue avg 4.5 over 2 reviews; confirmation review posts
  once; dashboard + bookings scoped to the logged-in publisher; status filter re-queries).
  Deviations: (1) dashboard/bookings live at **`/manage/*`** not `/app/*` (spec Part C said `/app`;
  reconciled — `/app` is Frappe Desk); (2) revenue uses `frappe.qb` `Sum` — this frappe rejects
  `"sum(x) as y"` string selects in `get_all`; (3) `get_order` lines now carry `name` + `reviewed`
  so the confirmation form can post + hide reviewed slots; (4) rebuilt SPA is gitignored — run
  `yarn --cwd frontend build`.

- **2026-07-07** — Phase 3 shipped. Booking Order gains `customer_email`/`customer`/`confirmed_on`.
  `Booking.validate` now owns derivation (end_time from start + weekday slot duration; amount
  recomputed via pricing engine; slot_key active/inactive from status). `BookingOrder.recompute_total`
  + `sync_status(status, **fields)` move the order and every line together (re-saving each line rewrites
  its slot_key → locks or frees). `hold_slots` validates venue Published + each slot legal + no dupes,
  then all-or-nothing insert under a savepoint (unique index → rollback → `{ok:False,
  reason:"slots_taken", taken:[…]}`); `confirm_payment` guards (own Pending payment, order Held, before
  `hold_expires_at`); added `create_account_from_order` + `get_order`. `tasks.expire_holds` (cron
  `* * * * *`) expires lapsed holds + marks payment Failed. Frontend: `Checkout` (editable cart + guest
  form → hold), `MockGateway` (10-min countdown + "Pay ₹X (mock)"), `Confirmation` (summary + create-
  account dialog); BookStub removed; routes `/v/:slug/book` + `/v/:slug/confirmed/:order`. 7 new tests
  (37 total green); agent-browser e2e green (2-slot order → pay → both slots locked, third free; account
  links customer). Deviations: (1) no `useCall` in this frappe-ui — kept `call`. (2) added `get_order`
  guest API (not in spec) for the confirmation payload; hold returns `expires_in` seconds so the client
  countdown avoids parsing naive server datetimes. (3) end_time/amount derivation moved out of the API
  into `Booking.validate` (single source of truth). (4) `create_account_from_order` inherits Frappe
  password-strength rules (weak passwords → 417). (5) built SPA is gitignored — run
  `yarn --cwd frontend build`.

- **2026-07-07** — Phase 2 shipped. Full pricing engine (`compute_price` surcharge loop: day-type
  + time-band, additive); slot engine gains exceptions (Closed / Special Hours override) +
  midnight-crossing (`close <= open` → +24h, times wrap mod 24h) + past-slot filter; `get_public_venue`
  full safe payload (city/address/description/rules/cover/gallery/contact, `avg_rating`/`review_count`=0)
  + resource `category`/`sort_order`; `get_slots` guarded by `_assert_public_resource` (venue Published
  + resource Active). Public page rebuilt: `VenueHero` (cover/gallery/rich-text rules) + `SlotGrid`
  (priced chips, multi-select, skeleton/closed states) + `SelectionCart` (sticky summary, remove, Book
  CTA) + `format.js` helpers; `BookStub` at `/v/:slug/book` carries selection via router state. 13 new
  tests (30 total green); agent-browser e2e green (weekend evening = base+weekend+peak; Closed/Special
  Hours; unpublished "not available"). Deviations: (1) native `<input type="date">` (not frappe-ui
  `DatePicker`) — reliable min-date + automation; (2) `/v/:slug/book` is a **stub** (real checkout is
  Phase 3) reading `history.state.selection`; (3) `prose` classes no-op (no `@tailwindcss/typography`
  installed) — rich-text still renders correctly; (4) rebuilt SPA is gitignored — run
  `yarn --cwd frontend build`.
- **2026-07-07** — Phase 1 shipped. Full Venue schema (7 new fields + gallery/exceptions/pricing
  child tables, tab/column breaks) + Venue Resource `category`/`sort_order`; 3 new child DocTypes;
  `Venue Publisher` role via pre-model-sync patch; `venue.py` (slug de-dupe, seed weekdays,
  publish/unpublish guards); `permissions.py` (`venue_query`/`venue_resource_query` + `has_permission`)
  wired in hooks; `api/publisher.py` (get_current_publisher / become_publisher / publish_venue /
  unpublish_venue); publisher SPA at `/manage` (`ManageShell`, `MyVenues`, `VenueEditor` + 6 tab
  components). 11 new tests (17 total green); agent-browser e2e passes end-to-end.
  Deviations: (1) publisher app at **`/manage`** not `/app` — `/app` is Frappe Desk; one www page
  (`v.html`) serves both `/v` and `/manage`, vue-router dispatches by path. (2) frappe-ui 0.1.278:
  `Dialog` uses `v-model` + `:options.title` (not `v-model:open`); imperative confirm is
  `confirmDialog` (not `dialog.confirm`), needs `<Dialogs />` mounted; no `frappe-ui/list` subpath
  so lists are `divide-y` rows. (3) doc I/O via imperative `call('frappe.client.get|save|insert|
  delete', …)` — note it's `frappe.client.get`, there is no `get_doc`. (4) publish/unpublish
  wrappers accept `str | int` (autoincrement `name` arrives as a number → strict type-annotated
  args otherwise 417). (5) description/rules use `textarea` (rich `Editor` deferred). (6)
  lightweight top-bar `ManageShell` instead of full `DesktopShell` (2-page app).
- **2026-07-07** — Phase 0 shipped. 6 DocTypes + `slot_key` unique index; `engine/slots.py`
  + `engine/pricing.py`; guest `api/public.py` (get_public_venue / get_slots / hold_slots /
  confirm_payment); Vue SPA at `/v/:slug`. 6 tests green; agent-browser e2e passes
  (book → reload → slot shows unavailable). Deviations: used frappe-ui `call` (this version
  has no `useCall`); `hold_slots` rolls back to a savepoint (test-safe, same all-or-nothing
  semantics); built SPA (`public/frontend/`, `www/v.html`) is gitignored — run
  `yarn --cwd frontend build`.
- _(done)_ Specs authored; Phase 0 tracer bullet + PROGRESS.md added.
