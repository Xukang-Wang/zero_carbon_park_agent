<template>
  <div class="mf-stack">
    <!-- ==================== 1. 30-DAY SPOT MARKET BACKTEST & CfD ==================== -->
    <article class="panel">
      <div class="panel-heading">
        <div class="evidence-bot-head">
          <AgentBotAvatar role="economics" :state="spotBusy ? 'running' : 'idle'" :size="44" :floating="false" />
          <div>
            <span class="eyebrow">DUAL-TRACK DA/RT SPOT MARKET · CfD HEDGING & VPP CO-CLEARING</span>
            <h2>电力现货 30 天量化回测、负电价捕获与 CfD 风险对冲</h2>
          </div>
        </div>
        <span v-if="spot" class="pill pass-pill">
          储能严格切分：套利 {{ spot.capacity_split.arbitrage_kw }} kW + VPP {{ spot.capacity_split.vpp_ancillary_kw }} kW（零重复算账）
        </span>
      </div>

      <div class="mf-sliders">
        <label>CfD 差价合约对冲比例 <b>{{ cfdRatio }}%</b>
          <input type="range" v-model.number="cfdRatio" min="0" max="90" step="5" @change="loadSpot" />
        </label>
        <label>CfD 基准执行价 <b>{{ cfdStrike.toFixed(2) }} 元/kWh</b>
          <input type="range" v-model.number="cfdStrike" min="0.35" max="0.85" step="0.02" @change="loadSpot" />
        </label>
        <label>VPP 专用备用容量占比 <b>{{ vppShare }}%</b>
          <input type="range" v-model.number="vppShare" min="0" max="50" step="5" @change="loadSpot" />
        </label>
      </div>

      <div v-if="spot" class="mf-kpi-grid">
        <div class="mf-kpi">
          <small>30天对冲累计净收益</small>
          <strong>{{ fmt(spot.kpis.cum_hedged_cny, 0) }} <small>元</small></strong>
          <span>裸奔现货：{{ fmt(spot.kpis.cum_merchant_cny, 0) }} 元</span>
        </div>
        <div class="mf-kpi cyan">
          <small>负电价捕获收益 / 时段</small>
          <strong>{{ fmt(spot.kpis.neg_capture_cny, 0) }} <small>元</small></strong>
          <span>累计负电价 {{ spot.kpis.neg_price_hours }} 小时</span>
        </div>
        <div class="mf-kpi">
          <small>收益波动率降幅 (CfD)</small>
          <strong>{{ spot.kpis.volatility_reduction_pct }}%</strong>
          <span>对冲后 95% CVaR: {{ spot.hedged_risk.cvar95 }} 元/日</span>
        </div>
        <div class="mf-kpi amber">
          <small>VPP 净备用收益 / 偏差罚金</small>
          <strong>+{{ fmt(spot.kpis.vpp_ancillary_cny, 0) }} <small>元</small></strong>
          <span>RT 偏差考核 -{{ fmt(spot.kpis.imbalance_penalty_cny, 0) }} 元</span>
        </div>
      </div>

      <div v-if="spot" class="bottom-grid" style="margin-top:12px">
        <div>
          <OperationsChart :option="spotCumOption" label="30天现货累计收益与CfD对冲曲线" />
        </div>
        <div>
          <OperationsChart :option="spotLmpOption" label="当日24小时日前与实时节点电价曲线" />
        </div>
      </div>
    </article>

    <!-- ==================== 2. SPV PROJECT FINANCE & BANKABILITY ==================== -->
    <article class="panel">
      <div class="panel-heading">
        <div class="evidence-bot-head">
          <AgentBotAvatar role="report" :state="finBusy ? 'running' : 'idle'" :size="44" :floating="false" />
          <div>
            <span class="eyebrow">SPV PROJECT FINANCE · BANKABILITY · WACC / DSCR / WATERFALL / REITS</span>
            <h2>能源工程金融：WACC 折现、15 年现金流瀑布与 P50/P90 可融资性沙盘</h2>
          </div>
        </div>
        <span v-if="fin" :class="['pill', fin.bankable ? 'pass-pill' : 'warn-pill']">
          {{ fin.bankable ? 'BANKABLE · 过银行红线 ✓' : 'DSCR 预警 · 需优化资本结构' }}
        </span>
      </div>

      <div class="mf-sliders four">
        <label>债务杠杆比例 <b>{{ finForm.debt_ratio_pct }}%</b>
          <input type="range" v-model.number="finForm.debt_ratio_pct" min="30" max="85" step="5" @change="loadFinance" />
        </label>
        <label>银行贷款利率 <b>{{ finForm.debt_rate_pct.toFixed(1) }}%</b>
          <input type="range" v-model.number="finForm.debt_rate_pct" min="2.5" max="7.5" step="0.2" @change="loadFinance" />
        </label>
        <label>长期 PPA 锁价比例 <b>{{ finForm.ppa_ratio_pct }}%</b>
          <input type="range" v-model.number="finForm.ppa_ratio_pct" min="0" max="100" step="10" @change="loadFinance" />
        </label>
        <label>PPA 协议电价 <b>{{ finForm.ppa_price_cny.toFixed(2) }} 元/kWh</b>
          <input type="range" v-model.number="finForm.ppa_price_cny" min="0.34" max="0.82" step="0.02" @change="loadFinance" />
        </label>
      </div>

      <div v-if="fin" class="mf-kpi-grid five">
        <div class="mf-kpi">
          <small>项目总投资 / WACC</small>
          <strong>{{ fin.capital_structure.total_capex_wan }} <small>万元</small></strong>
          <span>税后 WACC {{ fin.capital_structure.wacc_pct }}%</span>
        </div>
        <div class="mf-kpi cyan">
          <small>P50 资本金 IRR / 全投资</small>
          <strong>{{ fin.p50.equity_irr_pct }}%</strong>
          <span>全投资 IRR {{ fin.p50.project_irr_pct }}% · NPV {{ fin.p50.npv_wan }} 万</span>
        </div>
        <div class="mf-kpi" :class="{ warn: !fin.bankable }">
          <small>P90 最低偿债覆盖率 DSCR</small>
          <strong>{{ fin.p90.min_dscr }}x</strong>
          <span>P50 Min {{ fin.p50.min_dscr }}x · LLCR {{ fin.p50.llcr }}x</span>
        </div>
        <div class="mf-kpi">
          <small>度电成本 LCOE / LCOS</small>
          <strong>{{ fin.p50.lcoe_cny_kwh }} <small>元</small></strong>
          <span>储能 LCOS {{ fin.lcos_cny_kwh }} 元/kWh</span>
        </div>
        <div class="mf-kpi amber">
          <small>绿色 REITs 退出估值 (Y4)</small>
          <strong>{{ fin.reits_exit_valuation_wan }} <small>万元</small></strong>
          <span>资产增值倍数 {{ fin.reits_moic }}×</span>
        </div>
      </div>

      <div v-if="fin" class="fin-charts-grid">
        <div class="fin-chart-box">
          <span class="eyebrow">YEAR-1 CASH FLOW WATERFALL</span>
          <h3>首年现金流瀑布拆解（万元）</h3>
          <OperationsChart :option="waterfallOption" label="首年项目现金流瀑布图" />
        </div>
        <div class="fin-chart-box">
          <span class="eyebrow">15-YEAR CFADS & DSCR BANKABILITY</span>
          <h3>15 年偿债现金流与 P50/P90 DSCR 红线</h3>
          <OperationsChart :option="dscrOption" label="15年CFADS与DSCR曲线" />
        </div>
        <div class="fin-chart-box">
          <span class="eyebrow">EQUITY IRR SENSITIVITY HEATMAP</span>
          <h3>PPA 电价 × CAPEX 资本金 IRR 敏感性热力矩阵</h3>
          <OperationsChart :option="heatmapOption" label="资本金IRR敏感性热力矩阵" />
        </div>
      </div>
      <p v-if="fin" class="method-note">{{ fin.bankability_verdict }} · 税务口径含新能源“三免三减半”所得税优惠。</p>
    </article>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import axios from 'axios'
