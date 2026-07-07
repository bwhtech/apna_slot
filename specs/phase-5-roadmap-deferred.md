# Phase 5 — Roadmap / Deferred

Explicitly **out of the MVP** (Phases 1–4). Captured here so the MVP schema stays forward-
compatible. Not ordered; pick per demand. Each references how the MVP already leaves room.

## 1. Real payment gateway

Swap the mock for a real gateway using the bench's existing **`payments`** / **`razorpay_frappe`**
(or `payu`) app. The `Payment Transaction` DocType (00-architecture §1.6) already carries
`gateway` / `gateway_ref` and is the only integration seam. `confirm_payment` becomes a
verify-signature/callback step instead of a pass-through; `hold_slot` still creates the Pending
payment. Booking flow and slot locking are unchanged.

## 2. Customer self-cancellation & refunds

Per-venue cancellation policy (e.g. free > 24h before start), a customer "Cancel booking"
action, and a refund path (dependent on real payments). On cancel: Booking → `Cancelled`,
`slot_key` rewritten to the inactive form (§2) → slot frees immediately. Add `cancelled_on`,
`refund_status`, and policy fields on Venue.

## 3. Marketplace browse & search

A public homepage listing all Published venues with filters (city, sport/category, date
availability) and venue search — beyond the shareable-link discovery of the MVP. Reuses the
existing public APIs; adds a `search_venues(...)` endpoint and public browse routes.

## 4. Platform monetization

Commission or fees introduced in 00-architecture's decisions as "none for MVP". Options:
per-booking % commission, flat convenience fee, or publisher subscription. Adds platform-fee /
net-payout fields on Booking or Payment and a payout ledger; pairs with real payments.

## 5. Per-resource custom schedules

MVP shares availability + pricing at the venue level. Allow a resource to **override** the
venue's weekly template, exceptions, or pricing (e.g. a premium court with different hours or
price). Move (or duplicate) the availability/pricing child tables onto `Venue Resource`, with
"inherit from venue" as the default.

## 6. Customer account area ("My Bookings")

The MVP already supports optional account creation and links `customer` on bookings. Build a
customer-facing area to view upcoming/past bookings, re-book, and manage profile.

## 7. Additional notification channels

SMS / WhatsApp booking confirmations and reminders (India-common for turf), reminder before
slot start, and publisher digest emails. Extends the Phase 4 email trigger with more channels.

## 8. Operational hardening (as needed)

- Admin moderation/approval before a venue goes public.
- Multi-currency / locale beyond INR.
- Recurring bookings (book the same slot weekly).
- Waitlist for fully-booked slots.
- Analytics exports / reports for publishers.
