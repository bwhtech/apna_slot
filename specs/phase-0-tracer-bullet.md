# Phase 0 — Tracer Bullet (thinnest end-to-end thread)

**Goal.** Fire one thin thread through **every layer** of the architecture — DocType → slot
engine → server pricing → public API → public page → hold with the **unique-index slot lock** →
mock payment → Confirmed booking that **blocks the slot**. No publisher UI, no cart, no
surcharges, no emails. The point is **fast feedback**: prove the spine (slot-locking + server-
authoritative pricing) works before investing in Phases 1–4.

Tracer-bullet discipline (per CLAUDE.md / Pragmatic Programmer): this code is **real and
kept** — every DocType, engine, and API here is the same one Phases 1–4 grow. It is *thin*, not
*throwaway*. Nothing scaffolded is later deleted; it is only widened.

Depends on: [00-architecture.md](00-architecture.md) §1.2/§1.4/§1.5–1.6 (schema), §2 (slot
lock), §3 (engines), §4 (APIs).

## The thread (one straight line, no branches)

Administrator seeds one venue in **Desk** → a customer opens `/v/:slug`, sees today's slots for
one resource with a server-computed price → clicks one slot → holds it → clicks "Pay (mock)" →
sees "Booked" → reopening the page shows that slot as **unavailable**. That is the whole slice.

## In scope (thinnest viable)

**DocTypes** (define minimal fields now, add the rest in Phase 1/3):
- `Venue` — `venue_name`, `slug`, `status`, `base_price`, `currency`, plus child
  `weekly_availability` (**Venue Weekly Availability**: `weekday`, `is_open`, `open_time`,
  `close_time`, `slot_duration_minutes`).
- `Venue Resource` — `resource_name`, `venue`, `status`.
- `Booking Order` — `venue`, `customer_name`, `customer_phone`, `status`, `total_amount`,
  `hold_expires_at`, `payment`.
- `Booking` — `order`, `venue`, `resource`, `booking_date`, `start_time`, `end_time`,
  `slot_key` (**unique index**, §2), `status`, `amount`.
- `Payment Transaction` — `order`, `amount`, `gateway`, `status`, `gateway_ref`, `paid_on`.

**Engines:**
- `engine/pricing.py::compute_price(venue, weekday, start_time)` — **base price only** (no
  surcharge rules yet; the loop over `pricing_rules` is a no-op until Phase 2).
- `engine/slots.py::get_slots_for(resource, date)` — weekly template only: step `open_time` →
  `close_time` by `slot_duration_minutes`; mark `available` if no active Booking on
  `(resource, date, start)`; exclude past slots. **No exceptions, no midnight-cross yet**
  (Phase 2 adds §3.3).

**APIs** (`api/public.py`, `allow_guest=True`, `ignore_permissions=True`, filter to
`Published`):
- `get_public_venue(slug)` — `{venue: {venue_name, base_price, currency}, resources: [{name,
  resource_name}]}`; 404 if not Published.
- `get_slots(resource, date)` — `[{start, end, price, available}]`.
- `hold_slots(venue, slots, customer)` — accepts the **list** shape from day one (Phase 3 needs
  it) but Phase 0 sends a **single-element** list. One transaction: create `Booking Order`
  (`Held`, `hold_expires_at = now + 10min`) + one `Booking` line (active `slot_key`,
  server-computed `amount`) + `Payment Transaction` (`Mock`, `Pending`). On the unique-index
  hit return `{ok: false, reason: "slots_taken"}`.
- `confirm_payment(payment)` — mock pass-through: Payment `Success`, Order + line `Confirmed`.

**Frontend:** one public route `/v/:slug` (single Vue page, inline states — no separate
checkout/confirmation routes yet). Fixed to the venue's **first Active resource** and **today**.
Slot chips (time + price); click one → `hold_slots` → show total + "Pay ₹X (mock)" → confirm →
"Booked ✓". Uses `useCall` (frappe-ui rule: no raw fetch). Minimal styling, semantic tokens.

## Explicitly deferred (added by later phases, not reworked)

- Publisher signup + `/app` venue editor, resources UI, gallery, exceptions → **Phase 1**
  (Phase 0 seeds the venue via Desk / `bench console`).
- Pricing-rule surcharges, date exceptions, midnight-cross, resource/date pickers, multi-slot
  cart → **Phase 2**.
- Multi-slot all-or-nothing rollback, 10-min countdown UI, `expire_holds` scheduler job,
  account creation → **Phase 3** (Phase 0 holds simply accumulate; acceptable for a tracer).
- `permission_query_conditions` / `has_permission` scoping → **Phase 1** (Phase 0 runs public
  reads through `ignore_permissions`; Desk seeding is Administrator).
- Emails, reviews, dashboard → **Phase 4**.

## Acceptance criteria

- Seed one Published venue + one Active resource + one open weekday in Desk; `/v/:slug` renders
  its name and today's slots with `price == base_price`.
- Clicking a slot then "Pay (mock)" yields a **Confirmed** Booking Order + line + a `Success`
  Payment; `total_amount == base_price`.
- After confirming, `get_slots` reports that slot `available: false` (the unique `slot_key`
  blocks it); a second `hold_slots` on the same slot returns `slots_taken`.
- A Draft venue's slug returns "not available"; guests cannot read the Venue DocType directly.

## Tests

- Unit: `get_slots_for` count + boundaries for a known weekly row; `compute_price` == base.
- Integration: `hold_slots` → `confirm_payment` confirms; a second `hold_slots` on the held
  slot raises the unique-index error and returns `slots_taken`.
- e2e (agent-browser): open `/v/:slug`, book a slot, reload, confirm it shows unavailable.

## Implementation notes (reconciled after build)

- **As built:** `apna_slot/apna_slot/doctype/*` (6 DocTypes), `apna_slot/engine/{slots,pricing}.py`,
  `apna_slot/api/public.py`, SPA at `apna_slot/frontend` served via `www/v.py` +
  `website_route_rules` (`/v/<path>` → `v`). Tests in `apna_slot/tests/`.
- **`call`, not `useCall`:** the installed frappe-ui exposes `call` / `createResource`
  (no `useCall`). The page uses `call()` — still the library primitive, no raw fetch.
- **Savepoint rollback:** `hold_slots` wraps the order+lines in a DB savepoint and rolls back
  to it on the `slot_key` collision (same all-or-nothing guarantee, and clean inside the
  per-class test transaction) instead of a full `frappe.db.rollback()`.
- **Slot-key normalisation:** `Booking.set_slot_key` formats date/time (`getdate` / `get_time`)
  so the active key is stable regardless of input type.
- **Build:** the SPA build output (`public/frontend/`, `www/v.html`) is gitignored; regenerate
  with `yarn --cwd frontend build`.
- **Seed:** demo venue `smasharena` (Court A, all-week 06:00–22:00, ₹500) created via
  `bench console`; page renders at `/v/smasharena`.
