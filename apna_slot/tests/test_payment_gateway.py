import hashlib
import hmac

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from apna_slot.api import public
from apna_slot.tests.fixtures import customer, line, make_resource, make_venue

SECRET = "rzp_test_secret"


class TestPaymentGateway(IntegrationTestCase):
	def setUp(self):
		self.venue = make_venue(base_price=500)
		self.resource = make_resource(self.venue)
		self.date = add_days(getdate(), 3).isoformat()
		self.slots = public.get_slots(self.resource, self.date)
		self.hold = public.hold_slots(
			self.venue, [line(self.resource, self.date, self.slots[0])], customer()
		)
		self.payment = self.hold["payment"]
		frappe.conf.razorpay_key_secret = SECRET

	def tearDown(self):
		frappe.conf.pop("razorpay_key_secret", None)

	def _use_razorpay(self, order_id="order_test"):
		frappe.db.set_value(
			"Payment Transaction", self.payment, {"gateway": "Razorpay", "gateway_order_id": order_id}
		)
		return order_id

	def _sign(self, order_id, payment_id):
		body = f"{order_id}|{payment_id}".encode()
		return hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()

	def test_mock_gateway_confirms(self):
		result = public.confirm_payment(self.payment)
		self.assertEqual(result["status"], "Confirmed")
		self.assertTrue(frappe.db.get_value("Payment Transaction", self.payment, "gateway_ref").startswith("MOCK-"))

	def test_razorpay_valid_signature_confirms(self):
		order_id = self._use_razorpay()
		signature = self._sign(order_id, "pay_123")
		result = public.confirm_payment(self.payment, razorpay_payment_id="pay_123", razorpay_signature=signature)
		self.assertEqual(result["status"], "Confirmed")
		self.assertEqual(frappe.db.get_value("Payment Transaction", self.payment, "gateway_ref"), "pay_123")

	def test_razorpay_tampered_signature_rejected(self):
		self._use_razorpay()
		with self.assertRaises(frappe.ValidationError):
			public.confirm_payment(self.payment, razorpay_payment_id="pay_123", razorpay_signature="forged")
		self.assertEqual(frappe.db.get_value("Booking Order", self.hold["order"], "status"), "Held")
		self.assertEqual(frappe.db.get_value("Payment Transaction", self.payment, "status"), "Pending")

	def test_razorpay_missing_params_rejected(self):
		self._use_razorpay()
		with self.assertRaises(frappe.ValidationError):
			public.confirm_payment(self.payment)

	def test_razorpay_duplicate_callback_is_rejected(self):
		order_id = self._use_razorpay()
		signature = self._sign(order_id, "pay_123")
		public.confirm_payment(self.payment, razorpay_payment_id="pay_123", razorpay_signature=signature)
		with self.assertRaises(frappe.ValidationError):
			public.confirm_payment(self.payment, razorpay_payment_id="pay_123", razorpay_signature=signature)

	def test_razorpay_unconfigured_secret_rejected(self):
		frappe.conf.pop("razorpay_key_secret", None)
		order_id = self._use_razorpay()
		with self.assertRaises(frappe.ValidationError):
			public.confirm_payment(self.payment, razorpay_payment_id="pay_123", razorpay_signature="x")
