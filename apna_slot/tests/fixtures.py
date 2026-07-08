"""Shared builders for Phase 0 tests."""

import frappe

WEEKDAYS = [
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
]


def make_venue(
	base_price=500,
	open_time="06:00:00",
	close_time="22:00:00",
	duration=60,
	status="Published",
	publisher=None,
):
	# Unique slug per venue: IntegrationTestCase rolls back once per class, so
	# every setUp in a class must avoid the slug unique index.
	suffix = frappe.generate_hash(length=6)
	venue = frappe.new_doc("Venue")
	venue.venue_name = f"Test Arena {suffix}"
	venue.slug = f"test-arena-{suffix}"
	venue.status = status
	venue.base_price = base_price
	if publisher:
		venue.publisher = publisher
	for day in WEEKDAYS:
		venue.append(
			"weekly_availability",
			{
				"weekday": day,
				"is_open": 1,
				"open_time": open_time,
				"close_time": close_time,
				"slot_duration_minutes": duration,
			},
		)
	venue.insert(ignore_permissions=True)
	return venue.name


def make_resource(venue, status="Active"):
	resource = frappe.new_doc("Venue Resource")
	resource.resource_name = "Test Court"
	resource.venue = venue
	resource.status = status
	resource.insert(ignore_permissions=True)
	return resource.name


def customer(email=None):
	return {"name": "Test Customer", "phone": "9999999999", "email": email}


def line(resource, date, slot):
	return {"resource": resource, "date": date, "start": slot["start"]}


def make_confirmed_booking(
	venue, resource, date, start="10:00:00", email=None, customer=None, status="Confirmed"
):
	"""A Confirmed order + one line, bypassing slot availability (test-only)."""
	order = frappe.new_doc("Booking Order")
	order.venue = venue
	order.customer_name = "Test Customer"
	order.customer_email = email
	order.customer = customer
	order.status = status
	order.insert(ignore_permissions=True)
	booking = frappe.new_doc("Booking")
	booking.order = order.name
	booking.venue = venue
	booking.resource = resource
	booking.booking_date = date
	booking.start_time = start
	booking.status = status
	booking.insert(ignore_permissions=True)
	order.recompute_total()
	return {"order": order.name, "booking": booking.name}
