<template>
  <div class="dg-stack">
    <!-- ==================== 1. 650/1192 DIRECT GREEN REDLINES ==================== -->
    <article class="panel">
      <div class="panel-heading">
        <div class="evidence-bot-head">
          <AgentBotAvatar role="carbon" :state="loading ? 'running' : 'idle'" :size="44" :floating="false" />
          <div>
            <span class="eyebrow">NDRC 650 / 1192 DIRECT GREEN POWER · 910 & CBAM HUB</span>
            <h2>绿电直连三大政策红线、储能混充纯度与欧盟 CBAM 账本</h2>
          </div>
        </div>
        <div class="twin-controls-inline">
          <select v-model.number="windowDays" class="compact-select" @change="load">
            <option :value="1">当日 (24h)</option>
            <option :value="7">近 7 日滚动</option>
            <option :value="30">近 30 日月度</option>
          </select>
          <select v-model="strategy" class="compact-select" @change="load">
            <option value="optimal">HiGHS LP-MPC 策略</option>
            <option value="robust">鲁棒安全策略</option>
            <option value="carbon">低碳优先策略</option>
          </select>
        </div>
      </div>

      <!-- 3 Policy Redline Radial Gauges -->
      <div v-if="dg" class="redline-grid">
        <div v-for="r in dg.redlines" :key="r.id" :class="['redline-card', r.passed ? 'pass' : 'fail']">
          <RadialGauge
            :percent="r.value_pct"
            :display-value="String(r.value_pct)"
            unit="%"
            :color-start="r.passed ? '#63f0b8' : '#fbbf24'"
            :color-end="r.passed ? '#5ee0f5' : '#f87171'"
          />
          <div class="redline-meta">
            <span class="eyebrow">{{ r.policy_ref }}</span>
            <h3>{{ r.name }}</h3>
            <p>政策红线：<b>{{ r.operator }} {{ r.threshold_pct }}%</b> · <span :class="r.passed ? 'ok-txt' : 'warn-txt'">{{ r.passed ? '合规达标 ✓' : '触发红线预警 ⚠' }}</span></p>
          </div>
        </div>
      </div>

      <div v-if="dg && !dg.all_redlines_passed" class="action-callout" style="margin-top:12px">
        <span>⚠ 当前窗口存在绿电直连红线未达标项，建议触发 MILP 防逆流（≤20%）+ PEM 绿氢消纳闭环优化方案。</span>
        <button class="button primary compact-btn" @click="triggerRedlineAction">→ 派发 650 防逆流闭环工单</button>
      </div>
    </article>

    <!-- ==================== 2. 1192 TARIFF LEDGER & BATTERY DILUTION ==================== -->
    <div v-if="dg" class="bottom-grid">
      <article class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">1192-DOC TARIFF & CAPACITY OPTIMIZATION</span>
            <h2>1192 号文电费账本与接网容量压减测算</h2>
          </div>
          <span class="pill pass-pill">年省 {{ dg.tariff_ledger.annual_saving_wan }} 万元</span>
        </div>
        <div class="dg-sliders">
          <label>压减后接网容量 <b>{{ reservedMw.toFixed(1) }} MW</b>
            <input type="range" v-model.number="reservedMw" min="1.5" max="5.0" step="0.1" @change="load" />
          </label>
          <label>内部电源 LCOE <b>{{ internalLcoe.toFixed(2) }} 元/kWh</b>
            <input type="range" v-model.number="internalLcoe" min="0.16" max="0.42" step="0.02" @change="load" />
          </label>
        </div>
        <OperationsChart :option="tariffChartOption" label="传统公网与绿电直连年度电费拆解" />
      </article>

      <article class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">PHYSICAL GREEN ATTRIBUTE TRACING</span>
            <h2>储能混充绿电属性稀释追踪（杜绝洗绿）</h2>
          </div>
          <span class="pill">期末绿电纯度 {{ dg.dilution.end_battery_green_purity_pct }}%</span>
        </div>
        <p class="small-muted" style="margin-bottom:8px">
          窗口内公网火电混充量：<b>{{ dg.dilution.mixed_grid_charge_kwh }} kWh</b> · 放电时严格按实时电池内物理绿电占比归集，防止谷电套利虚增绿电认证。
        </p>
        <OperationsChart :option="dilutionChartOption" label="24小时物理绿电直供与储能绿电纯度曲线" />
      </article>
    </div>

    <!-- ==================== 3. EU CBAM + 910 EQUIVALENT AUDIT ==================== -->
    <div class="bottom-grid">
      <article v-if="dg" class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">EU CBAM BORDER CARBON ADJUSTMENT LEDGER</span>
            <h2>出口产品欧盟 CBAM 碳关税节省账本</h2>
          </div>
          <span class="pill pass-pill">年省关税 {{ dg.cbam.total_annual_saving_wan }} 万元</span>
        </div>
        <div class="dg-sliders">
          <label>EU ETS 碳价 <b>€{{ euEts }} / tCO₂</b>
            <input type="range" v-model.number="euEts" min="45" max="140" step="5" @change="load" />
          </label>
          <div class="cbam-spread-pill">
            <span>中欧净碳价差</span>
            <b>€{{ dg.cbam.net_spread_eur_t }} / tCO₂</b>
          </div>
        </div>
        <div class="comparison-table four-col">
          <div class="table-head"><span>出口产品 (CN Code)</span><span>传统 / 直连碳强</span><span>CBAM 税负 (€/t)</span><span>年省关税</span></div>
          <div v-for="p in dg.cbam.products" :key="p.cn_code">
            <span><b>{{ p.name }}</b> <small>({{ p.cn_code }})</small></span>
            <b>{{ p.base_intensity_t_t }} → {{ p.direct_green_intensity_t_t }}</b>
            <b>€{{ p.base_cbam_eur_t }} → €{{ p.direct_green_cbam_eur_t }}</b>
            <b class="ok-txt">{{ p.annual_saving_wan }} 万元</b>
          </div>
        </div>
      </article>

      <article v-if="national910" class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">NDRC 910-DOC EQUIVALENT COAL & 24/7 CFE</span>
            <h2>发改环资〔2025〕910号文核验与 24/7 CFE</h2>
          </div>
          <span :class="['pill', national910.core_indicator.passed ? 'pass-pill' : 'warn-pill']">
            {{ national910.core_indicator.passed ? '910 达标 ✓' : '待提绿降碳' }}
          </span>
        </div>
        <div class="audit-910-strip">
          <div>
            <small>等价值强度（国标 0.300）</small>
            <strong>{{ national910.core_indicator.value_tco2_tce }} <small>tCO₂/tce</small></strong>
          </div>
          <div class="trap">
            <small>误用当量值陷阱（0.1229）</small>
            <strong>{{ national910.core_indicator.calorific_trap_value_tco2_tce }} <small>(+{{ national910.core_indicator.trap_distortion_pct }}%)</small></strong>
          </div>
          <div>
            <small>24/7 小时绿电匹配</small>
            <strong>{{ national910.cfe_24_7_pct }}%</strong>
          </div>
        </div>
        <OperationsChart :option="cfeChartOption" label="24/7 小时级 CFE 绿电同步匹配度" />
      </article>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import AgentBotAvatar from './AgentBotAvatar.vue'
