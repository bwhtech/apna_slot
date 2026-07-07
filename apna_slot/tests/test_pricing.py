import frappe
from frappe.tests import IntegrationTestCase

from apna_slot.engine.pricing import compute_price
from apna_slot.tests.fixtures import make_venue


class TestPricing(IntegrationTestCase):
	def setUp(self):
		self.venue = frappe.get_doc("Venue", make_venue(base_price=500))
		self._add_rule("Weekend", "Weekend", "00:00:00", "23:59:59", 200)
		self._add_rule("Peak", "All", "18:00:00", "22:00:00", 300)
		self.venue.save(ignore_permissions=True)

	def _add_rule(self, label, day_type, from_time, to_time, amount):
		self.venue.append(
			"pricing_rules",
			{
				"label": label,
				"day_type": day_type,
				"from_time": from_time,
				"to_time": to_time,
				"surcharge_amount": amount,
			},
		)

	def test_base_only_off_peak_weekday(self):
		self.assertEqual(compute_price(self.venue, "Monday", "09:00:00"), 500)

	def test_weekend_evening_stacks_both_surcharges(self):
		# base 500 + weekend 200 + peak 300 = 1000
		self.assertEqual(compute_price(self.venue, "Saturday", "19:00:00"), 1000)

	def test_weekday_peak_only(self):
		self.assertEqual(compute_price(self.venue, "Wednesday", "19:00:00"), 800)

	def test_weekend_off_peak(self):
		self.assertEqual(compute_price(self.venue, "Sunday", "10:00:00"), 700)

	def test_band_end_is_exclusive(self):
		# Peak band is 18:00–22:00; 22:00 start does not match.
		self.assertEqual(compute_price(self.venue, "Monday", "22:00:00"), 500)
