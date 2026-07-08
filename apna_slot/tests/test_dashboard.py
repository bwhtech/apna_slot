import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate

from apna_slot.api import publisher
from apna_slot.tests.fixtures import make_confirmed_booking, make_resource, make_venue

PUBLISHER_ROLE = "Venue Publisher"


def make_publisher_user(email):
	if not frappe.db.exists("User", email):
		user = frappe.new_doc("User")
		user.email = email
		user.first_name = "Publisher"
		user.user_type = "Website User"
		user.insert(ignore_permissions=True)
	user = frappe.get_doc("User", email)
	if PUBLISHER_ROLE not in [row.role for row in user.roles]:
		user.append("roles", {"role": PUBLISHER_ROLE})
		user.save(ignore_permissions=True)
	return email


class TestPublisherDashboard(IntegrationTestCase):
	def setUp(self):
		# IntegrationTestCase rolls back once per class, not per test, so every
		# publisher must be unique per test to keep venue ownership isolated.
		self.suffix = frappe.generate_hash(length=6)
		self.today = getdate().isoformat()
		self.alice = make_publisher_user(f"alice-{self.suffix}@example.com")
		self.bob = make_publisher_user(f"bob-{self.suffix}@example.com")
		self.addCleanup(frappe.set_user, "Administrator")

		self.venue_a = make_venue(publisher=self.alice)
		self.resource_a = make_resource(self.venue_a)
		make_confirmed_booking(self.venue_a, self.resource_a, self.today, start="10:00:00")
		make_confirmed_booking(self.venue_a, self.resource_a, self.today, start="11:00:00")

		self.venue_b = make_venue(publisher=self.bob)
		self.resource_b = make_resource(self.venue_b)
		make_confirmed_booking(self.venue_b, self.resource_b, self.today, start="10:00:00")

	def test_dashboard_scoped_to_own_venues(self):
		frappe.set_user(self.alice)
		data = publisher.get_publisher_dashboard()
		self.assertEqual(data["bookings_today"], 2)
		self.assertEqual(data["revenue_month"], 1000)
		self.assertEqual([str(row["venue"]) for row in data["by_venue"]], [str(self.venue_a)])

	def test_other_publisher_sees_different_numbers(self):
		frappe.set_user(self.bob)
		data = publisher.get_publisher_dashboard()
		self.assertEqual(data["bookings_today"], 1)
		self.assertEqual(data["revenue_month"], 500)

	def test_publisher_with_no_venues_gets_zeroes(self):
		frappe.set_user(make_publisher_user(f"carol-{self.suffix}@example.com"))
		data = publisher.get_publisher_dashboard()
		self.assertEqual(data["bookings_today"], 0)
		self.assertEqual(data["upcoming"], [])

	def test_bookings_list_excludes_other_publishers(self):
		frappe.set_user(self.alice)
		names = frappe.get_list("Booking", pluck="name", limit_page_length=0)
		venues = {str(frappe.db.get_value("Booking", name, "venue")) for name in names}
		self.assertEqual(venues, {str(self.venue_a)})
