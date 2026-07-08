import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.api import public
from apna_slot.tests.fixtures import make_confirmed_booking, make_resource, make_venue


class TestReviews(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue()
		self.slug = frappe.db.get_value("Venue", self.venue, "slug")
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 1).isoformat()

	def _confirmed(self, start="10:00:00"):
		return make_confirmed_booking(
			self.venue, self.resource, self.date, start=start, customer=frappe.session.user
		)["booking"]

	def test_review_a_confirmed_booking(self):
		booking = self._confirmed()
		result = public.create_review(booking, 4, "Great turf")
		self.assertTrue(result["ok"])
		review = frappe.get_doc("Venue Review", result["review"])
		self.assertEqual(str(review.venue), str(self.venue))
		self.assertEqual(review.rating, 0.8)

	def test_second_review_on_same_booking_rejected(self):
		booking = self._confirmed()
		public.create_review(booking, 5, "Nice")
		with self.assertRaises(frappe.ValidationError):
			public.create_review(booking, 3, "Changed my mind")

	def test_non_confirmed_booking_cannot_be_reviewed(self):
		held = make_confirmed_booking(
			self.venue, self.resource, self.date, customer=frappe.session.user, status="Held"
		)["booking"]
		with self.assertRaises(frappe.ValidationError):
			public.create_review(held, 5, "Too early")

	def test_invalid_star_value_rejected(self):
		booking = self._confirmed()
		with self.assertRaises(frappe.ValidationError):
			public.create_review(booking, 6, "Off the scale")

	def test_venue_page_reflects_average_and_count(self):
		public.create_review(self._confirmed("10:00:00"), 5, "Excellent")
		public.create_review(self._confirmed("11:00:00"), 4, "Good")
		payload = public.get_public_venue(self.slug)["venue"]
		self.assertEqual(payload["review_count"], 2)
		self.assertEqual(payload["avg_rating"], 4.5)
		self.assertEqual(len(payload["reviews"]), 2)
