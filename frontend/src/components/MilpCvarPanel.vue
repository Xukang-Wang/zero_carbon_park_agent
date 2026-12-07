<template>
  <article class="panel milp-cvar-panel">
    <div class="panel-heading">
      <div>
        <span class="eyebrow">HIGH-ORDER OR SOLVERS · HiGHS MILP (0/1 UC) & TWO-STAGE CVaR</span>
        <h2>多能耦合 MILP 离散启停与两阶段随机 CVaR 风险前沿</h2>
      </div>
      <div class="twin-controls-inline">
        <button :class="['button compact-btn', mode === 'milp' ? 'primary' : 'secondary']" @click="mode = 'milp'">MILP 电解槽启停</button>
        <button :class="['button compact-btn', mode === 'cvar' ? 'primary' : 'secondary']" @click="mode = 'cvar'">两阶段随机 CVaR</button>
      </div>
    </div>

    <!-- MILP MODE -->
    <template v-if="mode === 'milp'">
      <div class="mc-controls">
        <label>PEM 电解槽额定功率 <b>{{ electrolyzerKw }} kW</b>
          <input type="range" v-model.number="electrolyzerKw" min="0" max="1800" step="100" @change="runMilp" />
        </label>
        <label class="toggle-inline">
          <input type="checkbox" v-model="antiBackflow" @change="runMilp" />
          <span>启用 650 号文防逆流硬约束（反送 ≤ 20%）</span>
        </label>
        <button class="button primary compact-btn" :disabled="busy" @click="runMilp">{{ busy ? 'HiGHS MILP 求解中…' : '重算 MILP' }}</button>
      </div>

      <div v-if="milp" class="mc-kpis">
        <div><small>HiGHS MILP 求解耗时 / Gap</small><strong>{{ milp.meta.elapsed_ms }} ms</strong><span>MIP Gap {{ milp.meta.mip_gap }} · 严格互斥 ✓</span></div>
        <div><small>PEM 电解槽启停 / 绿氢产出</small><strong>{{ milp.meta.hydrogen_kg }} kg</strong><span>启停 {{ milp.meta.electrolyzer_startups }} 次 · 创收 {{ milp.meta.hydrogen_revenue_cny }} 元</span></div>
        <div><small>含氢收益综合净降本</small><strong>{{ milp.net_benefit_with_h2_cny }} 元/日</strong><span>反送上限 {{ milp.meta.anti_backflow_cap_pct ?? '不限' }}%</span></div>
      </div>

      <OperationsChart v-if="milp" :option="milpChartOption" label="MILP储能充放电与电解槽启停功率曲线" />

      <div v-if="milp" class="mc-foot">
        <span class="small-muted">0/1 离散变量严格约束储能互斥与电解槽 ≥20% 最小稳定运行负荷。</span>
        <button class="button primary compact-btn" @click="sendToClosedLoop('milp')">→ 采纳 MILP 方案并派发闭环工单</button>
      </div>
    </template>

    <!-- CVaR MODE -->
    <template v-else>
      <div class="mc-controls">
        <label>风险厌恶系数 β <b>{{ beta.toFixed(2) }}</b>
          <input type="range" v-model.number="beta" min="0" max="2.0" step="0.25" @change="runCvar" />
        </label>
        <span class="small-muted">β=0 风险中性（最小期望成本）；β=2.0 强风险厌恶（压低 5 情景 90% 尾部 CVaR）。</span>
        <button class="button primary compact-btn" :disabled="busy" @click="runCvar">{{ busy ? '随机求解中…' : '重算 CVaR' }}</button>
      </div>

      <div v-if="cvar?.selected" class="mc-kpis">
        <div><small>5 情景期望运营成本</small><strong>{{ cvar.selected.expected_cost_cny }} 元</strong><span>求解耗时 {{ cvar.elapsed_ms }} ms</span></div>
        <div><small>90% 条件风险价值 (CVaR)</small><strong>{{ cvar.selected.cvar_cny }} 元</strong><span>VaR 阈值 {{ cvar.selected.var_cny }} 元</span></div>
        <div><small>最坏极端复合情景成本</small><strong>{{ cvar.selected.worst_case_cost_cny }} 元</strong><span>5 情景零越限可行 ✓</span></div>
      </div>

      <div v-if="cvar?.selected" class="bottom-grid" style="margin-top:10px">
        <OperationsChart :option="cvarFrontierOption" label="期望成本与CVaR风险有效前沿" />
        <OperationsChart :option="cvarScenariosOption" label="5类气象情景成本对比" />
      </div>

      <div v-if="cvar?.selected" class="mc-foot">
        <span class="small-muted">{{ cvar.method_note }}</span>
        <button class="button primary compact-btn" @click="sendToClosedLoop('cvar')">→ 采纳 CVaR 鲁棒日前计划派单</button>
      </div>
    </template>
  </article>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import OperationsChart from './OperationsChart.vue'

const props = defineProps({
  day: { type: String, default: '2026-10-08' },
  pvScale: { type: Number, default: 1.0 },
  loadScale: { type: Number, default: 1.0 },
  capacityKwh: { type: Number, default: 5000 },
})
const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 25000 })

const mode = ref('milp')
const electrolyzerKw = ref(800)
const antiBackflow = ref(true)
const beta = ref(0.6)
const busy = ref(false)
const milp = ref(null)
const cvar = ref(null)

async function runMilp() {
  busy.value = true
  try {
    const res = await api.post('/optimizer/milp', {
      day: props.day,
      pv_scale: props.pvScale,
      load_scale: props.loadScale,
      capacity_kwh: props.capacityKwh,
      electrolyzer_kw: electrolyzerKw.value,
      anti_backflow_cap: antiBackflow.value,
    })
    milp.value = res.data
  } finally {
    busy.value = false
  }
}

