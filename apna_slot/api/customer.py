"""Customer account APIs — a logged-in customer views their own bookings.

Auth-gated and scoped to ``frappe.session.user`` via the ``customer`` link on
Booking Order; never returns another customer's data.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

ORDER_LIMIT = 100


@frappe.whitelist()
def get_my_bookings():
	"""The session customer's confirmed orders, split into upcoming and past."""
	_assert_logged_in()
	return _split_by_time(_my_confirmed_orders())


@frappe.whitelist()
def cancel_booking(order: str):
	"""Cancel the caller's own upcoming Confirmed order — frees every held slot.

	No refund yet (that needs the live gateway from 5.4); the ``slot_key`` rewrite
	on the Cancelled transition makes the slots immediately re-bookable.
	"""
	_assert_logged_in()
	doc = _my_cancellable_order(order)
	doc.sync_status("Cancelled")
	return {"ok": True, "order": doc.name, "status": doc.status}


def _my_cancellable_order(order):
	doc = frappe.get_doc("Booking Order", order)
	_assert_owns(doc)
	if doc.status != "Confirmed":
		frappe.throw(_("Only a confirmed booking can be cancelled."))
	if not _has_upcoming_slot(doc):
		frappe.throw(_("A booking that has already started cannot be cancelled."))
	return doc


def _assert_owns(order):
	if order.customer != frappe.session.user:
		frappe.throw(_("This booking belongs to another account."), frappe.PermissionError)


def _has_upcoming_slot(order):
	now = now_datetime()
	lines = frappe.get_all("Booking", filters={"order": order.name}, fields=["booking_date", "start_time"])
	return any(_slot_datetime(line) >= now for line in lines)


def _assert_logged_in():
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in to view your bookings."), frappe.PermissionError)


def _my_confirmed_orders():
	orders = frappe.get_all(
		"Booking Order",
		filters={"customer": frappe.session.user, "status": "Confirmed"},
		fields=["name", "venue", "status", "total_amount"],
		order_by="creation desc",
		limit=ORDER_LIMIT,
	)
	venues = _venue_cards([order.venue for order in orders])
	lines_by_order = _lines_by_order([order.name for order in orders])
	for order in orders:
		order["venue"] = venues.get(str(order.venue))
		order["lines"] = lines_by_order.get(order.name, [])
	return orders


def _venue_cards(names):
	if not names:
		return {}
	rows = frappe.get_all(
		"Venue",
		filters={"name": ["in", list(set(names))]},
		fields=["name", "venue_name", "slug", "city"],
	)
	return {str(row.name): row for row in rows}


def _lines_by_order(order_names):
	if not order_names:
		return {}
	lines = frappe.get_all(
		"Booking",
		filters={"order": ["in", order_names]},
		fields=["name", "order", "resource", "booking_date", "start_time", "end_time", "amount"],
		order_by="booking_date asc, start_time asc",
	)
	resource_names = _resource_names([line.resource for line in lines])
	grouped = {}
	for line in lines:
		line["resource_name"] = resource_names.get(line.resource)
		grouped.setdefault(line.order, []).append(line)
	return grouped


def _resource_names(names):
	if not names:
		return {}
	rows = frappe.get_all(
		"Venue Resource",
		filters={"name": ["in", list(set(names))]},
		fields=["name", "resource_name"],
	)
	return {row.name: row.resource_name for row in rows}


def _split_by_time(orders):
	now = now_datetime()
	upcoming = [order for order in orders if _is_upcoming(order, now)]
	past = [order for order in orders if not _is_upcoming(order, now)]
	upcoming.sort(key=lambda order: _first_slot(order, now))
	past.sort(key=lambda order: _first_slot(order, now), reverse=True)
	return {"upcoming": upcoming, "past": past}


def _is_upcoming(order, now):
	return any(_slot_datetime(line) >= now for line in order["lines"])


def _first_slot(order, fallback):
	slots = [_slot_datetime(line) for line in order["lines"]]
	return min(slots) if slots else fallback


def _slot_datetime(line):
	return get_datetime(f"{line['booking_date']} {line['start_time']}")
