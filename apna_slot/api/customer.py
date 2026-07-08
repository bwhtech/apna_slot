"""Customer account APIs — a logged-in customer views their own bookings.

Auth-gated and scoped to ``frappe.session.user`` via the ``customer`` link on
Booking Order; never returns another customer's data.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime


@frappe.whitelist()
def get_my_bookings():
	"""The session customer's confirmed orders, split into upcoming and past."""
	_assert_logged_in()
	return _split_by_time(_my_confirmed_orders())


def _assert_logged_in():
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in to view your bookings."), frappe.PermissionError)


def _my_confirmed_orders():
	orders = frappe.get_all(
		"Booking Order",
		filters={"customer": frappe.session.user, "status": "Confirmed"},
		fields=["name", "venue", "status", "total_amount", "confirmed_on"],
		order_by="creation desc",
	)
	for order in orders:
		order["venue"] = _venue_card(order.venue)
		order["lines"] = _order_lines(order.name)
	return orders


def _venue_card(venue):
	return frappe.db.get_value("Venue", venue, ["venue_name", "slug", "city"], as_dict=True)


def _order_lines(order):
	lines = frappe.get_all(
		"Booking",
		filters={"order": order},
		fields=["name", "resource", "booking_date", "start_time", "end_time", "amount"],
		order_by="booking_date asc, start_time asc",
	)
	for line in lines:
		line["resource_name"] = frappe.db.get_value("Venue Resource", line.resource, "resource_name")
	return lines


def _split_by_time(orders):
	now = now_datetime()
	upcoming = [order for order in orders if _is_upcoming(order, now)]
	past = [order for order in orders if not _is_upcoming(order, now)]
	upcoming.sort(key=_first_slot)
	past.sort(key=_first_slot, reverse=True)
	return {"upcoming": upcoming, "past": past}


def _is_upcoming(order, now):
	return any(_slot_datetime(line) >= now for line in order["lines"])


def _first_slot(order):
	return min(_slot_datetime(line) for line in order["lines"])


def _slot_datetime(line):
	return get_datetime(f"{line['booking_date']} {line['start_time']}")
