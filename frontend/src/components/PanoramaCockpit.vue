<template>
  <div class="panorama-cockpit">
    <div v-if="loading" class="loading-panel">正在构建园区全链路桑基流、16 节点知识图谱与水务/VPP 态势…</div>
    <template v-else-if="pano">
      <!-- Row 1: Energy-Carbon Sankey Flow + VPP Virtual Power Plant Pool -->
      <div class="pano-top-grid">
        <article class="panel sankey-panel">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">ENERGY & CARBON SANKEY FLOW</span>
              <h2>源网荷储算水 · 全链路能量流向桑基图</h2>
            </div>
            <span class="pill">单位：MWh / 日 · 严格能量守恒</span>
          </div>
          <OperationsChart :option="sankeyOption" label="园区全链路能量桑基流向图" />
        </article>

        <article class="panel vpp-panel">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">VIRTUAL POWER PLANT · VPP AGGREGATION</span>
              <h2>虚拟电厂可调资源池与市场协同</h2>
            </div>
            <span class="pill">{{ pano.vpp.total_up_reserve_mw }} MW 净上调池</span>
          </div>
          <div class="vpp-hero-row">
            <div>
              <span>可申报顶峰/调频容量</span>
              <strong>{{ fmt(pano.vpp.total_up_reserve_kw, 0) }} <small>kW</small></strong>
            </div>
            <div>
              <span>估算辅助服务日收益</span>
              <strong>{{ fmt(pano.vpp.est_ancillary_revenue_cny, 0) }} <small>元/日</small></strong>
            </div>
          </div>
          <div class="vpp-bars">
            <div v-for="res in pano.vpp.resources" :key="res.name" class="vpp-bar-item">
              <div class="vpp-bar-head">
                <b>{{ res.name }}</b>
                <span>{{ fmt(res.kw, 0) }} kW · <i>{{ res.response }}</i></span>
              </div>
              <div class="vpp-bar-track">
                <div class="vpp-bar-fill" :style="{ width: `${Math.min(100, (res.kw / pano.vpp.total_up_reserve_kw) * 100)}%` }"></div>
              </div>
            </div>
          </div>
          <p class="method-note">✓ {{ pano.vpp.anti_double_count_note }}</p>
        </article>
      </div>

      <!-- Row 2: Interactive 16-Node Multi-Domain Knowledge Graph & Multi-Hop BFS Lineage -->
      <article class="panel kg-panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">KNOWLEDGE GRAPH · MULTI-HOP CAUSAL & CARBON LINEAGE</span>
            <h2>16 节点源网荷储碳水知识图谱 · 点击任意节点执行多跳 BFS 血缘追溯</h2>
          </div>
          <div class="twin-controls-inline">
            <span class="pill">当前聚焦：{{ trace?.center?.name || selectedNode }}</span>
            <button class="button primary compact-btn" @click="$emit('ask-ai', `请结合知识图谱分析节点「${trace?.center?.name || selectedNode}」的上游供能血缘、下游碳排影响及协同优化建议`)">
              ✨ AI 溯源诊断
            </button>
          </div>
        </div>

        <div class="kg-canvas-wrap">
          <svg viewBox="0 0 1080 440" class="kg-svg" role="img" aria-label="园区多域知识图谱与因果血缘追踪">
            <defs>
              <filter id="kg-glow" x="-30%" y="-30%" width="160%" height="160%">
                <feGaussianBlur stdDeviation="3.5" result="b" />
                <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
              </filter>
            </defs>
            <!-- Swimlane headers -->
            <g font-size="9.5" fill="#5e8c79" font-family="monospace" letter-spacing="1.4">
              <text x="95" y="24" text-anchor="middle">01 / 能源与资源供给</text>
              <text x="320" y="24" text-anchor="middle">02 / 微网母线与转换</text>
              <text x="565" y="24" text-anchor="middle">03 / 工业·智算·水氢负荷</text>
              <text x="805" y="24" text-anchor="middle">04 / 市场聚合与碳核算</text>
              <text x="985" y="24" text-anchor="middle">05 / 国标达标</text>
            </g>

            <!-- Directed Graph Edges -->
            <g v-for="edge in pano.graph.edges" :key="edge.source + '-' + edge.target + '-' + edge.rel">
              <path
                :d="edgePath(edge)"
                fill="none"
                :stroke="isEdgeActive(edge) ? '#72f5be' : '#1f3b33'"
                :stroke-width="isEdgeActive(edge) ? 2.3 : 1.2"
                :opacity="isEdgeActive(edge) ? 0.92 : 0.36"
                :filter="isEdgeActive(edge) ? 'url(#kg-glow)' : undefined"
              />
              <circle v-if="isEdgeActive(edge)" r="3.8" fill="#d8ffec" filter="url(#kg-glow)">
                <animateMotion :path="edgePath(edge)" dur="1.7s" repeatCount="indefinite" />
              </circle>
            </g>

            <!-- 16 Graph Nodes -->
            <g
              v-for="node in pano.graph.nodes"
              :key="node.id"
              :transform="`translate(${node.x}, ${node.y})`"
              class="kg-node"
              :class="{ active: isNodeActive(node.id), center: selectedNode === node.id, dimmed: trace && !isNodeActive(node.id) }"
              tabindex="0"
              role="button"
              @click="selectGraphNode(node.id)"
              @keydown.enter="selectGraphNode(node.id)"
            >
              <circle v-if="selectedNode === node.id" r="46" fill="#68f0b81f" class="kg-pulse" />
              <rect
                x="-68"
                y="-26"
                width="136"
                height="54"
                rx="10"
                :fill="selectedNode === node.id ? '#184438' : '#0c211c'"
                :stroke="catColor(node.category)"
                :stroke-width="selectedNode === node.id ? 2.2 : 1.2"
              />
              <circle cx="-54" cy="-11" r="3.2" :fill="catColor(node.category)" />
              <text x="-45" y="-8" fill="#89b5a2" font-size="8.5" font-family="monospace">{{ node.id }}</text>
              <text x="0" y="8" text-anchor="middle" fill="#effcf4" font-size="11.5" font-weight="550">{{ node.name }}</text>
              <text x="0" y="22" text-anchor="middle" :fill="catColor(node.category)" font-size="9.5" font-family="monospace">
                {{ node.value }} {{ node.unit }}
              </text>
            </g>
          </svg>
        </div>

        <!-- Lineage Trace Result Strip -->
        <div v-if="trace" class="lineage-grid">
          <div class="lineage-box">
            <span class="eyebrow">UPSTREAM CAUSAL / ENERGY SOURCES (上游溯源)</span>
            <div v-if="trace.upstream.length" class="hop-chips">
              <span v-for="h in trace.upstream" :key="h.node_id + h.hop" class="hop-chip">
                <i>H{{ h.hop }}</i> {{ h.node_name }} <small>({{ h.label }})</small>
              </span>
            </div>
            <p v-else class="small-muted">当前节点为源头供给节点，无更上游物理输入。</p>
          </div>
          <div class="lineage-box">
            <span class="eyebrow">DOWNSTREAM CARBON / SYSTEM IMPACTS (下游影响)</span>
            <div v-if="trace.downstream.length" class="hop-chips">
              <span v-for="h in trace.downstream" :key="h.node_id + h.hop" class="hop-chip cyan">
                <i>H{{ h.hop }}</i> {{ h.node_name }} <small>({{ h.label }})</small>
              </span>
            </div>
            <p v-else class="small-muted">当前节点为终端核算归集节点。</p>
          </div>
        </div>
      </article>

      <!-- Row 3: 6-Bus DC-OPF Branch Flow & Bus LMP Topology -->
      <DcOpfTopology />

      <!-- Row 4: Industrial Water Biochemical Telemetry & Biogas Recovery -->
      <article class="panel water-panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">INDUSTRIAL WATER & BIOGAS RECOVERY · Z-SCORE MONITOR</span>
            <h2>工业废水多变量监测（COD / 氨氮 / 硝氮）与厌氧产沼资源回收</h2>
          </div>
          <span :class="['pill', pano.water.severity === 'normal' ? 'pass-pill' : 'warn-pill']">
            峰值 Z-Score {{ pano.water.max_z_score }} · {{ pano.water.severity === 'normal' ? '水质平稳达标' : '接近预警阈值' }}
          </span>
        </div>
        <div class="kpi-grid" style="margin-top:14px">
          <div class="kpi-card"><div class="kpi-label">日处理工业水量</div><div class="kpi-value">{{ fmt(pano.water.total_water_m3, 0) }}<small>m³</small></div><div class="kpi-foot"><span>全园区产线汇流</span></div></div>
          <div class="kpi-card"><div class="kpi-label">工业中水重复利用率</div><div class="kpi-value">{{ fmt(pano.water.reuse_rate_pct, 1) }}<small>%</small></div><div class="kpi-foot"><span>国标引导目标 ≥ 80%</span></div></div>
          <div class="kpi-card"><div class="kpi-label">峰值 COD 浓度</div><div class="kpi-value">{{ fmt(pano.water.peak_cod_mg_l, 1) }}<small>mg/L</small></div><div class="kpi-foot"><span>预警线 250 / 阈值 300 mg/L</span></div></div>
          <div class="kpi-card"><div class="kpi-label">厌氧甲烷回收折合发电</div><div class="kpi-value">{{ fmt(pano.water.biogas_power_kwh, 0) }}<small>kWh</small></div><div class="kpi-foot"><span>回收 CH₄ {{ fmt(pano.water.biogas_ch4_m3, 1) }} m³</span></div></div>
        </div>
        <OperationsChart :option="waterChartOption" label="24小时水质COD氨氮硝氮监测曲线" />
      </article>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import OperationsChart from './OperationsChart.vue'
