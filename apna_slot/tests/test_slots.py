import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.engine.pricing import compute_price
from apna_slot.engine.slots import get_slots_for
from apna_slot.tests.fixtures import make_resource, make_venue


class TestSlots(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue(open_time="09:00:00", close_time="12:00:00", duration=60)
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 3).isoformat()

	def test_slot_count_and_boundaries(self):
		slots = get_slots_for(self.resource, self.date)
		self.assertEqual(len(slots), 3)
		self.assertEqual(slots[0]["start"], "09:00:00")
		self.assertEqual(slots[-1]["end"], "12:00:00")

	def test_compute_price_is_base(self):
		venue = frappe.get_doc("Venue", self.venue)
		self.assertEqual(compute_price(venue, "Monday", "09:00:00"), venue.base_price)

	def test_closed_weekday_has_no_slots(self):
		venue = frappe.get_doc("Venue", self.venue)
		for row in venue.weekly_availability:
			row.is_open = 0
		venue.save(ignore_permissions=True)
		self.assertEqual(get_slots_for(self.resource, self.date), [])
