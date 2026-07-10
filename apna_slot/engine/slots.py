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
DAY_MINUTES = 24 * 60


def get_slots_for(resource, date):
	"""Return ``[{start, end, price, available}]`` for the resource on the date.

	Weekly template minus exceptions (Closed / Special Hours) minus active bookings, with
	per-slot price, midnight-crossing hours, and past-slot exclusion.
	"""
	date = getdate(date)
	resource_doc = frappe.get_cached_doc("Venue Resource", resource)
	venue = frappe.get_cached_doc("Venue", resource_doc.venue)
	schedule = resource_doc if resource_doc.override_schedule else venue
	hours = _hours_for(venue, schedule, date)
	if not hours:
		return []

	weekday = WEEKDAYS[date.weekday()]
	slots = [
		{
			"start": start,
			"end": end,
			"price": compute_price(venue, weekday, start),
			"available": _is_available(resource, date, start),
		}
		for start, end in _windows(hours)
	]
	return _drop_past(slots, date)


def _hours_for(venue, schedule, date):
	"""Open/close/duration (minutes) for the date, or ``None`` when closed.

	``schedule`` supplies the weekly template (the resource when it overrides, else the
	venue); exceptions stay venue-level. A same-day exception wins over the template:
	``Closed`` shuts the day, ``Special Hours`` overrides open/close (keeping the duration).
	"""
	exception = _exception_for(venue, date)
	row = _weekday_row(schedule, date)
	duration = (row.slot_duration_minutes if row else None) or 60

	if exception:
		if exception.exception_type == "Closed":
			return None
		return _hours(exception.open_time, exception.close_time, duration)

	if not row or not row.is_open:
		return None
	return _hours(row.open_time, row.close_time, duration)


def _hours(open_time, close_time, duration):
	open_m = _minutes(open_time)
	close_m = _minutes(close_time)
	if close_m <= open_m:
		close_m += DAY_MINUTES  # crosses midnight — close is next day
	return {"open": open_m, "close": close_m, "step": int(duration)}


def _weekday_row(schedule, date):
	weekday = WEEKDAYS[date.weekday()]
	for row in schedule.weekly_availability:
		if row.weekday == weekday:
			return row
	return None


def _exception_for(venue, date):
	for row in venue.availability_exceptions:
		if getdate(row.date) == date:
			return row
	return None


def _windows(hours):
	windows = []
	start = hours["open"]
	while start + hours["step"] <= hours["close"]:
		windows.append((_format(start), _format(start + hours["step"])))
		start += hours["step"]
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
	minutes %= DAY_MINUTES  # wrap post-midnight times (24:00 → 00:00)
	return f"{minutes // 60:02d}:{minutes % 60:02d}:00"
