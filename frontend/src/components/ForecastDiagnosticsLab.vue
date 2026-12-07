<template>
  <div class="lab-stack">
    <!-- ==================== 1. PROBABILISTIC CQR FORECASTING ==================== -->
    <article class="panel">
      <div class="panel-heading">
        <div class="evidence-bot-head">
          <AgentBotAvatar role="forecast" :state="loading ? 'running' : 'idle'" :size="44" :floating="false" />
          <div>
            <span class="eyebrow">WEATHER-DRIVEN PROBABILISTIC FORECASTING · GBR-CQR</span>
            <h2>气象物理融合概率时序预测与多模型回测</h2>
          </div>
        </div>
        <div class="twin-controls-inline">
          <button v-for="t in targets" :key="t.key" :class="['button compact-btn', target === t.key ? 'primary' : 'secondary']" @click="selectTarget(t.key)">
            {{ t.label }}
          </button>
        </div>
      </div>

      <div v-if="forecast" class="lab-kpi-row">
        <div class="lab-kpi-box">
          <small>GBR-CQR 预测精度</small>
          <strong>{{ forecast.leaderboard[0].mape_pct }}% <small>MAPE</small></strong>
          <span>较基线降误差 {{ (forecast.leaderboard[2].mape_pct - forecast.leaderboard[0].mape_pct).toFixed(2) }}%</span>
        </div>
        <div class="lab-kpi-box cyan">
          <small>CRPS 概率评分 (越低越优)</small>
          <strong>{{ forecast.leaderboard[0].crps_kw }} <small>kW</small></strong>
          <span>Pinball P50: {{ forecast.leaderboard[0].pinball_p50 }} kW</span>
        </div>
        <div class="lab-kpi-box">
          <small>80% 区间实际覆盖率 (PICP)</small>
          <strong>{{ forecast.leaderboard[0].coverage_picp_pct }}%</strong>
          <span>CQR 校准偏移 {{ forecast.cqr_shift_kw }} kW</span>
        </div>
        <div class="lab-kpi-box amber">
          <small>当日气象体制 / 耗时</small>
          <strong>{{ regimeLabel(forecast.weather_summary?.regime) }}</strong>
          <span>峰值辐照 {{ forecast.weather_summary?.max_ghi }} W/m² · {{ forecast.elapsed_ms }} ms</span>
        </div>
      </div>

      <div v-if="forecast" class="forecast-grid">
        <div>
          <OperationsChart :option="fanChartOption" label="GBR-CQR P10-P50-P90 概率预测风扇图" />
        </div>
        <div>
          <OperationsChart :option="fiChartOption" label="气象与滞后特征重要性排序" />
        </div>
      </div>

      <div v-if="forecast" class="comparison-table four-col" style="margin-top:14px">
        <div class="table-head">
          <span>模型方案（严格时间因果三段分割）</span>
          <span>MAPE / RMSE</span>
          <span>CRPS / Winkler</span>
          <span>覆盖率 PICP / 锐度 PINAW</span>
        </div>
        <div v-for="(m, idx) in forecast.leaderboard" :key="m.model" :class="{ 'highlight-row': idx === 0 }">
          <span><b>{{ m.model }}</b></span>
          <b>{{ m.mape_pct }}% · {{ m.rmse_kw }} kW</b>
          <b>{{ m.crps_kw }} · {{ m.winkler_kw }}</b>
          <b>{{ m.coverage_picp_pct }}% · {{ m.sharpness_pinaw_pct }}%</b>
        </div>
      </div>
      <p v-if="forecast" class="method-note">{{ forecast.method_note }}</p>
    </article>

    <!-- ==================== 2. EKF & FFT SIGNAL DIAGNOSTICS ==================== -->
    <div class="bottom-grid">
      <!-- EKF SOC & Innovation Residual -->
      <article class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">1ST-ORDER RC ECM · EXTENDED KALMAN FILTER</span>
            <h2>电芯 EKF 卡尔曼滤波状态估计与故障注入</h2>
          </div>
          <select v-model="ekfFault" class="compact-select" @change="loadEkf">
            <option value="healthy">健康基准工况</option>
            <option value="resistance_jump">注入：欧姆内阻突变 (×2.35)</option>
            <option value="micro_short">注入：电芯内部微短路漏电</option>
          </select>
        </div>

        <div v-if="ekf" class="mini-stat-strip">
          <span>初始偏差 <b>+{{ ekf.init_soc_error_pct }}%</b></span>
          <span>收敛后 RMSE <b>{{ ekf.converged_rmse_pct }}%</b></span>
          <span>最大新息残差 <b :class="{ 'text-amber': ekf.alarm_triggered }">{{ ekf.max_innovation_v }} V</b></span>
          <span :class="['pill', ekf.alarm_triggered ? 'warn-pill' : 'pass-pill']">{{ ekf.status }}</span>
        </div>

        <OperationsChart v-if="ekf" :option="ekfChartOption" label="EKF SOC 收敛与电压新息曲线" />

        <div v-if="ekf && ekf.alarm_triggered" class="action-callout">
          <span>⚡ EKF 于 <b>{{ ekf.alarm_time }}</b> 检出端电压新息越限（{{ ekf.max_innovation_v }} V），建议立即隔离异常电池簇并切换鲁棒限倍率运行。</span>
          <button class="button primary compact-btn" @click="dispatchClosedLoop('ekf')">→ 发起闭环处置工单</button>
        </div>
      </article>

      <!-- FFT + Hilbert Envelope Bearing BPFO + Hysteresis -->
      <article class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">FFT + HILBERT ENVELOPE · HYSTERESIS ALARM</span>
            <h2>旋转设备轴承包络谱诊断与滞回状态机</h2>
          </div>
          <select v-model="fftFault" class="compact-select" @change="loadFft">
            <option value="outer_race_bpfo">故障：轴承外圈剥落 (BPFO)</option>
            <option value="unbalance_1x">故障：转子动平衡偏心 (1X)</option>
            <option value="healthy">健康基线振动信号</option>
          </select>
        </div>

        <div v-if="fft" class="mini-stat-strip">
          <span>转速 <b>{{ fft.rpm }} RPM</b></span>
          <span>外圈特征 BPFO <b>{{ fft.bpfo_hz }} Hz</b></span>
          <span>包络信噪比 <b :class="{ 'text-amber': fft.fault_detected }">{{ fft.bpfo_snr }}×</b></span>
          <span v-if="hysteresis">滞回滤除毛刺 <b>{{ hysteresis.false_alarm_suppressed }} 次</b></span>
        </div>

        <OperationsChart v-if="fft" :option="fftChartOption" label="原始 FFT 与希尔伯特包络解调频谱" />

        <div v-if="fft" class="action-callout" :class="{ ok: !fft.fault_detected }">
          <span>{{ fft.diagnosis }}</span>
          <button v-if="fft.fault_detected" class="button primary compact-btn" @click="dispatchClosedLoop('fft')">→ 派发预测性维护工单</button>
        </div>
      </article>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import AgentBotAvatar from './AgentBotAvatar.vue'
