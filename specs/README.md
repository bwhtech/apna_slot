# ApnaSlot — Product & Spec Index

ApnaSlot is a **multi-tenant, slot-based venue booking platform** built on **Frappe
Framework** with a **Frappe UI (Vue 3)** front end. Anyone can sign up, list one or more
venues (turf grounds, courts, halls, rooms), define bookable slots with availability and
pricing, and publish a shareable public link. Customers open that link, browse the venue,
pick a slot, pay (mock gateway for now), and receive a confirmed booking that **blocks the
slot** so no one else can take it.

## Personas

| Persona | Who | How they access | Frappe identity |
|---|---|---|---|
| **Publisher** | Owns/manages venues; defines slots, availability, rules, pricing; publishes listings | Authenticated publisher app | User with **Venue Publisher** role |
| **Customer** | Books a slot on a public link | Public page, no login required; may create an account after booking | Guest → optionally **Website User** |
| **Platform Admin** | Operates the platform | Frappe Desk | **System Manager** |

## Glossary

- **Venue** — a listed property/location owned by one publisher (e.g. "SmashArena").
- **Resource** — an independently bookable unit inside a venue (e.g. "Court A"). A venue has
  one or more resources; two resources can be booked for the same time simultaneously.
- **Slot** — a concrete bookable time window on a resource for a date, derived from the
  venue's weekly template (e.g. `Court A · 2026-08-10 · 18:00–19:00`).
- **Weekly template** — per-weekday operating hours + slot length that generate slots.
- **Exception** — a specific date that overrides the template (Closed or Special Hours).
- **Pricing rule** — an additive surcharge on the base price for a day-type/time-band.
- **Hold** — a temporary 10-minute lock created when a customer starts checkout.
- **Booking** — the record of one reserved slot; when Confirmed it blocks the slot.
- **Booking Order** — one or more bookings (slots) placed and paid together in a single
  checkout; held / confirmed / expired as a unit.

## Locked product decisions

| Area | Decision |
|---|---|
| Resource model | Venue → **multiple bookable Resources**; slots & bookings attach to a Resource |
| Multi-slot booking | A customer can book **multiple slots in one checkout** → one **Booking Order**, one payment, all-or-nothing |
| Availability & pricing scope | Defined **at Venue level** (shared across its resources) in MVP; per-resource custom hours deferred |
| Customer auth | **Guest checkout** (name/phone/email) + **optional account** offered after booking |
| Availability model | **Weekly template** (per-weekday open/close + slot length) **+ date exceptions** |
| Pricing model | **Additive**: `base_price` + surcharges by day-type (weekday/weekend) and time-band |
| Double-booking prevention | **10-minute hold + auto-expiry**, backed by a DB **unique index** on the slot key |
| Discovery | **Shareable links** in MVP; browse/search marketplace deferred |
| MVP extras | **Email confirmations, reviews/ratings, publisher dashboard** (customer cancellation deferred) |
| Monetization | **No commission** in MVP (publisher credited full amount) |

## Phases

Each phase is an independently shippable slice. Build in order; each assumes the previous.
**Phase 0 is the tracer bullet** — the thinnest thread through every layer, built first to
de-risk the architecture before the fuller phases widen it.

| Phase | Spec | Outcome |
|---|---|---|
| **0** | [phase-0-tracer-bullet.md](phase-0-tracer-bullet.md) | Thinnest end-to-end thread: Desk-seeded venue → public page → hold (unique-index lock) → mock confirm blocks the slot |
| **1** | [phase-1-publisher-venue-management.md](phase-1-publisher-venue-management.md) | Publisher creates & publishes a venue with resources, availability, pricing |
| **2** | [phase-2-public-venue-availability.md](phase-2-public-venue-availability.md) | Public link shows the venue + live slot availability & prices |
| **3** | [phase-3-booking-locking-payment.md](phase-3-booking-locking-payment.md) | End-to-end booking of one or **multiple slots** with slot locking + mock payment |
| **4** | [phase-4-notifications-reviews-dashboard.md](phase-4-notifications-reviews-dashboard.md) | Email confirmations, reviews, publisher dashboard — **MVP complete** |
| **5** | [phase-5-roadmap-deferred.md](phase-5-roadmap-deferred.md) | Post-MVP, sequenced 5.1–5.8: marketplace, My Bookings, notification channels, real payments, cancellation/refunds, commission, per-resource schedules, hardening |

**Shared reference:** [00-architecture.md](00-architecture.md) — the full data model, roles &
permissions, slot-locking design, pricing engine, API surface, and frontend architecture that
every phase points back to.

## Environment

- App: `apna_slot` · Module: `Apna Slot` · Site: `apnaslot.localhost`
- Bench already has `payments`, `razorpay_frappe`, `payu` — the real gateway (Phase 5) drops
  in behind the mock without changing the booking flow.
