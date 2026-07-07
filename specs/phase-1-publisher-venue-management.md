# Phase 1 — Publisher: Venue Listing & Management

**Goal.** A person signs up as a publisher, creates a venue with resources, description,
rules, gallery, weekly availability, date exceptions, and pricing rules, then publishes or
unpublishes it. This lays the venue-side schema, roles, and publisher app. **Not yet publicly
bookable** — Phases 2–3 add that.

Depends on: [00-architecture.md](00-architecture.md). Reuses its Venue / Venue Resource /
child-table definitions, roles, and permission model.

## User stories

- As a visitor I can sign up and land in the publisher app with the **Venue Publisher** role.
- As a publisher I can create a venue and edit its details, rules, and gallery.
- As a publisher I can add/remove **resources** (courts/grounds) under a venue.
- As a publisher I can set **weekly availability** (per-weekday hours + slot length) and mark
  **exception dates** (closed / special hours).
- As a publisher I can define **pricing rules** (base price + day-type/time-band surcharges).
- As a publisher I can **publish** a venue (get a shareable slug) and **unpublish** it.
- As a publisher I only ever see **my own** venues, resources, and (later) bookings.

## Backend

**DocTypes** (define + `bench --site apnaslot.localhost migrate`): `Venue`, `Venue Resource`,
and child tables `Venue Gallery`, `Venue Weekly Availability`, `Venue Availability Exception`,
`Venue Pricing Rule` — exactly as specified in 00-architecture §1.

**Role & signup:**
- Create the **Venue Publisher** role.
- Signup: reuse Frappe's built-in signup / `frappe.core.doctype.user`. On first login (or a
  small onboarding endpoint) assign the Venue Publisher role. Simplest: a signup handler
  (`doc_events` on User `after_insert`, or a whitelisted `signup_as_publisher`) that adds the
  role. Keep the door open for admins to create publishers too.

**Venue controller (`venue.py`):**
- `validate`: set `publisher = frappe.session.user` if new; generate a unique `slug` from
  `venue_name` (slugify + numeric suffix on collision); require `base_price`.
- Publish state machine: `publish()` → set `status = Published`, `published_on = now()` (guard:
  must have ≥1 Active resource and ≥1 open weekday); `unpublish()` → `status = Unpublished`.
  Expose as document methods called from the UI (frappe-ui `useCall` to a thin whitelisted
  wrapper, or standard workflow buttons).
- Default-seed the 7 `weekly_availability` rows (Mon–Sun) on new venue for a friendly editor.

**Permissions:** implement `apna_slot.permissions.venue_query` and `venue_resource_query`
(scope to `publisher = frappe.session.user`; resources join through their venue) and register
in `hooks.py` `permission_query_conditions` + `has_permission` (00-architecture §5).

## Frontend

Publisher SPA routes (00-architecture §6): `/app` and `/app/venues/:name`.

- **Auth gate:** unauthenticated → redirect to Frappe login; authenticated non-publisher →
  prompt/assign publisher role.
- **My Venues** (`/app`): `DesktopShell` + `List`/`ListRow` of the publisher's venues (name,
  city, status badge, resource count). "New Venue" → `Dialog` with `FormControl` for name →
  creates via `useDoc`/`useCall`, routes to editor. Data via `useList('Venue', …)`.
- **Venue editor** (`/app/venues/:name`): `useDoc('Venue', name)` with sections:
  - **Details** — `venue_name`, `city`, `address`, `contact_phone`, `base_price`; `Editor`
    (from `frappe-ui/editor`) for `description` and `rules`; cover image upload.
  - **Gallery** — add/remove images (`gallery` child rows).
  - **Resources** — inline list to add/rename/toggle resources (`Venue Resource` docs linked to
    this venue).
  - **Availability** — 7 weekday rows (open/close/slot length, `is_open` toggle) + an
    exceptions sub-list (date, type, hours).
  - **Pricing** — base price + a table of pricing rules (label, day-type, time band, surcharge).
  - **Publish** — status pill + Publish/Unpublish button (`dialog.confirm`), and the shareable
    URL (`/v/:slug`) shown with copy-to-clipboard once Published.
- Writes use `immediate: false` + explicit `submit()` (frappe-ui rule 5).

## Acceptance criteria

- A new user can become a publisher and reach `/app`.
- Creating a venue auto-generates a unique slug; two venues named the same get distinct slugs.
- A venue with resources + open weekdays + base price can be Published; `published_on` set;
  shareable URL shown. Missing resource or all-closed week blocks publish with a clear error.
- Publisher A cannot see Publisher B's venues/resources (verify via `useList` and via
  `bench --site apnaslot.localhost console` permission check).
- Weekly availability, exceptions, and pricing rules persist and reload correctly in the editor.

## Out of scope (later phases)

Public rendering (Phase 2), slot generation & booking (Phases 2–3), per-resource custom hours
(Phase 5), dashboard/analytics (Phase 4).
