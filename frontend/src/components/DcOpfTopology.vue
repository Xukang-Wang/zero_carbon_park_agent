<template>
  <article class="panel dcopf-panel">
    <div class="panel-heading">
      <div>
        <span class="eyebrow">DC OPTIMAL POWER FLOW · NODAL LOCATIONAL MARGINAL PRICE (LMP)</span>
        <h2>6 母线微网直流最优潮流（DC-OPF）与支路阻塞节点电价拓扑</h2>
      </div>
      <div class="twin-controls-inline">
        <span v-if="opf" :class="['pill', opf.congested_lines > 0 ? 'warn-pill' : 'pass-pill']">
          {{ opf.congested_lines > 0 ? `${opf.congested_lines} 条支路阻塞 · 价差 ${opf.lmp_spread_cny_kwh} 元` : '全网零阻塞 · LMP 均衡 ✓' }}
        </span>
      </div>
    </div>

    <div class="opf-sliders">
      <label>园区负荷压力倍率 <b>{{ loadMult.toFixed(2) }}×</b>
        <input type="range" v-model.number="loadMult" min="0.7" max="1.5" step="0.05" @change="solve" />
      </label>
      <label>支路热稳定限额倍率 <b>{{ limitScale.toFixed(2) }}×</b>
        <input type="range" v-model.number="limitScale" min="0.55" max="1.3" step="0.05" @change="solve" />
      </label>
      <label>光伏实时出力 <b>{{ pvMw.toFixed(1) }} MW</b>
        <input type="range" v-model.number="pvMw" min="0.4" max="4.8" step="0.2" @change="solve" />
      </label>
    </div>

    <div v-if="opf" class="opf-stage">
      <svg viewBox="0 0 780 350" class="opf-svg" role="img" aria-label="6母线微网直流最优潮流拓扑图">
        <!-- Lines -->
        <g v-for="line in opf.lines" :key="line.id">
          <line
            :x1="busPos(line.source).x" :y1="busPos(line.source).y"
            :x2="busPos(line.target).x" :y2="busPos(line.target).y"
            :stroke="lineColor(line)"
            :stroke-width="line.congested ? 4.2 : 2.6"
            :stroke-dasharray="line.congested ? '8 4' : undefined"
            :class="{ 'opf-cong-line': line.congested }"
            stroke-linecap="round"
          />
          <circle v-if="Math.abs(line.flow_mw) > 0.05" r="3.6" :fill="lineColor(line)">
            <animateMotion :dur="Math.max(1.1, 3.2 - line.utilization_pct / 50) + 's'" repeatCount="indefinite" :path="linePath(line)" />
          </circle>
          <g :transform="`translate(${(busPos(line.source).x + busPos(line.target).x) / 2}, ${(busPos(line.source).y + busPos(line.target).y) / 2})`">
            <rect x="-34" y="-10" width="68" height="20" rx="6" fill="#091a16ee" :stroke="lineColor(line)" stroke-width="0.9" />
            <text text-anchor="middle" y="3" :fill="lineColor(line)" font-size="9" font-family="monospace">
              {{ Math.abs(line.flow_mw).toFixed(1) }}/{{ line.limit_mw.toFixed(1) }}MW
            </text>
          </g>
        </g>

        <!-- Buses -->
        <g v-for="bus in opf.buses" :key="bus.id" :transform="`translate(${bus.x}, ${bus.y})`">
          <rect x="-64" y="-30" width="128" height="60" rx="12" fill="#0c231ee8" :stroke="busStroke(bus)" stroke-width="1.6" />
          <text text-anchor="middle" y="-11" fill="#9bc3b6" font-size="9.5" font-weight="600">{{ bus.name }}</text>
          <text text-anchor="middle" y="6" :fill="bus.congestion_cny_kwh > 0.02 ? '#fbbf24' : '#7ef5be'" font-size="12" font-weight="700" font-family="monospace">
            LMP {{ bus.lmp_cny_kwh.toFixed(3) }} 元
          </text>
          <text text-anchor="middle" y="21" fill="#81a79c" font-size="9">
            {{ bus.gen_mw > 0 ? `注入 ${bus.gen_mw}MW` : `负荷 ${bus.load_mw}MW` }} · θ {{ bus.angle_deg }}°
          </text>
        </g>
      </svg>
    </div>

    <p v-if="opf" class="method-note">{{ opf.physics_note }} 拖动上方「负荷倍率」或「支路限额倍率」可实时诱发馈线阻塞并观察节点电价分化。</p>
  </article>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 15000 })
const loadMult = ref(1.15)
const limitScale = ref(0.85)
const pvMw = ref(3.0)
const opf = ref(null)

async function solve() {
  const res = await api.post('/optimizer/dc-opf', {
    load_multiplier: loadMult.value,
    line_limit_scale: limitScale.value,
    pv_mw: pvMw.value,
  })
  opf.value = res.data
}

function busPos(id) {
  const found = opf.value?.buses?.find(b => b.id === id)
  return found ? { x: found.x, y: found.y } : { x: 0, y: 0 }
}

function linePath(line) {
  const a = busPos(line.source)
  const b = busPos(line.target)
  return line.flow_mw >= 0 ? `M ${a.x} ${a.y} L ${b.x} ${b.y}` : `M ${b.x} ${b.y} L ${a.x} ${a.y}`
}

function lineColor(line) {
  if (line.congested) return '#f87171'
  if (line.utilization_pct >= 75) return '#fbbf24'
  return '#6ef5be'
}

function busStroke(bus) {
  if (bus.congestion_cny_kwh > 0.05) return '#f87171'
  if (bus.type === 'gen' || bus.type === 'storage') return '#6ef5be'
  if (bus.type === 'slack') return '#5ee0f5'
  return '#4b7c6e'
}

onMounted(solve)
</script>

<style scoped>
.dcopf-panel { margin-top: 16px; }
.opf-sliders { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0; }
.opf-sliders label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #a7c9be; }
.opf-sliders b { color: #7ef5be; }
.opf-stage { border-radius: 16px; background: radial-gradient(circle at 50% 45%, rgba(20, 58, 48, 0.45), rgba(7, 19, 17, 0.92)); border: 1px solid rgba(118, 245, 190, 0.16); overflow: hidden; }
.opf-svg { width: 100%; height: auto; display: block; }
.opf-cong-line { animation: opfPulse 1.2s ease-in-out infinite; }
@keyframes opfPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.45; } }
</style>