import AgentBotAvatar from './AgentBotAvatar.vue'
import OperationsChart from './OperationsChart.vue'

const props = defineProps({ day: { type: String, default: '2026-10-08' } })
const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 20000 })

const cfdRatio = ref(60)
const cfdStrike = ref(0.58)
const vppShare = ref(25)
const spotBusy = ref(false)
const finBusy = ref(false)
const spot = ref(null)
const fin = ref(null)

const finForm = reactive({
  pv_mw: 5.0,
  wind_mw: 3.0,
  bess_mwh: 5.0,
  debt_ratio_pct: 70,
  debt_rate_pct: 4.2,
  equity_cost_pct: 9.0,
  loan_years: 10,
  ppa_ratio_pct: 70,
  ppa_price_cny: 0.54,
  merchant_price_cny: 0.62,
})

const fmt = (v, d = 1) => Number(v || 0).toLocaleString('zh-CN', { minimumFractionDigits: d, maximumFractionDigits: d })

async function loadSpot() {
  spotBusy.value = true
  try {
    const res = await api.get('/spot/backtest', {
      params: { day: props.day, days: 30, cfd_ratio_pct: cfdRatio.value, cfd_strike_cny: cfdStrike.value, vpp_reserve_share_pct: vppShare.value },
    })
    spot.value = res.data
  } finally {
    spotBusy.value = false
  }
}

