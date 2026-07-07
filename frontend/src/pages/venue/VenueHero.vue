<script setup>
const props = defineProps({ venue: { type: Object, required: true } })
</script>

<template>
  <section>
    <div
      class="relative flex h-56 items-end overflow-hidden rounded-2xl bg-surface-gray-3 sm:h-72"
    >
      <img
        v-if="venue.cover_image"
        :src="venue.cover_image"
        :alt="venue.venue_name"
        class="absolute inset-0 h-full w-full object-cover"
      />
      <div class="absolute inset-0 bg-gradient-to-t from-black/70 to-transparent" />
      <div class="relative p-5 text-white">
        <h1 class="text-2xl font-semibold sm:text-3xl">{{ venue.venue_name }}</h1>
        <p v-if="venue.city" class="mt-1 flex items-center gap-1 text-sm text-white/85">
          <span class="lucide-map-pin size-4" aria-hidden="true" />
          {{ venue.city }}
        </p>
      </div>
    </div>

    <div
      v-if="venue.gallery?.length"
      class="mt-3 flex gap-2 overflow-x-auto pb-1"
    >
      <img
        v-for="(photo, index) in venue.gallery"
        :key="index"
        :src="photo.image"
        :alt="photo.caption || ''"
        class="h-24 w-32 flex-none rounded-lg object-cover"
      />
    </div>

    <div
      v-if="venue.address || venue.contact_phone"
      class="mt-4 flex flex-wrap gap-x-6 gap-y-1 text-sm text-ink-gray-6"
    >
      <span v-if="venue.address" class="flex items-center gap-1.5">
        <span class="lucide-map-pin size-4" aria-hidden="true" />
        {{ venue.address }}
      </span>
      <span v-if="venue.contact_phone" class="flex items-center gap-1.5">
        <span class="lucide-phone size-4" aria-hidden="true" />
        {{ venue.contact_phone }}
      </span>
    </div>

    <div
      v-if="venue.description"
      class="prose prose-sm mt-4 max-w-none text-ink-gray-7"
      v-html="venue.description"
    />

    <div v-if="venue.rules" class="mt-4">
      <h2 class="mb-1 text-sm font-medium text-ink-gray-8">Booking rules</h2>
      <div class="prose prose-sm max-w-none text-ink-gray-6" v-html="venue.rules" />
    </div>
  </section>
</template>
