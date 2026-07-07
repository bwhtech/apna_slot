import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, getdate, now_datetime

from apna_slot import tasks
from apna_slot.api import public
from apna_slot.tests.fixtures import customer, line, make_resource, make_venue


class TestBookingLifecycle(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue(base_price=500)
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 3).isoformat()
		self.slots = public.get_slots(self.resource, self.date)

	def _lines(self, *slots):
		return [line(self.resource, self.date, slot) for slot in slots]

	def _hold(self, *slots, email=None):
		return public.hold_slots(self.venue, self._lines(*slots), customer(email=email))

	def _is_available(self, slot):
		refreshed = public.get_slots(self.resource, self.date)
		return next(s for s in refreshed if s["start"] == slot["start"])["available"]

	def test_all_or_nothing_leaves_no_partial_order(self):
		taken_slot, free_slot = self.slots[0], self.slots[1]
		public.confirm_payment(self._hold(taken_slot)["payment"])
		orders_before = frappe.db.count("Booking Order")

		result = self._hold(free_slot, taken_slot)
		self.assertFalse(result["ok"])
		self.assertEqual(result["reason"], "slots_taken")
		self.assertEqual([s["start"] for s in result["taken"]], [taken_slot["start"]])
		# No order created for the failed attempt; the free slot stays available.
		self.assertEqual(frappe.db.count("Booking Order"), orders_before)
		self.assertTrue(self._is_available(free_slot))

	def test_duplicate_slot_in_request_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self._hold(self.slots[0], self.slots[0])

	def test_expire_holds_frees_every_slot(self):
		hold = self._hold(self.slots[0], self.slots[1])
		self.assertFalse(self._is_available(self.slots[0]))

		frappe.db.set_value(
			"Booking Order", hold["order"], "hold_expires_at", add_to_date(now_datetime(), minutes=-1)
		)
		tasks.expire_holds()

		self.assertEqual(frappe.db.get_value("Booking Order", hold["order"], "status"), "Expired")
		self.assertEqual(frappe.db.get_value("Payment Transaction", hold["payment"], "status"), "Failed")
		self.assertTrue(self._is_available(self.slots[0]))
		self.assertTrue(self._is_available(self.slots[1]))

	def test_confirm_after_expiry_is_rejected(self):
		hold = self._hold(self.slots[0])
		frappe.db.set_value(
			"Booking Order", hold["order"], "hold_expires_at", add_to_date(now_datetime(), minutes=-1)
		)
		with self.assertRaises(frappe.ValidationError):
			public.confirm_payment(hold["payment"])

	def test_create_account_links_customer(self):
		email = f"guest-{frappe.generate_hash(length=6)}@example.com"
		hold = self._hold(self.slots[0], email=email)
		public.confirm_payment(hold["payment"])

		result = public.create_account_from_order(hold["order"], "s3cret-pass-123")
		self.assertTrue(result["ok"])
		self.assertEqual(frappe.db.get_value("Booking Order", hold["order"], "customer"), email)
		self.assertTrue(frappe.db.exists("User", email))
