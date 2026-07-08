"""Order confirmation emails.

Wired in ``hooks.py`` via ``doc_events`` on Booking Order ``on_update``. Exactly
one customer email and one publisher email are queued on the transition to
``Confirmed`` — never on Held/Expired/Cancelled, and never twice.
"""

import frappe
from frappe.utils import format_time


def on_booking_order_update(doc, method=None):
	if _confirmed_transition(doc):
		frappe.enqueue(
			"apna_slot.notifications.send_confirmation_emails",
			queue="short",
			order=doc.name,
			now=bool(frappe.flags.in_test),
		)


def _confirmed_transition(doc):
	"""True only when a previously-saved order flips to Confirmed (never on insert)."""
	before = doc.get_doc_before_save()
	return doc.status == "Confirmed" and bool(before) and before.status != "Confirmed"


def send_confirmation_emails(order):
	order_doc = frappe.get_doc("Booking Order", order)
	for email in build_confirmation_emails(order_doc):
		# Best-effort: a mail outage must never fail an already-paid booking.
		try:
			frappe.sendmail(**email)
		except Exception:
			frappe.log_error(title=f"ApnaSlot: confirmation email failed ({order})")


def build_confirmation_emails(order_doc):
	"""One email for the customer, one for the venue publisher (both list all slots)."""
	venue = frappe.get_cached_doc("Venue", order_doc.venue)
	lines = _slot_lines(order_doc)
	emails = []
	if order_doc.customer_email:
		emails.append(_customer_email(order_doc, venue, lines))
	if venue.publisher:
		emails.append(_publisher_email(order_doc, venue, lines))
	return emails


def _customer_email(order_doc, venue, lines):
	return {
		"recipients": [order_doc.customer_email],
		"subject": f"Booking confirmed — {venue.venue_name} ({order_doc.name})",
		"message": frappe.render_template(_CUSTOMER_TEMPLATE, _context(order_doc, venue, lines)),
	}


def _publisher_email(order_doc, venue, lines):
	return {
		"recipients": [venue.publisher],
		"subject": f"New booking — {venue.venue_name} ({order_doc.name})",
		"message": frappe.render_template(_PUBLISHER_TEMPLATE, _context(order_doc, venue, lines)),
	}


def _slot_lines(order_doc):
	rows = frappe.get_all(
		"Booking",
		filters={"order": order_doc.name},
		fields=["resource", "booking_date", "start_time", "end_time", "amount"],
		order_by="booking_date asc, start_time asc",
	)
	for row in rows:
		row.resource_name = frappe.db.get_value("Venue Resource", row.resource, "resource_name")
		row.start = format_time(row.start_time, "HH:mm")
		row.end = format_time(row.end_time, "HH:mm")
	return rows


def _context(order_doc, venue, lines):
	return {"order": order_doc, "venue": venue, "lines": lines}


_CUSTOMER_TEMPLATE = """
<p>Hi {{ order.customer_name or "there" }},</p>
<p>Your booking at <b>{{ venue.venue_name }}</b> is confirmed. Order <b>{{ order.name }}</b>.</p>
<ul>
{% for line in lines %}
	<li>{{ line.resource_name }} — {{ line.booking_date }}, {{ line.start }}-{{ line.end }}
		(₹{{ "{:,.0f}".format(line.amount or 0) }})</li>
{% endfor %}
</ul>
<p><b>Total paid: ₹{{ "{:,.0f}".format(order.total_amount or 0) }}</b></p>
{% if venue.address %}<p>Address: {{ venue.address }}</p>{% endif %}
{% if venue.rules %}<p>Venue rules:</p>{{ venue.rules }}{% endif %}
<p>See you there!</p>
"""

_PUBLISHER_TEMPLATE = """
<p>You have a new booking at <b>{{ venue.venue_name }}</b> (Order {{ order.name }}).</p>
<p>Customer: {{ order.customer_name or "Guest" }}
	{% if order.customer_phone %}· {{ order.customer_phone }}{% endif %}
	{% if order.customer_email %}· {{ order.customer_email }}{% endif %}</p>
<ul>
{% for line in lines %}
	<li>{{ line.resource_name }} — {{ line.booking_date }}, {{ line.start }}-{{ line.end }}
		(₹{{ "{:,.0f}".format(line.amount or 0) }})</li>
{% endfor %}
</ul>
<p><b>Total: ₹{{ "{:,.0f}".format(order.total_amount or 0) }}</b></p>
"""
