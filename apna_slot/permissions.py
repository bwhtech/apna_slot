"""Row-level scoping: a publisher only ever sees their own venues and resources.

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
	user = user or frappe.session.user
	if is_admin(user):
		return ""
	return (
		"`tabVenue Resource`.venue in "
		f"(select name from `tabVenue` where publisher = {frappe.db.escape(user)})"
	)


def has_venue_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_admin(user):
		return True
	# New doc: publisher is assigned to the session user on validate.
	if not doc.get("publisher"):
		return True
	return doc.publisher == user


def has_venue_resource_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if is_admin(user):
		return True
	return frappe.db.get_value("Venue", doc.venue, "publisher") == user


def is_admin(user: str) -> bool:
	return user == "Administrator" or "System Manager" in frappe.get_roles(user)
