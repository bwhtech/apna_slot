<script setup>
import { computed } from 'vue'
import { Button } from 'frappe-ui'
import { money, clockTime } from '../../format'

const props = defineProps({ items: { type: Array, default: () => [] } })
const emit = defineEmits(['book', 'remove'])

const total = computed(() => props.items.reduce((sum, item) => sum + Number(item.price), 0))
</script>

<template>
  <div
    v-if="items.length"
    class="fixed inset-x-0 bottom-0 border-t border-outline-gray-2 bg-surface-white shadow-lg"
  >
    <div class="mx-auto max-w-2xl p-4">
      <div class="mb-3 max-h-32 space-y-1 overflow-y-auto">
        <div
          v-for="item in items"
          :key="item.key"
          class="flex items-center justify-between text-sm text-ink-gray-7"
        >
          <span>
            {{ item.resourceName }} · {{ item.date }} ·
            {{ clockTime(item.start) }}–{{ clockTime(item.end) }}
          </span>
          <span class="flex items-center gap-2">
            <span class="tabular-nums">{{ money(item.price) }}</span>
            <button
              class="lucide-x size-4 text-ink-gray-5 hover:text-ink-red-6"
              aria-label="Remove"
              @click="emit('remove', item.key)"
            />
          </span>
        </div>
      </div>

      <div class="flex items-center justify-between">
        <p class="text-ink-gray-8">
          <b>{{ items.length }}</b> slot(s) · <b class="tabular-nums">{{ money(total) }}</b>
        </p>
        <Button variant="solid" theme="blue" @click="emit('book')">
          Book {{ items.length }} slot(s)
        </Button>
      </div>
    </div>
  </div>
</template>
