# ApnaSlot — Implementation Progress

Tracks phase-by-phase build status. Specs live in [`specs/`](specs/README.md); the shared data
model / mechanisms are in [`specs/00-architecture.md`](specs/00-architecture.md).

**Legend:** ⬜ not started · 🔄 in progress · ✅ done · ⏸ blocked

## Status at a glance

| Phase | Slice | Status |
|---|---|---|
| **0** | [Tracer bullet](specs/phase-0-tracer-bullet.md) — end-to-end thread + slot lock | ✅ |
| **1** | [Publisher venue management](specs/phase-1-publisher-venue-management.md) | ⬜ |
| **2** | [Public venue page & availability](specs/phase-2-public-venue-availability.md) | ⬜ |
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

## Phase 1 — Publisher venue management ⬜

- [ ] Full Venue + Venue Resource + all child tables (gallery, exceptions, pricing rules)
- [ ] Venue Publisher role + signup handler
- [ ] `venue.py`: slug de-dupe, publish/unpublish state machine, seed 7 weekday rows
- [ ] `permissions.py` + hooks: `venue_query`, `venue_resource_query`, `has_permission`
- [ ] Publisher SPA: `/app` (My Venues), `/app/venues/:name` (editor)
- [ ] Tests: slug uniqueness, publish guards, cross-publisher isolation
- [ ] Acceptance (see spec)

## Phase 2 — Public venue page & availability ⬜

- [ ] `compute_price` full surcharge rules · `get_slots_for` exceptions + midnight-cross + past-filter
- [ ] `get_public_venue` full payload · `get_slots` venue-Published/resource-Active guards
- [ ] Public `/v/:slug`: hero, gallery, rules, resource + date pickers, multi-select slot cart
- [ ] Tests: pricing math, closed/special-hours, past-slot exclusion, unpublished 404
- [ ] Acceptance (see spec)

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

- **2026-07-07** — Phase 0 shipped. 6 DocTypes + `slot_key` unique index; `engine/slots.py`
  + `engine/pricing.py`; guest `api/public.py` (get_public_venue / get_slots / hold_slots /
  confirm_payment); Vue SPA at `/v/:slug`. 6 tests green; agent-browser e2e passes
  (book → reload → slot shows unavailable). Deviations: used frappe-ui `call` (this version
  has no `useCall`); `hold_slots` rolls back to a savepoint (test-safe, same all-or-nothing
  semantics); built SPA (`public/frontend/`, `www/v.html`) is gitignored — run
  `yarn --cwd frontend build`.
- _(done)_ Specs authored; Phase 0 tracer bullet + PROGRESS.md added.
