<script setup>
import { ref, computed, onMounted } from "vue";
import { Badge, Button } from "frappe-ui";
import MyShell from "./MyShell.vue";
import { getMyBookings, cancelBooking } from "../customer";
import { money, clockTime } from "../format";

const loading = ref(true);
const error = ref(false);
const data = ref({ upcoming: [], past: [] });
const tab = ref("upcoming");
const confirmingOrder = ref(null);
const cancellingOrder = ref(null);

const orders = computed(() => data.value[tab.value] || []);

async function load() {
	loading.value = true;
	try {
		data.value = await getMyBookings();
		error.value = false;
	} catch (e) {
		error.value = true;
	} finally {
		loading.value = false;
	}
}

async function cancel(order) {
	cancellingOrder.value = order.name;
	try {
		await cancelBooking(order.name);
		confirmingOrder.value = null;
		await load();
	} finally {
		cancellingOrder.value = null;
	}
}

onMounted(load);
</script>

<template>
	<MyShell>
		<h1 class="mb-6 text-2xl font-semibold">My Bookings</h1>

		<div class="mb-5 flex gap-6 border-b border-outline-gray-1 text-sm">
			<button
				v-for="key in ['upcoming', 'past']"
				:key="key"
				class="-mb-px border-b-2 px-1 py-2 capitalize"
				:class="
					tab === key
						? 'border-ink-gray-9 font-medium text-ink-gray-9'
						: 'border-transparent text-ink-gray-6 hover:text-ink-gray-8'
				"
				@click="tab = key"
			>
				{{ key }} ({{ data[key].length }})
			</button>
		</div>

		<p v-if="loading" class="text-ink-gray-5">Loading…</p>

		<div
			v-else-if="error"
			class="rounded-lg border border-outline-red-2 p-8 text-center text-sm text-ink-red-5"
		>
			Could not load your bookings. Please refresh or try again.
		</div>

		<div
			v-else-if="!orders.length"
			class="rounded-lg border border-outline-gray-2 p-8 text-center text-sm text-ink-gray-5"
		>
			No {{ tab }} bookings yet.
		</div>

		<div v-else class="space-y-3">
			<div
				v-for="order in orders"
				:key="order.name"
				class="rounded-lg border border-outline-gray-2"
			>
				<div
					class="flex items-center justify-between border-b border-outline-gray-1 px-4 py-2.5"
				>
					<router-link
						:to="`/v/${order.venue.slug}`"
						class="text-sm font-medium text-ink-gray-8 hover:underline"
					>
						{{ order.venue.venue_name }}
						<span v-if="order.venue.city" class="text-ink-gray-5"
							>· {{ order.venue.city }}</span
						>
					</router-link>
					<div class="flex items-center gap-3">
						<span class="tabular-nums text-sm text-ink-gray-7">{{
							money(order.total_amount)
						}}</span>
						<Badge :label="order.status" theme="green" variant="subtle" />
					</div>
				</div>
				<div class="divide-y divide-outline-gray-1">
					<div
						v-for="line in order.lines"
						:key="line.name"
						class="flex items-center justify-between px-4 py-2 text-sm text-ink-gray-7"
					>
						<span>{{ line.resource_name }}</span>
						<span class="text-ink-gray-5">
							{{ line.booking_date }} · {{ clockTime(line.start_time) }}–{{
								clockTime(line.end_time)
							}}
						</span>
					</div>
				</div>

				<div
					v-if="tab === 'upcoming'"
					class="flex flex-wrap items-center justify-end gap-2 border-t border-outline-gray-1 px-4 py-2.5"
				>
					<template v-if="confirmingOrder === order.name">
						<span class="mr-auto text-sm text-ink-gray-6">
							Cancel this booking? The slot will be released.
						</span>
						<Button label="Keep" @click="confirmingOrder = null" />
						<Button
							theme="red"
							variant="solid"
							label="Yes, cancel"
							:loading="cancellingOrder === order.name"
							@click="cancel(order)"
						/>
					</template>
					<Button
						v-else
						theme="red"
						variant="subtle"
						label="Cancel booking"
						@click="confirmingOrder = order.name"
					/>
				</div>
			</div>
		</div>
	</MyShell>
</template>
