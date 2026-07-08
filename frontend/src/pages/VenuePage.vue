<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call, Button } from 'frappe-ui'
import VenueHero from './venue/VenueHero.vue'
import SlotGrid from './venue/SlotGrid.vue'
import SelectionCart from './venue/SelectionCart.vue'
import ReviewList from './venue/ReviewList.vue'
import { todayISO, slotKey } from '../format'

const route = useRoute()
const router = useRouter()
const slug = route.params.slug

const method = (name) => `apna_slot.api.public.${name}`

const loading = ref(true)
const error = ref('')
const venue = ref(null)
const resources = ref([])
const activeResource = ref(null)
const date = ref(todayISO())
const slots = ref([])
const slotsLoading = ref(false)
const cart = reactive([])

const selectedStarts = computed(() => {
  const starts = new Set()
  for (const item of cart) {
    if (item.resource === activeResource.value?.name && item.date === date.value) {
      starts.add(item.start)
    }
  }
  return starts
})

onMounted(load)
watch([activeResource, date], loadSlots)

async function load() {
  loading.value = true
  try {
    const data = await call(method('get_public_venue'), { slug })
    venue.value = data.venue
    resources.value = data.resources
    activeResource.value = data.resources[0] || null
  } catch (e) {
    error.value = 'This venue is not available.'
  } finally {
    loading.value = false
  }
}

async function loadSlots() {
  if (!activeResource.value) return
  slotsLoading.value = true
  try {
    slots.value = await call(method('get_slots'), {
      resource: activeResource.value.name,
      date: date.value,
    })
  } finally {
    slotsLoading.value = false
  }
}

function toggle(slot) {
  const key = slotKey(activeResource.value.name, date.value, slot.start)
  const index = cart.findIndex((item) => item.key === key)
  if (index >= 0) {
    cart.splice(index, 1)
    return
  }
  cart.push({
    key,
    resource: activeResource.value.name,
    resourceName: activeResource.value.resource_name,
    date: date.value,
    start: slot.start,
    end: slot.end,
    price: slot.price,
  })
}

function removeFromCart(key) {
  const index = cart.findIndex((item) => item.key === key)
  if (index >= 0) cart.splice(index, 1)
}

function book() {
  // Phase 3 wires the checkout; carry the selection as router state.
  router.push({ path: `/v/${slug}/book`, state: { selection: JSON.stringify(cart) } })
}
</script>

<template>
  <div class="min-h-screen bg-surface-base pb-40 text-ink-gray-9">
    <div class="mx-auto max-w-2xl p-4 sm:p-6">
      <p v-if="loading" class="text-ink-gray-6">Loading…</p>

      <div
        v-else-if="error"
        class="rounded-lg border border-outline-gray-2 p-6 text-ink-gray-7"
      >
        {{ error }}
      </div>

      <template v-else>
        <VenueHero :venue="venue" />

        <div v-if="resources.length" class="mt-6 space-y-4">
          <div class="flex flex-wrap gap-2">
            <Button
              v-for="res in resources"
              :key="res.name"
              :variant="activeResource?.name === res.name ? 'solid' : 'subtle'"
              theme="gray"
              @click="activeResource = res"
            >
              <span class="flex flex-col items-start leading-tight">
                <span>{{ res.resource_name }}</span>
                <span v-if="res.category" class="text-xs text-ink-gray-5">
                  {{ res.category }}
                </span>
              </span>
            </Button>
          </div>

          <div class="flex items-center gap-2">
            <label class="text-sm text-ink-gray-6" for="date">Date</label>
            <input
              id="date"
              v-model="date"
              type="date"
              :min="todayISO()"
              class="rounded-lg border border-outline-gray-2 bg-surface-white px-3 py-1.5 text-sm text-ink-gray-8"
            />
          </div>

          <SlotGrid
            :slots="slots"
            :selected-starts="selectedStarts"
            :loading="slotsLoading"
            @toggle="toggle"
          />
        </div>

        <p v-else class="mt-6 text-ink-gray-5">This venue has no bookable resources yet.</p>

        <ReviewList :venue="venue" />
      </template>
    </div>

    <SelectionCart :items="cart" @book="book" @remove="removeFromCart" />
  </div>
</template>
