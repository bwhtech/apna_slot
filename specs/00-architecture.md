# 00 — Architecture (shared reference)

The single source of truth for the data model, permissions, and the two hard mechanisms
(slot locking, pricing). Phase specs reference this file instead of redefining schema.

All DocTypes live in the **Apna Slot** module of the `apna_slot` app. DocType folders are
created by `bench --site apnaslot.localhost migrate` after defining them in Desk (or by
committing the JSON) — never `mkdir` them.

---

## 1. Data model

### 1.1 Entity relationships

```mermaid
erDiagram
    USER ||--o{ VENUE : publishes
    VENUE ||--o{ VENUE_RESOURCE : has
    VENUE ||--o{ VENUE_GALLERY : "child · gallery"
    VENUE ||--o{ VENUE_WEEKLY_AVAILABILITY : "child · weekly_availability"
    VENUE ||--o{ VENUE_AVAILABILITY_EXCEPTION : "child · exceptions"
    VENUE ||--o{ VENUE_PRICING_RULE : "child · pricing_rules"
    VENUE_RESOURCE ||--o{ BOOKING : "booked as"
    BOOKING_ORDER ||--|{ BOOKING : "groups 1+ slots"
    BOOKING_ORDER ||--|| PAYMENT_TRANSACTION : "paid by"
    USER ||--o{ BOOKING_ORDER : "customer (optional)"
    VENUE ||--o{ VENUE_REVIEW : has
    VENUE_REVIEW ||--|| BOOKING : "proof of booking"
```

Design notes:
- **Availability + pricing sit on Venue** (all its resources share operating hours and price
  rules) while **bookings sit on Resource** (each resource books independently). Matches "3
  courts, same address & hours, booked independently" with minimal publisher setup.
  Per-resource custom hours is a Phase 5 item.
- **A Booking Order groups one or more Booking lines** so a customer can book **multiple slots
  in one checkout** and pay once. All lines share one venue and are held / confirmed / expired
  **atomically** (all-or-nothing).

### 1.2 Venue

Naming: **autoincrement** (`autoname = "autoincrement"` → integer `name`). The public URL uses
`slug`, not `name`.

| Field | Type | Notes |
|---|---|---|
| `venue_name` | Data | reqd |
| `publisher` | Link → User | reqd; set to `frappe.session.user` on insert; not editable by publisher |
| `slug` | Data | unique, reqd; auto-generated from `venue_name` (slugify + de-dupe) on validate |
| `status` | Select | `Draft`, `Published`, `Unpublished`; default `Draft` |
| `city` | Data | |
| `address` | Small Text | |
| `description` | Text Editor | publisher-controlled venue description |
| `rules` | Text Editor | publisher-controlled booking rules |
| `cover_image` | Attach Image | |
| `contact_phone` | Data | |
| `base_price` | Currency | reqd; per-slot base price |
| `currency` | Data | default `INR` |
| `published_on` | Datetime | read-only; set when status → Published |
| `gallery` | Table → Venue Gallery | |
| `weekly_availability` | Table → Venue Weekly Availability | ideally 7 rows (Mon–Sun) |
| `availability_exceptions` | Table → Venue Availability Exception | |
| `pricing_rules` | Table → Venue Pricing Rule | |

### 1.3 Child tables (all `istable: 1`)

**Venue Gallery** — `image` (Attach Image, reqd), `caption` (Data).

**Venue Weekly Availability** — one row per weekday:
| Field | Type | Notes |
|---|---|---|
| `weekday` | Select | `Monday`…`Sunday` |
| `is_open` | Check | default 1 |
| `open_time` | Time | |
| `close_time` | Time | may be past midnight (e.g. `01:00` = next day); see §3.3 |
| `slot_duration_minutes` | Int | default 60 |

**Venue Availability Exception** — date-level override:
| Field | Type | Notes |
|---|---|---|
| `date` | Date | reqd |
| `exception_type` | Select | `Closed`, `Special Hours` |
| `open_time` | Time | used when `Special Hours` |
| `close_time` | Time | used when `Special Hours` |

