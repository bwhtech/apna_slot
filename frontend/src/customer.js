import { call } from "frappe-ui";
import { loadSession, session } from "./publisher";

// Auth gate for customer routes: log in if guest, otherwise proceed (no role needed).
export async function ensureCustomer() {
	await loadSession();
	if (!session.authenticated) {
		const target = window.location.pathname + window.location.search;
		window.location.href = `/login?redirect-to=${encodeURIComponent(target)}`;
		return false;
	}
	return true;
}

export const getMyBookings = () => call("apna_slot.api.customer.get_my_bookings");

export const cancelBooking = (order) =>
	call("apna_slot.api.customer.cancel_booking", { order });
