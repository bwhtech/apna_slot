"""Publisher-facing endpoints: onboarding + venue publish state machine.

Venue/Resource reads and writes go through standard permissioned DocType access
(frappe-ui ``useList`` / ``call('frappe.client.*')``); only the actions that need
server logic live here.
"""

import frappe
from frappe import _
from frappe.utils import get_fullname

PUBLISHER_ROLE = "Venue Publisher"


@frappe.whitelist()
def get_current_publisher() -> dict:
	user = frappe.session.user
	if user == "Guest":
		return {"authenticated": False}
	return {
		"authenticated": True,
		"user": user,
		"full_name": get_fullname(user),
		"is_publisher": PUBLISHER_ROLE in frappe.get_roles(user),
	}


@frappe.whitelist()
def become_publisher() -> dict:
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please log in to continue."), frappe.PermissionError)
	user_doc = frappe.get_doc("User", user)
	if PUBLISHER_ROLE not in [row.role for row in user_doc.roles]:
		user_doc.append("roles", {"role": PUBLISHER_ROLE})
		user_doc.save(ignore_permissions=True)
	return {"ok": True, "is_publisher": True}


@frappe.whitelist()
def publish_venue(venue: str | int) -> dict:
	doc = frappe.get_doc("Venue", venue)
	doc.check_permission("write")
	doc.publish()
	return {"status": doc.status, "slug": doc.slug, "published_on": doc.published_on}


@frappe.whitelist()
def unpublish_venue(venue: str | int) -> dict:
	doc = frappe.get_doc("Venue", venue)
	doc.check_permission("write")
	doc.unpublish()
	return {"status": doc.status}
