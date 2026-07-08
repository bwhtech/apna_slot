from frappe.model.document import Document

from apna_slot.engine.commission import split


class PaymentTransaction(Document):
	def apply_commission(self):
		"""Record the platform fee / publisher net split for this payment."""
		self.platform_fee, self.publisher_net = split(self.amount)
