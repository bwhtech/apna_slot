# Phase 3 — Booking, Slot Locking & Mock Payment

**Goal.** End-to-end booking: a customer selects **one or more slots**, holds them together,
pays once through a mock gateway, and gets a Confirmed **Booking Order** that **blocks every
slot** so no one else can take them. Guests book without an account; an account can be created
after. This is the core of the product.

Depends on: Phase 2 (public slots + selection cart) and
[00-architecture.md](00-architecture.md) §1.5–1.6 (Booking Order, Booking line, Payment), §2
(slot locking), §4 (APIs).

## User stories

- As a customer I can select **several slots** (across resources/dates in this venue) and book
  them **together in one payment**.
- I enter name / phone / email once for the whole order.
- The selected slots are **held for 10 minutes** while I pay; a single countdown shows the
  remaining time.
- I pay the **order total** via a **mock gateway** (pass-through) and get one confirmation
  covering all slots.
- If I abandon checkout, the hold **expires** and **all** the slots free up automatically.
- If any one of my selected slots was just taken, the **whole order fails** and tells me which
  — nothing is half-booked.
- Two people racing for the same slot → **exactly one** wins; the other's order is rejected.
- After confirming, I'm offered to **create an account** (optional).

## Backend

**DocTypes:** `Booking Order`, `Booking` (line), `Payment Transaction`
(00-architecture §1.5–1.6), with the per-line `slot_key` **unique index** (§2).

**Booking line controller (`booking.py`):**
- `validate`: derive `end_time` from `start_time` + the venue's slot duration; recompute
  `amount` server-side via the pricing engine (never trust a posted amount); set `slot_key`
  from status (active → `{resource}::{date}::{start}`, inactive → append `name`).
- Keep `slot_key` consistent with `status` on transitions.

**Booking Order controller (`booking_order.py`):**
- Roll up `total_amount = Σ line.amount`; keep all lines' `status` in sync with the order.

**APIs (`api/public.py`, `allow_guest=True`):**
- `hold_slots(venue, slots, customer)` — `slots` = `[{resource, date, start}, …]`:
  1. Validate the venue is Published and each slot is legal: resource Active & in this venue,
     within availability, date not a Closed exception, not in the past, and no duplicate slots
     in the request.
  2. In **one transaction**: create the `Booking Order` (`status = Held`,
     `hold_expires_at = now + 10min`, customer fields), then insert one `Booking` line per slot
     with active `slot_key` and server-computed `amount`.
  3. **All-or-nothing:** the first line insert that hits the unique index
     (`UniqueValidationError`/`IntegrityError`) rolls back the whole transaction; return
     `{ok: false, reason: "slots_taken", taken: [slot, …]}`. No partial order is ever created.
  4. On success create one `Payment Transaction` (`gateway = Mock`, `status = Pending`,
     `amount = order.total_amount`), link it on the order.
  5. Return `{order, lines, payment, total_amount, hold_expires_at}`.
- `confirm_payment(payment)` — **mock pass-through**: mark Payment `Success` + `paid_on`, set
  the Order → `Confirmed` (+ `confirmed_on`) and **all its lines** → `Confirmed` (slot_keys
  stay active). Guards: only the order's own Pending payment, only before `hold_expires_at`.
  Returns the confirmed order + lines. (Real gateway verification slots in here in Phase 5.)
- `create_account_from_order(order, password)`: create a Website User from the order's email,
  set `customer` on the order; optional.

**Hold-expiry job (`tasks.py`):** `expire_holds()` on cron `* * * * *` (register in `hooks.py`
`scheduler_events`): find Booking Orders `status = Held` & `hold_expires_at < now()` → set the
order **and all its lines** `Expired`, rewrite each line's `slot_key` to the inactive form
(freeing every slot), mark the Payment `Failed`.

## Frontend

Public routes (00-architecture §6): `/v/:slug/book`, `/v/:slug/confirmed/:order`.

- **Checkout** (`/v/:slug/book`): receives the selection cart from Phase 2.
  - Editable list of selected slots (resource · date · time · price) with per-row remove and a
    **total**; guest details form (`FormControl`: name reqd, phone reqd, email) once for the
    order.
  - "Proceed to pay" → `useCall('...hold_slots', {venue, slots, customer})`. On `slots_taken`,
    `toast.error` naming the taken slot(s), drop them from the cart, and send the user back to
    re-pick.
  - On hold success show a **single 10-minute countdown** (from `hold_expires_at`); at 0,
    disable pay and prompt to re-select.
- **Mock payment**: a clearly-labelled fake gateway screen (order total, "Pay ₹X (mock)").
  "Pay" → `useCall('...confirm_payment', {payment})` → confirmation.
- **Confirmation** (`/v/:slug/confirmed/:order`): order summary listing **all** booked slots
  (venue, per-slot resource/date/time, total, order id) + optional "Create an account to track
  your bookings" (`Dialog` → password → `create_account_from_order`).

## Acceptance criteria

- **Single-slot** and **multi-slot** happy paths: select slot(s) → hold → mock pay → Order +
  all lines Confirmed; every booked slot then shows **unavailable** in `get_slots`.
- **All-or-nothing:** in a multi-slot order where one slot is already booked, `hold_slots`
  creates **no** order and returns the taken slot; the still-free slots remain available.
- **Concurrency:** two `hold_slots` calls contending for the same `(resource, date, start)` in
  parallel → exactly one order holds it, the other returns `slots_taken`. Verify via a script
  hitting the API concurrently or two `bench --site apnaslot.localhost console` sessions.
- **Expiry:** create a multi-slot hold, pass `hold_expires_at`, run `expire_holds` → order +
  all lines `Expired`, every `slot_key` freed, all slots available again.
- `confirm_payment` after expiry is rejected; `total_amount` equals the sum of pricing-rule
  computations, not any client-sent value.
- Optional account creation links `customer` on the order and does not block guest bookings.

## Out of scope (later phases)

Confirmation emails (Phase 4), customer cancellation/refunds (Phase 5), real payment gateway
(Phase 5).
