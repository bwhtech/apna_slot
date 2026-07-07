# Phase 2 — Public Venue Page & Live Availability

**Goal.** A shareable link renders a published venue to the public. A customer picks a
resource and a date and sees the available slots with server-computed prices. **Read-only —
no booking yet** (Phase 3).

Depends on: Phase 1 (published venues exist) and [00-architecture.md](00-architecture.md)
§3 (pricing + slot-generation engines), §4 (public APIs).

## User stories

- As anyone with the link I can view a published venue: cover, gallery, description, rules,
  contact, and its resources.
- As a customer I can select a resource and a date and see that resource's open slots.
- Each slot shows its **price** and whether it is **available** or already booked.
- Closed days / exception dates / past slots show as unavailable (or the picker skips them).
- Unpublished / draft venues return a 404-style "not available" — never leak private data.

## Backend

**Pricing engine** (`engine/pricing.py`) — `compute_price(venue, weekday, start_time)` per
00-architecture §3.1.

**Slot engine** (`engine/slots.py`) — `get_slots_for(resource, date)` per §3.2/§3.3: weekly
template − exceptions − active bookings, with per-slot price and availability, excluding past
slots and handling midnight crossing.

**Whitelisted public APIs** (`api/public.py`, `allow_guest=True`, filter to `Published`,
`ignore_permissions=True`):
- `get_public_venue(slug)` → `{venue: {name, city, address, description, rules, cover_image,
  gallery, contact_phone, base_price, currency, avg_rating, review_count},
  resources: [{name, resource_name, category}]}`. Only `Active` resources; only if venue
  `status = Published` (else raise 404). `avg_rating`/`review_count` = 0 until Phase 4.
- `get_slots(resource, date)` → `[{start, end, price, available}]`. Validates the resource's
  venue is Published and the resource is Active.

Both endpoints must **not** expose `publisher`, draft venues, or inactive resources.

## Frontend

Public routes (00-architecture §6): `/v/:slug`.

- **Venue page** (`/v/:slug`): fetch via `useCall('...get_public_venue', {slug})`.
  - Hero: cover image + `venue_name` + city; gallery strip; `description` and `rules`
    (rendered rich text); contact.
  - **Resource selector** (tabs or `Select`) + **date picker** (default today; disable past
    dates).
  - **Slot grid**: on resource+date change, `useCall('...get_slots', {resource, date})`;
    render a responsive grid of slot chips showing time range + price. Available chips are
    **multi-selectable** (toggle to add/remove from a cart); booked/past chips are
    disabled/greyed. The cart may span **multiple resources and dates** within this venue.
  - **Selection cart**: a running client-side cart of selected slots with a sticky summary
    ("N slots · ₹total"). Prices shown are the server values from `get_slots` (re-validated on
    hold in Phase 3). CTA "Book N slot(s)" → Phase 3 checkout with the whole selection.
  - Loading & empty states (`ScrollArea`, skeletons); "Closed on this date" message when the
    day yields no slots.
- **Styling:** clean public look (not `DesktopShell`); semantic tokens; mobile-first (most
  shares open on phones). No auth required.
- The "Book" CTA is present but wired in Phase 3 (can route to `/v/:slug/book` carrying the
  selected slots as a stub).

## Acceptance criteria

- Opening `/v/:slug` of a Published venue shows its details, gallery, rules, and resources.
- Selecting a resource + date lists slots whose prices match the pricing rules (e.g. weekend
  evening = base + weekend + peak surcharges).
- A date marked `Closed` (exception) or a weekday with `is_open = 0` yields no slots with a
  clear message; a `Special Hours` exception overrides the weekly hours.
- Today's already-passed slots are not shown.
- A Draft/Unpublished venue's slug returns "not available"; guest cannot read Venue DocType
  directly (verify: `get_slots` on a resource of an unpublished venue is rejected).

## Out of scope (later phases)

Creating a hold/booking and payment (Phase 3), reviews display feeding `avg_rating` (Phase 4),
marketplace browse/search (Phase 5).

## Implementation notes (reconciled)

- `engine/slots.py::_hours_for` resolves the day's open/close/duration once (exception wins over
  the weekly row); midnight-crossing adds 24h to close and `_format` wraps times mod 24h, so a
  post-midnight slot's `start` is e.g. `00:00:00` while `booking_date` stays the opening date.
- `api/public.py::_assert_public_resource` guards `get_slots` (resource `Active` + venue
  `Published`); `get_public_venue` returns gallery + safe fields only, `avg_rating`/`review_count`
  hard-coded `0` until Phase 4.
- Frontend split: `VenueHero` / `SlotGrid` / `SelectionCart` + `format.js`; the client-side cart
  spans resources & dates. **Date picker is a native `<input type="date">`** (min = today) rather
  than frappe-ui `DatePicker` — reliable and automation-friendly.
- The **Book CTA routes to `/v/:slug/book`, a stub** (`BookStub.vue`) that reads the selection from
  `history.state`; the real hold + mock-payment checkout is Phase 3.
- `prose` typography classes are present but no-op (no `@tailwindcss/typography` plugin); rich-text
  `description`/`rules` still render via `v-html`.
