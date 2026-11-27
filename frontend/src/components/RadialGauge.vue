<template>
  <svg :width="size" :height="size" viewBox="0 0 88 88" class="radial-gauge" role="img" :aria-label="label">
    <defs>
      <linearGradient :id="`rg-${uid}`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" :stop-color="colorStart" />
        <stop offset="100%" :stop-color="colorEnd" />
      </linearGradient>
    </defs>
    <!-- Track Ring -->
    <circle cx="44" cy="44" r="35" fill="none" stroke="#1e382e" stroke-width="6.5" />
    <!-- Subtle tick marks -->
    <circle cx="44" cy="44" r="28" fill="none" stroke="#2d5243" stroke-width="1" stroke-dasharray="2 4" opacity="0.6" />
    <!-- Animated Value Arc -->
    <circle
      cx="44"
      cy="44"
      r="35"
      fill="none"
      :stroke="`url(#rg-${uid})`"
      stroke-width="6.5"
      stroke-linecap="round"
      :stroke-dasharray="circumference"
      :stroke-dashoffset="dashOffset"
      transform="rotate(-90 44 44)"
      class="gauge-arc"
    />
    <text x="44" y="45" text-anchor="middle" fill="#ecfff2" font-size="18" font-family="monospace" font-weight="600">{{ displayValue }}</text>
    <text x="44" y="60" text-anchor="middle" fill="#89b5a0" font-size="9">{{ unit }}</text>
  </svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  percent: { type: Number, default: 0 },
  displayValue: { type: [String, Number], default: '0' },
  unit: { type: String, default: '%' },
  label: { type: String, default: '指标环形仪表' },
  size: { type: [Number, String], default: 78 },
  colorStart: { type: String, default: '#5ef2c8' },
  colorEnd: { type: String, default: '#b5f57a' },
})

const uid = Math.random().toString(36).slice(2, 8)
const circumference = 2 * Math.PI * 35
const dashOffset = computed(() => {
  const clamped = Math.max(0, Math.min(100, Number(props.percent) || 0))
  return circumference * (1 - clamped / 100)
})
</script>

<style scoped>
.radial-gauge { display: block; flex-shrink: 0; }
.gauge-arc { transition: stroke-dashoffset 0.65s cubic-bezier(0.22, 1, 0.36, 1); filter: drop-shadow(0 0 6px rgba(102, 240, 184, 0.38)); }
</style>
