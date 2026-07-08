import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.api import public
from apna_slot.engine.commission import split
from apna_slot.tests.fixtures import customer, line, make_resource, make_venue


class TestCommission(IntegrationTestCase):
	def test_split_takes_the_platform_rate(self):
		self.assertEqual(split(1000, 10), (100, 900))

	def test_split_net_is_always_gross_minus_fee(self):
		fee, net = split(333.33, 10)
		self.assertEqual(fee + net, 333.33)

	def test_zero_rate_gives_the_publisher_everything(self):
		self.assertEqual(split(1000, 0), (0, 1000))

	def test_confirm_records_the_split(self):
		frappe.db.set_single_value("ApnaSlot Settings", "commission_rate", 10)
		payment = self._hold_one_slot()
		public.confirm_payment(payment)
		pay = frappe.get_doc("Payment Transaction", payment)
		self.assertEqual(pay.platform_fee, pay.amount / 10)
		self.assertEqual(pay.publisher_net, pay.amount - pay.platform_fee)

	def _hold_one_slot(self):
		venue = make_venue(base_price=500)
		resource = make_resource(venue)
		date = add_days(getdate(), 3).isoformat()
		slots = public.get_slots(resource, date)
		hold = public.hold_slots(venue, [line(resource, date, slots[0])], customer())
		return hold["payment"]