async function loadFinance() {
  finBusy.value = true
  try {
    const res = await api.post('/finance/evaluate', { ...finForm })
    fin.value = res.data
  } finally {
    finBusy.value = false
  }
}

const spotCumOption = computed(() => {
  if (!spot.value) return {}
  const d = spot.value.daily_series
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 54, right: 16, top: 34, bottom: 26 },
    xAxis: { type: 'category', data: d.map(x => x.day.slice(5)), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: { type: 'value', name: '累计元', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [
      { name: 'CfD 对冲累计净收益', type: 'line', smooth: true, data: d.map(x => x.cum_hedged_cny), lineStyle: { color: '#6ef5be', width: 2.5 }, areaStyle: { color: 'rgba(110, 245, 190, 0.14)' }, symbol: 'none' },
      { name: '裸奔现货累计净收益', type: 'line', smooth: true, data: d.map(x => x.cum_merchant_cny), lineStyle: { color: '#fbbf24', width: 1.8, type: 'dashed' }, symbol: 'none' },
    ],
  }
})

const spotLmpOption = computed(() => {
  if (!spot.value) return {}
  const h = spot.value.latest_hourly_lmp
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 48, right: 16, top: 34, bottom: 26 },
    xAxis: { type: 'category', data: h.map(x => x.hour), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: { type: 'value', name: '元/kWh', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [
      { name: '日前 DA LMP', type: 'line', smooth: true, data: h.map(x => x.da_lmp_cny), lineStyle: { color: '#5ee0f5', width: 2.2 }, symbol: 'none' },
      { name: '实时 RT LMP', type: 'line', smooth: true, data: h.map(x => x.rt_lmp_cny), lineStyle: { color: '#f472b6', width: 1.5, type: 'dotted' }, symbol: 'none' },
      { name: 'CfD 执行价', type: 'line', data: h.map(x => x.cfd_strike_cny), lineStyle: { color: '#fbbf24', width: 1.3, type: 'dashed' }, symbol: 'none' },
    ],
  }
})

const waterfallOption = computed(() => {
  if (!fin.value) return {}
  const wf = fin.value.waterfall_y1
  const bases = []
  const bars = []
  let running = 0
  for (const item of wf) {
    if (item.kind === 'pos') {
      bases.push(0)
      bars.push({ value: item.value_wan, itemStyle: { color: '#5ee0f5' } })
      running = item.value_wan
    } else if (item.kind === 'neg') {
      running = Math.max(0, running + item.value_wan)
      bases.push(Number(running.toFixed(1)))
      bars.push({ value: Math.abs(item.value_wan), itemStyle: { color: '#f87171' } })
    } else if (item.kind === 'sub') {
      bases.push(0)
      bars.push({ value: item.value_wan, itemStyle: { color: '#a78bfa' } })
      running = item.value_wan
    } else {
      bases.push(0)
      bars.push({ value: Math.max(0, item.value_wan), itemStyle: { color: '#6ef5be' } })
    }
  }
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    grid: { left: 46, right: 12, top: 20, bottom: 44 },
    xAxis: { type: 'category', data: wf.map(x => x.step), axisLabel: { color: '#b7d8cd', fontSize: 10, interval: 0, rotate: 18 } },
    yAxis: { type: 'value', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [
      { type: 'bar', stack: 'wf', silent: true, itemStyle: { color: 'transparent' }, data: bases },
      { type: 'bar', stack: 'wf', data: bars, barWidth: 22, itemStyle: { borderRadius: [4, 4, 0, 0] }, label: { show: true, position: 'top', color: '#e5fff4', fontSize: 10 } },
    ],
  }
})

