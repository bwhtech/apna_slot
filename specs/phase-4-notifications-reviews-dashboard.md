# Phase 4 — Notifications, Reviews & Publisher Dashboard

**Goal.** Round out the MVP with the three extras chosen for launch: **email confirmations**,
**reviews & ratings**, and a **publisher dashboard**. After this phase the MVP is complete.

Depends on: Phase 3 (Confirmed bookings exist) and [00-architecture.md](00-architecture.md)
§1.7 (Venue Review), §4 (dashboard API).

## Part A — Email confirmations

**User stories:** on a confirmed order the customer gets one confirmation email covering all
its slots; the publisher gets a "new booking" notification email.

**Backend:**
- Trigger on **Booking Order** → `Confirmed` (via `doc_events` Booking Order `on_update` in
  `hooks.py`, or at the end of `confirm_payment`). Send with `frappe.sendmail` (or a
  **Notification** DocType / Email Template for editable copy). **One email per order**, not per
  slot.
- **Customer email** → the order's `customer_email`: venue, the **list of booked slots**
  (resource/date/time each), order total, order id, venue address + rules.
- **Publisher email** → the venue's `publisher`: new-order summary with the slot list.
- Send in the background (`frappe.enqueue`) so payment confirmation stays snappy; guard against
  duplicate sends (only on the transition to Confirmed).

**Acceptance:** confirming a multi-slot order queues exactly one customer email and one
publisher email listing all slots; no email on Held/Expired/Cancelled.

## Part B — Reviews & ratings

**User stories:** after a confirmed booking a customer can leave a **star rating** (Frappe
`Rating` field) + comment; the venue page shows the average rating and reviews.

**Backend:**
- `Venue Review` DocType (00-architecture §1.7), `booking` unique (one review per booking).
- `create_review(booking, rating, comment)` (`api/public.py`, guest allowed but **gated**):
  the booking line must exist, be `Confirmed`, and belong to this customer via its **order**
  (match session user or the order's email/token), and not already reviewed. Sets
  `reviewer_name` from the order.
- Extend `get_public_venue` (Phase 2) to compute `avg_rating` (mean of the `Rating` fractions)
  + `review_count` and return the latest `Published` reviews. `create_review` accepts a star
  value and stores it in the `Rating` field.

**Frontend:**
- On the confirmation page and/or a "leave a review" link, a rating widget (stars) + comment
  `FormControl` → `create_review`.
- Venue page (`/v/:slug`) shows average rating, review count, and a reviews list.

**Acceptance:** a Confirmed booking can post one review; a second attempt on the same booking
is rejected; the venue page's average and count update; a non-confirmed booking cannot review.

## Part C — Publisher dashboard

**User stories:** a publisher sees their upcoming bookings and revenue at a glance.

**Backend:**
- `get_publisher_dashboard()` (`api/publisher.py`, Venue Publisher only, scoped to the
  session user's venues): totals (bookings today / this week, revenue this week / month from
  Confirmed bookings), upcoming bookings, and a per-venue breakdown. Revenue = sum of
  `amount` on Confirmed bookings (no commission in MVP → publisher revenue = gross).

**Frontend:**
- **Dashboard** route (`/manage/dashboard`, 00-architecture §6 — the publisher SPA lives under
  `/manage`, not `/app` which is Frappe Desk): stat tiles (today's bookings, week revenue,
  upcoming count) + upcoming bookings list + per-venue breakdown.
- **Bookings** route (`/manage/bookings`): list of the publisher's booking lines filterable by
  venue and status (`frappe.client.get_list('Booking', …)`, permission-scoped by §5); multi-slot
  orders are grouped by their `order` link.

**Acceptance:** dashboard shows only the logged-in publisher's numbers; revenue matches the sum
of that publisher's Confirmed bookings; another publisher sees different figures; bookings list
excludes other publishers' bookings.

## Out of scope (later phases)

Customer self-cancellation & refunds, SMS/WhatsApp notifications, customer "My Bookings" account
area, exportable reports — see [phase-5-roadmap-deferred.md](phase-5-roadmap-deferred.md).