**Venue Pricing Rule** — additive surcharge:
| Field | Type | Notes |
|---|---|---|
| `label` | Data | e.g. "Weekend evenings" |
| `day_type` | Select | `All`, `Weekday` (Mon–Fri), `Weekend` (Sat–Sun) |
| `from_time` | Time | band start (inclusive) |
| `to_time` | Time | band end (exclusive) |
| `surcharge_amount` | Currency | added to base when a slot matches |

### 1.4 Venue Resource

Naming: `naming_series` = `RES-.#####`.

| Field | Type | Notes |
|---|---|---|
| `resource_name` | Data | reqd (e.g. "Court A") |
| `venue` | Link → Venue | reqd |
| `category` | Data | free text in MVP (e.g. "Football Turf", "Badminton") |
| `status` | Select | `Active`, `Inactive`; default `Active` |
| `sort_order` | Int | display order on public page |

### 1.5 Booking Order + Booking (line)

A **Booking Order** groups one or more **Booking** lines so a customer can book **multiple
slots in one go** and pay once. All lines in an order belong to the **same venue** and move
through their lifecycle **atomically together** (all-or-nothing). One order → one Payment.

**Booking Order** — naming `naming_series` = `BKO-.YYYY.-.#####`:

| Field | Type | Notes |
|---|---|---|
| `venue` | Link → Venue | reqd; all lines share this venue |
| `customer_name` | Data | reqd |
| `customer_phone` | Data | reqd |
| `customer_email` | Data | |
| `customer` | Link → User | optional (set if account exists/created) |
| `status` | Select | `Held`, `Confirmed`, `Cancelled`, `Expired`; default `Held` |
| `total_amount` | Currency | sum of line amounts; server-computed |
| `hold_expires_at` | Datetime | 10-min hold for the whole order |
| `payment` | Link → Payment Transaction | one payment per order |
| `confirmed_on` | Datetime | |
| `created_via` | Select | `Web`, `Admin`; default `Web` |

**Booking** (one slot line) — naming `naming_series` = `BKG-.YYYY.-.#####`:

| Field | Type | Notes |
|---|---|---|
| `order` | Link → Booking Order | reqd |
| `venue` | Link → Venue | reqd (denormalized from order) |
| `resource` | Link → Venue Resource | reqd |
| `booking_date` | Date | reqd |
| `start_time` | Time | reqd |
| `end_time` | Time | reqd (derived) |
| `slot_key` | Data | **unique index**; see §2 |
| `status` | Select | mirrors order: `Held`, `Confirmed`, `Cancelled`, `Expired` |
| `amount` | Currency | this slot's price; server-computed |

Customer identity lives on the **order**; each **line** carries only the slot + its price. A
line's `status` is kept in sync with its order so the per-line `slot_key` lock (§2) stays
correct. Active states = **Held** and **Confirmed** (they hold the slot); inactive =
Cancelled, Expired.

```mermaid
stateDiagram-v2
    [*] --> Held: hold_slots() — insert order + N lines (all-or-nothing)
    Held --> Confirmed: confirm_payment() — mock success
    Held --> Expired: expire_holds() — 10-min timeout
    Confirmed --> Cancelled: Phase 5 (customer cancel)
    Expired --> [*]
    Cancelled --> [*]
    note right of Held: every line slot_key active → slot locked
    note right of Expired: lines' slot_key rewritten → slots freed
```

### 1.6 Payment Transaction

Naming: `naming_series` = `PAY-.YYYY.-.#####`. Modeled to be swapped for the `payments`
app's Payment Gateway controller in Phase 5 without touching Booking.

| Field | Type | Notes |
|---|---|---|
| `order` | Link → Booking Order | reqd (one payment per order) |
| `amount` | Currency | reqd; equals the order's `total_amount` |
| `gateway` | Select | `Mock` (default), `Razorpay` (future) |
| `status` | Select | `Pending`, `Success`, `Failed`; default `Pending` |
| `gateway_ref` | Data | mock reference / real gateway txn id |
| `paid_on` | Datetime | |

### 1.7 Venue Review

Naming: `naming_series` = `REV-.#####`.

