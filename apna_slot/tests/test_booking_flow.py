import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.api import public
from apna_slot.tests.fixtures import customer, line, make_resource, make_venue


class TestBookingFlow(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue(base_price=500)
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 3).isoformat()
		self.slots = public.get_slots(self.resource, self.date)
		self.target = self.slots[0]

	def _hold(self):
		return public.hold_slots(self.venue, [line(self.resource, self.date, self.target)], customer())

	def test_hold_then_confirm(self):
		hold = self._hold()
		self.assertTrue(hold["ok"])
		self.assertEqual(hold["total_amount"], 500)

		confirm = public.confirm_payment(hold["payment"])
		self.assertEqual(confirm["status"], "Confirmed")
		self.assertEqual(frappe.db.get_value("Booking Order", hold["order"], "status"), "Confirmed")
		self.assertEqual(frappe.db.get_value("Payment Transaction", hold["payment"], "status"), "Success")
		self.assertEqual(frappe.db.get_value("Booking", {"order": hold["order"]}, "status"), "Confirmed")
		self.assertEqual(frappe.db.get_value("Booking", {"order": hold["order"]}, "amount"), 500)

	def test_confirmed_slot_is_unavailable(self):
		public.confirm_payment(self._hold()["payment"])
		refreshed = public.get_slots(self.resource, self.date)
		booked = next(slot for slot in refreshed if slot["start"] == self.target["start"])
		self.assertFalse(booked["available"])

	def test_second_hold_on_same_slot_is_rejected(self):
		public.confirm_payment(self._hold()["payment"])
		second = self._hold()
		self.assertFalse(second["ok"])
		self.assertEqual(second["reason"], "slots_taken")
