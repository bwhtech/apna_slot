<script setup>
import { computed } from 'vue'

// Binds a Frappe Time string ("HH:MM:SS") to a native time input ("HH:MM").
const props = defineProps({ modelValue: String, label: String })
const emit = defineEmits(['update:modelValue'])

const local = computed({
  get: () => (props.modelValue || '').slice(0, 5),
  set: (value) => emit('update:modelValue', value ? `${value}:00` : ''),
})
</script>

<template>
  <label class="flex flex-col gap-1">
    <span v-if="label" class="text-xs text-ink-gray-5">{{ label }}</span>
    <input
      v-model="local"
      type="time"
      class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-sm text-ink-gray-8"
    />
  </label>
</template>
