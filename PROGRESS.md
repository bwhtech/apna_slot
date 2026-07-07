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
| **3** | [Booking, locking & mock payment](specs/phase-3-booking-locking-payment.md) | ⬜ |
| **4** | [Notifications, reviews & dashboard](specs/phase-4-notifications-reviews-dashboard.md) — MVP complete | ⬜ |
| **5** | [Roadmap / deferred](specs/phase-5-roadmap-deferred.md) | ⏸ post-MVP |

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

## Phase 3 — Booking, locking & mock payment ⬜

- [ ] `booking.py` / `booking_order.py` controllers (amount, slot_key, status sync)
- [ ] `hold_slots` multi-slot all-or-nothing · `confirm_payment` · `create_account_from_order`
- [ ] `tasks.py::expire_holds` scheduler (cron `* * * * *`) + hooks
- [ ] Checkout `/v/:slug/book`, confirmation `/v/:slug/confirmed/:order`, 10-min countdown
- [ ] Tests: single + multi happy path, all-or-nothing, concurrency race, expiry
- [ ] Acceptance (see spec)

## Phase 4 — Notifications, reviews & dashboard ⬜

- [ ] Confirmation emails (one per order) via `doc_events` / enqueue, dedupe on transition
- [ ] Venue Review DocType + `create_review` (gated) + `avg_rating`/`review_count` in `get_public_venue`
- [ ] `get_publisher_dashboard` + `/app/dashboard` + `/app/bookings`
- [ ] Tests: one-review-per-booking, dashboard scoping, email-on-confirm-only
- [ ] Acceptance (see spec) → **MVP complete**

---

## Log

_Newest first. One line per meaningful step (spec committed, phase started/shipped, decisions)._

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
