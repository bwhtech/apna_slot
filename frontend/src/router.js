import { createRouter, createWebHistory } from "vue-router";
import { ensurePublisher } from "./publisher";
import { ensureCustomer } from "./customer";

async function manageGuard() {
	return (await ensurePublisher()) ? true : false;
}

async function customerGuard() {
	return (await ensureCustomer()) ? true : false;
}

export const router = createRouter({
	history: createWebHistory(),
	routes: [
		{
			path: "/",
			name: "Browse",
			component: () => import("./pages/Browse.vue"),
		},
		{
			path: "/v/:slug",
			name: "Venue",
			component: () => import("./pages/VenuePage.vue"),
		},
		{
			path: "/v/:slug/book",
			name: "Book",
			component: () => import("./pages/Checkout.vue"),
		},
		{
			path: "/v/:slug/confirmed/:order",
			name: "Confirmed",
			component: () => import("./pages/Confirmation.vue"),
		},
		{
			path: "/my",
			redirect: "/my/bookings",
		},
		{
			path: "/my/bookings",
			name: "MyBookings",
			component: () => import("./pages/MyBookings.vue"),
			beforeEnter: customerGuard,
		},
		{
			path: "/manage",
			name: "MyVenues",
			component: () => import("./pages/MyVenues.vue"),
			beforeEnter: manageGuard,
		},
		{
			path: "/manage/dashboard",
			name: "Dashboard",
			component: () => import("./pages/Dashboard.vue"),
			beforeEnter: manageGuard,
		},
		{
			path: "/manage/bookings",
			name: "Bookings",
			component: () => import("./pages/Bookings.vue"),
			beforeEnter: manageGuard,
		},
		{
			path: "/manage/venues/:name",
			name: "VenueEditor",
			component: () => import("./pages/VenueEditor.vue"),
			props: true,
			beforeEnter: manageGuard,
		},
	],
});
