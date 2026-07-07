import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

WEEKDAYS = (
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
)


class Venue(Document):
	def validate(self):
		self.set_publisher()
		self.set_unique_slug()
		self.seed_weekly_availability()

	def set_publisher(self):
		if self.is_new() and not self.publisher:
			self.publisher = frappe.session.user

	def set_unique_slug(self):
		if not self.slug:
			self.slug = self.make_unique_slug(self.slugify(self.venue_name))

	def slugify(self, text):
		slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
		return slug or frappe.generate_hash(length=8)

	def make_unique_slug(self, base):
		slug, suffix = base, 2
		while self.slug_taken(slug):
			slug = f"{base}-{suffix}"
			suffix += 1
		return slug

	def slug_taken(self, slug):
		filters = {"slug": slug}
		if self.name:
			filters["name"] = ("!=", self.name)
		return bool(frappe.db.exists("Venue", filters))

	def seed_weekly_availability(self):
		if self.weekly_availability:
			return
		for weekday in WEEKDAYS:
			self.append(
				"weekly_availability",
				{"weekday": weekday, "is_open": 1, "open_time": "09:00:00", "close_time": "21:00:00"},
			)

	def publish(self):
		self.ensure_publishable()
		self.status = "Published"
		self.published_on = now_datetime()
		self.save()

	def unpublish(self):
		self.status = "Unpublished"
		self.save()

	def ensure_publishable(self):
		if not self.has_active_resource():
			frappe.throw(_("Add at least one active resource before publishing."))
		if not self.has_open_weekday():
			frappe.throw(_("Keep at least one weekday open before publishing."))

	def has_active_resource(self):
		return bool(frappe.db.exists("Venue Resource", {"venue": self.name, "status": "Active"}))

	def has_open_weekday(self):
		return any(row.is_open for row in self.weekly_availability)
