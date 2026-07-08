<script setup>
const props = defineProps({
  modelValue: { type: Number, default: 0 },
  readonly: { type: Boolean, default: false },
  max: { type: Number, default: 5 },
  size: { type: String, default: 'size-5' },
})
const emit = defineEmits(['update:modelValue'])

function set(value) {
  if (!props.readonly) emit('update:modelValue', value)
}
</script>

<template>
  <div class="flex items-center gap-0.5">
    <button
      v-for="star in max"
      :key="star"
      type="button"
      :disabled="readonly"
      :class="readonly ? 'cursor-default p-0' : 'cursor-pointer p-0.5'"
      :aria-label="`${star} star${star > 1 ? 's' : ''}`"
      @click="set(star)"
    >
      <span
        class="lucide-star"
        :class="[size, star <= modelValue ? 'fill-current text-ink-amber-3' : 'text-ink-gray-3']"
        aria-hidden="true"
      />
    </button>
  </div>
</template>
