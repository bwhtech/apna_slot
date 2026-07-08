"""Seed script for E2E Playwright tests.

Run via: bench --site <site> execute apna_slot.e2e_seed.setup_e2e_data
"""

import frappe

PUBLISHER_ROLE = "Venue Publisher"
VENUE_SLUG = "e2e-arena"
VENUE_NAME = "E2E Arena"

WEEKDAYS = [
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
]


def setup_e2e_data():
	"""Create the publisher, a Published venue, and an active resource for E2E tests."""
	_make_admin_publisher()
	venue = _ensure_published_venue()
	_ensure_resource(venue)
	# Seed script run via `bench execute`; commit persists fixtures for the test run.
	frappe.db.commit()  # nosemgrep


def _make_admin_publisher():
	"""Grant Administrator the Venue Publisher role so it can own the seed venue."""
	user = frappe.get_doc("User", "Administrator")
	if PUBLISHER_ROLE not in [row.role for row in user.roles]:
		user.append("roles", {"role": PUBLISHER_ROLE})
		user.save(ignore_permissions=True)


def _ensure_published_venue() -> str:
	"""Create a Published venue with a stable slug and full weekly availability."""
	existing = frappe.db.get_value("Venue", {"slug": VENUE_SLUG}, "name")
	if existing:
		return existing

	venue = frappe.new_doc("Venue")
	venue.venue_name = VENUE_NAME
	venue.slug = VENUE_SLUG
	venue.status = "Published"
	venue.base_price = 500
	venue.publisher = "Administrator"
	for day in WEEKDAYS:
		venue.append(
			"weekly_availability",
			{
				"weekday": day,
				"is_open": 1,
				"open_time": "06:00:00",
				"close_time": "22:00:00",
				"slot_duration_minutes": 60,
			},
		)
	venue.insert(ignore_permissions=True)
	return venue.name


def _ensure_resource(venue: str) -> str:
	"""Create an Active resource so the public slot grid has something to render."""
	existing = frappe.db.get_value(
		"Venue Resource", {"venue": venue, "resource_name": "Center Court"}, "name"
	)
	if existing:
		return existing

	resource = frappe.new_doc("Venue Resource")
	resource.resource_name = "Center Court"
	resource.venue = venue
	resource.status = "Active"
	resource.insert(ignore_permissions=True)
	return resource.name
