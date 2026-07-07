import frappe
from frappe.model.document import Document
from frappe.utils import get_time, getdate

# Held/Confirmed hold the slot; Cancelled/Expired free it.
ACTIVE_STATUSES = ("Held", "Confirmed")


class Booking(Document):
	def validate(self):
		self.set_slot_key()

	def set_slot_key(self):
		date = getdate(self.booking_date).isoformat()
		start = get_time(self.start_time).strftime("%H:%M:%S")
		base = f"{self.resource}::{date}::{start}"
		# Inactive rows append `name` so the row keeps a value that can never collide.
		self.slot_key = base if self.status in ACTIVE_STATUSES else f"{base}::{self.name}"
