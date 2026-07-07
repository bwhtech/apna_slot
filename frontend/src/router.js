import { createRouter, createWebHistory } from 'vue-router'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/v/:slug',
      name: 'Venue',
      component: () => import('./pages/VenuePage.vue'),
    },
  ],
})
