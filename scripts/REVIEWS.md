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
