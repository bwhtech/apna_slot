<script setup>
import { session } from '../publisher'
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-9">
    <header class="border-b border-outline-gray-1">
      <div class="mx-auto flex h-14 max-w-4xl items-center justify-between px-5">
        <router-link to="/manage" class="flex items-center gap-2 font-semibold text-ink-gray-9">
          <span class="lucide-calendar-clock size-5 text-ink-gray-7" aria-hidden="true" />
          ApnaSlot
        </router-link>
        <span class="text-sm text-ink-gray-5">{{ session.fullName || session.user }}</span>
      </div>
    </header>
    <main class="mx-auto max-w-4xl px-5 py-8">
      <slot />
    </main>
  </div>
</template>
