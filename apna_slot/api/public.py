"""Guest-facing booking APIs.

Every endpoint allows guests and only ever exposes ``Published`` venue data via
explicit filters + ``ignore_permissions``. Prices are recomputed server-side on
hold; the client never posts a price.
"""

import frappe
from frappe import _
from frappe.utils import add_to_date, get_datetime, now_datetime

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

	Validates every slot is legal, then in one transaction creates the order and
	one Booking line per slot. The first line to hit the ``slot_key`` unique index
	rolls back the whole order and returns ``{ok: False, reason: "slots_taken"}`` —
	no partial order is ever created.
	"""
	slots = frappe.parse_json(slots)
	customer = frappe.parse_json(customer)

	_assert_venue_published(venue)
	_assert_no_duplicates(slots)
	for slot in slots:
		_assert_slot_legal(venue, slot)

	frappe.db.savepoint("hold_slots")
	try:
		order = _create_order(venue, customer)
		_create_lines(order, venue, slots)
	except frappe.UniqueValidationError:
		frappe.db.rollback(save_point="hold_slots")
		return {"ok": False, "reason": "slots_taken", "taken": _taken_slots(slots)}

	order.recompute_total()
	payment = _create_payment(order)
	order.db_set("payment", payment.name)

	return {
		"ok": True,
		"order": order.name,
		"payment": payment.name,
		"lines": order.line_names(),
		"total_amount": order.total_amount,
		"hold_expires_at": order.hold_expires_at,
		"expires_in": HOLD_MINUTES * 60,
	}


@frappe.whitelist(allow_guest=True)
def confirm_payment(payment: str):
	"""Mock gateway: mark the payment Success and confirm the order + all lines."""
	pay = frappe.get_doc("Payment Transaction", payment)
	order = frappe.get_doc("Booking Order", pay.order)
	_assert_confirmable(pay, order)

	pay.status = "Success"
	pay.paid_on = now_datetime()
	pay.gateway_ref = f"MOCK-{pay.name}"
	pay.save(ignore_permissions=True)

	order.sync_status("Confirmed", confirmed_on=now_datetime())
	return {"ok": True, "order": order.name, "status": order.status}


@frappe.whitelist(allow_guest=True)
def get_order(order: str):
	"""Safe order summary for the confirmation page (guest-readable)."""
	doc = frappe.get_doc("Booking Order", order)
	venue = frappe.db.get_value("Venue", doc.venue, ["venue_name", "slug"], as_dict=True)
	lines = frappe.get_all(
		"Booking",
		filters={"order": doc.name},
		fields=["resource", "booking_date", "start_time", "end_time", "amount", "status"],
		order_by="booking_date asc, start_time asc",
	)
	for line in lines:
		line["resource_name"] = frappe.db.get_value("Venue Resource", line.resource, "resource_name")
	return {
		"order": doc.name,
		"status": doc.status,
		"total_amount": doc.total_amount,
		"customer_name": doc.customer_name,
		"customer_email": doc.customer_email,
		"has_account": bool(doc.customer),
		"venue": venue,
		"lines": lines,
	}


@frappe.whitelist(allow_guest=True)
def create_account_from_order(order: str, password: str):
	"""Optionally turn a guest order's email into a Website User (post-booking)."""
	doc = frappe.get_doc("Booking Order", order)
	if not doc.customer_email:
		frappe.throw(_("This order has no email to create an account with."))
	user = _ensure_website_user(doc.customer_email, doc.customer_name, password)
	doc.db_set("customer", user)
	return {"ok": True, "user": user}


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _assert_venue_published(venue):
	if frappe.db.get_value("Venue", venue, "status") != "Published":
		frappe.throw(_("This venue is not available."), frappe.DoesNotExistError)


def _assert_no_duplicates(slots):
	seen = set()
	for slot in slots:
		key = (slot["resource"], slot["date"], slot["start"])
		if key in seen:
			frappe.throw(_("The same slot was selected more than once."))
		seen.add(key)


def _assert_slot_legal(venue, slot):
	_assert_public_resource(slot["resource"])
	if str(frappe.db.get_value("Venue Resource", slot["resource"], "venue")) != str(venue):
		frappe.throw(_("Selected slot is not available."))
	if not _slot_of(slot):
		frappe.throw(_("Selected slot is not available."))


def _slot_of(slot):
	for candidate in get_slots_for(slot["resource"], slot["date"]):
		if candidate["start"] == slot["start"]:
			return candidate
	return None


def _taken_slots(slots):
	return [slot for slot in slots if not _slot_available(slot)]


def _slot_available(slot):
	found = _slot_of(slot)
	return bool(found and found["available"])


def _assert_confirmable(pay, order):
	if pay.status != "Pending":
		frappe.throw(_("This payment has already been processed."))
	if order.status != "Held":
		frappe.throw(_("This order can no longer be paid for."))
	if get_datetime(order.hold_expires_at) < now_datetime():
		frappe.throw(_("This hold has expired. Please re-select your slots."))


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def _create_order(venue, customer):
	order = frappe.new_doc("Booking Order")
	order.venue = venue
	order.customer_name = customer.get("name")
	order.customer_phone = customer.get("phone")
	order.customer_email = customer.get("email")
	order.status = "Held"
	order.hold_expires_at = add_to_date(now_datetime(), minutes=HOLD_MINUTES)
	order.insert(ignore_permissions=True)
	return order


def _create_lines(order, venue, slots):
	for slot in slots:
		booking = frappe.new_doc("Booking")
		booking.order = order.name
		booking.venue = venue
		booking.resource = slot["resource"]
		booking.booking_date = slot["date"]
		booking.start_time = slot["start"]
		booking.status = "Held"
		booking.insert(ignore_permissions=True)  # controller sets end_time/amount/slot_key


def _create_payment(order):
	payment = frappe.new_doc("Payment Transaction")
	payment.order = order.name
	payment.amount = order.total_amount
	payment.gateway = "Mock"
	payment.status = "Pending"
	payment.insert(ignore_permissions=True)
	return payment


def _ensure_website_user(email, full_name, password):
	if frappe.db.exists("User", email):
		return email
	user = frappe.new_doc("User")
	user.email = email
	user.first_name = full_name or email
	user.user_type = "Website User"
	user.new_password = password
	user.send_welcome_email = 0
	user.insert(ignore_permissions=True)
	return user.name
