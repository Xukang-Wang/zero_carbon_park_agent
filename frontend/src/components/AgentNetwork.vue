<template>
  <div class="agent-network">
    <svg viewBox="0 0 1080 430" aria-label="多 Agent 机器人协同神经拓扑图">
      <defs>
        <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="1" fill="#234242" />
        </pattern>
        <filter id="agent-glow" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="3.8" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <linearGradient id="reflex-grad" x1="1" y1="0" x2="0" y2="0">
          <stop offset="0%" stop-color="#f7c46c" />
          <stop offset="100%" stop-color="#6ef2d6" />
        </linearGradient>
      </defs>
      <rect width="1080" height="430" fill="url(#dots)" />

      <!-- Directed DAG synaptic edges with glowing data packets -->
      <g v-for="edge in edges" :key="edge.source + edge.target">
        <path
          :d="path(edge)"
          fill="none"
          :stroke="edgeColor(edge)"
          :stroke-width="status(edge.target) === 'running' ? 2.6 : status(edge.source) === 'completed' ? 1.9 : 1.3"
          :class="{ 'flow-path': status(edge.target) === 'running' }"
          :filter="status(edge.target) === 'running' ? 'url(#agent-glow)' : undefined"
        />
        <circle v-if="status(edge.target) === 'running'" r="4.8" fill="#dcffef" filter="url(#agent-glow)">
          <animateMotion :path="path(edge)" dur="1.05s" repeatCount="indefinite" />
        </circle>
        <circle v-else-if="status(edge.source) === 'completed' && status(edge.target) === 'completed'" r="2.8" fill="#63e6ba" opacity="0.72">
          <animateMotion :path="path(edge)" dur="3.0s" repeatCount="indefinite" />
        </circle>
      </g>

      <!-- Agentic Reflexion Feedback Arc (Risk Critic Bot -> Energy Dispatch Bot) -->
      <g v-if="reflexionArc" class="reflexion-arc" :class="{ active: reflexionActive }">
        <path
          :d="reflexionArc"
          fill="none"
          :stroke="reflexionActive ? 'url(#reflex-grad)' : '#445e58'"
          :stroke-width="reflexionActive ? 2.8 : 1.2"
          stroke-dasharray="6 5"
          :opacity="reflexionActive ? 0.96 : 0.35"
          :filter="reflexionActive ? 'url(#agent-glow)' : undefined"
        />
        <circle v-if="reflexionActive" r="4.8" fill="#ffd98a" filter="url(#agent-glow)">
          <animateMotion :path="reflexionArc" dur="1.3s" repeatCount="indefinite" />
        </circle>
        <text x="645" y="25" text-anchor="middle" :fill="reflexionActive ? '#ffd98a' : '#5e7e77'" font-size="10" letter-spacing="1.2">
          {{ reflexionActive ? '↺ A2A REFLEXION · 风险机器人触发 LP-MPC 自愈寻优' : '↺ A2A REFLEXION 反思回路' }}
        </text>
      </g>

      <!-- 7 Animated AI Agent Robot Nodes -->
      <g
        v-for="(node, index) in nodes"
        :key="node.id"
        :transform="`translate(${node.x},${node.y})`"
        class="agent-node"
        :class="`node-${status(node.id)}`"
        tabindex="0"
        role="button"
        :aria-label="node.name + '机器人，' + statusLabel(status(node.id))"
        @click="$emit('select', node.id)"
        @keydown.enter="$emit('select', node.id)"
        @keydown.space.prevent="$emit('select', node.id)"
      >
        <!-- Active Neural Pulse Aura -->
        <circle
          v-if="status(node.id) === 'running' || status(node.id) === 'reflexion'"
          r="58"
          :fill="status(node.id) === 'reflexion' ? '#f7c46c22' : '#55deb524'"
          class="node-pulse"
        />

        <!-- Outer Glass Card -->
        <rect
          x="-76"
          y="-46"
          width="152"
          height="102"
          rx="14"
          :fill="selected === node.id ? '#174036' : '#0d2224'"
          :stroke="nodeStroke(status(node.id))"
          :stroke-width="selected === node.id ? 2.2 : 1.4"
        />
        <!-- Top accent hairline -->
        <line x1="-54" y1="-45.5" x2="54" y2="-45.5" :stroke="roleColor(node.id)" stroke-width="1.6" opacity="0.65" />

        <!-- Index + Status LED -->
        <text x="-62" y="-26" fill="#77a29c" font-size="9" font-family="monospace">BOT/0{{ index + 1 }}</text>
        <circle cx="60" cy="-29" r="3.6" :fill="dotFill(status(node.id))" :filter="status(node.id) === 'running' ? 'url(#agent-glow)' : undefined" />

        <!-- Embedded Sleek SVG Mini Robot Head -->
        <g transform="translate(0, -10)" class="mini-bot-head">
          <line x1="0" y1="-14" x2="0" y2="-20" :stroke="roleColor(node.id)" stroke-width="1.6" stroke-linecap="round" />
          <circle cx="0" cy="-21.5" r="2.4" :fill="roleColor(node.id)" class="bot-antenna-dot" />
          <!-- Robot ears -->
          <rect x="-21" y="-8" width="3.5" height="9" rx="1.6" :fill="roleColor(node.id)" opacity="0.7" />
          <rect x="17.5" y="-8" width="3.5" height="9" rx="1.6" :fill="roleColor(node.id)" opacity="0.7" />
          <!-- Robot head -->
          <rect x="-17" y="-14" width="34" height="23" rx="7.5" fill="#133330" :stroke="roleColor(node.id)" stroke-width="1.35" />
          <!-- Visor -->
          <rect x="-12" y="-9" width="24" height="12" rx="4" fill="#061414" />
          <!-- Eyes react to status -->
          <template v-if="status(node.id) === 'running'">
            <rect x="-9" y="-5" width="7" height="4" rx="2" :fill="roleColor(node.id)" class="visor-scan" />
            <rect x="2" y="-5" width="7" height="4" rx="2" :fill="roleColor(node.id)" class="visor-scan" />
          </template>
          <template v-else-if="status(node.id) === 'reflexion'">
            <path d="M -9 -5 L -4 -3 L -9 -1 M 9 -5 L 4 -3 L 9 -1" fill="none" stroke="#ffd678" stroke-width="1.7" stroke-linecap="round" />
          </template>
          <template v-else>
            <circle cx="-5.5" cy="-3" r="2.5" :fill="status(node.id) === 'failed' ? '#ff8b80' : roleColor(node.id)" class="mini-eye-blink" />
            <circle cx="5.5" cy="-3" r="2.5" :fill="status(node.id) === 'failed' ? '#ff8b80' : roleColor(node.id)" class="mini-eye-blink" />
          </template>
        </g>

        <!-- Agent Name -->
        <text text-anchor="middle" y="21" fill="#f0fbf5" font-size="13.5" font-weight="550">{{ node.name }}</text>

        <!-- Compact Status Pill -->
        <rect x="-54" y="29" width="108" height="18" rx="9" fill="#081818" :stroke="nodeStroke(status(node.id))" stroke-opacity="0.45" stroke-width="0.9" />
        <text text-anchor="middle" y="41" :fill="status(node.id) === 'reflexion' ? '#ffd98a' : status(node.id) === 'completed' ? '#85f5be' : '#8fb0a8'" font-size="9.5">
          {{ statusLabel(status(node.id)) }}
        </text>

        <!-- Latency telemetry tag -->
        <text v-if="latencies[node.id] != null" x="64" y="-12" text-anchor="end" fill="#6de3b5" font-size="8.5" font-family="monospace">
          {{ latencies[node.id] }}ms
        </text>
      </g>
    </svg>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  edges: { type: Array, default: () => [] },
  states: { type: Object, default: () => ({}) },
  latencies: { type: Object, default: () => ({}) },
  reflexionActive: { type: Boolean, default: false },
  selected: String,
})
defineEmits(['select'])

