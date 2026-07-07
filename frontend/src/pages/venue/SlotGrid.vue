<script setup>
import { Button } from 'frappe-ui'
import { money, clockTime } from '../../format'

const props = defineProps({
  slots: { type: Array, default: () => [] },
  selectedStarts: { type: Object, default: () => new Set() },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['toggle'])

function isSelected(slot) {
  return props.selectedStarts.has(slot.start)
}
</script>

<template>
  <section>
    <h2 class="mb-3 text-sm font-medium text-ink-gray-8">Available slots</h2>

    <div v-if="loading" class="grid grid-cols-2 gap-2 sm:grid-cols-3">
      <div
        v-for="n in 6"
        :key="n"
        class="h-14 animate-pulse rounded-lg bg-surface-gray-2"
      />
    </div>

    <div v-else-if="slots.length" class="grid grid-cols-2 gap-2 sm:grid-cols-3">
      <Button
        v-for="slot in slots"
        :key="slot.start"
        :variant="isSelected(slot) ? 'solid' : 'subtle'"
        :theme="isSelected(slot) ? 'blue' : 'gray'"
        :disabled="!slot.available"
        class="!h-14"
        @click="emit('toggle', slot)"
      >
        <span class="flex flex-col items-center leading-tight">
          <span>{{ clockTime(slot.start) }}–{{ clockTime(slot.end) }}</span>
          <span class="text-xs" :class="isSelected(slot) ? 'text-white/85' : 'text-ink-gray-6'">
            {{ slot.available ? money(slot.price) : 'Booked' }}
          </span>
        </span>
      </Button>
    </div>

    <div
      v-else
      class="rounded-lg border border-dashed border-outline-gray-2 p-6 text-center text-sm text-ink-gray-5"
    >
      Closed on this date — no slots available.
    </div>
  </section>
</template>
