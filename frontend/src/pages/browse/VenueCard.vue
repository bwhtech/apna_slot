<script setup>
import { money } from '../../format'

defineProps({ venue: { type: Object, required: true } })
</script>

<template>
  <button
    type="button"
    class="group flex flex-col overflow-hidden rounded-2xl border border-outline-gray-2 bg-surface-white text-left transition hover:border-outline-gray-3 hover:shadow-md"
  >
    <div class="relative h-40 bg-surface-gray-3">
      <img
        v-if="venue.cover_image"
        :src="venue.cover_image"
        :alt="venue.venue_name"
        class="h-full w-full object-cover"
      />
      <span
        v-else
        class="lucide-image absolute inset-0 m-auto size-8 text-ink-gray-4"
        aria-hidden="true"
      />
    </div>

    <div class="flex flex-1 flex-col gap-1 p-4">
      <h2 class="font-medium text-ink-gray-8 group-hover:text-ink-gray-9">
        {{ venue.venue_name }}
      </h2>
      <p v-if="venue.city" class="flex items-center gap-1 text-sm text-ink-gray-5">
        <span class="lucide-map-pin size-3.5" aria-hidden="true" />
        {{ venue.city }}
      </p>

      <div class="mt-2 flex items-center justify-between">
        <span class="text-sm font-medium text-ink-gray-8">
          {{ money(venue.base_price) }}
          <span class="font-normal text-ink-gray-5">onwards</span>
        </span>
        <span
          v-if="venue.review_count"
          class="flex items-center gap-1 text-sm text-ink-gray-6"
        >
          <span class="lucide-star size-3.5 fill-current text-ink-amber-3" aria-hidden="true" />
          {{ venue.avg_rating }}
          <span class="text-ink-gray-4">({{ venue.review_count }})</span>
        </span>
      </div>
    </div>
  </button>
</template>
