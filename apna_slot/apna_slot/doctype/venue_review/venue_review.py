import frappe
from frappe.model.document import Document


class VenueReview(Document):
	def validate(self):
		self.set_venue_from_booking()

	def set_venue_from_booking(self):
		if not self.venue:
			self.venue = frappe.db.get_value("Booking", self.booking, "venue")