| Field | Type | Notes |
|---|---|---|
| `venue` | Link → Venue | reqd |
| `booking` | Link → Booking | reqd, **unique** (one review per booking) |
| `reviewer_name` | Data | |
| `customer` | Link → User | optional |
| `rating` | Rating | reqd; Frappe's 5-star **Rating** field (stored as a fraction 0–1) |
| `comment` | Small Text | |
| `status` | Select | `Published`, `Hidden`; default `Published` |

---

## 2. Slot locking — no double-booking

The invariant: **at most one active (Held/Confirmed) booking per `(resource, date, start)`**.

**Mechanism — unique index on `slot_key`:**

- Active booking → `slot_key = f"{resource}::{booking_date}::{start_time}"`.
- Inactive booking (Cancelled/Expired) → `slot_key = f"{resource}::{booking_date}::{start_time}::{name}"`
  (append the always-unique booking `name` so the row keeps a value but can never collide —
  avoids MariaDB empty-string/NULL subtleties).
- `slot_key` carries a **unique index** (`unique: 1` on the field, or an explicit index in a
  migration). Two concurrent holds on the same slot → the second `insert` raises an integrity
  error → that request loses the race cleanly.

**Where it's enforced:** in `hold_slots()` (§4) each line's `Booking.insert()` is guarded by
the unique index. A multi-slot order is **all-or-nothing**: on the first
`frappe.UniqueValidationError` / `pymysql.IntegrityError` the whole transaction rolls back (no
partial order) and the API returns which slot(s) were taken. No explicit table lock needed —
the DB does it.

**Hold expiry:** a scheduler job (`apna_slot.tasks.expire_holds`, cron `* * * * *`) finds
**Booking Orders** with `status = Held` and `hold_expires_at < now()`, sets the order **and all
its lines** to `Expired`, rewrites each line's `slot_key` to the inactive form (freeing every
slot), and marks the Payment `Failed`. Slot-generation (§3) also treats an
expired-but-not-yet-swept hold as free (defensive).

---

## 3. Pricing & slot-generation engines

Both are **server-authoritative**. The client never posts a price; it is recomputed on hold.

### 3.1 Price of a slot

```
price(slot) = venue.base_price
            + Σ rule.surcharge_amount
              for each venue pricing_rule where
                 day_type matches slot's weekday   (All | Weekday=Mon–Fri | Weekend=Sat–Sun)
              && rule.from_time <= slot.start_time < rule.to_time
```

Example: base ₹500, "Weekend" +₹200, "Peak 18:00–22:00" +₹300 → a Saturday 19:00 slot = ₹1000.

### 3.2 Slots for `(resource, date)`

1. `weekday = date.weekday()`; find the venue's `weekly_availability` row for that weekday.
2. Apply exceptions for `date`: `Closed` → no slots; `Special Hours` → override open/close.
   No exception and `is_open = 0` → no slots.
3. Step from `open_time` by `slot_duration_minutes` up to `close_time`, emitting
   `(start, end)` windows.
4. For each window compute `price` (§3.1) and `available` = no active Booking exists for
   `(resource, date, start)`.
5. Return `[{start, end, price, available}]`. Past slots (today, start < now) → excluded.

### 3.3 Midnight crossing

If `close_time <= open_time`, treat close as the next day (e.g. open 06:00, close 01:00 →
last slot ends 01:00 next day). Generation adds 24h to close when stepping; the slot's
`booking_date` stays the opening date.

---

## 4. API surface (whitelisted)

Public endpoints allow guest (`allow_guest=True`) and only ever expose `status = Published`
data via explicit filters + `ignore_permissions`.

| Endpoint | Auth | Purpose |
|---|---|---|
| `get_public_venue(slug)` | guest | Published venue payload: details, rules, gallery, active resources, avg rating |
| `get_slots(resource, date)` | guest | Slot list with price + availability (§3.2) |
| `hold_slots(venue, slots, customer)` | guest | `slots` = list of `{resource, date, start}`. Create Held **Booking Order** + one Booking line per slot (**all-or-nothing**) + Pending payment; returns order, lines, payment, `total_amount`, `hold_expires_at` |
| `confirm_payment(payment)` | guest (bound to order) | Mock: mark Success → Order + **all lines** Confirmed; triggers confirmation email (Phase 4) |
| `create_account_from_order(order, password)` | guest | Optional: create Website User, link `customer` on the order |
| `create_review(booking, rating, comment)` | guest/customer | Review gated on a Confirmed booking |
| `get_publisher_dashboard()` | Venue Publisher | Aggregates for the dashboard (Phase 4) |

