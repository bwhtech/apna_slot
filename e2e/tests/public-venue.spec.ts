import { test, expect } from "@playwright/test";

// Stable slug seeded by apna_slot.e2e_seed.setup_e2e_data.
const SEEDED_SLUG = "e2e-arena";
const SEEDED_VENUE_NAME = "E2E Arena";

test.describe("Public venue page", () => {
	test("renders the seeded venue and its slot grid", async ({ page }) => {
		await page.goto(`/v/${SEEDED_SLUG}`);
		await page.waitForLoadState("domcontentloaded");

		// Venue name from the seeded Published venue
		await expect(
			page.getByText(SEEDED_VENUE_NAME).first(),
		).toBeVisible({ timeout: 15000 });

		// The slot grid renders time slots for the active resource
		await expect(page.getByText(/\d{1,2}:\d{2}/).first()).toBeVisible({
			timeout: 15000,
		});
	});
});