import DcOpfTopology from './DcOpfTopology.vue'

const props = defineProps({ day: String })
defineEmits(['ask-ai'])

const api = axios.create({ baseURL: '/api/v1/operations', timeout: 20000 })
const pano = ref(null), trace = ref(null), selectedNode = ref('WWTP-01'), loading = ref(true)
const fmt = (n, d = 1) => Number.isFinite(Number(n)) ? Number(n).toLocaleString('zh-CN', { minimumFractionDigits: d, maximumFractionDigits: d }) : '—'

const catColor = (cat) => ({
  source: '#7ef5b8',
  grid: '#67e8f9',
  storage: '#bdf788',
  load: '#7cc4ff',
  market: '#fbbf24',
  carbon: '#f59e7a',
})[cat] || '#8ef5c0'

function edgePath(edge) {
  const a = pano.value?.graph.nodes.find((n) => n.id === edge.source)
  const b = pano.value?.graph.nodes.find((n) => n.id === edge.target)
  if (!a || !b) return ''
  if (a.x === b.x) {
    return `M ${a.x} ${a.y + (b.y > a.y ? 26 : -26)} L ${b.x} ${b.y + (b.y > a.y ? -26 : 26)}`
  }
  const dir = b.x > a.x ? 1 : -1
  const sx = a.x + dir * 68
  const tx = b.x - dir * 68
  return `M ${sx} ${a.y} C ${(sx + tx) / 2} ${a.y}, ${(sx + tx) / 2} ${b.y}, ${tx} ${b.y}`
}

