import frappe
from frappe.tests import IntegrationTestCase


class TestPublisherIsolation(IntegrationTestCase):
	def setUp(self):
		self.alice = self.make_publisher("alice.publisher@example.com")
		self.bob = self.make_publisher("bob.publisher@example.com")
		self.alice_venue = self.make_venue(self.alice)
		self.bob_venue = self.make_venue(self.bob)

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_publisher(self, email):
		if not frappe.db.exists("User", email):
			user = frappe.new_doc("User")
			user.email = email
			user.first_name = email.split("@")[0]
			user.append("roles", {"role": "Venue Publisher"})
			user.insert(ignore_permissions=True)
		return email

	def make_venue(self, publisher):
		venue = frappe.new_doc("Venue")
		venue.venue_name = f"Arena {frappe.generate_hash(length=6)}"
		venue.publisher = publisher
		venue.base_price = 300
		venue.insert(ignore_permissions=True)
		return venue.name

	def test_list_scoped_to_own_venues(self):
		frappe.set_user(self.alice)
		names = [row.name for row in frappe.get_list("Venue", limit_page_length=0)]
		self.assertIn(self.alice_venue, names)
		self.assertNotIn(self.bob_venue, names)

	def test_cannot_read_other_publisher_venue(self):
		frappe.set_user(self.alice)
		self.assertTrue(frappe.has_permission("Venue", doc=self.alice_venue, ptype="read"))
		self.assertFalse(frappe.has_permission("Venue", doc=self.bob_venue, ptype="read"))

	def test_resource_list_scoped_through_venue(self):
		resource = frappe.get_doc(
			{
				"doctype": "Venue Resource",
				"resource_name": "Court",
				"venue": self.bob_venue,
				"status": "Active",
			}
		).insert(ignore_permissions=True)
		frappe.set_user(self.alice)
		names = [row.name for row in frappe.get_list("Venue Resource", limit_page_length=0)]
		self.assertNotIn(resource.name, names)
