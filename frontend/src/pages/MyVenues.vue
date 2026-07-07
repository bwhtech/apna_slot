<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { call, Button, Dialog, FormControl, Badge, toast } from 'frappe-ui'
import ManageShell from './ManageShell.vue'

const router = useRouter()
const venues = ref([])
const counts = ref({})
const loading = ref(true)
const showNew = ref(false)
const saving = ref(false)
const form = ref({ venue_name: '', base_price: 500 })

onMounted(loadVenues)

async function loadVenues() {
  loading.value = true
  try {
    venues.value = await call('frappe.client.get_list', {
      doctype: 'Venue',
      fields: ['name', 'venue_name', 'city', 'status'],
      order_by: 'modified desc',
      limit_page_length: 0,
    })
    await loadCounts()
  } finally {
    loading.value = false
  }
}

async function loadCounts() {
  const rows = await call('frappe.client.get_list', {
    doctype: 'Venue Resource',
    fields: ['venue'],
    limit_page_length: 0,
  })
  const tally = {}
  for (const row of rows) tally[row.venue] = (tally[row.venue] || 0) + 1
  counts.value = tally
}

async function createVenue() {
  if (!form.value.venue_name) return
  saving.value = true
  try {
    const doc = await call('frappe.client.insert', {
      doc: {
        doctype: 'Venue',
        venue_name: form.value.venue_name,
        base_price: form.value.base_price || 0,
      },
    })
    toast.success('Venue created')
    router.push(`/manage/venues/${doc.name}`)
  } catch (error) {
    toast.error(error.messages?.[0] || 'Could not create venue')
  } finally {
    saving.value = false
  }
}

const statusTheme = (status) =>
  ({ Published: 'green', Unpublished: 'orange', Draft: 'gray' })[status] || 'gray'
</script>

<template>
  <ManageShell>
    <div class="mb-6 flex items-center justify-between">
      <h1 class="text-2xl font-semibold">My Venues</h1>
      <Button variant="solid" theme="gray" icon-left="lucide-plus" label="New Venue" @click="showNew = true" />
    </div>

    <p v-if="loading" class="text-ink-gray-5">Loading…</p>

    <div
      v-else-if="!venues.length"
      class="flex flex-col items-center justify-center gap-3 py-16 text-center"
    >
      <div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
        <span class="lucide-building-2 size-6" aria-hidden="true" />
      </div>
      <p class="text-base text-ink-gray-7">No venues yet</p>
      <p class="text-sm text-ink-gray-5">Create your first venue to start taking bookings.</p>
    </div>

    <div v-else class="divide-y divide-outline-gray-1 border-y border-outline-gray-1">
      <button
        v-for="venue in venues"
        :key="venue.name"
        class="flex w-full items-center justify-between gap-4 px-1 py-3 text-left hover:bg-surface-gray-1"
        @click="router.push(`/manage/venues/${venue.name}`)"
      >
        <div class="min-w-0">
          <p class="truncate font-medium text-ink-gray-8">{{ venue.venue_name }}</p>
          <p class="mt-0.5 text-sm text-ink-gray-5">
            {{ venue.city || 'No city' }} · {{ counts[venue.name] || 0 }} resource(s)
          </p>
        </div>
        <Badge :label="venue.status" :theme="statusTheme(venue.status)" variant="subtle" />
      </button>
    </div>

    <Dialog v-model="showNew" :options="{ title: 'New Venue' }">
      <template #body-content>
        <div class="space-y-4">
          <FormControl v-model="form.venue_name" label="Venue Name" required placeholder="Green Turf Arena" />
          <FormControl v-model="form.base_price" type="number" label="Base Price (₹ per slot)" />
        </div>
        <div class="mt-6 flex justify-end gap-2">
          <Button label="Cancel" @click="showNew = false" />
          <Button variant="solid" theme="gray" label="Create" :loading="saving" @click="createVenue" />
        </div>
      </template>
    </Dialog>
  </ManageShell>
</template>
