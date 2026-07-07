"""Server-authoritative slot pricing. The client never posts a price."""

from frappe.utils import get_time

WEEKEND = ("Saturday", "Sunday")


def compute_price(venue, weekday, start_time):
	"""Price of one slot: base + every matching pricing rule (architecture 3.1)."""
	price = venue.base_price
	for rule in venue.pricing_rules:
		if _rule_matches(rule, weekday, start_time):
			price += rule.surcharge_amount
	return price


def _rule_matches(rule, weekday, start_time):
	return _day_matches(rule.day_type, weekday) and _time_matches(rule, start_time)


def _day_matches(day_type, weekday):
	if day_type == "All":
		return True
	if day_type == "Weekend":
		return weekday in WEEKEND
	return weekday not in WEEKEND  # Weekday = Mon–Fri


def _time_matches(rule, start_time):
	start = get_time(start_time)
	return get_time(rule.from_time) <= start < get_time(rule.to_time)
