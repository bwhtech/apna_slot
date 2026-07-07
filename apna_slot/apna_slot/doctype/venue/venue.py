import re

import frappe
from frappe.model.document import Document


class Venue(Document):
	def validate(self):
		if not self.slug:
			self.slug = self.make_slug()

	def make_slug(self):
		# Phase 1 adds collision de-dupe; base slugify only for now.
		slug = re.sub(r"[^a-z0-9]+", "-", (self.venue_name or "").lower()).strip("-")
		return slug or frappe.generate_hash(length=8)
