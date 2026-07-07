"""Guest-facing booking APIs.

Every endpoint allows guests and only ever exposes ``Published`` venue data via
explicit filters + ``ignore_permissions``. Prices are recomputed server-side on
hold; the client never posts a price.
"""

import frappe
from frappe import _
from frappe.utils import add_to_date, now_datetime

from apna_slot.engine.slots import get_slots_for

HOLD_MINUTES = 10


@frappe.whitelist(allow_guest=True)
def get_public_venue(slug: str):
	name = frappe.db.get_value("Venue", {"slug": slug, "status": "Published"})
	if not name:
		frappe.throw(_("This venue is not available."), frappe.DoesNotExistError)

	venue = frappe.get_cached_doc("Venue", name)
	resources = frappe.get_all(
		"Venue Resource",
		filters={"venue": name, "status": "Active"},
		fields=["name", "resource_name", "category"],
		order_by="sort_order asc, creation asc",
	)
	return {
		"venue": _public_venue_payload(venue),
		"resources": resources,
	}


def _public_venue_payload(venue):
	"""Only fields safe for guests — never ``publisher`` or draft-only data."""
	return {
		"name": venue.name,
		"venue_name": venue.venue_name,
		"slug": venue.slug,
		"city": venue.city,
		"address": venue.address,
		"description": venue.description,
		"rules": venue.rules,
		"cover_image": venue.cover_image,
		"contact_phone": venue.contact_phone,
		"base_price": venue.base_price,
		"currency": venue.currency,
		"gallery": [{"image": row.image, "caption": row.caption} for row in venue.gallery],
		"avg_rating": 0,  # Phase 4
		"review_count": 0,  # Phase 4
	}


@frappe.whitelist(allow_guest=True)
def get_slots(resource: str, date: str):
	_assert_public_resource(resource)
	return get_slots_for(resource, date)


def _assert_public_resource(resource):
	"""Reject slots for inactive resources or non-Published venues (no data leak)."""
	row = frappe.db.get_value("Venue Resource", resource, ["venue", "status"], as_dict=True)
	if not row or row.status != "Active":
		frappe.throw(_("This resource is not available."), frappe.DoesNotExistError)
	if frappe.db.get_value("Venue", row.venue, "status") != "Published":
		frappe.throw(_("This venue is not available."), frappe.DoesNotExistError)


@frappe.whitelist(allow_guest=True)
def hold_slots(venue: str | int, slots: list | str, customer: dict | str):
	"""Hold one or more slots as a single all-or-nothing Booking Order.

	Phase 0 sends a single-element ``slots`` list, but the list shape is the
	contract from day one. On a slot-key collision the whole order rolls back
	and ``{ok: False, reason: "slots_taken"}`` is returned.
	"""
	slots = frappe.parse_json(slots)
	customer = frappe.parse_json(customer)

	frappe.db.savepoint("hold_slots")
	try:
		order = _create_order(venue, customer)
		total = _create_lines(order, venue, slots)
	except frappe.UniqueValidationError:
		frappe.db.rollback(save_point="hold_slots")
		return {"ok": False, "reason": "slots_taken"}

	payment = _create_payment(order, total)
	order.db_set("total_amount", total)
	order.db_set("payment", payment.name)

	return {
		"ok": True,
		"order": order.name,
		"payment": payment.name,
		"total_amount": total,
		"hold_expires_at": order.hold_expires_at,
	}


@frappe.whitelist(allow_guest=True)
def confirm_payment(payment: str):
	"""Mock gateway: mark the payment Success and confirm the order + all lines."""
	pay = frappe.get_doc("Payment Transaction", payment)
	pay.status = "Success"
	pay.paid_on = now_datetime()
	pay.gateway_ref = f"MOCK-{pay.name}"
	pay.save(ignore_permissions=True)

	order = frappe.get_doc("Booking Order", pay.order)
	order.status = "Confirmed"
	order.save(ignore_permissions=True)
	for line in frappe.get_all("Booking", filters={"order": order.name}, pluck="name"):
		booking = frappe.get_doc("Booking", line)
		booking.status = "Confirmed"
		booking.save(ignore_permissions=True)

	return {"ok": True, "order": order.name, "status": order.status}


def _create_order(venue, customer):
	order = frappe.new_doc("Booking Order")
	order.venue = venue
	order.customer_name = customer.get("name")
	order.customer_phone = customer.get("phone")
	order.status = "Held"
	order.hold_expires_at = add_to_date(now_datetime(), minutes=HOLD_MINUTES)
	order.insert(ignore_permissions=True)
	return order


def _create_lines(order, venue, slots):
	total = 0
	for slot in slots:
		resolved = _resolve_slot(slot)
		booking = frappe.new_doc("Booking")
		booking.order = order.name
		booking.venue = venue
		booking.resource = slot["resource"]
		booking.booking_date = slot["date"]
		booking.start_time = slot["start"]
		booking.end_time = resolved["end"]
		booking.status = "Held"
		booking.amount = resolved["price"]
		booking.insert(ignore_permissions=True)  # slot_key unique index enforces the lock
		total += resolved["price"]
	return total


def _resolve_slot(slot):
	for candidate in get_slots_for(slot["resource"], slot["date"]):
		if candidate["start"] == slot["start"]:
			return candidate
	frappe.throw(_("Selected slot is not available."))


def _create_payment(order, total):
	payment = frappe.new_doc("Payment Transaction")
	payment.order = order.name
	payment.amount = total
	payment.gateway = "Mock"
	payment.status = "Pending"
	payment.insert(ignore_permissions=True)
	return payment