const activeSet = computed(() => new Set(trace.value?.active_ids || []))
const isNodeActive = (id) => activeSet.value.has(id)
const isEdgeActive = (e) => activeSet.value.has(e.source) && activeSet.value.has(e.target)

async function selectGraphNode(nodeId) {
  selectedNode.value = nodeId
  try {
    trace.value = (await api.get('/lineage-trace', { params: { node_id: nodeId } })).data
  } catch { /* ignore */ }
}

async function loadPanorama() {
  loading.value = true
  try {
    pano.value = (await api.get('/panorama', { params: props.day ? { day: props.day } : {} })).data
    await selectGraphNode(selectedNode.value)
  } finally {
    loading.value = false
  }
}

const sankeyOption = computed(() => ({
  backgroundColor: 'transparent',
  tooltip: {
    trigger: 'item',
    backgroundColor: '#0e241d',
    borderColor: '#3a6e59',
    textStyle: { color: '#ecfff4' },
    valueFormatter: (v) => `${fmt(v, 2)} MWh`,
  },
  series: [{
    type: 'sankey',
    left: 16,
    right: 115,
    top: 16,
    bottom: 16,
    nodeWidth: 14,
    nodeGap: 14,
    emphasis: { focus: 'adjacency' },
    lineStyle: { color: 'gradient', curveness: 0.48, opacity: 0.42 },
    itemStyle: { borderWidth: 1, borderColor: '#8ef5c4' },
    label: { color: '#dcf5e7', fontSize: 11 },
    color: ['#7ef5b8', '#5eead4', '#fbbf24', '#bef264', '#38bdf8', '#60a5fa', '#818cf8', '#34d399', '#a3e635', '#6ee7b7'],
    data: pano.value?.sankey.nodes || [],
    links: pano.value?.sankey.links || [],
  }],
}))

