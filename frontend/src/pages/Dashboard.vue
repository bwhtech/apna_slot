<script setup>
import { ref, onMounted } from 'vue'
import { call } from 'frappe-ui'
import ManageShell from './ManageShell.vue'
import { money, clockTime } from '../format'

const loading = ref(true)
const data = ref(null)

const tiles = () => [
  { label: "Today's bookings", value: data.value.bookings_today },
  { label: 'This week', value: data.value.bookings_week },
  { label: 'Revenue (week)', value: money(data.value.revenue_week) },
  { label: 'Revenue (month)', value: money(data.value.revenue_month) },
]

onMounted(async () => {
  try {
    data.value = await call('apna_slot.api.publisher.get_publisher_dashboard')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <ManageShell>
    <h1 class="mb-6 text-2xl font-semibold">Dashboard</h1>

    <p v-if="loading" class="text-ink-gray-5">Loading…</p>

    <template v-else-if="data">
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div
          v-for="tile in tiles()"
          :key="tile.label"
          class="rounded-lg border border-outline-gray-2 p-4"
        >
          <p class="text-sm text-ink-gray-5">{{ tile.label }}</p>
          <p class="mt-1 text-xl font-semibold tabular-nums text-ink-gray-9">{{ tile.value }}</p>
        </div>
      </div>

      <h2 class="mb-3 mt-8 text-sm font-medium text-ink-gray-8">Upcoming bookings</h2>
      <div
        v-if="!data.upcoming.length"
        class="rounded-lg border border-outline-gray-2 p-6 text-center text-sm text-ink-gray-5"
      >
        No upcoming bookings yet.
      </div>
      <div v-else class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
        <div
          v-for="booking in data.upcoming"
          :key="booking.name"
          class="flex items-center justify-between gap-4 p-3 text-sm"
        >
          <div class="min-w-0">
            <p class="truncate font-medium text-ink-gray-8">
              {{ booking.venue_name }} · {{ booking.resource_name }}
            </p>
            <p class="mt-0.5 text-ink-gray-5">
              {{ booking.booking_date }} · {{ clockTime(booking.start_time) }}–{{ clockTime(booking.end_time) }}
              <span v-if="booking.customer_name">· {{ booking.customer_name }}</span>
            </p>
          </div>
          <span class="tabular-nums text-ink-gray-7">{{ money(booking.amount) }}</span>
        </div>
      </div>

      <template v-if="data.by_venue.length">
        <h2 class="mb-3 mt-8 text-sm font-medium text-ink-gray-8">By venue (this month)</h2>
        <div class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
          <div
            v-for="row in data.by_venue"
            :key="row.venue"
            class="flex items-center justify-between p-3 text-sm"
          >
            <span class="font-medium text-ink-gray-8">{{ row.venue_name }}</span>
            <span class="text-ink-gray-5">
              {{ row.bookings }} booking(s) ·
              <b class="tabular-nums text-ink-gray-7">{{ money(row.revenue_month) }}</b>
            </span>
          </div>
        </div>
      </template>
    </template>
  </ManageShell>
</template>
