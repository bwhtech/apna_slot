<script setup>
import StarRating from '../../components/StarRating.vue'

const props = defineProps({ venue: { type: Object, required: true } })
</script>

<template>
  <section v-if="venue.review_count" class="mt-8">
    <div class="flex items-center gap-3">
      <h2 class="text-sm font-medium text-ink-gray-8">Reviews</h2>
      <span class="flex items-center gap-1.5 text-sm text-ink-gray-6">
        <StarRating :model-value="Math.round(venue.avg_rating)" readonly size="size-4" />
        <b class="tabular-nums text-ink-gray-8">{{ venue.avg_rating }}</b>
        · {{ venue.review_count }} review(s)
      </span>
    </div>

    <div class="mt-3 divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
      <div v-for="(review, index) in venue.reviews" :key="index" class="p-3">
        <div class="flex items-center justify-between">
          <span class="text-sm font-medium text-ink-gray-8">{{ review.reviewer_name }}</span>
          <StarRating :model-value="review.rating" readonly size="size-4" />
        </div>
        <p v-if="review.comment" class="mt-1 text-sm text-ink-gray-6">{{ review.comment }}</p>
      </div>
    </div>
  </section>
</template>
