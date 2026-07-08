import { APIRequestContext } from "@playwright/test";
import { createDoc, deleteDoc, getDoc, getList } from "./frappe";

const WEEKDAYS = [
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
];

/**
 * Venue document interface.
 */
export interface Venue {
	name: string;
	venue_name: string;
	slug: string;
	status: string;
	base_price?: number;
	publisher?: string;
	creation?: string;
	modified?: string;
}

/**
 * Venue Resource document interface.
 */
export interface VenueResource {
	name: string;
	resource_name: string;
	venue: string;
	status: string;
}

/**
 * Booking Order document interface.
 */
export interface BookingOrder {
	name: string;
	venue: string;
	customer_name?: string;
	customer_email?: string;
	status: string;
	total_amount?: number;
}

/**
 * Generate a unique venue name for tests.
 */
export function generateVenueName(prefix = "E2E Test Arena"): string {
	const timestamp = Date.now();
	const random = Math.random().toString(36).substring(2, 8);
	return `${prefix} ${timestamp}-${random}`;
}

/**
 * Weekly availability rows for a venue (all days open).
 */
function weeklyAvailability(
	openTime = "06:00:00",
	closeTime = "22:00:00",
	duration = 60,
): Record<string, unknown>[] {
	return WEEKDAYS.map((weekday) => ({
		weekday,
		is_open: 1,
		open_time: openTime,
		close_time: closeTime,
		slot_duration_minutes: duration,
	}));
}

/**
 * Create a test Venue (with full weekly availability) via API.
 */
export async function createTestVenue(
	request: APIRequestContext,
	options: {
		venue_name?: string;
		slug?: string;
		base_price?: number;
		status?: string;
		publisher?: string;
	} = {},
): Promise<Venue> {
	const venue_name = options.venue_name || generateVenueName();
	const slug =
		options.slug ||
		venue_name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

	return createDoc<Venue>(request, "Venue", {
		venue_name,
		slug,
		status: options.status ?? "Published",
		base_price: options.base_price ?? 500,
		publisher: options.publisher,
		weekly_availability: weeklyAvailability(),
	});
}

/**
 * Create an Active Venue Resource under a venue via API.
 */
export async function createTestResource(
	request: APIRequestContext,
	options: { venue: string; resource_name?: string; status?: string },
): Promise<VenueResource> {
	return createDoc<VenueResource>(request, "Venue Resource", {
		resource_name: options.resource_name || "Test Court",
		venue: options.venue,
		status: options.status ?? "Active",
	});
}

/**
 * Get a Venue by name via API.
 */
export async function getVenue(
	request: APIRequestContext,
	name: string,
): Promise<Venue> {
	return getDoc<Venue>(request, "Venue", name);
}

/**
 * Cleanup test venues matching a name pattern.
 * Deletes linked bookings and resources first to avoid LinkExistsError.
 */
export async function cleanupTestVenues(
	request: APIRequestContext,
	namePattern = "E2E Test Arena",
): Promise<void> {
	const venues = await getList<Venue>(request, "Venue", {
		fields: ["name"],
		filters: { venue_name: ["like", `${namePattern}%`] },
		limit: 100,
	});

	for (const venue of venues) {
		await deleteLinked(request, "Booking", { venue: venue.name });
		await deleteLinked(request, "Booking Order", { venue: venue.name });
		await deleteLinked(request, "Venue Resource", { venue: venue.name });
		try {
			await deleteDoc(request, "Venue", venue.name);
		} catch (error) {
			console.warn(`Failed to delete venue ${venue.name}:`, error);
		}
	}
}

/**
 * Delete every document of a doctype matching filters (best-effort).
 */
async function deleteLinked(
	request: APIRequestContext,
	doctype: string,
	filters: Record<string, unknown>,
): Promise<void> {
	const rows = await getList<{ name: string }>(request, doctype, {
		fields: ["name"],
		filters,
		limit: 500,
	});
	for (const row of rows) {
		try {
			await deleteDoc(request, doctype, row.name);
		} catch (error) {
			console.warn(`Failed to delete ${doctype} ${row.name}:`, error);
		}
	}
}