import OperationsChart from './OperationsChart.vue'

const props = defineProps({ day: { type: String, default: '2026-10-08' } })
const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 25000 })

const targets = [
  { key: 'load_kw', label: '园区总负荷' },
  { key: 'pv_kw', label: '屋顶光伏' },
  { key: 'wind_kw', label: '分散式风电' },
]
const target = ref('load_kw')
const ekfFault = ref('micro_short')
const fftFault = ref('outer_race_bpfo')
const loading = ref(false)
const forecast = ref(null)
const ekf = ref(null)
const fft = ref(null)
const hysteresis = ref(null)

const regimeLabel = r => ({ sunny: '晴朗高光', cloudy: '多云交替', rainy: '梅雨弱光', heatwave: '高温热浪', gale: '持续强风' }[r] || r)

async function loadForecast() {
  loading.value = true
  try {
    const res = await api.get('/forecast/probabilistic', { params: { day: props.day, target: target.value } })
    forecast.value = res.data
  } finally {
    loading.value = false
  }
}

async function loadEkf() {
  const res = await api.get('/diagnostics/ekf', { params: { day: props.day, fault_mode: ekfFault.value } })
  ekf.value = res.data
}

async function loadFft() {
  const [fRes, hRes] = await Promise.all([
    api.get('/diagnostics/fft', { params: { fault_mode: fftFault.value } }),
    api.get('/diagnostics/hysteresis', { params: { day: props.day } }),
  ])
  fft.value = fRes.data
  hysteresis.value = hRes.data
}

