<script setup>
import { ref, onMounted } from 'vue'
import { call, FormControl, Button, toast } from 'frappe-ui'

const props = defineProps({ venue: [String, Number] })

const resources = ref([])
const loading = ref(true)

onMounted(load)

async function load() {
  loading.value = true
  try {
    resources.value = await call('frappe.client.get_list', {
      doctype: 'Venue Resource',
      filters: { venue: props.venue },
      fields: ['name', 'resource_name', 'category', 'status', 'sort_order'],
      order_by: 'sort_order asc, creation asc',
      limit_page_length: 0,
    })
  } finally {
    loading.value = false
  }
}

const addResource = () =>
  resources.value.push({ resource_name: '', category: '', status: 'Active', sort_order: 0 })

async function saveResource(row) {
  if (!row.resource_name) return toast.error('Resource name is required')
  const doc = { doctype: 'Venue Resource', venue: props.venue, ...row }
  const saved = row.name
    ? await call('frappe.client.save', { doc })
    : await call('frappe.client.insert', { doc })
  Object.assign(row, saved)
  toast.success('Resource saved')
}

async function deleteResource(row, index) {
  if (row.name) {
    await call('frappe.client.delete', { doctype: 'Venue Resource', name: row.name })
  }
  resources.value.splice(index, 1)
  toast.success('Resource removed')
}
</script>

<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between">
      <div>
        <h3 class="text-lg font-medium text-ink-gray-8">Resources</h3>
        <p class="text-sm text-ink-gray-5">Courts, grounds, or rooms booked independently.</p>
      </div>
      <Button variant="subtle" icon-left="lucide-plus" label="Add Resource" @click="addResource" />
    </div>

    <p v-if="loading" class="text-sm text-ink-gray-5">Loading…</p>
    <p v-else-if="!resources.length" class="text-sm text-ink-gray-5">
      No resources yet. Add at least one to publish.
    </p>

    <div v-else class="space-y-3">
      <div
        v-for="(row, index) in resources"
        :key="row.name || index"
        class="flex flex-wrap items-end gap-3 rounded border border-outline-gray-2 p-3"
      >
        <FormControl v-model="row.resource_name" label="Name" placeholder="Court A" />
        <FormControl v-model="row.category" label="Category" placeholder="Badminton" />
        <FormControl
          v-model="row.status"
          type="select"
          label="Status"
          :options="['Active', 'Inactive']"
        />
        <Button icon-left="lucide-check" label="Save" @click="saveResource(row)" />
        <Button variant="ghost" theme="red" icon="lucide-trash-2" @click="deleteResource(row, index)" />
      </div>
    </div>
  </div>
</template>