const dscrOption = computed(() => {
  if (!fin.value) return {}
  const y50 = fin.value.p50.yearly
  const y90 = fin.value.p90.yearly
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 10 } },
    grid: { left: 44, right: 46, top: 52, bottom: 26 },
    xAxis: { type: 'category', data: y50.map(x => x.year), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: [
      { type: 'value', name: '万元', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
      { type: 'value', name: 'DSCR', min: 0.8, max: 2.5, axisLabel: { color: '#fbbf24' }, splitLine: { show: false } },
    ],
    series: [
      { name: 'CFADS', type: 'bar', data: y50.map(x => x.cfads_wan), itemStyle: { color: 'rgba(94, 224, 245, 0.55)', borderRadius: [4, 4, 0, 0] } },
      { name: '还本付息', type: 'bar', data: y50.map(x => x.debt_service_wan), itemStyle: { color: 'rgba(248, 113, 113, 0.55)', borderRadius: [4, 4, 0, 0] } },
      { name: 'P50 DSCR', type: 'line', yAxisIndex: 1, data: y50.map(x => x.dscr), lineStyle: { color: '#6ef5be', width: 2.2 }, symbol: 'circle', symbolSize: 5 },
      { name: 'P90 DSCR', type: 'line', yAxisIndex: 1, data: y90.map(x => x.dscr), lineStyle: { color: '#fbbf24', width: 2, type: 'dashed' }, symbol: 'none' },
    ],
  }
})

const heatmapOption = computed(() => {
  if (!fin.value) return {}
  const s = fin.value.sensitivity
  return {
    backgroundColor: 'transparent',
    tooltip: { position: 'top', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' }, formatter: p => `PPA ${s.ppa_axis[p.value[0]]} 元 × CAPEX ${s.capex_axis[p.value[1]]}<br/>资本金 IRR: <b>${p.value[2]}%</b>` },
    grid: { left: 48, right: 14, top: 14, bottom: 32 },
    xAxis: { type: 'category', data: s.ppa_axis.map(v => `${v}元`), axisLabel: { color: '#b7d8cd', fontSize: 10 } },
    yAxis: { type: 'category', data: s.capex_axis, axisLabel: { color: '#b7d8cd', fontSize: 10 } },
    visualMap: { min: 2, max: 20, show: false, inRange: { color: ['#3f1d27', '#7c3f1c', '#1c5a4d', '#34c38f', '#82f7c2'] } },
    series: [{
      type: 'heatmap',
      data: s.cells.map(c => [c.x, c.y, c.equity_irr_pct]),
      label: { show: true, formatter: p => `${p.value[2]}%`, color: '#f3fff8', fontSize: 10 },
      itemStyle: { borderColor: '#0a1c18', borderWidth: 2, borderRadius: 4 },
    }],
  }
})

watch(() => props.day, loadSpot)
onMounted(() => { loadSpot(); loadFinance() })
</script>

<style scoped>
.mf-stack { display: flex; flex-direction: column; gap: 18px; }
.mf-sliders { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0; }
.mf-sliders.four { grid-template-columns: repeat(4, 1fr); }
.mf-sliders label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #a7c9be; }
.mf-sliders b { color: #7ef5be; }
.mf-kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.mf-kpi-grid.five { grid-template-columns: repeat(5, 1fr); }
.mf-kpi {
  padding: 12px 14px; border-radius: 14px;
  background: rgba(14, 38, 33, 0.7); border: 1px solid rgba(118, 245, 190, 0.22);
  display: flex; flex-direction: column; gap: 3px;
}
.mf-kpi.cyan { border-color: rgba(94, 224, 245, 0.28); }
.mf-kpi.amber { border-color: rgba(251, 191, 36, 0.3); }
.mf-kpi.warn { border-color: rgba(248, 113, 113, 0.48); background: rgba(58, 20, 24, 0.45); }
.mf-kpi small { color: #8fb4a7; font-size: 11px; }
.mf-kpi strong { font-size: 19px; color: #f2fff8; font-variant-numeric: tabular-nums; }
.mf-kpi span { font-size: 11px; color: #7deec0; }
.fin-charts-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 16px; }
.fin-chart-box { padding: 12px; border-radius: 14px; background: rgba(9, 25, 22, 0.65); border: 1px solid rgba(118, 245, 190, 0.14); }
.fin-chart-box h3 { margin: 4px 0 8px; font-size: 13px; color: #ebfff5; }
@media (max-width: 1180px) {
  .fin-charts-grid { grid-template-columns: 1fr; }
  .mf-kpi-grid.five, .mf-sliders.four { grid-template-columns: repeat(2, 1fr); }
}
</style>