import OperationsChart from './OperationsChart.vue'
import RadialGauge from './RadialGauge.vue'

const props = defineProps({
  day: { type: String, default: '2026-10-08' },
  national910: { type: Object, default: null },
})
const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 20000 })

const windowDays = ref(7)
const strategy = ref('optimal')
const reservedMw = ref(3.2)
const internalLcoe = ref(0.24)
const euEts = ref(78)
const loading = ref(false)
const dg = ref(null)

async function load() {
  loading.value = true
  try {
    const res = await api.get('/direct-green/audit', {
      params: {
        day: props.day,
        days: windowDays.value,
        strategy: strategy.value,
        reserved_grid_mw: reservedMw.value,
        internal_lcoe_cny: internalLcoe.value,
        eu_ets_eur_t: euEts.value,
      },
    })
    dg.value = res.data
  } finally {
    loading.value = false
  }
}

function triggerRedlineAction() {
  window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
    detail: {
      source_module: 'direct_green',
      title: '650 号文绿电直连红线预警 · 启用 MILP 防逆流与绿氢消纳',
      detail: dg.value.redlines.map(r => `${r.name} ${r.value_pct}% (${r.passed ? '达标' : '未达标'})`).join('；'),
      day: props.day,
      severity: 'warning',
      snapshot: { strategy: 'milp', anti_backflow_cap: true, reserved_grid_mw: reservedMw.value },
    },
  }))
}

const tariffChartOption = computed(() => {
  if (!dg.value) return {}
  const opts = dg.value.tariff_ledger.options
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 50, right: 16, top: 48, bottom: 32 },
    xAxis: { type: 'category', data: opts.map(o => o.name), axisLabel: { color: '#cde8df', fontSize: 10.5, interval: 0 } },
    yAxis: { type: 'value', name: '万元/年', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [
      { name: '电量/内部LCOE', type: 'bar', stack: 't', data: opts.map(o => o.energy_cost_wan), itemStyle: { color: '#5ee0f5' }, barWidth: 32 },
      { name: '固定接网容量费', type: 'bar', stack: 't', data: opts.map(o => o.capacity_fee_wan), itemStyle: { color: '#fbbf24' } },
      { name: '系统运行与交叉补贴', type: 'bar', stack: 't', data: opts.map(o => o.system_fee_wan), itemStyle: { color: '#a78bfa', borderRadius: [6, 6, 0, 0] } },
    ],
  }
})