Publisher **read** access to Venue / Venue Resource / Booking Order / Booking uses standard
permissioned DocType access through frappe-ui `useList` / `useDoc` (no bespoke endpoints
needed).

Suggested code layout: `apna_slot/apna_slot/api/public.py` (guest endpoints),
`.../api/publisher.py`, `apna_slot/apna_slot/engine/pricing.py` + `engine/slots.py`,
`apna_slot/tasks.py` (scheduler), `apna_slot/permissions.py` (query conditions).

---

## 5. Roles & permissions

**Roles:** `Venue Publisher` (new), `System Manager` (admin), `Guest`/`Website User`
(customers).

| DocType | Venue Publisher | Guest / Website User | System Manager |
|---|---|---|---|
| Venue | CRUD **own** (scoped by `publisher`) | none direct (public via API) | all |
| Venue Resource | CRUD own (via `venue.publisher`) | none direct | all |
| Booking Order | read orders on own venues | create via API only; read own if `customer = user` | all |
| Booking (line) | read lines on own venues | via API only; read own via order | all |
| Payment Transaction | read own | none (server-created) | all |
| Venue Review | read own venues' | create via API; public read via API | all |

**Enforcement:**
- `permission_query_conditions` hook (`apna_slot.permissions.venue_query`,
  `booking_order_query`, `booking_query`, …) restrict list/read to
  `publisher = frappe.session.user` (Booking Orders/lines join through `venue.publisher`).
- `has_permission` hook mirrors the condition for single-doc reads.
- Guests get **no** direct DocType read; every public read goes through a whitelisted API
  that filters to `Published` and uses `ignore_permissions=True` deliberately.

---

## 6. Frontend architecture

One **Vite + Vue 3 + frappe-ui** SPA at `apna_slot/frontend`, bootstrapped per the frappe-ui
`SETUP.md` (Tailwind **v3**, Vite **5**, `exports` subpaths, `optimizeDeps.exclude:
['frappe-ui']`, `app.use(FrappeUI)`, `vue-router`). Two route groups:

**Public (no auth):**
- `/v/:slug` — venue page: cover, gallery, description, rules, rating, resource + date picker,
  slot grid.
- `/v/:slug/book` — checkout: guest details, price summary, mock payment, hold countdown.
- `/v/:slug/confirmed/:booking` — confirmation + optional "create account".

**Publisher (Frappe login gated) — served under `/manage`** (`/app` is Frappe Desk; a website
route rule there would shadow it, so the publisher SPA lives at `/manage`):
- `/manage` — My Venues list.
- `/manage/venues/:name` — venue editor (details · resources · weekly availability · exceptions ·
  pricing · publish toggle).
- `/manage/bookings` — bookings calendar/list.
- `/manage/dashboard` — earnings & upcoming (Phase 4).

**Conventions (from frappe-ui skill):** `DesktopShell` frame for the publisher app; `List` /
`ListRow` for lists; `FormControl` / `TextInput` / `Select` / `Dialog` for forms; data via
`useList` / `useDoc` / `useCall` (never raw fetch/axios); `toast` + `dialog.confirm` for
one-shot UI; **semantic tokens only** (`bg-surface-*`, `text-ink-*`, `border-outline-*`);
color = `variant` + `theme`.

**Serving:** build assets emitted into `apna_slot/public/frontend`; `website_route_rules` in
`hooks.py` map both `/v/<path>` and `/manage/<path>` to the single built web page (`www/v.html`),
and vue-router dispatches by path. Publisher routes check session and redirect to Frappe login
when unauthenticated.

---

## 7. hooks.py touch-points (cumulative across phases)

- `scheduler_events` → cron `* * * * *`: `apna_slot.tasks.expire_holds` (Phase 3).
- `permission_query_conditions` + `has_permission` for Venue / Venue Resource / Booking Order /
  Booking / Venue Review (Phase 1+).
- `website_route_rules` for the SPA routes (Phase 1/2).
- `doc_events`: Booking Order `on_update` → send confirmation email when → Confirmed (Phase 4).
