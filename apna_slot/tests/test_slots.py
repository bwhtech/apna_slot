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

	def test_closed_exception_overrides_open_day(self):
		self._add_exception("Closed")
		self.assertEqual(get_slots_for(self.resource, self.date), [])

	def test_special_hours_exception_overrides_weekly(self):
		self._add_exception("Special Hours", open_time="10:00:00", close_time="11:00:00")
		slots = get_slots_for(self.resource, self.date)
		self.assertEqual(len(slots), 1)
		self.assertEqual(slots[0]["start"], "10:00:00")
		self.assertEqual(slots[0]["end"], "11:00:00")

	def test_midnight_crossing_generates_next_day_slots(self):
		venue = make_venue(open_time="22:00:00", close_time="01:00:00", duration=60)
		resource = make_resource(venue)
		slots = get_slots_for(resource, self.date)
		# 22:00, 23:00, 00:00 (wrapped) → 3 slots; last ends at 01:00.
		self.assertEqual([s["start"] for s in slots], ["22:00:00", "23:00:00", "00:00:00"])
		self.assertEqual(slots[-1]["end"], "01:00:00")

	def _add_exception(self, exception_type, open_time=None, close_time=None):
		venue = frappe.get_doc("Venue", self.venue)
		venue.append(
			"availability_exceptions",
			{
				"date": self.date,
				"exception_type": exception_type,
				"open_time": open_time,
				"close_time": close_time,
			},
		)
		venue.save(ignore_permissions=True)
