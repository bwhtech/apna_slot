"""Platform commission — split a confirmed payment into platform fee + publisher net.

The rate lives in the ``ApnaSlot Settings`` single; a 0 rate leaves the full
amount with the publisher (the MVP behaviour).
"""

import frappe
from frappe.utils import flt


def commission_rate():
	return flt(frappe.db.get_single_value("ApnaSlot Settings", "commission_rate"))


def split(amount, rate=None):
	"""Return ``(platform_fee, publisher_net)`` for a gross amount at the commission rate."""
	rate = commission_rate() if rate is None else rate
	fee = flt(flt(amount) * flt(rate) / 100, 2)
	return fee, flt(amount) - fee
