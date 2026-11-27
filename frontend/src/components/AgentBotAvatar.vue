<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 64 64"
    class="agent-bot"
    :class="[`state-${state}`, { floating }]"
    role="img"
    :aria-label="label"
  >
    <defs>
      <linearGradient :id="`bot-body-${uid}`" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" :stop-color="palette.bodyTop" />
        <stop offset="100%" :stop-color="palette.bodyBot" />
      </linearGradient>
      <linearGradient :id="`bot-visor-${uid}`" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#071816" />
        <stop offset="50%" stop-color="#0e2c29" />
        <stop offset="100%" stop-color="#071816" />
      </linearGradient>
      <filter :id="`bot-glow-${uid}`" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="2.2" result="b" />
        <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
    </defs>

    <!-- Outer Neural Orbit Ring -->
    <circle
      cx="32"
      cy="34"
      r="27"
      fill="none"
      :stroke="palette.accent"
      stroke-width="1"
      stroke-dasharray="5 5"
      :opacity="state === 'running' || state === 'reflexion' ? 0.78 : 0.28"
      class="bot-orbit"
    />

    <!-- Antenna with live signal beacon -->
    <line x1="32" y1="14" x2="32" y2="7" :stroke="palette.accent" stroke-width="2" stroke-linecap="round" />
    <circle cx="32" cy="6" r="3" :fill="palette.accent" :filter="`url(#bot-glow-${uid})`" class="bot-beacon" />

    <!-- Side Ear Thrusters / Sensors -->
    <rect x="8" y="26" width="5" height="12" rx="2.5" :fill="palette.accent" opacity="0.7" />
    <rect x="51" y="26" width="5" height="12" rx="2.5" :fill="palette.accent" opacity="0.7" />

    <!-- Robot Head Chassis -->
    <rect
      x="13"
      y="14"
      width="38"
      height="32"
      rx="11"
      :fill="`url(#bot-body-${uid})`"
      :stroke="palette.accent"
      stroke-width="1.6"
    />
    <!-- Top Specular Highlight -->
    <path d="M 21 17 L 43 17" stroke="#ffffff" stroke-opacity="0.35" stroke-width="1.5" stroke-linecap="round" />

    <!-- Face Visor Screen -->
    <rect x="18" y="22" width="28" height="16" rx="6" :fill="`url(#bot-visor-${uid})`" :stroke="palette.accent" stroke-opacity="0.45" stroke-width="1" />

    <!-- Animated Glowing Eyes -->
    <g class="bot-eyes" :filter="`url(#bot-glow-${uid})`">
      <template v-if="state === 'reflexion'">
        <path d="M 22 28 L 28 31 L 22 33" fill="none" :stroke="palette.eye" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
        <path d="M 42 28 L 36 31 L 42 33" fill="none" :stroke="palette.eye" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
      </template>
      <template v-else-if="state === 'running'">
        <rect x="21" y="27" width="8" height="5" rx="2.5" :fill="palette.eye" class="eye-scan" />
        <rect x="35" y="27" width="8" height="5" rx="2.5" :fill="palette.eye" class="eye-scan" />
      </template>
      <template v-else>
        <circle cx="25.5" cy="30" r="3.2" :fill="palette.eye" class="eye-blink" />
        <circle cx="38.5" cy="30" r="3.2" :fill="palette.eye" class="eye-blink" />
      </template>
    </g>

    <!-- Micro Voice / Neural Equalizer Bar -->
    <g v-if="state === 'running' || state === 'completed'" opacity="0.85">
      <rect x="27" y="40" width="2" height="3" rx="1" :fill="palette.accent" class="eq-bar" />
      <rect x="31" y="39" width="2" height="4.5" rx="1" :fill="palette.accent" class="eq-bar" style="animation-delay:0.15s" />
      <rect x="35" y="40" width="2" height="3" rx="1" :fill="palette.accent" class="eq-bar" style="animation-delay:0.3s" />
    </g>

    <!-- Hover Thruster Base / Collar -->
    <path d="M 22 48 Q 32 54 42 48" fill="none" :stroke="palette.accent" stroke-width="2" stroke-linecap="round" opacity="0.7" />
    <ellipse cx="32" cy="56" rx="11" ry="3" :fill="palette.accent" opacity="0.22" class="bot-shadow" />
  </svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  role: { type: String, default: 'orchestrator' },
  state: { type: String, default: 'idle' },
  size: { type: [Number, String], default: 44 },
  floating: { type: Boolean, default: true },
  label: { type: String, default: 'AI Agent 机器人' },
})

