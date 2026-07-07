<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call, Button, FormControl, toast } from 'frappe-ui'
import MockGateway from './checkout/MockGateway.vue'
import { money, clockTime, slotKey } from '../format'

const route = useRoute()
const router = useRouter()
const slug = route.params.slug
const method = (name) => `apna_slot.api.public.${name}`

const venue = ref(null)
const cart = reactive(parseSelection())
const form = reactive({ name: '', phone: '', email: '' })
const holding = ref(false)
const paying = ref(false)
const hold = ref(null) // { order, payment, total_amount, expires_in }

const total = computed(() => cart.reduce((sum, item) => sum + Number(item.price), 0))

onMounted(loadVenue)

function parseSelection() {
  try {
    return JSON.parse(history.state?.selection || '[]')
  } catch (e) {
    return []
  }
}

async function loadVenue() {
  try {
    const data = await call(method('get_public_venue'), { slug })
    venue.value = data.venue
  } catch (e) {
    toast.error('This venue is not available.')
  }
}

function removeItem(key) {
  const index = cart.findIndex((item) => item.key === key)
  if (index >= 0) cart.splice(index, 1)
}

async function proceed() {
  if (!form.name || !form.phone) {
    toast.error('Name and phone are required.')
    return
  }
  holding.value = true
  try {
    const result = await call(method('hold_slots'), {
      venue: venue.value.name,
      slots: cart.map((item) => ({ resource: item.resource, date: item.date, start: item.start })),
      customer: { name: form.name, phone: form.phone, email: form.email },
    })
    if (!result.ok) return onSlotsTaken(result.taken || [])
    hold.value = result
  } finally {
    holding.value = false
  }
}

function onSlotsTaken(taken) {
  const takenKeys = new Set(taken.map((slot) => slotKey(slot.resource, slot.date, slot.start)))
  for (let index = cart.length - 1; index >= 0; index--) {
    if (takenKeys.has(cart[index].key)) cart.splice(index, 1)
  }
  toast.error('Some slots were just taken. They have been removed — please re-select.')
}

async function pay() {
  paying.value = true
  try {
    await call(method('confirm_payment'), { payment: hold.value.payment })
    router.push(`/v/${slug}/confirmed/${hold.value.order}`)
  } catch (e) {
    toast.error(e.messages?.[0] || 'Payment could not be completed.')
    paying.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-9">
    <div class="mx-auto max-w-2xl p-4 sm:p-6">
      <button
        class="mb-4 flex items-center gap-1 text-sm text-ink-gray-6 hover:text-ink-gray-8"
        @click="router.push(`/v/${slug}`)"
      >
        <span class="lucide-arrow-left size-4" aria-hidden="true" /> Back to venue
      </button>

      <template v-if="!hold">
        <h1 class="text-xl font-semibold">Checkout</h1>
        <p v-if="venue" class="mt-1 text-sm text-ink-gray-6">{{ venue.venue_name }}</p>

        <div class="mt-4 divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
          <div
            v-for="item in cart"
            :key="item.key"
            class="flex items-center justify-between p-3 text-sm"
          >
            <span>
              {{ item.resourceName }} · {{ item.date }} ·
              {{ clockTime(item.start) }}–{{ clockTime(item.end) }}
            </span>
            <span class="flex items-center gap-3">
              <span class="tabular-nums">{{ money(item.price) }}</span>
              <button
                class="lucide-x size-4 text-ink-gray-5 hover:text-ink-red-6"
                aria-label="Remove"
                @click="removeItem(item.key)"
              />
            </span>
          </div>
          <p v-if="!cart.length" class="p-3 text-sm text-ink-gray-5">
            No slots selected. Go back to pick some.
          </p>
        </div>

        <p class="mt-3 text-ink-gray-8">
          Total <b class="tabular-nums">{{ money(total) }}</b>
        </p>

        <div v-if="cart.length" class="mt-6 space-y-4">
          <h2 class="text-base font-medium">Your details</h2>
          <FormControl v-model="form.name" label="Name" required placeholder="Full name" />
          <FormControl v-model="form.phone" label="Phone" required placeholder="Mobile number" />
          <FormControl
            v-model="form.email"
            type="email"
            label="Email"
            description="Optional — to create an account later."
          />
          <Button
            variant="solid"
            theme="blue"
            class="w-full"
            :loading="holding"
            :label="`Proceed to pay ${money(total)}`"
            @click="proceed"
          />
        </div>
      </template>

      <MockGateway
        v-else
        :amount="hold.total_amount"
        :expires-in="hold.expires_in"
        :paying="paying"
        @pay="pay"
      />
    </div>
  </div>
</template>
