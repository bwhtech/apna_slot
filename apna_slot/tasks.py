"""Scheduled jobs. Registered in hooks.py `scheduler_events`."""

import frappe
from frappe.utils import now_datetime


def expire_holds():
	"""Free slots whose 10-minute hold lapsed before payment (cron `* * * * *`).

	Each expired order and all its lines move to `Expired`; re-saving the lines
	rewrites their slot_key to the inactive form, releasing every held slot.
	"""
	overdue = frappe.get_all(
		"Booking Order",
		filters={"status": "Held", "hold_expires_at": ["<", now_datetime()]},
		pluck="name",
	)
	for name in overdue:
		_expire(name)


def _expire(name):
	order = frappe.get_doc("Booking Order", name)
	order.sync_status("Expired")
	if order.payment:
		frappe.db.set_value("Payment Transaction", order.payment, "status", "Failed")
