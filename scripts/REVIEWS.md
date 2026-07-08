# QA Review — Phase 5.2 Customer "My Bookings"

**Commit:** `a5e98e1` — feat: implement Phase 5.2 customer "My Bookings"
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ DONE — shipped; all 6 findings resolved in follow-up (see Resolution).

---

## Scope reviewed

`apna_slot/api/customer.py` (`get_my_bookings`, `_my_confirmed_orders`, `_venue_card`,
`_order_lines`, `_split_by_time`, `_is_upcoming`, `_first_slot`, `_slot_datetime`),
`hooks.py` (`/my/<path>` website route rule), `tests/test_customer_api.py` (4 new tests),
`frontend/src/customer.js`, `frontend/src/pages/MyBookings.vue`, `frontend/src/pages/MyShell.vue`,
`frontend/src/router.js`.

## Verification done

- **Unit/integration:** `run-tests --module apna_slot.tests.test_customer_api` → **4/4 green**.
  Full app suite `run-tests --app apna_slot` → **57/57 green** — no regression. Confirms commit claims.
- **Scoping proof:** `customer` is `Link → User`; Booking Order read perms are System Manager +
  Venue Publisher only. `frappe.get_all` ignores permissions by default, so the guard rests
  **entirely** on the explicit `filters={"customer": frappe.session.user}` — verified correct. The
  commit message's "ignore_permissions" wording is effectively accurate (get_all implies it).
- **Isolation:** `test_cross_customer_isolation` — bob sees only his 1 upcoming (0 past), never
  alice's 1+1. A broken filter would surface 2 upcoming / 1 past. Leak caught by count.
- **Guest:** `test_guest_is_rejected` → `frappe.PermissionError`. Confirmed.
- **Datetime split:** `_slot_datetime` builds naive local datetime from `booking_date`+`start_time`,
  compared to `now_datetime()` (both system-tz naive) — consistent. `end_time` is auto-set by
  `Booking.validate`, so fixtures/UI carry it (no "null" render).

## What is correct

- Own-data-only guard is sound: explicit `customer` filter + auth gate; no injection (dict filter
  is parameterized); guest thrown before any query.
- `_order_lines` / `_venue_card` trust the already-scoped `order.name` — safe (venue is public data).
- Frontend `clockTime`/`money` handle the API payload; `session.fullName || session.user` falls back
  cleanly. `customerGuard` mirrors the proven `manageGuard` login-redirect pattern.
- `/my/bookings` deep-link/refresh works — `/my/<path>` rule serves the SPA.
- Confirmed-only + upcoming/past split by first slot is coherent for the slice.

---

## Findings (all non-blocking)

### 1. 🟠 MEDIUM — Shipped page has zero UI entry points (user story unreachable)
`grep` for `my/bookings` / `MyBookings` across `frontend/src` finds **no `router-link`** anywhere
outside the route def. `MyShell.vue` header links only to `/`. Browse header and the post-booking
`Confirmation.vue` never link to it. So "a logged-in customer views their bookings" is only reachable
by hand-typing the URL — the shipped user story isn't actually navigable in the product.
**Fix:** add one link (Browse header when authenticated, and/or a "View my bookings" link on the
confirmation page). Likely a deliberate "thinnest slice" deferral, but it's a one-line follow-up.

