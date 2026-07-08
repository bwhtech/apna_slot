from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot import notifications
from apna_slot.api import public
from apna_slot.tests.fixtures import customer, line, make_resource, make_venue

CUSTOMER_EMAIL = "guest.reviewer@example.com"


class TestConfirmationEmails(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue()
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 2).isoformat()
		self.slots = public.get_slots(self.resource, self.date)

	def _hold(self, *targets):
		targets = targets or (self.slots[0],)
		lines = [line(self.resource, self.date, slot) for slot in targets]
		return public.hold_slots(self.venue, lines, customer(email=CUSTOMER_EMAIL))

	def test_confirm_triggers_one_send(self):
		with patch("apna_slot.notifications.send_confirmations") as spy:
			hold = self._hold(self.slots[0], self.slots[1])
			spy.assert_not_called()  # a bare hold never notifies
			public.confirm_payment(hold["payment"])
			spy.assert_called_once()
			self.assertEqual(spy.call_args.kwargs["order"], hold["order"])

	def test_no_send_when_hold_expires(self):
		with patch("apna_slot.notifications.send_confirmations") as spy:
			hold = self._hold()
			frappe.get_doc("Booking Order", hold["order"]).sync_status("Expired")
			spy.assert_not_called()

	def test_one_email_per_recipient_lists_every_slot(self):
		hold = self._hold(self.slots[0], self.slots[1])
		order_doc = frappe.get_doc("Booking Order", hold["order"])
		emails = notifications.build_confirmation_emails(order_doc)

		self.assertEqual(len(emails), 2)  # one customer + one publisher
		recipients = {next(iter(email["recipients"])) for email in emails}
		self.assertIn(CUSTOMER_EMAIL, recipients)
		for email in emails:
			self.assertEqual(email["message"].count("<li>"), 2)

	def test_sms_built_for_customer_with_phone(self):
		hold = self._hold(self.slots[0])
		order_doc = frappe.get_doc("Booking Order", hold["order"])
		messages = notifications.build_confirmation_messages(order_doc)

		self.assertEqual(len(messages), 1)  # one customer SMS per order
		self.assertEqual(messages[0]["receiver_list"], [order_doc.customer_phone])
		self.assertIn(order_doc.name, messages[0]["msg"])

	def test_no_sms_without_phone(self):
		hold = self._hold(self.slots[0])
		order_doc = frappe.get_doc("Booking Order", hold["order"])
		order_doc.customer_phone = None
		self.assertEqual(notifications.build_confirmation_messages(order_doc), [])

	def test_sms_outage_never_raises(self):
		hold = self._hold(self.slots[0])
		order_doc = frappe.get_doc("Booking Order", hold["order"])
		with patch("apna_slot.notifications._sms_configured", return_value=True), patch(
			"apna_slot.notifications.send_sms", side_effect=Exception("gateway down")
		):
			notifications.send_confirmation_sms(order_doc)  # best-effort: must not raise

	def test_sms_skipped_when_gateway_unconfigured(self):
		hold = self._hold(self.slots[0])
		order_doc = frappe.get_doc("Booking Order", hold["order"])
		with patch("apna_slot.notifications._sms_configured", return_value=False), patch(
			"apna_slot.notifications.send_sms"
		) as send:
			notifications.send_confirmation_sms(order_doc)
			send.assert_not_called()  # dark gateway → skipped, not a silent no-op send

	def test_no_phone_never_touches_gateway_gate(self):
		hold = self._hold(self.slots[0])
		order_doc = frappe.get_doc("Booking Order", hold["order"])
		order_doc.customer_phone = None
		with patch("apna_slot.notifications._sms_configured") as gate:
			notifications.send_confirmation_sms(order_doc)
			gate.assert_not_called()  # phone-less order never probes/flags a dark gateway
