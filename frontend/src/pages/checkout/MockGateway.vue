<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Button } from 'frappe-ui'
import { money } from '../../format'

const props = defineProps({
  amount: { type: Number, default: 0 },
  expiresIn: { type: Number, default: 600 },
  paying: { type: Boolean, default: false },
})
const emit = defineEmits(['pay'])

const remaining = ref(props.expiresIn)
let timer = null

const expired = computed(() => remaining.value <= 0)
const countdown = computed(() => {
  const minutes = Math.floor(Math.max(remaining.value, 0) / 60)
  const seconds = Math.max(remaining.value, 0) % 60
  return `${minutes}:${String(seconds).padStart(2, '0')}`
})

onMounted(() => {
  timer = setInterval(() => {
    if (remaining.value > 0) remaining.value -= 1
  }, 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div>
    <div class="mb-4 flex items-center justify-between">
      <h1 class="text-xl font-semibold">Payment</h1>
      <span
        class="rounded-full px-2.5 py-1 text-xs font-medium tabular-nums"
        :class="expired ? 'bg-surface-red-2 text-ink-red-4' : 'bg-surface-gray-2 text-ink-gray-7'"
      >
        {{ expired ? 'Hold expired' : `Holds for ${countdown}` }}
      </span>
    </div>

    <div class="rounded-lg border border-outline-gray-2 bg-surface-white p-5">
      <div class="mb-1 flex items-center gap-2 text-sm text-ink-gray-6">
        <span class="lucide-shield-check size-4" aria-hidden="true" />
        Mock gateway — no real charge
      </div>
      <p class="text-2xl font-semibold tabular-nums">{{ money(amount) }}</p>

      <Button
        variant="solid"
        theme="green"
        class="mt-5 w-full"
        :disabled="expired"
        :loading="paying"
        :label="`Pay ${money(amount)} (mock)`"
        @click="emit('pay')"
      />

      <p v-if="expired" class="mt-3 text-center text-sm text-ink-red-5">
        This hold expired. Please go back and re-select your slots.
      </p>
    </div>
  </div>
</template>