### 2. 🟡 LOW/MEDIUM — N+1 query pattern reintroduced (the exact smell 5.1 finding #1 just fixed)
`customer.py:29,37,43` — `_my_confirmed_orders` runs one `_venue_card` **per order** + one
`_order_lines` **per order** + one `get_value("resource_name")` **per line**, and there is **no
limit/pagination** on the customer's orders. Lower blast radius than 5.1's guest search (auth-gated,
self-scoped, bounded by one customer's history) — but it grows with booking history and reloads
every order on each visit, and it's the same pattern the team just grouped away in 5.1.
**Fix:** batch venue + resource_name lookups (single `get_all` with `IN`), add a `limit` when history widens.

### 3. 🟡 LOW — `_first_slot` crashes on a line-less order
`customer.py:64` — `min(_slot_datetime(line) for line in order["lines"])` raises `ValueError` on an
empty `lines`, 500-ing the whole endpoint. `_is_upcoming` tolerates it (`any([])` → past), but the
sort key does not. A Confirmed order normally has ≥1 line, so this needs data inconsistency to fire —
still unguarded. **Fix:** skip/park orders with no lines, or default the sort key.

### 4. 🟡 LOW — API error is swallowed into the empty state
`MyBookings.vue:14` — `onMounted` uses `try/finally` with **no `catch`**. A mid-session failure
(e.g. session expired after guard passed) leaves `data` at `{upcoming:[],past:[]}`, so the UI shows
"No upcoming bookings yet." — masking the error as an empty account. **Fix:** add `catch` → error state.

### 5. 🔵 NIT — `confirmed_on` selected but never used
`customer.py:27` — fetched into every order payload; neither the API nor `MyBookings.vue` reads it.
Dead field. **Fix:** drop it, or render it.

### 6. 🔵 NIT — `/my` (bare) has no route or rule
`hooks.py` adds only `/my/<path>` (manage got both `/manage` **and** `/manage/<path>`); vue-router
has only `/my/bookings`. Visiting `/my` 404s. Not linked, so harmless — just inconsistent.

---

## Verdict

Thinnest-slice goal met on the backend and page: scoping is correct, guest is rejected, cross-customer
isolation holds, 57/57 tests green. No security, data-leak, or correctness defect blocks shipping.
The one finding worth acting on before calling the *user story* done is #1 — the feature exists but is
undiscoverable in the UI. #2 (N+1) should be batched when the order list widens, consistent with the
5.1 fix. Everything else is LOW/nit.

---

## Resolution (all findings fixed)

- **#1** — added UI entry points: `Browse.vue` header shows a **"My bookings"** link when
  `session.authenticated` (loads session on mount), and `Confirmation.vue` shows a **"View my
  bookings"** link once the account is linked. The user story is now navigable in-product.
- **#2** — `_my_confirmed_orders` no longer runs per-order/per-line queries. It batches into three
  bulk `get_all(... "in" ...)` calls — `_venue_cards`, `_lines_by_order`, `_resource_names` — and
  adds `limit=ORDER_LIMIT (100)`. No N+1; bounded page. (Venue `name` is int but the Booking Order
  `venue` link comes back as a string, so card keys are normalized with `str()`.)
- **#3** — `_first_slot(order, fallback)` returns `min(slots) if slots else fallback` (the `now`
  from `_split_by_time`), so a line-less order no longer 500s the endpoint on `min([])`.
- **#4** — `MyBookings.vue` `onMounted` gains a `catch` that sets an `error` flag; a load failure now
  renders a red "Could not load your bookings" state instead of masquerading as an empty account.
- **#5** — dropped the unused `confirmed_on` from the order payload.
- **#6** — added `{"from_route": "/my", "to_route": "v"}` in `hooks.py` and a `/my → /my/bookings`
  vue-router redirect; visiting bare `/my` no longer 404s.

4/4 `test_customer_api` green, full app 57/57 green, frontend rebuilt.

---

---

# QA Review — Phase 5.1 Marketplace Browse & Search

**Commit:** `fef8124` — feat: implement Phase 5.1 marketplace browse & search
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ DONE — shipped; all 4 findings resolved in follow-up `fef8124`+ (see Resolution)

---

## Scope reviewed

`apna_slot/api/public.py` (`search_venues`, `_text_filters`, `_venue_card`, `list_cities`),
`hooks.py` (`home_page = "v"`), `test_public_api.py` (4 new tests),
`frontend/src/pages/Browse.vue`, `frontend/src/pages/browse/VenueCard.vue`, `router.js`.

## Verification done

- **Unit/integration:** `bench run-tests --module apna_slot.tests.test_public_api` → **9/9 green** (4 new).
- **Live API:** `list_cities` → `["Bengaluru","Jagdalpur","Mumbai"]`; `search_venues` returns
  Published-only card payloads with `avg_rating`/`review_count`, **no `publisher` / draft leak**.