function selectTarget(k) {
  target.value = k
  loadForecast()
}

function dispatchClosedLoop(kind) {
  if (kind === 'ekf' && ekf.value) {
    window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
      detail: {
        source_module: 'signal_diagnostics',
        title: `BMS EKF 检出电芯异常（${ekfFault.value === 'micro_short' ? '内部微短路' : '内阻突变'}）`,
        detail: `于 ${ekf.value.alarm_time} 触发电压新息越限 ${ekf.value.max_innovation_v} V，建议隔离异常电池簇并切入鲁棒限倍率运行。`,
        day: props.day,
        severity: 'critical',
        snapshot: { fault_mode: ekfFault.value, max_innovation_v: ekf.value.max_innovation_v },
      },
    }))
  } else if (kind === 'fft' && fft.value) {
    window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
      detail: {
        source_module: 'signal_diagnostics',
        title: `旋转设备包络谱检出轴承故障 (${fft.value.bpfo_hz} Hz · SNR ${fft.value.bpfo_snr}×)`,
        detail: fft.value.diagnosis,
        day: props.day,
        severity: 'warning',
        snapshot: { fault_mode: fftFault.value, bpfo_hz: fft.value.bpfo_hz, bpfo_snr: fft.value.bpfo_snr },
      },
    }))
  }
}

const fanChartOption = computed(() => {
  if (!forecast.value) return {}
  const s = forecast.value.series
  const hours = s.map(x => x.hour)
  const p10 = s.map(x => x.cqr_p10_kw)
  const band = s.map(x => Math.max(0, +(x.cqr_p90_kw - x.cqr_p10_kw).toFixed(1)))
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 48, right: 16, top: 36, bottom: 26 },
    xAxis: { type: 'category', data: hours, axisLabel: { color: '#8db3a6', fontSize: 11 } },
    yAxis: { type: 'value', name: 'kW', nameTextStyle: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.12)' } }, axisLabel: { color: '#8db3a6' } },
    series: [
      { name: 'P10 下界', type: 'line', stack: 'cqr', data: p10, lineStyle: { opacity: 0 }, symbol: 'none', tooltip: { show: false } },
      { name: '80% CQR 置信带', type: 'line', stack: 'cqr', data: band, lineStyle: { opacity: 0 }, symbol: 'none', areaStyle: { color: 'rgba(94, 224, 245, 0.22)' } },
      { name: 'GBR-CQR P50', type: 'line', smooth: true, data: s.map(x => x.cqr_p50_kw), lineStyle: { color: '#6ef5be', width: 2.5 }, symbol: 'none' },
      { name: '实际观测值', type: 'line', smooth: true, data: s.map(x => x.actual_kw), lineStyle: { color: '#fbbf24', width: 2, type: 'dashed' }, symbol: 'circle', symbolSize: 5 },
      { name: '7日均值基线', type: 'line', smooth: true, data: s.map(x => x.baseline_p50_kw), lineStyle: { color: '#94a3b8', width: 1.3, type: 'dotted' }, symbol: 'none' },
    ],
  }
})

const fiChartOption = computed(() => {
  if (!forecast.value) return {}
  const fi = [...forecast.value.feature_importance].reverse()
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    grid: { left: 108, right: 24, top: 20, bottom: 24 },
    xAxis: { type: 'value', name: '%', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    yAxis: { type: 'category', data: fi.map(x => x.feature), axisLabel: { color: '#cfeae0', fontSize: 11 } },
    series: [{
      type: 'bar',
      data: fi.map(x => x.importance_pct),
      barWidth: 14,
      itemStyle: {
        borderRadius: [0, 6, 6, 0],
        color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: '#2da587' }, { offset: 1, color: '#7ef5be' }] },
      },
      label: { show: true, position: 'right', formatter: '{c}%', color: '#9feec7', fontSize: 11 },
    }],
  }
})

