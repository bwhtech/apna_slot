<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { call, FormControl, Badge } from 'frappe-ui'
import ManageShell from './ManageShell.vue'
import { money, clockTime } from '../format'

const loading = ref(true)
const bookings = ref([])
const venues = ref([])
const venueNames = ref({})
const resourceNames = ref({})
const orders = ref({})

const statusFilter = ref('Confirmed')
const venueFilter = ref('')

const statusOptions = ['', 'Held', 'Confirmed', 'Cancelled', 'Expired'].map((value) => ({
  label: value || 'All statuses',
  value,
}))
const venueOptions = computed(() => [
  { label: 'All venues', value: '' },
  ...venues.value.map((venue) => ({ label: venue.venue_name, value: venue.name })),
])

// Group booking lines under their order so multi-slot orders read as one booking.
const groups = computed(() => {
  const byOrder = new Map()
  for (const line of bookings.value) {
    if (!byOrder.has(line.order)) byOrder.set(line.order, [])
    byOrder.get(line.order).push(line)
  }
  return [...byOrder.entries()].map(([order, lines]) => ({
    order,
    lines,
    customer: orders.value[order]?.customer_name,
    status: lines[0].status,
    total: lines.reduce((sum, line) => sum + (line.amount || 0), 0),
  }))
})

const statusTheme = (status) =>
  ({ Confirmed: 'green', Held: 'orange', Cancelled: 'red', Expired: 'gray' })[status] || 'gray'

onMounted(loadReferenceData)
watch([statusFilter, venueFilter], loadBookings)

async function loadReferenceData() {
  venues.value = await call('frappe.client.get_list', {
    doctype: 'Venue',
    fields: ['name', 'venue_name'],
    limit_page_length: 0,
  })
  venueNames.value = Object.fromEntries(venues.value.map((v) => [v.name, v.venue_name]))
  const resources = await call('frappe.client.get_list', {
    doctype: 'Venue Resource',
    fields: ['name', 'resource_name'],
    limit_page_length: 0,
  })
  resourceNames.value = Object.fromEntries(resources.map((r) => [r.name, r.resource_name]))
  await loadBookings()
}

async function loadBookings() {
  loading.value = true
  try {
    const filters = {}
    if (statusFilter.value) filters.status = statusFilter.value
    if (venueFilter.value) filters.venue = venueFilter.value
    bookings.value = await call('frappe.client.get_list', {
      doctype: 'Booking',
      fields: ['name', 'order', 'venue', 'resource', 'booking_date', 'start_time', 'end_time', 'amount', 'status'],
      filters,
      order_by: 'booking_date desc, start_time asc',
      limit_page_length: 0,
    })
    await loadOrders()
  } finally {
    loading.value = false
  }
}

async function loadOrders() {
  const orderIds = [...new Set(bookings.value.map((line) => line.order))]
  if (!orderIds.length) return (orders.value = {})
  const rows = await call('frappe.client.get_list', {
    doctype: 'Booking Order',
    fields: ['name', 'customer_name'],
    filters: { name: ['in', orderIds] },
    limit_page_length: 0,
  })
  orders.value = Object.fromEntries(rows.map((row) => [row.name, row]))
}
</script>

<template>
  <ManageShell>
    <div class="mb-6 flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-semibold">Bookings</h1>
      <div class="flex items-center gap-2">
        <FormControl type="select" :options="venueOptions" v-model="venueFilter" />
        <FormControl type="select" :options="statusOptions" v-model="statusFilter" />
      </div>
    </div>

    <p v-if="loading" class="text-ink-gray-5">Loading…</p>

    <div
      v-else-if="!groups.length"
      class="rounded-lg border border-outline-gray-2 p-8 text-center text-sm text-ink-gray-5"
    >
      No bookings match these filters.
    </div>

    <div v-else class="space-y-3">
      <div
        v-for="group in groups"
        :key="group.order"
        class="rounded-lg border border-outline-gray-2"
      >
        <div class="flex items-center justify-between border-b border-outline-gray-1 px-4 py-2.5">
          <div class="text-sm">
            <span class="font-medium text-ink-gray-8">{{ group.order }}</span>
            <span v-if="group.customer" class="text-ink-gray-5"> · {{ group.customer }}</span>
          </div>
          <div class="flex items-center gap-3">
            <span class="tabular-nums text-sm text-ink-gray-7">{{ money(group.total) }}</span>
            <Badge :label="group.status" :theme="statusTheme(group.status)" variant="subtle" />
          </div>
        </div>
        <div class="divide-y divide-outline-gray-1">
          <div
            v-for="line in group.lines"
            :key="line.name"
            class="flex items-center justify-between px-4 py-2 text-sm text-ink-gray-7"
          >
            <span>
              {{ venueNames[line.venue] }} · {{ resourceNames[line.resource] }}
            </span>
            <span class="text-ink-gray-5">
              {{ line.booking_date }} · {{ clockTime(line.start_time) }}–{{ clockTime(line.end_time) }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </ManageShell>
</template>