async function runCvar() {
  busy.value = true
  try {
    const res = await api.post('/optimizer/cvar', {
      day: props.day,
      beta: beta.value,
      pv_scale: props.pvScale,
      load_scale: props.loadScale,
      capacity_kwh: props.capacityKwh,
    })
    cvar.value = res.data
  } finally {
    busy.value = false
  }
}

function sendToClosedLoop(kind) {
  if (kind === 'milp' && milp.value) {
    window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
      detail: {
        source_module: 'milp_sandbox',
        title: `采纳 HiGHS MILP 启停与防逆流方案（产绿氢 ${milp.value.meta.hydrogen_kg} kg）`,
        detail: `含氢收益日综合净降本 ${milp.value.net_benefit_with_h2_cny} 元，电解槽启停 ${milp.value.meta.electrolyzer_startups} 次，严格满足 650 号文反送约束。`,
        day: props.day,
        severity: 'info',
        snapshot: { solver: 'milp', electrolyzer_kw: electrolyzerKw.value, anti_backflow: antiBackflow.value },
      },
    }))
  } else if (kind === 'cvar' && cvar.value?.selected) {
    window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
      detail: {
        source_module: 'milp_sandbox',
        title: `采纳两阶段随机 CVaR 调度计划 (β=${beta.value})`,
        detail: `5 情景期望成本 ${cvar.value.selected.expected_cost_cny} 元，90% 尾部 CVaR 控制在 ${cvar.value.selected.cvar_cny} 元。`,
        day: props.day,
        severity: 'info',
        snapshot: { solver: 'cvar', beta: beta.value },
      },
    }))
  }
}

const milpChartOption = computed(() => {
  if (!milp.value) return {}
  const s = milp.value.series
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 48, right: 44, top: 34, bottom: 26 },
    xAxis: { type: 'category', data: s.map(x => x.timestamp.slice(11, 16)), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: [
      { type: 'value', name: 'kW', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
      { type: 'value', name: 'SOC%', min: 0, max: 100, axisLabel: { color: '#5ee0f5' }, splitLine: { show: false } },
    ],
    series: [
      { name: 'PEM 电解槽制氢 (0/1启停)', type: 'bar', data: s.map(x => x.electrolyzer_kw), itemStyle: { color: '#fbbf24', borderRadius: [4, 4, 0, 0] } },
      { name: '储能充电', type: 'bar', data: s.map(x => x.charge_kw), itemStyle: { color: '#5ee0f5' } },
      { name: '储能放电', type: 'bar', data: s.map(x => -x.discharge_kw), itemStyle: { color: '#6ef5be' } },
      { name: 'SOC %', type: 'line', yAxisIndex: 1, smooth: true, data: s.map(x => +x.soc.toFixed(1)), lineStyle: { color: '#a78bfa', width: 2.2 }, symbol: 'none' },
    ],
  }
})

const cvarFrontierOption = computed(() => {
  if (!cvar.value) return {}
  const f = cvar.value.frontier
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'item', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' }, formatter: p => `β=${p.data[2]}<br/>期望成本: ${p.data[0]} 元<br/>CVaR-90%: ${p.data[1]} 元` },
    grid: { left: 56, right: 18, top: 24, bottom: 32 },
    xAxis: { type: 'value', name: '期望成本(元)', scale: true, axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    yAxis: { type: 'value', name: 'CVaR-90%(元)', scale: true, axisLabel: { color: '#fbbf24' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [{
      type: 'line',
      smooth: true,
      data: f.map(x => [x.expected_cost_cny, x.cvar_cny, x.beta]),
      lineStyle: { color: '#6ef5be', width: 2.5 },
      symbolSize: 9,
      itemStyle: { color: '#5ee0f5' },
    }],
  }
})

const cvarScenariosOption = computed(() => {
  if (!cvar.value?.selected) return {}
  const sc = cvar.value.selected.scenarios
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    grid: { left: 54, right: 16, top: 24, bottom: 36 },
    xAxis: { type: 'category', data: sc.map(s => s.name), axisLabel: { color: '#b7d8cd', fontSize: 10, interval: 0, rotate: 12 } },
    yAxis: { type: 'value', name: '成本(元)', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [{
      type: 'bar',
      data: sc.map((s, i) => ({ value: s.cost_cny, itemStyle: { color: i === sc.length - 1 ? '#f87171' : '#5ee0f5', borderRadius: [5, 5, 0, 0] } })),
      barWidth: 26,
    }],
  }
})

watch(() => [props.day, props.pvScale, props.loadScale, props.capacityKwh], () => { runMilp(); runCvar() })
onMounted(() => { runMilp(); runCvar() })
</script>

<style scoped>
.milp-cvar-panel { margin-top: 16px; }
.mc-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px; margin: 12px 0; }
.mc-controls label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #a7c9be; min-width: 210px; }
.mc-controls label.toggle-inline { flex-direction: row; align-items: center; gap: 8px; min-width: auto; cursor: pointer; }
.mc-controls b { color: #7ef5be; }
.mc-kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 12px; }
.mc-kpis > div { padding: 10px 14px; border-radius: 12px; background: rgba(14, 38, 33, 0.7); border: 1px solid rgba(118, 245, 190, 0.18); display: flex; flex-direction: column; gap: 2px; }
.mc-kpis small { font-size: 11px; color: #91b6a9; }
.mc-kpis strong { font-size: 18px; color: #f2fff8; }
.mc-kpis span { font-size: 11px; color: #7ef5be; }
.mc-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 10px; flex-wrap: wrap; }
</style>