const ekfChartOption = computed(() => {
  if (!ekf.value) return {}
  const s = ekf.value.series
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 46, right: 46, top: 36, bottom: 26 },
    xAxis: { type: 'category', data: s.map(x => x.time), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: [
      { type: 'value', name: 'SOC %', min: 15, max: 95, axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
      { type: 'value', name: '新息 V', axisLabel: { color: '#f5b971' }, splitLine: { show: false } },
    ],
    series: [
      { name: '真实 SOC', type: 'line', smooth: true, data: s.map(x => x.soc_true_pct), lineStyle: { color: '#74f5bc', width: 2 }, symbol: 'none' },
      { name: 'EKF 估计 SOC', type: 'line', smooth: true, data: s.map(x => x.soc_ekf_pct), lineStyle: { color: '#5ee0f5', width: 2, type: 'dashed' }, symbol: 'none' },
      { name: '端电压新息残差 (V)', type: 'bar', yAxisIndex: 1, data: s.map(x => x.innovation_v), itemStyle: { color: 'rgba(251, 191, 36, 0.55)', borderRadius: 3 } },
    ],
  }
})

const fftChartOption = computed(() => {
  if (!fft.value) return {}
  const sp = fft.value.spectrum
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#0b1e1a', borderColor: '#2c5c4e', textStyle: { color: '#eafaf2' } },
    legend: { top: 0, textStyle: { color: '#9ec2b6', fontSize: 11 } },
    grid: { left: 46, right: 16, top: 36, bottom: 26 },
    xAxis: { type: 'category', name: 'Hz', data: sp.map(x => x.freq_hz), axisLabel: { color: '#8db3a6', fontSize: 10 } },
    yAxis: { type: 'value', name: '幅值', axisLabel: { color: '#8db3a6' }, splitLine: { lineStyle: { color: 'rgba(120,180,160,0.1)' } } },
    series: [
      { name: '原始 FFT 频谱', type: 'line', data: sp.map(x => x.raw_amp), lineStyle: { color: 'rgba(148, 163, 184, 0.65)', width: 1.2 }, symbol: 'none' },
      { name: '希尔伯特包络解调谱', type: 'line', data: sp.map(x => x.envelope_amp), lineStyle: { color: '#f472b6', width: 2.2 }, areaStyle: { color: 'rgba(244, 114, 182, 0.16)' }, symbol: 'none' },
    ],
  }
})

watch(() => props.day, () => { loadForecast(); loadEkf(); loadFft() })
onMounted(() => { loadForecast(); loadEkf(); loadFft() })
</script>

<style scoped>
.lab-stack { display: flex; flex-direction: column; gap: 18px; }
.lab-kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 14px 0; }
.lab-kpi-box {
  padding: 12px 14px; border-radius: 14px;
  background: rgba(15, 39, 34, 0.68); border: 1px solid rgba(118, 245, 190, 0.2);
  display: flex; flex-direction: column; gap: 4px;
}
.lab-kpi-box.cyan { border-color: rgba(94, 224, 245, 0.28); }
.lab-kpi-box.amber { border-color: rgba(251, 191, 36, 0.3); }
.lab-kpi-box small { color: #8fb4a7; font-size: 11px; }
.lab-kpi-box strong { font-size: 20px; color: #effef6; font-variant-numeric: tabular-nums; }
.lab-kpi-box span { font-size: 11px; color: #7cefc0; }
.forecast-grid { display: grid; grid-template-columns: 1.55fr 1fr; gap: 16px; }
.four-col > div { display: grid; grid-template-columns: 1.5fr 1fr 1fr 1fr; gap: 8px; }
.highlight-row { background: rgba(118, 245, 190, 0.08); border-radius: 8px; }
.mini-stat-strip { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; font-size: 12px; color: #9ec0b5; margin-bottom: 10px; }
.mini-stat-strip b { color: #effff8; }
.compact-select { background: rgba(12, 32, 28, 0.9); color: #e8fbf3; border: 1px solid rgba(118, 245, 190, 0.28); border-radius: 10px; padding: 6px 10px; font-size: 12px; }
.action-callout {
  margin-top: 10px; padding: 10px 12px; border-radius: 12px;
  background: rgba(251, 191, 36, 0.1); border: 1px solid rgba(251, 191, 36, 0.32);
  display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: #ffecc2;
}
.action-callout.ok { background: rgba(118, 245, 190, 0.08); border-color: rgba(118, 245, 190, 0.25); color: #bff7dd; }
@media (max-width: 1024px) {
  .lab-kpi-row { grid-template-columns: repeat(2, 1fr); }
  .forecast-grid { grid-template-columns: 1fr; }
}
</style>
