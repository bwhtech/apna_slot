<script setup>
import { session } from '../publisher'

const links = [
  { to: '/manage/dashboard', label: 'Dashboard' },
  { to: '/manage', label: 'My Venues' },
  { to: '/manage/bookings', label: 'Bookings' },
]
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-9">
    <header class="border-b border-outline-gray-1">
      <div class="mx-auto flex h-14 max-w-4xl items-center justify-between px-5">
        <div class="flex items-center gap-6">
          <router-link to="/manage" class="flex items-center gap-2 font-semibold text-ink-gray-9">
            <span class="lucide-calendar-clock size-5 text-ink-gray-7" aria-hidden="true" />
            ApnaSlot
          </router-link>
          <nav class="flex items-center gap-4 text-sm">
            <router-link
              v-for="link in links"
              :key="link.to"
              :to="link.to"
              class="text-ink-gray-6 hover:text-ink-gray-9"
              exact-active-class="text-ink-gray-9 font-medium"
            >
              {{ link.label }}
            </router-link>
          </nav>
        </div>
        <span class="text-sm text-ink-gray-5">{{ session.fullName || session.user }}</span>
      </div>
    </header>
    <main class="mx-auto max-w-4xl px-5 py-8">
      <slot />
    </main>
  </div>
</template>