const waterChartOption = computed(() => {
  const rows = pano.value?.water.series || []
  return {
    backgroundColor: 'transparent',
    color: ['#67e8f9', '#9ef7be', '#fbbf24'],
    tooltip: { trigger: 'axis', backgroundColor: '#0e241d', borderColor: '#3a6e59', textStyle: { color: '#ecfff4' } },
    legend: { bottom: 0, textStyle: { color: '#98bca9', fontSize: 11 } },
    grid: { top: 28, left: 52, right: 52, bottom: 52 },
    xAxis: { type: 'category', data: rows.map(r => r.hour), axisLine: { lineStyle: { color: '#2b4d3e' } } },
    yAxis: [
      { type: 'value', name: 'COD (mg/L)', splitLine: { lineStyle: { color: '#1e382e', type: 'dashed' } } },
      { type: 'value', name: '氨氮 / 硝氮 (mg/L)', splitLine: { show: false } },
    ],
    series: [
      {
        name: 'COD 化学需氧量 (mg/L)',
        type: 'line',
        smooth: 0.3,
        showSymbol: false,
        areaStyle: { opacity: 0.12 },
        markLine: { silent: true, lineStyle: { color: '#f59e7a', type: 'dashed' }, data: [{ yAxis: 250, name: '预警线' }] },
        data: rows.map(r => r.cod_mg_l),
      },
      { name: '氨氮 NH₃-N (mg/L)', type: 'line', yAxisIndex: 1, smooth: 0.3, showSymbol: false, data: rows.map(r => r.nh3_mg_l) },
      { name: '硝氮 NO₃-N (mg/L)', type: 'line', yAxisIndex: 1, smooth: 0.3, showSymbol: false, lineStyle: { type: 'dashed' }, data: rows.map(r => r.no3_mg_l) },
    ],
  }
})

watch(() => props.day, loadPanorama)
onMounted(loadPanorama)
</script>

<style scoped>
.pano-top-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; }
.vpp-hero-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
.vpp-hero-row > div { padding: 12px 14px; border-radius: 10px; background: rgba(10, 27, 22, 0.78); border: 1px solid rgba(86, 174, 138, 0.28); }
.vpp-hero-row span { font-size: 10px; color: #8cb4a2; display: block; }
.vpp-hero-row strong { font-size: 22px; color: #f0fff6; font-weight: 600; display: block; margin-top: 6px; font-variant-numeric: tabular-nums; }
.vpp-hero-row small { font-size: 10px; color: #8cb29f; font-weight: 400; }

.vpp-bars { display: flex; flex-direction: column; gap: 12px; }
.vpp-bar-head { display: flex; justify-content: space-between; font-size: 11px; color: #d4f0e0; margin-bottom: 5px; gap: 8px; }
.vpp-bar-head span { font-family: monospace; font-size: 10.5px; color: #8ee8bc; }
.vpp-bar-head i { font-style: normal; color: #7ca896; font-family: sans-serif; }
.vpp-bar-track { height: 7px; border-radius: 999px; background: rgba(20, 48, 38, 0.75); overflow: hidden; }
.vpp-bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #38bdf8, #84f5be); transition: width 0.5s ease; }

.kg-canvas-wrap { margin-top: 12px; border-radius: 12px; background: radial-gradient(ellipse at center, rgba(18, 48, 42, 0.75), rgba(8, 20, 17, 0.92)); border: 1px solid rgba(78, 158, 126, 0.25); overflow-x: auto; }
.kg-svg { width: 100%; min-width: 820px; display: block; }
.kg-node { cursor: pointer; outline: none; transition: opacity 0.22s ease, filter 0.22s ease; }
.kg-node.dimmed { opacity: 0.32; }
.kg-node:hover, .kg-node.center { filter: drop-shadow(0 0 10px rgba(118, 245, 190, 0.45)); opacity: 1; }
.kg-pulse { animation: kgPulse 1.4s ease-in-out infinite alternate; }
@keyframes kgPulse { from { opacity: 0.25; } to { opacity: 0.65; } }

.lineage-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }
.lineage-box { padding: 13px 15px; border-radius: 10px; background: rgba(9, 24, 20, 0.78); border: 1px solid rgba(82, 162, 128, 0.26); }
.hop-chips { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 9px; }
.hop-chip { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; padding: 4px 9px; border-radius: 7px; background: rgba(24, 62, 48, 0.65); border: 1px solid rgba(102, 224, 168, 0.38); color: #dcffea; }
.hop-chip.cyan { background: rgba(18, 52, 64, 0.65); border-color: rgba(103, 232, 249, 0.38); color: #d6f9ff; }
.hop-chip i { font-style: normal; font-family: monospace; font-size: 9.5px; color: #8ef5be; font-weight: 600; }
.hop-chip small { color: #94bca9; font-size: 10px; }

@media (max-width: 1050px) {
  .pano-top-grid, .lineage-grid { grid-template-columns: 1fr; }
}
</style>