const uid = Math.random().toString(36).slice(2, 8)

const palettes = {
  orchestrator: { bodyTop: '#1f5246', bodyBot: '#0f2924', accent: '#76f5be', eye: '#a6ffda' },
  quality:      { bodyTop: '#1e4e5c', bodyBot: '#0e252e', accent: '#68e3f5', eye: '#b2f7ff' },
  forecast:     { bodyTop: '#244b66', bodyBot: '#112434', accent: '#7ec8ff', eye: '#c4e6ff' },
  carbon:       { bodyTop: '#1d543c', bodyBot: '#0d291d', accent: '#8ef59c', eye: '#c9ffd0' },
  dispatch:     { bodyTop: '#275742', bodyBot: '#122c21', accent: '#b7f578', eye: '#e3ffbd' },
  economics:    { bodyTop: '#4e4823', bodyBot: '#242110', accent: '#f5d273', eye: '#ffebb3' },
  risk:         { bodyTop: '#593726', bodyBot: '#2b1810', accent: '#ffae73', eye: '#ffd4b0' },
  report:       { bodyTop: '#2a4d57', bodyBot: '#12262d', accent: '#7af0dc', eye: '#c7fff4' },
  aidc:         { bodyTop: '#194d66', bodyBot: '#0c2433', accent: '#5be2ff', eye: '#bef5ff' },
}

const palette = computed(() => {
  if (props.state === 'reflexion') return palettes.risk
  if (props.state === 'failed') return { bodyTop: '#5a2525', bodyBot: '#2a1010', accent: '#ff8a80', eye: '#ffc2bc' }
  return palettes[props.role] || palettes.orchestrator
})
</script>

<style scoped>
.agent-bot { display: inline-block; flex-shrink: 0; overflow: visible; }
.agent-bot.floating { animation: botFloat 3.4s ease-in-out infinite; }
.bot-orbit { transform-origin: 32px 34px; animation: botSpin 16s linear infinite; }
.state-running .bot-orbit { animation-duration: 4.5s; }
.bot-beacon { animation: botPulse 1.8s ease-in-out infinite alternate; }
.eye-blink { transform-origin: center; animation: eyeBlink 4.2s ease-in-out infinite; }
.eye-scan { animation: eyeScan 0.8s ease-in-out infinite alternate; }
.eq-bar { animation: eqBounce 0.7s ease-in-out infinite alternate; transform-origin: bottom; }
.bot-shadow { animation: shadowPulse 3.4s ease-in-out infinite; transform-origin: 32px 56px; }

@keyframes botFloat { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-4px); } }
@keyframes shadowPulse { 0%, 100% { transform: scaleX(1); opacity: 0.26; } 50% { transform: scaleX(0.78); opacity: 0.14; } }
@keyframes botSpin { to { transform: rotate(360deg); } }
@keyframes botPulse { from { opacity: 0.45; } to { opacity: 1; } }
@keyframes eyeBlink { 0%, 92%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.15); } }
@keyframes eyeScan { from { opacity: 0.55; } to { opacity: 1; } }
@keyframes eqBounce { from { transform: scaleY(0.45); } to { transform: scaleY(1.25); } }
@media (prefers-reduced-motion: reduce) { .agent-bot, .agent-bot * { animation: none !important; } }
</style>
