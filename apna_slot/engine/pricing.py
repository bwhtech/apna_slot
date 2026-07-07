"""Server-authoritative slot pricing. The client never posts a price."""


def compute_price(venue, weekday, start_time):
	"""Price of one slot.

	Phase 0: base price only. Phase 2 adds the surcharge loop over
	``venue.pricing_rules`` (day-type + time-band), per architecture 3.1.
	"""
	return venue.base_price
