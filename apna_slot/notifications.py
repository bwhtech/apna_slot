"""Order confirmation notifications (email + SMS).

Wired in ``hooks.py`` via ``doc_events`` on Booking Order ``on_update``. On the
transition to ``Confirmed`` — never on Held/Expired/Cancelled, and never twice —
each channel delivers one message per recipient. Every send is best-effort: an
outage on one channel must never fail an already-paid booking.
"""

import frappe
from frappe.core.doctype.sms_settings.sms_settings import send_sms
from frappe.utils import format_time


def on_booking_order_update(doc, method=None):
	if _confirmed_transition(doc):
		frappe.enqueue(
			"apna_slot.notifications.send_confirmations",
			queue="short",
			order=doc.name,
			now=bool(frappe.flags.in_test),
		)


def _confirmed_transition(doc):
	"""True only when a previously-saved order flips to Confirmed (never on insert)."""
	before = doc.get_doc_before_save()
	return doc.status == "Confirmed" and bool(before) and before.status != "Confirmed"


def send_confirmations(order):
	"""Fan the confirmation out to every channel for one order (slot lines built once)."""
	order_doc = frappe.get_doc("Booking Order", order)
	lines = _slot_lines(order_doc)
	send_confirmation_emails(order_doc, lines)
	send_confirmation_sms(order_doc, lines)


def send_confirmation_emails(order_doc, lines=None):
	for email in build_confirmation_emails(order_doc, lines):
		_deliver(frappe.sendmail, email, order_doc.name, "email")


def send_confirmation_sms(order_doc, lines=None):
	messages = build_confirmation_messages(order_doc, lines)
	if not messages or not _sms_configured():
		return
	for message in messages:
		_deliver(send_sms, message, order_doc.name, "SMS")


def _sms_configured():
	"""Skip + flag when SMS Settings has no gateway — send_sms would silently no-op."""
	if frappe.db.get_single_value("SMS Settings", "sms_gateway_url"):
		return True
	frappe.log_error(title="ApnaSlot: SMS gateway not configured — confirmation SMS skipped")
	return False


def _deliver(send, payload, order, channel):
	"""Best-effort dispatch: a channel outage never fails a paid booking."""
	try:
		send(**payload)
	except Exception:
		frappe.log_error(title=f"ApnaSlot: confirmation {channel} failed ({order})")


def build_confirmation_emails(order_doc, lines=None):
	"""One email for the customer, one for the venue publisher (both list all slots)."""
	venue = frappe.get_cached_doc("Venue", order_doc.venue)
	lines = _slot_lines(order_doc) if lines is None else lines
	emails = []
	if order_doc.customer_email:
		emails.append(_customer_email(order_doc, venue, lines))
	if venue.publisher:
		emails.append(_publisher_email(order_doc, venue, lines))
	return emails


def build_confirmation_messages(order_doc, lines=None):
	"""SMS confirmation for the customer; empty when no phone is on file."""
	phone = (order_doc.customer_phone or "").strip()
	if not phone:
		return []
	venue = frappe.get_cached_doc("Venue", order_doc.venue)
	lines = _slot_lines(order_doc) if lines is None else lines
	return [
		{
			"receiver_list": [phone],
			"msg": _confirmation_sms(order_doc, venue, lines),
			"success_msg": False,
		}
	]


def _confirmation_sms(order_doc, venue, lines):
	first = lines[0] if lines else None
	when = f"{first.booking_date} {first.start}" if first else "your slot"
	total = f"{order_doc.total_amount or 0:,.0f}"
	return (
		f"Booking confirmed at {venue.venue_name}! "
		f"{len(lines)} slot(s) from {when}. "
		f"Total Rs {total}. Order {order_doc.name}"
	)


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