const dilutionChartOption = computed(() => {
  if (!dg.value) return {}
  const s = dg.value.dilution.series
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 46, right: 48, top: 52, bottom: 26 },
    xAxis: { type: 'category', data: s.map(x => x.hour), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: [
      { type: 'value', name: 'kW', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
      { type: 'value', name: '纯度%', min: 0, max: 100, axisLabel: { color: '#7cf5bf' }, splitLine: { show: false } },
    ],
    series: [
      { name: '直连绿电', type: 'bar', stack: 's', data: s.map(x => x.direct_green_kw), itemStyle: { color: '#45d99e' } },
      { name: '储能绿电放电', type: 'bar', stack: 's', data: s.map(x => x.battery_green_dis_kw), itemStyle: { color: '#5ee0f5' } },
      { name: '公网补电', type: 'bar', stack: 's', data: s.map(x => x.grid_import_kw), itemStyle: { color: 'rgba(148,163,184,0.45)' } },
      { name: '储能物理绿电纯度 %', type: 'line', yAxisIndex: 1, smooth: true, data: s.map(x => x.battery_green_purity_pct), lineStyle: { color: '#fbbf24', width: 2.4 }, symbol: 'none' },
    ],
  }
})

const cfeChartOption = computed(() => {
  const h = props.national910?.hourly_cfe || []
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    grid: { left: 42, right: 16, top: 20, bottom: 24 },
    xAxis: { type: 'category', data: h.map(x => x.hour), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: { type: 'value', max: 100, name: 'CFE%', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [{
      type: 'bar',
      data: h.map(x => ({
        value: x.cfe_pct,
        itemStyle: { color: x.cfe_pct >= 85 ? '#6ef5be' : (x.cfe_pct >= 50 ? '#5ee0f5' : '#f59e0b'), borderRadius: [4, 4, 0, 0] },
      })),
    }],
  }
})

watch(() => props.day, load)
onMounted(load)
</script>

<style scoped>
.dg-stack { display: flex; flex-direction: column; gap: 18px; }
.redline-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 14px; }
.redline-card {
  display: flex; align-items: center; gap: 14px; padding: 14px; border-radius: 16px;
  background: rgba(12, 34, 30, 0.72); border: 1px solid rgba(118, 245, 190, 0.24);
}
.redline-card.fail { border-color: rgba(251, 191, 36, 0.45); background: rgba(45, 29, 14, 0.45); }
.redline-meta h3 { margin: 4px 0; font-size: 15px; color: #f2fff8; }
.redline-meta p { margin: 0; font-size: 12px; color: #9fc2b6; }
.ok-txt { color: #7ef5be; font-weight: 700; }
.warn-txt { color: #fbbf24; font-weight: 700; }
.dg-sliders { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
.dg-sliders label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #a7c9be; }
.dg-sliders b { color: #7ef5be; }
.cbam-spread-pill {
  padding: 8px 12px; border-radius: 12px; background: rgba(94, 224, 245, 0.1);
  border: 1px solid rgba(94, 224, 245, 0.25); display: flex; flex-direction: column; justify-content: center;
}
.cbam-spread-pill span { font-size: 11px; color: #9dc5d1; }
.cbam-spread-pill b { font-size: 16px; color: #7ae9ff; }
.audit-910-strip { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 10px; }
.audit-910-strip > div { padding: 10px 12px; border-radius: 12px; background: rgba(14, 38, 33, 0.65); border: 1px solid rgba(118, 245, 190, 0.18); }
.audit-910-strip > div.trap { border-color: rgba(248, 113, 113, 0.35); background: rgba(54, 18, 22, 0.4); }
.audit-910-strip small { display: block; font-size: 11px; color: #9bbeb2; }
.audit-910-strip strong { font-size: 18px; color: #f0fff7; }
.four-col > div { display: grid; grid-template-columns: 1.4fr 1fr 1fr 0.8fr; gap: 8px; }
.compact-select { background: rgba(12, 32, 28, 0.9); color: #e8fbf3; border: 1px solid rgba(118, 245, 190, 0.28); border-radius: 10px; padding: 6px 10px; font-size: 12px; }
.action-callout {
  padding: 10px 14px; border-radius: 12px; background: rgba(251, 191, 36, 0.1); border: 1px solid rgba(251, 191, 36, 0.35);
  display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 12px; color: #ffecc2;
}
@media (max-width: 1080px) { .redline-grid { grid-template-columns: 1fr; } }
</style>
