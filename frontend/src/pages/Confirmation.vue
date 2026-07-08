<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call, Button, Dialog, FormControl, toast } from 'frappe-ui'
import { money, clockTime } from '../format'
import ReviewForm from './confirmation/ReviewForm.vue'

const route = useRoute()
const router = useRouter()
const method = (name) => `apna_slot.api.public.${name}`

const loading = ref(true)
const order = ref(null)
const showAccount = ref(false)
const password = ref('')
const creating = ref(false)

onMounted(loadOrder)

async function loadOrder() {
  try {
    order.value = await call(method('get_order'), { order: route.params.order })
  } catch (e) {
    toast.error('Order not found.')
  } finally {
    loading.value = false
  }
}

function markReviewed(booking) {
  const line = order.value.lines.find((item) => item.name === booking)
  if (line) line.reviewed = true
}

async function createAccount() {
  if (!password.value) return
  creating.value = true
  try {
    await call(method('create_account_from_order'), {
      order: order.value.order,
      password: password.value,
    })
    order.value.has_account = true
    showAccount.value = false
    toast.success('Account created. You can now log in with your email.')
  } catch (e) {
    toast.error(e.messages?.[0] || 'Could not create account.')
  } finally {
    creating.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-9">
    <div class="mx-auto max-w-2xl p-4 sm:p-6">
      <p v-if="loading" class="text-ink-gray-6">Loading…</p>

      <template v-else-if="order">
        <div class="flex items-center gap-3">
          <span class="lucide-circle-check-big size-8 text-ink-green-5" aria-hidden="true" />
          <div>
            <h1 class="text-xl font-semibold">Booking confirmed</h1>
            <p class="text-sm text-ink-gray-6">
              {{ order.venue?.venue_name }} · Order {{ order.order }}
            </p>
          </div>
        </div>

        <div class="mt-6 divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
          <div
            v-for="(line, index) in order.lines"
            :key="index"
            class="flex items-center justify-between p-3 text-sm"
          >
            <span>
              {{ line.resource_name }} · {{ line.booking_date }} ·
              {{ clockTime(line.start_time) }}–{{ clockTime(line.end_time) }}
            </span>
            <span class="tabular-nums">{{ money(line.amount) }}</span>
          </div>
        </div>

        <p class="mt-3 text-ink-gray-8">
          Total paid <b class="tabular-nums">{{ money(order.total_amount) }}</b>
        </p>

        <div class="mt-6 flex flex-wrap gap-2">
          <Button variant="solid" theme="gray" label="Book more" @click="router.push(`/v/${order.venue.slug}`)" />
          <Button
            v-if="!order.has_account && order.customer_email"
            variant="subtle"
            theme="gray"
            label="Create an account to track your bookings"
            @click="showAccount = true"
          />
        </div>
        <p v-if="order.has_account" class="mt-3 text-sm text-ink-green-6">
          Account linked — log in with {{ order.customer_email }}.
        </p>

        <ReviewForm :order="order" @reviewed="markReviewed" />
      </template>

      <p v-else class="text-ink-gray-6">Order not found.</p>
    </div>

    <Dialog v-model="showAccount" :options="{ title: 'Create your account' }">
      <template #body-content>
        <div class="space-y-4">
          <FormControl
            :model-value="order?.customer_email"
            label="Email"
            disabled
          />
          <FormControl
            v-model="password"
            type="password"
            label="Password"
            required
            placeholder="Choose a password"
          />
        </div>
        <div class="mt-6 flex justify-end gap-2">
          <Button label="Cancel" @click="showAccount = false" />
          <Button variant="solid" theme="gray" label="Create account" :loading="creating" @click="createAccount" />
        </div>
      </template>
    </Dialog>
  </div>
</template>
