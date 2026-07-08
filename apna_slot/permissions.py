"""Row-level scoping: a publisher only ever sees their own venues and everything
hanging off them (resources, orders, bookings, reviews).

Registered in ``hooks.py`` via ``permission_query_conditions`` (list/report reads)
and ``has_permission`` (single-doc reads/writes). System Managers are unscoped.
"""

import frappe


def venue_query(user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_admin(user):
		return ""
	return f"`tabVenue`.publisher = {frappe.db.escape(user)}"


def venue_resource_query(user: str | None = None) -> str:
	return _venue_scoped_query("Venue Resource", user)


def booking_order_query(user: str | None = None) -> str:
	return _venue_scoped_query("Booking Order", user)


def booking_query(user: str | None = None) -> str:
	return _venue_scoped_query("Booking", user)


def venue_review_query(user: str | None = None) -> str:
	return _venue_scoped_query("Venue Review", user)


def _venue_scoped_query(doctype: str, user: str | None) -> str:
	"""Restrict a DocType with a ``venue`` link to the caller's own venues."""
	user = user or frappe.session.user
	if is_admin(user):
		return ""
	return f"`tab{doctype}`.venue in {_own_venues_subquery(user)}"


def _own_venues_subquery(user: str) -> str:
	return f"(select name from `tabVenue` where publisher = {frappe.db.escape(user)})"


def has_venue_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_admin(user):
		return True
	# New doc: publisher is assigned to the session user on validate.
	if not doc.get("publisher"):
		return True
	return doc.publisher == user


def has_venue_resource_permission(doc, ptype=None, user=None):
	return _owns_venue(doc.get("venue"), user)


def has_booking_order_permission(doc, ptype=None, user=None):
	return _owns_venue(doc.get("venue"), user)


def has_booking_permission(doc, ptype=None, user=None):
	return _owns_venue(doc.get("venue"), user)


def has_venue_review_permission(doc, ptype=None, user=None):
	return _owns_venue(doc.get("venue"), user)


def _owns_venue(venue, user=None):
	user = user or frappe.session.user
	if is_admin(user):
		return True
	return bool(venue) and frappe.db.get_value("Venue", venue, "publisher") == user


def is_admin(user: str) -> bool:
	return user == "Administrator" or "System Manager" in frappe.get_roles(user)
