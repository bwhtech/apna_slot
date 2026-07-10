# Phase 5 — Post-MVP (sequenced, ready for implementation)

The MVP (Phases 0–4) is complete. This phase widens it into a marketplace product. The eight
deferred items are now **ordered into tracer-bullet sub-phases** — each a thin vertical slice
through every layer, independently shippable, building on the ones before it. Build in order.

**Ordering rationale.** Marketplace browse/search, My Bookings, and notification channels come
first: they are the highest-value next steps and need **no payment work**. Real payments (5.4)
then unblocks the money-dependent slices (cancellation/refunds, monetization). Schema-touching
and operational work land last.

Shared reference: [00-architecture.md](00-architecture.md). Each sub-phase notes the seams the
MVP already left open.

**Legend:** ⬜ ready · 🔄 in progress · ✅ done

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

## 5.1 — Marketplace browse & search ✅

**Shipped (thinnest slice).** `search_venues(city, q, start, page_length)` + `list_cities()`
(both `allow_guest`, Published-only, card payload — no `publisher`/draft leak) → `/` browse page
(`Browse.vue` + `VenueCard.vue`) with a live **city** filter and text search over name/city.
`home_page = "v"` serves the SPA at the site root; the card grid reuses the public-venue look.
Card click → `/v/:slug`. **Deferred to the next widening:** the `category` filter (no venue-level
category field yet — category lives on Venue Resource), `date` availability filtering
(`get_slots_for` reuse), pagination UI, and a separate `/search` route (the single `/` page does
browse + search + filter). Tests: 4 new in `test_public_api.py` (published-only / drafts &
`publisher` hidden, city filter, text match, `list_cities`) — 53 total green. agent-browser e2e
green (`/` lists 6 Published venues → Mumbai filter → 1 card → opens `/v/sunrise-sports-club`).

**Goal.** A public homepage lists every Published venue with filters and search, so customers
discover venues beyond a shared link.

**Tracer bullet.** `search_venues()` returning all Published venues → a `/` browse page
rendering venue cards → one filter (city) live. Widen to more filters after the thread is green.

**Backend** (`api/public.py`, `allow_guest=True`, Published-only, `ignore_permissions=True`):
- `search_venues(city=None, category=None, date=None, q=None, start=0, page_length=20)` →
  `[{slug, venue_name, city, category, cover_image, base_price, currency, avg_rating,
  review_count}]`. Reuses the Phase 2 public payload shape; leaks no `publisher`/draft data.
- `date` availability filtering reuses `engine/slots.get_slots_for` (a venue matches if any
  resource has an open slot that date).

**Frontend.** Public routes: `/` (browse) and `/search`. Venue-card grid, filter bar (city,
category, date, text), empty/loading states. Mobile-first, no auth. Reuse the venue card look
from the public venue page.

**Tests.** Only Published venues returned; each filter narrows correctly; text search matches
name/city; pagination; a draft venue never appears.

**Acceptance.** `/` lists Published venues; filtering by city + date shows only matching venues
with availability; clicking a card opens `/v/:slug`; drafts never surface (agent-browser e2e).

---

## 5.2 — Customer account area — "My Bookings" ✅

