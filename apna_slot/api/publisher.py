"""Publisher-facing endpoints: onboarding + venue publish state machine.

Venue/Resource reads and writes go through standard permissioned DocType access
(frappe-ui ``useList`` / ``call('frappe.client.*')``); only the actions that need
server logic live here.
"""

import frappe
from frappe import _
from frappe.query_builder.functions import Sum
from frappe.utils import get_first_day, get_first_day_of_week, get_fullname, getdate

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
def get_publisher_dashboard() -> dict:
	"""Aggregates scoped to the caller's own venues (Confirmed bookings only)."""
	user = _require_publisher()
	venues = _my_venues(user)
	if not venues:
		return _empty_dashboard()
	today = getdate()
	return {
		"bookings_today": _bookings_count(venues, {"booking_date": today}),
		"bookings_week": _bookings_count(venues, {"booking_date": [">=", get_first_day_of_week(today)]}),
		"revenue_week": _revenue(venues, get_first_day_of_week(today)),
		"revenue_month": _revenue(venues, get_first_day(today)),
		"upcoming": _upcoming_bookings(venues, today),
		"by_venue": _venue_breakdown(venues, get_first_day(today)),
	}


def _require_publisher() -> str:
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please log in to continue."), frappe.PermissionError)
	if PUBLISHER_ROLE not in frappe.get_roles(user):
		frappe.throw(_("You are not a venue publisher."), frappe.PermissionError)
	return user


def _my_venues(user: str) -> list[str]:
	return frappe.get_all("Venue", filters={"publisher": user}, pluck="name")


def _empty_dashboard() -> dict:
	return {
		"bookings_today": 0,
		"bookings_week": 0,
		"revenue_week": 0,
		"revenue_month": 0,
		"upcoming": [],
		"by_venue": [],
	}


def _confirmed(venues: list[str], extra: dict) -> dict:
	return {"venue": ["in", venues], "status": "Confirmed", **extra}


def _bookings_count(venues: list[str], extra: dict) -> int:
	return frappe.db.count("Booking", _confirmed(venues, extra))


def _revenue(venues: list[str], since) -> float:
	booking = frappe.qb.DocType("Booking")
	total = (
		frappe.qb.from_(booking)
		.select(Sum(booking.amount))
		.where(booking.venue.isin(venues))
		.where(booking.status == "Confirmed")
		.where(booking.booking_date >= since)
	).run()[0][0]
	return total or 0


def _upcoming_bookings(venues: list[str], today) -> list[dict]:
	rows = frappe.get_all(
		"Booking",
		filters=_confirmed(venues, {"booking_date": [">=", today]}),
		fields=["name", "order", "venue", "resource", "booking_date", "start_time", "end_time", "amount"],
		order_by="booking_date asc, start_time asc",
		limit=25,
	)
	_enrich(rows)
	return rows


def _enrich(rows: list[dict]) -> None:
	for row in rows:
		row.venue_name = frappe.db.get_value("Venue", row.venue, "venue_name")
		row.resource_name = frappe.db.get_value("Venue Resource", row.resource, "resource_name")
		row.customer_name = frappe.db.get_value("Booking Order", row.order, "customer_name")


def _venue_breakdown(venues: list[str], month_start) -> list[dict]:
	breakdown = []
	for venue in venues:
		breakdown.append(
			{
				"venue": venue,
				"venue_name": frappe.db.get_value("Venue", venue, "venue_name"),
				"bookings": _bookings_count([venue], {}),
				"revenue_month": _revenue([venue], month_start),
			}
		)
	return breakdown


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
