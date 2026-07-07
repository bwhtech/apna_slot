<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button } from 'frappe-ui'
import { money, clockTime } from '../format'

const route = useRoute()
const router = useRouter()

const selection = computed(() => {
  try {
    return JSON.parse(history.state?.selection || '[]')
  } catch (e) {
    return []
  }
})
const total = computed(() => selection.value.reduce((sum, item) => sum + Number(item.price), 0))
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-9">
    <div class="mx-auto max-w-2xl p-6">
      <h1 class="text-xl font-semibold">Checkout</h1>
      <p class="mt-1 text-sm text-ink-gray-6">
        Payment &amp; hold are wired in Phase 3. Your selection:
      </p>

      <div class="mt-4 divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
        <div
          v-for="item in selection"
          :key="item.key"
          class="flex items-center justify-between p-3 text-sm"
        >
          <span>
            {{ item.resourceName }} · {{ item.date }} ·
            {{ clockTime(item.start) }}–{{ clockTime(item.end) }}
          </span>
          <span class="tabular-nums">{{ money(item.price) }}</span>
        </div>
        <p v-if="!selection.length" class="p-3 text-sm text-ink-gray-5">No slots selected.</p>
      </div>

      <p class="mt-3 text-ink-gray-8">Total <b class="tabular-nums">{{ money(total) }}</b></p>

      <Button class="mt-4" variant="subtle" theme="gray" @click="router.push(`/v/${route.params.slug}`)">
        Back to venue
      </Button>
    </div>
  </div>
</template>