- **Home page:** `/` serves the SPA (title `ApnaSlot`, `#app`, frontend bundle) → HTTP 200.
  `/app` still 301→`/desk` for system users, so `home_page = "v"` does **not** break desk access.
- Draft-hidden, city-filter, and text-search paths all covered by tests + confirmed live.

## What is correct

- Published-only guard holds under text search: `filters={"status":"Published"}` AND `or_filters`
  combine as AND in Frappe, so `q` never surfaces drafts (test proves it).
- Card payload leaks nothing sensitive — no `publisher`, no draft fields.
- `like` value is parameterized by Frappe → no SQL injection via `q`.
- `list_cities` correctly excludes null/empty city (`["is","set"]`) and de-dupes.
- Frontend collapses empty `city`/`q` to `undefined` — no spurious empty-string filters.

---

## Findings (non-blocking)

### 1. 🟠 MEDIUM — N+1 review query + unbounded `page_length` (guest-facing amplification)
`public.py:106,116` — `search_venues` runs one `_review_summary` query **per venue** in the page,
and `page_length` has **no upper bound**. A guest can call
`search_venues(page_length=100000)` and force ~100k review queries in one request — a cheap DB
amplification / mild DoS vector on an `allow_guest` endpoint. `_review_summary` also fetches every
review row (name/comment/creation) per venue just to compute an average the card discards.
**Fix:** cap `page_length` (e.g. `min(int(page_length), 50)`); compute avg/count with a single
`GROUP BY` aggregate over all venues in the page instead of a per-venue call.

### 2. 🟠 MEDIUM — Search input has no debounce + stale-response race
`Browse.vue:19` — `watch([city, query], load)` fires `load()` on **every keystroke**, so typing
"mumbai" issues 6 requests (each triggering finding #1's N+1). Responses can also resolve
out of order — a slower earlier request can overwrite the latest results with stale data.
**Fix:** debounce the query watcher (~300ms) and guard against stale responses (drop a response
whose request is no longer the latest, e.g. a request token/sequence check).

### 3. 🟡 LOW — `page_length` is deprecated in `frappe.get_all`
`public.py:104` — test run emits `V17FrappeDeprecationWarning: The 'page_length' parameter is
deprecated. Use 'limit' instead.` Works today, breaks on v17.
**Fix:** rename to `limit` in the `get_all` call.

### 4. 🟡 LOW — `money()` ignores the card's `currency`
`VenueCard.vue` / `format.js:1` — card payload carries `currency`, but `money()` hardcodes `₹`.
Harmless while every venue is INR, but a non-INR venue would render the wrong symbol.
**Fix:** either drop `currency` from the card payload, or have `money()` honor it.

---

## Verdict

Thinnest-slice goal met: guest browse + city filter + text search are live, Published-only,
leak-free, tested, and confirmed end-to-end. No correctness or security defect blocks shipping.
Findings #1 and #2 (N+1 + unbounded page + no debounce) should be addressed when pagination/
filters widen in the next slice, since that is exactly when the query volume grows.

---

## Resolution (all findings fixed)

- **#1** — `search_venues` now caps `page_length` at `MAX_PAGE_LENGTH = 50` and replaces the
  per-venue `_review_summary` calls with one grouped query `_review_summaries` (`Avg`/`Count`
  `GROUP BY venue`). No more N+1 and no guest-facing amplification. Verified live:
  `_review_summaries(["274","275"])` → `{274: 4.0/1, 275: 4.5/2}` (matches the old per-venue path).
- **#2** — `Browse.vue` splits the watcher: `city` loads immediately, `query` is debounced 300ms.
  `load()` guards against stale responses via a monotonic `latest` token (out-of-order responses
  dropped).
- **#3** — `get_all` now passes `limit=` instead of the deprecated `page_length=`; the
  `V17FrappeDeprecationWarning` is gone from the test run.
- **#4** — dropped the unused `currency` field from the card payload (the card renders only
  `base_price` via `money()`), so no INR/non-INR symbol mismatch is possible.

9/9 `test_public_api` green after the changes; frontend rebuilt.
