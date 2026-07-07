import frappe
from frappe.model.document import Document
from frappe.utils import get_time, getdate

from apna_slot.engine.pricing import compute_price

# Held/Confirmed hold the slot; Cancelled/Expired free it.
ACTIVE_STATUSES = ("Held", "Confirmed")
WEEKDAYS = [
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
]
DEFAULT_DURATION = 60
DAY_MINUTES = 24 * 60


class Booking(Document):
	def validate(self):
		venue = frappe.get_cached_doc("Venue", self.venue)
		self.set_end_time(venue)
		self.set_amount(venue)
		self.set_slot_key()

	def set_end_time(self, venue):
		start = _minutes(self.start_time)
		self.end_time = _format(start + self._duration(venue))

	def set_amount(self, venue):
		# Never trust a posted amount — always recompute from the pricing engine.
		self.amount = compute_price(venue, self._weekday(), self.start_time)

	def set_slot_key(self):
		date = getdate(self.booking_date).isoformat()
		start = get_time(self.start_time).strftime("%H:%M:%S")
		base = f"{self.resource}::{date}::{start}"
		# Inactive rows append `name` so the row keeps a value that can never collide.
		self.slot_key = base if self.status in ACTIVE_STATUSES else f"{base}::{self.name}"

	def _weekday(self):
		return WEEKDAYS[getdate(self.booking_date).weekday()]

	def _duration(self, venue):
		for row in venue.weekly_availability:
			if row.weekday == self._weekday():
				return int(row.slot_duration_minutes or DEFAULT_DURATION)
		return DEFAULT_DURATION


def _minutes(value):
	time = get_time(value)
	return time.hour * 60 + time.minute


def _format(minutes):
	minutes %= DAY_MINUTES  # wrap post-midnight times (24:00 → 00:00)
	return f"{minutes // 60:02d}:{minutes % 60:02d}:00"
