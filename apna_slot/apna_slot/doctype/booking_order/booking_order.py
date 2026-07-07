import frappe
from frappe.model.document import Document


class BookingOrder(Document):
	def line_names(self):
		return frappe.get_all("Booking", filters={"order": self.name}, pluck="name")

	def recompute_total(self):
		amounts = frappe.get_all("Booking", filters={"order": self.name}, pluck="amount")
		self.db_set("total_amount", sum(amounts))

	def sync_status(self, status, **fields):
		"""Move the order and every line to `status` together (all-or-nothing lifecycle).

		Re-saving each line lets `Booking.set_slot_key` rewrite its slot_key: active
		statuses keep the slot locked, inactive ones free it.
		"""
		self.status = status
		for field, value in fields.items():
			setattr(self, field, value)
		self.save(ignore_permissions=True)
		for name in self.line_names():
			line = frappe.get_doc("Booking", name)
			line.status = status
			line.save(ignore_permissions=True)