const status = (id) => props.states[id] || 'idle'
const statusLabel = (state) => ({
  idle: '待命 · 等待依赖',
  running: '神经计算中…',
  completed: '✓ 证据就绪',
  failed: '✕ 执行异常',
  skipped: '上游跳过',
  reflexion: '↺ 反思反馈',
})[state] || state

const roleColor = (id) => ({
  quality: '#68e3f5',
  forecast: '#7ec8ff',
  carbon: '#8ef59c',
  dispatch: '#b7f578',
  economics: '#f5d273',
  risk: '#ffae73',
  report: '#7af0dc',
})[id] || '#76f5be'

const nodeStroke = (state) => ({
  completed: '#4fd1a5',
  failed: '#f09883',
  running: '#c8f7ab',
  reflexion: '#f7c46c',
})[state] || '#2f4e4e'

const dotFill = (state) => ({
  completed: '#5ce4bb',
  running: '#c8f7ab',
  reflexion: '#ffd98a',
  failed: '#f09883',
})[state] || '#607a76'

function edgeColor(edge) {
  if (status(edge.target) === 'running') return '#b8ff9c'
  if (status(edge.source) === 'completed') return '#5ce4bb'
  return '#2a4446'
}

function path(edge) {
  const a = props.nodes.find((n) => n.id === edge.source)
  const b = props.nodes.find((n) => n.id === edge.target)
  if (!a || !b) return ''
  return `M ${a.x + 76} ${a.y + 5} C ${(a.x + b.x) / 2} ${a.y + 5}, ${(a.x + b.x) / 2} ${b.y + 5}, ${b.x - 76} ${b.y + 5}`
}

const reflexionArc = computed(() => {
  const risk = props.nodes.find((n) => n.id === 'risk')
  const disp = props.nodes.find((n) => n.id === 'dispatch')
  if (!risk || !disp) return ''
  return `M ${risk.x} ${risk.y - 46} C ${risk.x} 14, ${disp.x} 14, ${disp.x} ${disp.y - 46}`
})
</script>

<style scoped>
.agent-network svg { width: 100%; display: block; min-height: 260px; }
.agent-node { cursor: pointer; outline: none; }
.agent-node:focus rect { stroke: #fff; stroke-width: 2.5; }
.agent-node:hover rect:first-of-type { fill: #194238; }
.flow-path { stroke-dasharray: 7 6; animation: flow 0.8s linear infinite; }
.reflexion-arc.active path { animation: flow 1.05s linear infinite; }
.node-pulse { animation: pulse 0.9s ease-in-out infinite alternate; }
.bot-antenna-dot { animation: pulse 1.6s ease-in-out infinite alternate; }
.visor-scan { animation: pulse 0.55s ease-in-out infinite alternate; }
.mini-eye-blink { transform-box: fill-box; transform-origin: center; animation: miniBlink 4.6s ease-in-out infinite; }
@keyframes flow { to { stroke-dashoffset: -26; } }
@keyframes pulse { to { opacity: .25; } }
@keyframes miniBlink { 0%, 92%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.15); } }
@media(prefers-reduced-motion: reduce) { * { animation: none !important; } }
</style>
