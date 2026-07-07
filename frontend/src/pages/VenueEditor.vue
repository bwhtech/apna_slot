<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { call, Button, Badge, toast } from 'frappe-ui'
import ManageShell from './ManageShell.vue'
import DetailsTab from './editor/DetailsTab.vue'
import ResourcesTab from './editor/ResourcesTab.vue'
import AvailabilityTab from './editor/AvailabilityTab.vue'
import PricingTab from './editor/PricingTab.vue'
import GalleryTab from './editor/GalleryTab.vue'
import PublishTab from './editor/PublishTab.vue'

const props = defineProps({ name: String })
const router = useRouter()

const doc = ref(null)
const loading = ref(true)
const saving = ref(false)
const tab = ref('Details')
const tabs = ['Details', 'Resources', 'Availability', 'Pricing', 'Gallery', 'Publish']
const CHILD_TABLES = ['weekly_availability', 'availability_exceptions', 'pricing_rules', 'gallery']

onMounted(load)

function normalize(fetched) {
  for (const table of CHILD_TABLES) fetched[table] = fetched[table] || []
  return fetched
}

async function load() {
  loading.value = true
  try {
    doc.value = normalize(await call('frappe.client.get', { doctype: 'Venue', name: props.name }))
  } catch (error) {
    toast.error('Could not load venue')
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    doc.value = normalize(await call('frappe.client.save', { doc: doc.value }))
    toast.success('Saved')
  } catch (error) {
    toast.error(error.messages?.[0] || 'Save failed')
  } finally {
    saving.value = false
  }
}

const statusTheme = (status) =>
  ({ Published: 'green', Unpublished: 'orange', Draft: 'gray' })[status] || 'gray'
</script>

<template>
  <ManageShell>
    <p v-if="loading" class="text-ink-gray-5">Loading…</p>

    <template v-else-if="doc">
      <div class="mb-6 flex items-center justify-between gap-4">
        <div class="flex min-w-0 items-center gap-3">
          <Button variant="ghost" icon="lucide-arrow-left" aria-label="Back" @click="router.push('/manage')" />
          <h1 class="truncate text-2xl font-semibold">{{ doc.venue_name }}</h1>
          <Badge :label="doc.status" :theme="statusTheme(doc.status)" variant="subtle" />
        </div>
        <Button variant="solid" theme="gray" label="Save" :loading="saving" @click="save" />
      </div>

      <div class="mb-6 flex flex-wrap gap-1 border-b border-outline-gray-1">
        <button
          v-for="name in tabs"
          :key="name"
          class="border-b-2 px-3 py-2 text-sm"
          :class="
            tab === name
              ? 'border-ink-gray-9 font-medium text-ink-gray-9'
              : 'border-transparent text-ink-gray-5 hover:text-ink-gray-7'
          "
          @click="tab = name"
        >
          {{ name }}
        </button>
      </div>

      <DetailsTab v-if="tab === 'Details'" :doc="doc" />
      <ResourcesTab v-else-if="tab === 'Resources'" :venue="doc.name" />
      <AvailabilityTab v-else-if="tab === 'Availability'" :doc="doc" />
      <PricingTab v-else-if="tab === 'Pricing'" :doc="doc" />
      <GalleryTab v-else-if="tab === 'Gallery'" :doc="doc" />
      <PublishTab v-else :doc="doc" @reload="load" />
    </template>
  </ManageShell>
</template>
