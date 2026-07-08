import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.api import customer
from apna_slot.tests.fixtures import make_confirmed_booking, make_resource, make_venue


def make_website_user(email):
	if not frappe.db.exists("User", email):
		user = frappe.new_doc("User")
		user.email = email
		user.first_name = "Customer"
		user.user_type = "Website User"
		user.insert(ignore_permissions=True)
	return email


class TestMyBookings(IntegrationTestCase):
	def setUp(self):
		# IntegrationTestCase rolls back once per class — unique users keep isolation.
		self.suffix = frappe.generate_hash(length=6)
		self.future = add_days(getdate(), 3).isoformat()
		self.past = add_days(getdate(), -3).isoformat()
		self.addCleanup(frappe.set_user, "Administrator")

		self.alice = make_website_user(f"alice-{self.suffix}@example.com")
		self.bob = make_website_user(f"bob-{self.suffix}@example.com")

		self.venue = make_venue()
		self.resource = make_resource(self.venue)
		make_confirmed_booking(self.venue, self.resource, self.future, customer=self.alice)
		make_confirmed_booking(self.venue, self.resource, self.past, customer=self.alice)
		make_confirmed_booking(self.venue, self.resource, self.future, start="12:00:00", customer=self.bob)

	def test_customer_sees_own_upcoming_and_past(self):
		frappe.set_user(self.alice)
		data = customer.get_my_bookings()
		self.assertEqual(len(data["upcoming"]), 1)
		self.assertEqual(len(data["past"]), 1)

	def test_cross_customer_isolation(self):
		frappe.set_user(self.bob)
		data = customer.get_my_bookings()
		self.assertEqual(len(data["upcoming"]), 1)
		self.assertEqual(len(data["past"]), 0)

	def test_lines_carry_venue_and_resource(self):
		frappe.set_user(self.alice)
		order = customer.get_my_bookings()["upcoming"][0]
		self.assertEqual(order["venue"]["slug"], frappe.db.get_value("Venue", self.venue, "slug"))
		self.assertTrue(order["lines"][0]["resource_name"])

	def test_guest_is_rejected(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			customer.get_my_bookings()
