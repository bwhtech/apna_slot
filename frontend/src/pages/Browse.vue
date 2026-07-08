<script setup>
import { ref, onMounted, watch } from "vue";
import { useRouter } from "vue-router";
import { call, FormControl } from "frappe-ui";
import VenueCard from "./browse/VenueCard.vue";
import { loadSession, session } from "../publisher";

const router = useRouter();
const method = (name) => `apna_slot.api.public.${name}`;

const loading = ref(true);
const venues = ref([]);
const cityOptions = ref([{ label: "All cities", value: "" }]);
const city = ref("");
const query = ref("");

onMounted(async () => {
	loadSession();
	await loadCities();
	await load();
});
watch(city, load);
watch(query, debounce(load, 300));

async function loadCities() {
	const cities = await call(method("list_cities"));
	cityOptions.value = [
		{ label: "All cities", value: "" },
		...cities.map((name) => ({ label: name, value: name })),
	];
}

let latest = 0;
async function load() {
	const token = ++latest;
	loading.value = true;
	try {
		const result = await call(method("search_venues"), {
			city: city.value || undefined,
			q: query.value || undefined,
		});
		if (token === latest) venues.value = result;
	} finally {
		if (token === latest) loading.value = false;
	}
}

function debounce(fn, wait) {
	let timer;
	return (...args) => {
		clearTimeout(timer);
		timer = setTimeout(() => fn(...args), wait);
	};
}

function open(venue) {
	router.push(`/v/${venue.slug}`);
}
</script>

<template>
	<div class="min-h-screen bg-surface-base text-ink-gray-9">
		<div class="mx-auto max-w-5xl p-4 sm:p-6">
			<header class="mb-6 flex items-start justify-between gap-4">
				<div>
					<h1 class="text-2xl font-semibold sm:text-3xl">Find a venue</h1>
					<p class="mt-1 text-sm text-ink-gray-6">
						Browse and book turf grounds, courts and halls near you.
					</p>
				</div>
				<router-link
					v-if="session.authenticated"
					to="/my/bookings"
					class="shrink-0 text-sm font-medium text-ink-gray-7 hover:text-ink-gray-9 hover:underline"
				>
					My bookings
				</router-link>
			</header>

			<div class="mb-6 flex flex-wrap items-end gap-3">
				<FormControl
					type="text"
					class="min-w-56 flex-1"
					placeholder="Search by name or city"
					v-model="query"
				>
					<template #prefix>
						<span class="lucide-search size-4 text-ink-gray-5" aria-hidden="true" />
					</template>
				</FormControl>
				<FormControl type="select" :options="cityOptions" v-model="city" />
			</div>

			<p v-if="loading" class="text-ink-gray-5">Loading…</p>

			<div
				v-else-if="!venues.length"
				class="rounded-lg border border-outline-gray-2 p-8 text-center text-sm text-ink-gray-5"
			>
				No venues match your search.
			</div>

			<div v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
				<VenueCard
					v-for="venue in venues"
					:key="venue.slug"
					:venue="venue"
					@click="open(venue)"
				/>
			</div>
		</div>
	</div>
</template>