**Shipped (thinnest slice).** `api/customer.py::get_my_bookings()` (auth-gated, scoped to
`frappe.session.user` via the Booking Order `customer` link, Confirmed only) returns
`{upcoming, past}` split by slot datetime, each order carrying its venue card + slot lines →
`/my/bookings` (`MyBookings.vue` upcoming/past tabs + `MyShell.vue` nav, `customerGuard` login
gate). The order card shows every slot line inline (serving as the per-order detail).
**Deferred to the next widening:** the separate `/my/bookings/:order` route, "Re-book"
(pre-fill the venue cart), profile edit, and the generic `permission_query_conditions` customer
read path (the dedicated API is self-scoped, so generic list reads stay publisher-only — already
safe). Tests: 4 new in `test_customer_api.py` (own upcoming/past, cross-customer isolation, lines
carry venue+resource, guest rejected) — 57 total green. agent-browser e2e green (customer logs in
→ sees own upcoming order with its slots; another customer's bookings never appear).

**Goal.** A logged-in customer views their upcoming and past bookings and re-books a slot. The
MVP already offers optional account creation and links `customer` on the Booking Order.

**Tracer bullet.** `get_my_bookings()` for the logged-in user → `/my/bookings` list → one
booking's detail. Re-book and profile edit follow.

**Backend** (`api/customer.py`, auth required, scoped to `frappe.session.user`):
- `get_my_bookings()` → upcoming/past Booking Orders (with their slot lines) where
  `customer` = the session user. Never returns another customer's data.
- Permission scoping: Booking / Booking Order gain a **customer** read path alongside the
  Phase 4 publisher scoping (`permission_query_conditions` + `has_permission` — extend the
  shared helper, don't fork it).

**Frontend.** Authenticated customer routes `/my/bookings` (upcoming + past tabs) and
`/my/bookings/:order`. "Re-book" pre-fills the venue page cart with the same slot on a new date.
Optional profile edit (name/phone/email). Reuse `ManageShell`-style nav for customers.

**Tests.** A customer sees only their own orders; upcoming vs past split by slot datetime;
cross-customer isolation; re-book routes to the venue with the slot pre-selected.

**Acceptance.** Customer logs in → sees own upcoming/past bookings → opens one → re-books it;
another customer's bookings are never visible (agent-browser e2e).

---

## 5.3 — Additional notification channels ✅

**Shipped (thinnest slice).** SMS confirmation now fans out alongside the Phase 4 email on the
same Held→Confirmed transition. `notifications.py` gained a channel dispatcher: `on_update`
enqueues `send_confirmations(order)`, which delivers `send_confirmation_emails` (unchanged) and
`send_confirmation_sms` through one best-effort `_deliver(send, payload, ...)` helper — a gateway
outage on either channel is caught + logged and never fails a paid booking. `build_confirmation_
messages(order_doc)` is pure/testable (mirrors `build_confirmation_emails`): one customer SMS per
order (skipped when no phone on file), sent via Frappe's standard
`frappe.core.doctype.sms_settings.sms_settings.send_sms` — reusing the built-in **SMS Settings**
as provider config instead of a bespoke Settings DocType. Tests: 3 new in `test_notifications.py`
(SMS built for a customer with a phone, none without, outage never raises) — 60 total green.
**Deferred to the next widening:** WhatsApp renderer, the pre-slot **reminder** task (idempotent
`reminder_sent` flag on Booking), the daily **publisher digest**, and the per-venue channel toggle
(a bespoke Settings DocType is unneeded for the confirmation thread — SMS Settings already gates it).

**Goal.** Extend the Phase 4 email-on-confirm trigger with SMS/WhatsApp confirmations, a
pre-slot reminder, and a publisher digest — India-common for turf bookings.

**Tracer bullet.** SMS confirmation on the existing Held→Confirmed transition (reuses the
Phase 4 `on_update` guard + `enqueue`) → then reminder-before-slot → then digest.

**Backend** (extend `notifications.py`):
- Channel abstraction: `build_confirmation_messages` already pure/testable — add SMS/WhatsApp
  renderers behind a small channel interface; send is best-effort (an outage never fails a
  paid booking, same guarantee as Phase 4).
- **Reminder:** a scheduled task (`tasks.py`) fires a message N minutes before slot start for
  Confirmed bookings; idempotent (a `reminder_sent` flag on Booking).
- **Publisher digest:** daily scheduled email summarising the publisher's upcoming bookings.
- Provider config (SMS/WhatsApp gateway keys) in a single Settings DocType; channels toggle
  per venue.

**Tests.** Confirmation fans out to enabled channels only; reminder fires once (idempotent) and
only for Confirmed future slots; digest scoped per publisher; mail/SMS outage never raises.

**Acceptance.** Confirming a booking sends email + SMS; a reminder arrives once before the slot;
publisher receives a daily digest (agent-browser / log assertion e2e).

---

## 5.4 — Real payment gateway 🔄

**Shipped (thinnest slice).** The **gateway verify seam**. `confirm_payment` is no longer a
trusting pass-through: it dispatches on the Payment Transaction's `gateway` to a new
`engine/payments.py` strategy (`gateway_for` → `MockGateway` | `RazorpayGateway`).
`RazorpayGateway.verify` recomputes Razorpay's HMAC-SHA256 signature over
`f"{gateway_order_id}|{payment_id}"` with `razorpay_key_secret` (site config) and rejects a
tampered/missing signature before an order can reach Confirmed; the verified `razorpay_payment_id`
is stored as `gateway_ref`. Payment Transaction gains a `gateway_order_id` field. Mock stays the
default (always accepts → `MOCK-<name>`), so the existing hold→pay→confirm flow, the frontend mock
button, and every prior test are unchanged; `_assert_confirmable` already blocks duplicate/expired
callbacks. Tests: 6 new in `test_payment_gateway.py` (mock confirms; Razorpay valid → Confirmed,
tampered → rejected + stays Held, missing params rejected, duplicate rejected, unconfigured secret
rejected) — 68 total green.

**Widened (create-order seam).** `_create_payment` now allocates a `gateway_order_id` at hold time
via the same strategy: `MockGateway.create_order` returns `MOCK-ORDER-<name>`;
`RazorpayGateway.create_order` calls the standard Razorpay Orders API
(`razorpay.Client(...).order.create({amount_paise, currency, receipt})`) and stores the returned
`order.id`. So the verify seam always signs over a real `<order_id>|<payment_id>` — flipping the
default to Razorpay no longer signs over `None`. Adds `razorpay_key_id` to site config; the
`razorpay` client is imported lazily. 3 new tests — 71 total green. **Still deferred** (need real
keys + sandbox): flipping the default gateway to Razorpay, the Checkout SDK launch on the frontend,
and the sandbox agent-browser e2e.

**Goal.** Swap the mock gateway for a real one using the bench's existing `payments` /
`razorpay_frappe` (or `payu`) app. Booking flow and slot locking are **unchanged** — the
`Payment Transaction` DocType (00-architecture §1.6) is the only integration seam.

**Tracer bullet.** `hold_slots` still creates the Pending `Payment Transaction`; the checkout
launches the real gateway; `confirm_payment` becomes a **verify-signature/callback** step
instead of a pass-through. One end-to-end sandbox payment confirms a booking.

**Backend.**
- `hold_slots` unchanged (creates Pending payment + 10-min hold).
- Replace `confirm_payment` pass-through with gateway verification: on a valid
  signature/callback, mark the `Payment Transaction` captured (store `gateway` / `gateway_ref`)
  and drive the Booking Order Held→Confirmed. Reject invalid/duplicate callbacks.
- Handle the abandoned-payment path: hold auto-expiry (Phase 3 `expire_holds`) already frees
  the slot if payment never completes.

**Frontend.** Checkout launches the gateway (redirect or SDK) instead of the mock button; the
confirmation page is reached via the verified callback. Keep the 10-min countdown.

**Tests.** Valid signature → Confirmed; tampered/invalid signature → rejected, slot stays held
then expires; duplicate callback is idempotent; hold expiry frees the slot when payment never
returns.

**Acceptance.** A sandbox payment confirms a real booking and locks the slot; a failed/abandoned
payment leaves the slot free after expiry (agent-browser e2e against gateway sandbox).

---

## 5.5 — Customer self-cancellation & refunds 🔄

**Shipped (thinnest slice).** Cancel with **no refund** — the tracer bullet.
`api/customer.py::cancel_booking(order)` (auth-gated, owner-scoped via the Booking Order
`customer` link, same scope as `get_my_bookings`) drives an upcoming Confirmed order through
`BookingOrder.sync_status("Cancelled")`; each line's `slot_key` is rewritten to the inactive form
(00-architecture §2) so the slots free immediately and are re-bookable. Guards reject a non-owner
(`PermissionError`), a guest, a non-Confirmed order, and an already-started booking; the
Held→Confirmed notification guard means the Cancelled re-save sends no email/SMS. Frontend:
`MyBookings.vue` upcoming cards gain an inline **Cancel booking** action (confirm → free the slot,
reload). Tests: 4 new in `test_customer_api.py` (cancel marks Cancelled + frees the slot, non-owner
rejected, guest rejected, past booking rejected) — 75 total green. **Deferred to the next widening**
(needs the live 5.4 gateway): the refund path — Venue cancellation-policy fields, Booking
`cancelled_on`/`refund_status`, gateway refund + policy math (free/partial/non-refundable at the
cutoff), the cancellation notification, and the policy-outcome preview before confirming.

**Goal.** A customer cancels a booking under a per-venue policy; the slot frees immediately and
(where policy allows) a refund is issued. Depends on real payments (5.4).

**Tracer bullet.** Cancel with no refund first — Booking → `Cancelled`, `slot_key` rewritten to
the inactive form (00-architecture §2) so the slot frees. Layer the refund path on after.

**Backend.**
- Venue gains cancellation-policy fields (e.g. free if > N hours before start); Booking gains
  `cancelled_on` + `refund_status`.
- `cancel_booking(order_or_booking)` (auth, owner-scoped): flips status, rewrites `slot_key` to
  the inactive form → slot frees, evaluates policy, and (if refundable) triggers a gateway
  refund via the 5.4 seam.

**Frontend.** "Cancel booking" action in **My Bookings** (5.2) showing the policy outcome
(free / partial / non-refundable) before confirming.

**Tests.** Cancel frees the slot immediately (re-bookable); policy computes refund correctly at
boundaries (just over / just under the cutoff); refund status transitions; non-owner cannot
cancel.

**Acceptance.** Customer cancels within the free window → slot frees + refund issued; cancelling
inside the cutoff frees the slot with no/partial refund per policy (agent-browser e2e).

---

## 5.6 — Platform monetization / commission 🔄

**Shipped (thinnest slice).** The **commission split on each confirmed payment** — the tracer
bullet. A new `ApnaSlot Settings` single holds a `commission_rate` (Percent, default 0 → the
publisher keeps everything, i.e. MVP behaviour until an operator opts in).
`engine/commission.py::split(amount, rate=None)` returns `(platform_fee, publisher_net)` — the fee
rounded to currency minor units, the net always `gross − fee` (no rounding drift). Payment
Transaction gains read-only `platform_fee` / `publisher_net` fields;
`PaymentTransaction.apply_commission()` records the split and `confirm_payment` calls it right
before saving the Success payment, so every confirmed booking persists its fee/net. The split is
gateway-agnostic (it splits `pay.amount`), so the mock confirm thread carries it today with no
dependency on the live 5.4 cutover. Tests: 4 new in `test_commission.py` (split takes the rate,
net == gross − fee, zero rate → full publisher credit, confirm persists the split) — 79 total green.
**Deferred to the next widening:** the per-venue rate override, the publisher-net **payout ledger**
DocType, and surfacing gross/fee/net on the publisher dashboard.

**Goal.** Introduce platform revenue (00-architecture decisions record "none for MVP"). Depends
on real payments (5.4). Start with a per-booking % commission; convenience fee / subscription
are variants of the same seam.

**Tracer bullet.** Compute + persist a commission split on each confirmed payment (platform fee
vs publisher net) → surface it → a simple payout ledger.

**Backend.**
- Platform-fee / net-payout fields on Booking or Payment Transaction; a commission rate in
  platform settings (optionally per-venue override).
- On confirmation, split the amount: `platform_fee` + `publisher_net`; record both. A **payout
  ledger** DocType accrues publisher balances.

**Frontend.** Publisher dashboard (Phase 4) shows gross / fee / net and a payout summary.

**Tests.** Split math (rounding to currency minor units); net = gross − fee; ledger accrues per
publisher; a zero-rate venue behaves like the MVP (full credit).

**Acceptance.** A confirmed booking records the correct fee + net; the publisher dashboard shows
net earnings and payout balance (unit + agent-browser e2e).

---

## 5.7 — Per-resource custom schedules 🔄

**Shipped (thinnest slice).** Resource-level **weekly-hours override**, the tracer bullet. Venue
Resource gains an `override_schedule` (Check, default 0 → inherit) and its own `weekly_availability`
table (reusing the `Venue Weekly Availability` child), shown only when the override is on.
`VenueResource.validate` seeds 7 inheriting weekday rows the first time the override is switched on,
mirroring the venue seed. `engine/slots.get_slots_for` resolves the schedule source
(`resource_doc if resource_doc.override_schedule else venue`) and threads it through
`_hours_for`/`_weekday_row`; exceptions + pricing stay venue-level for this slice. Backward-
compatible — default off means every existing resource inherits the venue unchanged. Tests: 3 new
in `test_slots.py` (inherits by default, override uses its own hours, siblings resolve
independently) — 82 total green. **Deferred to the next widening:** per-resource exceptions +
pricing override (duplicate those child tables onto the resource, resolve resource-first in
`engine/pricing`), and the publisher-SPA resource-editor "Override venue schedule" toggle (the
field is Desk-editable today).

**Goal.** Let a resource **override** the venue's weekly template, exceptions, or pricing (e.g.
a premium court with different hours/price). MVP shares availability + pricing at venue level.

**Tracer bullet.** One override — resource-level weekly hours — with "inherit from venue" as the
default, threaded through `engine/slots.get_slots_for`. Extend to exceptions + pricing after.

**Backend.**
- Duplicate the availability/pricing child tables onto `Venue Resource` with an `inherit_from_venue`
  default; `engine/slots` + `engine/pricing` resolve resource override first, else venue.
- Backward-compatible: existing venues keep working (inherit = on).

**Frontend.** Resource editor (Phase 1 SPA) gains an "Override venue schedule/pricing" toggle
that reveals the resource-level tables.

**Tests.** Inheriting resource matches venue slots/prices; overriding resource uses its own
hours/pricing; mixed resources in one venue resolve independently; existing data unaffected.

**Acceptance.** A premium resource with custom hours + price shows different slots/prices than a
sibling that inherits, on the same venue (unit + agent-browser e2e).

---

## 5.8 — Operational hardening ⬜

Ongoing backlog; pick per demand. Each is an independent slice on the same seams above.

- **Admin moderation** — approval before a venue goes public (adds a review state to the
  publish state machine).
- **Multi-currency / locale** beyond INR.
- **Recurring bookings** — book the same slot weekly (generates a series of holds/bookings).
- **Waitlist** for fully-booked slots (notify when a hold expires / a booking cancels).
- **Analytics exports / reports** for publishers.

Each ships with its own tests + acceptance when scheduled.
