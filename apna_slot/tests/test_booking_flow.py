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

	def _hold(self, *targets):
		targets = targets or (self.target,)
		lines = [line(self.resource, self.date, slot) for slot in targets]
		return public.hold_slots(self.venue, lines, customer())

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

	def test_multi_slot_happy_path(self):
		hold = self._hold(self.slots[0], self.slots[1])
		self.assertTrue(hold["ok"])
		self.assertEqual(len(hold["lines"]), 2)
		self.assertEqual(hold["total_amount"], 1000)

		public.confirm_payment(hold["payment"])
		self.assertEqual(frappe.db.get_value("Booking Order", hold["order"], "status"), "Confirmed")
		statuses = frappe.get_all("Booking", {"order": hold["order"]}, pluck="status")
		self.assertEqual(statuses, ["Confirmed", "Confirmed"])

	def test_held_slot_blocks_second_hold_before_payment(self):
		# A hold alone (unpaid) already locks the slot.
		self.assertTrue(self._hold()["ok"])
		second = self._hold()
		self.assertFalse(second["ok"])
		self.assertEqual(second["reason"], "slots_taken")
