"""Slot generation for a (resource, date). Server-authoritative — see architecture 3.2."""

import frappe
from frappe.utils import get_time, getdate, now_datetime

from apna_slot.engine.pricing import compute_price

WEEKDAYS = [
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
]
ACTIVE_STATUSES = ("Held", "Confirmed")


def get_slots_for(resource, date):
	"""Return ``[{start, end, price, available}]`` from the weekly template.

	Phase 0: weekly template only. Phase 2 adds exceptions + midnight-cross.
	"""
	date = getdate(date)
	venue = _venue_of(resource)
	row = _weekday_row(venue, date)
	if not row or not row.is_open:
		return []

	weekday = WEEKDAYS[date.weekday()]
	slots = [
		{
			"start": start,
			"end": end,
			"price": compute_price(venue, weekday, start),
			"available": _is_available(resource, date, start),
		}
		for start, end in _windows(row)
	]
	return _drop_past(slots, date)


def _venue_of(resource):
	venue_name = frappe.db.get_value("Venue Resource", resource, "venue")
	return frappe.get_cached_doc("Venue", venue_name)


def _weekday_row(venue, date):
	weekday = WEEKDAYS[date.weekday()]
	for row in venue.weekly_availability:
		if row.weekday == weekday:
			return row
	return None


def _windows(row):
	open_m = _minutes(row.open_time)
	close_m = _minutes(row.close_time)
	step = int(row.slot_duration_minutes or 60)
	windows = []
	start = open_m
	while start + step <= close_m:
		windows.append((_format(start), _format(start + step)))
		start += step
	return windows


def _is_available(resource, date, start):
	return not frappe.db.exists(
		"Booking",
		{
			"resource": resource,
			"booking_date": date,
			"start_time": start,
			"status": ["in", ACTIVE_STATUSES],
		},
	)


def _drop_past(slots, date):
	today = getdate()
	if date > today:
		return slots
	if date < today:
		return []
	now = now_datetime().strftime("%H:%M:%S")
	return [slot for slot in slots if slot["start"] >= now]


def _minutes(value):
	time = get_time(value)
	return time.hour * 60 + time.minute


def _format(minutes):
	return f"{minutes // 60:02d}:{minutes % 60:02d}:00"
