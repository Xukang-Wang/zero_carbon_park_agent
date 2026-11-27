<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="app-icon" aria-hidden="true">
    <template v-if="name === 'overview'">
      <rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" />
    </template>
    <template v-else-if="name === 'missions'">
      <path d="M12 3l2.2 4.8L19 10l-4.8 2.2L12 17l-2.2-4.8L5 10l4.8-2.2z" />
      <path d="M19 16l.9 2.1L22 19l-2.1.9L19 22l-.9-2.1L16 19l2.1-.9z" />
    </template>
    <template v-else-if="name === 'management'">
      <path d="M4 19h16" /><rect x="6" y="11" width="3" height="8" rx="1" /><rect x="11" y="7" width="3" height="12" rx="1" /><rect x="16" y="4" width="3" height="15" rx="1" />
    </template>
    <template v-else-if="name === 'agents'">
      <rect x="5" y="7" width="14" height="11" rx="3" /><path d="M12 7V4" /><circle cx="12" cy="3" r="1" fill="currentColor" />
      <circle cx="9.5" cy="12.5" r="1.2" fill="currentColor" /><circle cx="14.5" cy="12.5" r="1.2" fill="currentColor" />
      <path d="M2 12h3M19 12h3" />
    </template>
    <template v-else-if="name === 'scenarios'">
      <path d="M4 18L9 11l4 3 7-9" /><circle cx="9" cy="11" r="1.5" fill="currentColor" /><circle cx="13" cy="14" r="1.5" fill="currentColor" /><circle cx="20" cy="5" r="1.5" fill="currentColor" />
    </template>
    <template v-else-if="name === 'carbon'">
      <path d="M19 5c-6 0-11 3.5-12 10 0 2 1.5 4 4 4 6.5 0 10-5 10-12 0-1.1-.9-2-2-2z" /><path d="M7 19c1.5-3 4.5-6 9-8" />
    </template>
    <template v-else-if="name === 'orders'">
      <path d="M9 5H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3" />
      <rect x="9" y="3" width="6" height="4" rx="1" /><path d="M9 13l2 2 4-4" />
    </template>
    <template v-else-if="name === 'data'">
      <ellipse cx="12" cy="5" rx="7" ry="3" /><path d="M5 5v6c0 1.7 3.1 3 7 3s7-1.3 7-3V5" /><path d="M5 11v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" />
    </template>
    <template v-else-if="name === 'bolt'">
      <path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" />
    </template>
    <template v-else-if="name === 'sun'">
      <circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </template>
    <template v-else-if="name === 'shield'">
      <path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6l7-3z" /><path d="M9 12l2 2 4-4" />
    </template>
    <template v-else-if="name === 'cpu'">
      <rect x="6" y="6" width="12" height="12" rx="2" /><rect x="9.5" y="9.5" width="5" height="5" rx="1" />
      <path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4" />
    </template>
    <template v-else-if="name === 'coin'">
      <circle cx="12" cy="12" r="8" /><path d="M9.5 9.5c0-1.4 1.1-2.2 2.5-2.2s2.5.8 2.5 2c0 1.5-2.5 1.8-2.5 3.4M12 16.5v.5" />
    </template>
    <template v-else-if="name === 'panorama'">
      <polygon points="12 2 2 7 12 12 22 7 12 2" /><polyline points="2 12 12 17 22 12" /><polyline points="2 17 12 22 22 17" />
    </template>
    <template v-else-if="name === 'water'">
      <path d="M12 2.7l5.5 6.4a7.5 7.5 0 1 1-11 0L12 2.7z" />
    </template>
    <template v-else-if="name === 'tour'">
      <polygon points="6 4 20 12 6 20 6 4" />
    </template>
    <template v-else>
      <circle cx="12" cy="12" r="8" /><circle cx="12" cy="12" r="2.5" fill="currentColor" />
    </template>
  </svg>
</template>

<script setup>
defineProps({ name: { type: String, default: 'overview' }, size: { type: [Number, String], default: 17 } })
</script>

<style scoped>
.app-icon { display: inline-block; flex-shrink: 0; vertical-align: middle; }
</style>
