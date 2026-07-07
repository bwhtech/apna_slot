import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.api.public import get_public_venue, get_slots
from apna_slot.tests.fixtures import make_resource, make_venue


class TestPublicApi(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue(status="Published")
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 2).isoformat()

	def test_get_public_venue_returns_safe_payload(self):
		data = get_public_venue(frappe.db.get_value("Venue", self.venue, "slug"))
		self.assertNotIn("publisher", data["venue"])
		self.assertEqual(data["venue"]["avg_rating"], 0)
		self.assertEqual(len(data["resources"]), 1)

	def test_get_public_venue_rejects_unpublished(self):
		slug = frappe.db.get_value("Venue", self.venue, "slug")
		frappe.db.set_value("Venue", self.venue, "status", "Unpublished")
		with self.assertRaises(frappe.DoesNotExistError):
			get_public_venue(slug)

	def test_get_slots_rejects_resource_of_unpublished_venue(self):
		frappe.db.set_value("Venue", self.venue, "status", "Draft")
		with self.assertRaises(frappe.DoesNotExistError):
			get_slots(self.resource, self.date)

	def test_get_slots_rejects_inactive_resource(self):
		inactive = make_resource(self.venue, status="Inactive")
		with self.assertRaises(frappe.DoesNotExistError):
			get_slots(inactive, self.date)

	def test_get_slots_returns_priced_slots(self):
		slots = get_slots(self.resource, self.date)
		self.assertTrue(slots)
		self.assertIn("price", slots[0])
		self.assertIn("available", slots[0])
