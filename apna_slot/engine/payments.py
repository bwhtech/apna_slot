"""Payment gateway strategies for confirming a held order.

The mock gateway trusts the caller (dev/local). A real gateway verifies a
signed callback before the order is confirmed, so a tampered or replayed
callback can never drive an order to Confirmed.
"""

import hashlib
import hmac

import frappe
from frappe import _


def gateway_for(payment):
	"""Return the verifier matching a Payment Transaction's gateway."""
	return _GATEWAYS.get(payment.gateway, MockGateway)()


class MockGateway:
	"""Dev gateway — no real payment; the callback is always accepted."""

	def create_order(self, payment):
		return f"MOCK-ORDER-{payment.name}"

	def verify(self, payment, params):
		return f"MOCK-{payment.name}"


class RazorpayGateway:
	"""Verifies Razorpay's HMAC-SHA256 payment signature before confirming."""

	def create_order(self, payment):
		"""Allocate a Razorpay order id so the signature is bound to this order."""
		import razorpay

		client = razorpay.Client(auth=(_razorpay_key_id(), _razorpay_secret()))
		order = client.order.create(
			{"amount": _in_paise(payment.amount), "currency": "INR", "receipt": payment.name}
		)
		return order["id"]

	def verify(self, payment, params):
		payment_id = params.get("razorpay_payment_id")
		signature = params.get("razorpay_signature")
		if not payment_id or not signature:
			frappe.throw(_("Missing payment confirmation from the gateway."))
		self._assert_signature(payment.gateway_order_id, payment_id, signature)
		return payment_id

	def _assert_signature(self, order_id, payment_id, signature):
		expected = self._sign(f"{order_id}|{payment_id}")
		if not hmac.compare_digest(expected, signature):
			frappe.throw(_("Payment verification failed."))

	def _sign(self, body):
		secret = _razorpay_secret()
		return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def _razorpay_key_id():
	key_id = frappe.conf.get("razorpay_key_id")
	if not key_id:
		frappe.throw(_("Razorpay is not configured."))
	return key_id


def _razorpay_secret():
	secret = frappe.conf.get("razorpay_key_secret")
	if not secret:
		frappe.throw(_("Razorpay is not configured."))
	return secret


def _in_paise(amount):
	return int(round((amount or 0) * 100))


_GATEWAYS = {"Mock": MockGateway, "Razorpay": RazorpayGateway}
