<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { call, Button } from 'frappe-ui'

const route = useRoute()
const slug = route.params.slug

const loading = ref(true)
const error = ref('')
const venue = ref(null)
const resource = ref(null)
const date = ref(todayISO())
const slots = ref([])
const selected = ref(null)
const hold = ref(null)
const paying = ref(false)
const justBooked = ref(false)

const method = (name) => `apna_slot.api.public.${name}`

onMounted(load)

async function load() {
  loading.value = true
  try {
    const data = await call(method('get_public_venue'), { slug })
    venue.value = data.venue
    resource.value = data.resources[0]
    await loadSlots()
  } catch (e) {
    error.value = 'This venue is not available.'
  } finally {
    loading.value = false
  }
}

async function loadSlots() {
  slots.value = await call(method('get_slots'), {
    resource: resource.value.name,
    date: date.value,
  })
}

async function selectAndHold(slot) {
  if (!slot.available || hold.value) return
  selected.value = slot
  justBooked.value = false
  const result = await call(method('hold_slots'), {
    venue: venue.value.name,
    slots: [{ resource: resource.value.name, date: date.value, start: slot.start }],
    customer: { name: 'Guest', phone: '0000000000' },
  })
  if (!result.ok) {
    selected.value = null
    error.value = 'That slot was just taken. Please pick another.'
    await loadSlots()
    return
  }
  error.value = ''
  hold.value = result
}

async function pay() {
  paying.value = true
  try {
    await call(method('confirm_payment'), { payment: hold.value.payment })
    hold.value = null
    selected.value = null
    justBooked.value = true
    await loadSlots()
  } finally {
    paying.value = false
  }
}

function todayISO() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

function money(amount) {
  return `₹${Number(amount).toLocaleString('en-IN')}`
}

function clockTime(value) {
  return String(value).slice(0, 5)
}
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-9">
    <div class="mx-auto max-w-2xl p-6">
      <p v-if="loading" class="text-ink-gray-6">Loading…</p>

      <div
        v-else-if="error && !venue"
        class="rounded-lg border border-outline-gray-2 p-6 text-ink-gray-7"
      >
        {{ error }}
      </div>

      <template v-else>
        <header class="mb-6">
          <h1 class="text-2xl font-semibold">{{ venue.venue_name }}</h1>
          <p class="mt-1 text-ink-gray-6">
            {{ resource.resource_name }} · {{ date }}
          </p>
        </header>

        <div
          v-if="justBooked"
          class="mb-4 rounded-lg border border-outline-green-2 bg-surface-green-2 p-3 font-medium text-ink-green-6"
        >
          Booked ✓
        </div>

        <p
          v-if="error"
          class="mb-4 rounded-lg border border-outline-red-2 bg-surface-red-2 p-3 text-ink-red-6"
        >
          {{ error }}
        </p>

        <section>
          <h2 class="mb-3 text-sm text-ink-gray-5">Available slots today</h2>

          <div v-if="slots.length" class="grid grid-cols-2 gap-2 sm:grid-cols-3">
            <Button
              v-for="slot in slots"
              :key="slot.start"
              :variant="selected && selected.start === slot.start ? 'solid' : 'subtle'"
              theme="gray"
              :disabled="!slot.available || (!!hold && (!selected || selected.start !== slot.start))"
              @click="selectAndHold(slot)"
            >
              <span class="flex flex-col items-center leading-tight">
                <span>{{ clockTime(slot.start) }}</span>
                <span class="text-xs text-ink-gray-6">
                  {{ slot.available ? money(slot.price) : 'Booked' }}
                </span>
              </span>
            </Button>
          </div>

          <p v-else class="text-ink-gray-5">No slots available today.</p>
        </section>

        <section
          v-if="hold"
          class="mt-6 rounded-lg border border-outline-gray-2 p-4"
        >
          <p class="mb-3 text-ink-gray-8">
            Total <b>{{ money(hold.total_amount) }}</b>
          </p>
          <Button variant="solid" theme="blue" :loading="paying" @click="pay">
            Pay {{ money(hold.total_amount) }} (mock)
          </Button>
        </section>
      </template>
    </div>
  </div>
</template>
