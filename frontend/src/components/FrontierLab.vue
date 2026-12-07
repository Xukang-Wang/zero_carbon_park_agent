<template>
  <div class="frontier-lab">
    <!-- Sub-Navigation Pillar Tabs -->
    <div class="frontier-tabs" role="tablist" aria-label="前沿实验室子模块">
      <button v-for="t in tabs" :key="t.id" role="tab" :aria-selected="activeTab === t.id" :class="['frontier-tab', { active: activeTab === t.id }]" @click="activeTab = t.id">
        <span class="tab-badge">{{ t.tag }}</span>
        <b>{{ t.label }}</b>
        <small>{{ t.sub }}</small>
      </button>
    </div>

    <div v-if="loading" class="loading-panel">正在初始化构网摇摆方程、SOP 柔性配网、PINN 热电孪生与博弈议事厅…</div>

    <template v-else>
      <!-- ==================== TAB 1: GRID-FORMING (GFM) & SOFT OPEN POINT (SOP) ==================== -->
      <section v-if="activeTab === 'grid'" class="frontier-section">
        <div class="frontier-two-col">
          <!-- Left: Grid-Forming VSG Frequency Ride-Through -->
          <article class="panel gfm-panel">
            <div class="panel-heading">
              <div>
                <span class="eyebrow">GRID-SIDE FRONTIER · VIRTUAL SYNCHRONOUS MACHINE (VSG)</span>
                <h2>构网型变流器 (GFM) vs 跟网型 (GFL) 弱电网频率穿越</h2>
              </div>
              <span :class="['pill', gfm?.gfm_passed ? 'pass-pill' : 'warn-pill']">
                GFM 最低频 {{ gfm?.gfm_nadir_hz }} Hz · {{ gfm?.gfm_passed ? '稳定穿越 ✓' : '边界预警' }}
              </span>
            </div>

            <!-- One-Click Chaos Disturbance Presets -->
            <div class="chaos-bar">
              <span>混沌扰动注入：</span>
              <button class="chaos-btn" @click="applyGfmPreset(25, 6, 18, 1.8)">⚡ 常规弱网 25% 冲击</button>
              <button class="chaos-btn warn" @click="applyGfmPreset(40, 8, 24, 1.3)">🌪 极弱网 SCR=1.3 + 40% 骤降</button>
              <button class="chaos-btn cyan" @click="applyGfmPreset(30, 12, 30, 1.5)">🛡️ 高惯量 H=12s 强构网</button>
            </div>

            <div class="frontier-sliders">
              <label>负荷/光伏冲击幅度 <b>{{ gfmForm.disturbance_pct }}%</b><input type="range" v-model.number="gfmForm.disturbance_pct" min="10" max="48" step="1" @change="runGfm" /></label>
              <label>构网虚拟惯量 (H) <b>{{ gfmForm.inertia_h }} s</b><input type="range" v-model.number="gfmForm.inertia_h" min="2" max="14" step="0.5" @change="runGfm" /></label>
              <label>电网短路比 (SCR) <b>{{ gfmForm.scr }}</b><input type="range" v-model.number="gfmForm.scr" min="1.1" max="4.5" step="0.1" @change="runGfm" /></label>
            </div>

            <div class="mini-kpi-3" v-if="gfm">
              <div class="mk-box danger"><span>GFL 跟网最低频</span><b>{{ gfm.gfl_nadir_hz }} Hz</b><small>{{ gfm.gfl_trip_risk ? '⚠ 触发低频切机风险' : '安全' }}</small></div>
              <div class="mk-box ok"><span>GFM 构网最低频</span><b>{{ gfm.gfm_nadir_hz }} Hz</b><small>抬升 +{{ gfm.nadir_improvement_hz }} Hz</small></div>
              <div class="mk-box cyan"><span>GFM 最大频率变化率</span><b>{{ gfm.gfm_max_rocof_hz_s }} Hz/s</b><small>vs GFL {{ gfm.gfl_max_rocof_hz_s }} Hz/s</small></div>
            </div>

            <OperationsChart :option="gfmChart" label="GFM与GFL弱电网频率穿越对比曲线" />
          </article>

          <!-- Right: Soft Open Point (SOP) 3-Feeder Flexible Distribution Network -->
          <article class="panel sop-panel">
            <div class="panel-heading">
              <div>
                <span class="eyebrow">ACTIVE DISTRIBUTION · SOFT OPEN POINT (SOP)</span>
                <h2>智能软开关 (SOP) 三馈线柔性互联与电压治理</h2>
              </div>
              <label class="reflex-toggle">
                <input type="checkbox" v-model="sopForm.sop_enabled" @change="runSop" />
                <span>{{ sopForm.sop_enabled ? 'SOP 柔性互联已开启' : '传统辐射状断开' }}</span>
              </label>
            </div>

            <div class="frontier-sliders" style="grid-template-columns:1fr">
              <label>
                馈线 B 午间高比例光伏反送倍率 <b>{{ sopForm.pv_surge_pct }}%</b>
                <input type="range" v-model.number="sopForm.pv_surge_pct" min="60" max="210" step="10" @change="runSop" />
              </label>
            </div>

            <!-- Interactive SVG 3-Feeder SOP Topology -->
            <div class="sop-svg-box" v-if="sop">
              <svg viewBox="0 0 520 220" class="sop-svg" role="img" aria-label="三馈线智能软开关柔性互联拓扑图">
                <defs>
                  <filter id="sop-glow" x="-30%" y="-30%" width="160%" height="160%">
                    <feGaussianBlur stdDeviation="3.5" result="b" />
                    <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
                  </filter>
                </defs>
                <!-- Main Substation Bus -->
                <rect x="20" y="20" width="26" height="180" rx="6" fill="#13332b" stroke="#6ee8b8" stroke-width="1.2" />
                <text x="33" y="110" text-anchor="middle" fill="#aef5cc" font-size="9" transform="rotate(-90 33 110)" letter-spacing="2">110kV 变电站</text>

                <!-- 3 Feeder Lines -->
                <g v-for="(fd, idx) in sop.feeders" :key="fd.id" :transform="`translate(0, ${45 + idx * 65})`">
                  <line x1="46" y1="0" x2="290" y2="0" :stroke="voltageColor(sopForm.sop_enabled ? fd.v_sop : fd.v_open)" stroke-width="3" />
                  <rect x="112" y="-20" width="164" height="40" rx="8" fill="#0b1f1a" :stroke="voltageColor(sopForm.sop_enabled ? fd.v_sop : fd.v_open)" stroke-width="1.3" />
                  <text x="124" y="-3" fill="#e6f8ed" font-size="10.5" font-weight="550">{{ fd.name }}</text>
                  <text x="124" y="13" :fill="voltageColor(sopForm.sop_enabled ? fd.v_sop : fd.v_open)" font-size="10" font-family="monospace">
                    电压 {{ sopForm.sop_enabled ? fd.v_sop : fd.v_open }} p.u. {{ voltageStatus(sopForm.sop_enabled ? fd.v_sop : fd.v_open) }}
                  </text>
                </g>

                <!-- Back-to-Back VSC Soft Open Point Bridge -->
                <path d="M 290 45 L 365 45 L 365 175 L 290 175 M 290 110 L 365 110" fill="none" :stroke="sopForm.sop_enabled ? '#67e8f9' : '#2a4640'" :stroke-width="sopForm.sop_enabled ? 2.8 : 1.5" :stroke-dasharray="sopForm.sop_enabled ? undefined : '5 5'" :filter="sopForm.sop_enabled ? 'url(#sop-glow)' : undefined" />
                <template v-if="sopForm.sop_enabled">
                  <circle r="4" fill="#d4fbff" filter="url(#sop-glow)"><animateMotion path="M 290 110 L 365 110 L 365 45 L 290 45" dur="1.4s" repeatCount="indefinite" /></circle>
                  <circle r="4" fill="#a8ffda" filter="url(#sop-glow)"><animateMotion path="M 290 110 L 365 110 L 365 175 L 290 175" dur="1.6s" repeatCount="indefinite" /></circle>
                </template>
                <rect x="382" y="70" width="122" height="80" rx="11" :fill="sopForm.sop_enabled ? '#0e3642' : '#10211d'" :stroke="sopForm.sop_enabled ? '#67e8f9' : '#35564d'" stroke-width="1.5" />
                <text x="443" y="96" text-anchor="middle" :fill="sopForm.sop_enabled ? '#9cf2ff' : '#7b9e93'" font-size="11" font-weight="600">VSC-SOP 柔直桥</text>
                <text x="443" y="116" text-anchor="middle" fill="#e6fbff" font-size="12" font-family="monospace">互济 {{ sop.sop_transfer_mw }} MW</text>
                <text x="443" y="136" text-anchor="middle" fill="#8ef5be" font-size="9.5">降损 {{ sop.loss_reduction_pct }}%</text>
              </svg>
            </div>

            <div class="mini-kpi-3" v-if="sop">
              <div class="mk-box cyan"><span>SOP 跨馈线互济</span><b>{{ sop.sop_transfer_mw }} MW</b><small>消除光伏反送阻塞</small></div>
              <div class="mk-box ok"><span>配网网损降幅</span><b>-{{ sop.loss_reduction_pct }}%</b><small>{{ sop.loss_open_kw }} → {{ sop.loss_sop_kw }} kW</small></div>
              <div class="mk-box" :class="sop.sop_violations === 0 ? 'ok' : 'danger'"><span>节点电压越限数</span><b>{{ sopForm.sop_enabled ? sop.sop_violations : sop.open_violations }} 处</b><small>安全域 0.95–1.05 p.u.</small></div>
            </div>
            <p class="method-note">{{ sop?.physics_note }}</p>
          </article>
        </div>
      </section>

      <!-- ==================== TAB 2: HYBRID MULTI-TIMESCALE BESS + PINN THERMAL TWIN ==================== -->
      <section v-else-if="activeTab === 'bess'" class="frontier-section">
        <!-- 5-Layer Hybrid Multi-Timescale Storage Spectrum -->
        <article class="panel">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">STORAGE-SIDE FRONTIER · MULTI-TIMESCALE HYBRID MATRIX</span>
              <h2>五维混合储能矩阵（毫秒飞轮 · 构网锂电 · 全钒液流 · PEM 绿氢 · V2G 车网互动）</h2>
            </div>
            <label class="v2g-slider-inline">
              <span>V2G 接入电动车辆 <b>{{ bessForm.v2g_ev_count }} 辆</b></span>
              <input type="range" v-model.number="bessForm.v2g_ev_count" min="0" max="400" step="20" @change="runBess" />
            </label>
          </div>
          <div class="hybrid-grid" v-if="bess">
            <div v-for="layer in bess.hybrid_layers" :key="layer.id" class="hybrid-card" :style="{ borderTopColor: layer.color }">
              <span class="layer-time" :style="{ color: layer.color }">{{ layer.timescale }}</span>
              <h3>{{ layer.name }}</h3>
              <p>{{ layer.role }}</p>
              <div class="layer-nums">
                <div><small>峰值功率</small><b>{{ fmt(layer.peak_kw, 0) }} kW</b></div>
                <div><small>日吞吐/容量</small><b>{{ fmt(layer.energy_mwh, 2) }} MWh</b></div>
                <div><small>度电成本</small><b>{{ layer.lcoe_cny }} 元</b></div>
              </div>
            </div>
          </div>
        </article>

        <!-- PINN Thermal-Electrochemical BMS Digital Twin & Fault Injection -->
        <article class="panel pinn-panel" v-if="bess">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">PHYSICS-INFORMED NEURAL NETWORK · BMS THERMAL RUNAWAY GUARD</span>
              <h2>电池数字孪生（一阶 RC + PINN 物理残差热失控提前预警）</h2>
            </div>
            <div class="twin-controls-inline">
              <span class="pill cyan-pill">PINN 代理推理 {{ bess.pinn_bms.inference_ms }} ms（较 FEM 加速 {{ bess.pinn_bms.speedup_factor }}）</span>
              <span :class="['pill', bess.pinn_bms.early_warn_hour ? 'warn-pill' : 'pass-pill']">{{ bess.pinn_bms.status }}</span>
            </div>
          </div>

          <div class="chaos-bar">
            <span>电池热电故障注入演练：</span>
            <button :class="['chaos-btn', { on: bessForm.fault_mode === 'healthy' }]" @click="setFault('healthy')">✓ 健康正常工况</button>
            <button :class="['chaos-btn warn', { on: bessForm.fault_mode === 'micro_short' }]" @click="setFault('micro_short')">🔥 注入电芯内部微短路</button>
            <button :class="['chaos-btn cyan', { on: bessForm.fault_mode === 'cooling_loss' }]" @click="setFault('cooling_loss')">❄️ 注入液冷回路流量衰减</button>
          </div>

          <div class="mini-kpi-3">
            <div class="mk-box" :class="bess.pinn_bms.max_residual_c >= 3 ? 'danger' : 'ok'">
              <span>最大 PINN 温升残差</span>
              <b>+{{ bess.pinn_bms.max_residual_c }} °C</b>
              <small>预警阈值 ΔT ≥ {{ bess.pinn_bms.pinn_residual_threshold_c }} °C</small>
            </div>
            <div class="mk-box cyan">
              <span>PINN 首次提前拦截时刻</span>
              <b>{{ bess.pinn_bms.early_warn_hour || '无异常' }}</b>
              <small>远早于 45°C 硬件热失控阈值</small>
            </div>
            <div class="mk-box ok">
              <span>数字孪生加速比</span>
              <b>{{ bess.pinn_bms.speedup_factor }}</b>
              <small>PINN {{ bess.pinn_bms.inference_ms }}ms vs 数值求解 {{ bess.pinn_bms.numerical_fem_ms }}ms</small>
            </div>
          </div>
          <OperationsChart :option="pinnChart" label="PINN电池热电孪生实测与残差预警曲线" />
        </article>
      </section>

      <!-- ==================== TAB 3: MULTI-AGENT ADVERSARIAL DEBATE ARENA ==================== -->
      <section v-else-if="activeTab === 'debate'" class="frontier-section">
        <article class="panel debate-arena">
          <div class="panel-heading">
            <div class="evidence-bot-head">
              <AgentBotAvatar role="orchestrator" :state="debateBusy ? 'running' : 'idle'" :size="48" />
              <div>
                <span class="eyebrow">AI-NATIVE MULTI-AGENT ADVERSARIAL DEBATE · SSE LIVE CONSENSUS</span>
                <h2>多智能体对抗博弈议事厅（经济套利 vs 零碳 CFE vs 构网物理护栏）</h2>
              </div>
            </div>
            <div class="twin-controls-inline">
              <select v-model="debateScenario" :disabled="debateBusy" aria-label="选择博弈议题">
                <option value="negative_lmp_overvoltage">议题 1：午间现货负电价 (-0.14元) + 光伏馈线过电压</option>
                <option value="weak_grid_frequency_dip">议题 2：弱网 25% 频率跌落 + 电芯微短路热残差</option>
              </select>
              <button class="button primary" :disabled="debateBusy" @click="startDebate">
                {{ debateBusy ? '三方 Agent 激辩仲裁中…' : '⚡ 启动三方博弈仲裁' }}
              </button>
            </div>
          </div>

          <div v-if="debateTitle" class="debate-topic-banner">
            <span>当前博弈危机场景</span>
            <b>{{ debateTitle }}</b>
          </div>

          <!-- 3-Column Debating AI Robot Pods -->
          <div class="debate-pods">
            <div v-for="pod in debateTurns" :key="pod.agent" class="debate-pod" :class="`pod-${pod.role}`">
              <div class="pod-head">
                <AgentBotAvatar :role="pod.role" :state="pod.role === 'risk' ? 'reflexion' : 'completed'" :size="46" :floating="false" />
                <div>
                  <span class="eyebrow">ROUND 0{{ pod.round }} · {{ pod.stance }}</span>
                  <h3>{{ pod.agent }}</h3>
                </div>
                <time>{{ pod.elapsed_ms }} ms</time>
              </div>
              <p class="pod-proposal">{{ pod.proposal }}</p>
              <div class="pod-kpis">
                <span v-for="(val, k) in pod.kpi" :key="k"><i>{{ k }}</i><b>{{ val }}</b></span>
              </div>
            </div>
          </div>

          <!-- Chief Arbitrator Pareto Consensus Box -->
          <div v-if="debateConsensus" class="consensus-box">
            <div class="consensus-head">
              <AgentBotAvatar role="orchestrator" state="completed" :size="54" />
              <div>
                <span class="eyebrow">CHIEF ARBITRATOR CONSENSUS · {{ debateConsensus.mode === 'llm_arbitrated' ? 'LLM 仲裁' : 'HiGHS 帕累托共识' }}</span>
                <h3>{{ debateConsensus.verdict }}</h3>
              </div>
            </div>
            <div class="consensus-bars">
              <div v-for="(score, label) in debateConsensus.scores" :key="label" class="c-bar-item">
                <span>{{ label }} <b>{{ score }}/100</b></span>
                <div><i :style="{ width: score + '%' }"></i></div>
              </div>
            </div>
            <div class="consensus-metrics">
              <div v-for="m in debateConsensus.metrics" :key="m.label">
                <span>{{ m.label }}</span>
                <b>{{ m.value }}</b>
              </div>
            </div>
            <div style="display:flex;justify-content:flex-end;margin-top:12px">
              <button class="button primary compact-btn" @click="adoptConsensusToClosedLoop">
                → 采纳帕累托共识并派发闭环工单
              </button>
            </div>
          </div>
        </article>
      </section>

      <!-- ==================== TAB 4: SPOT MARKET NEGATIVE LMP & CFD HEDGING ==================== -->
      <section v-else class="frontier-section">
        <article class="panel" v-if="bess">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">ELECTRICITY SPOT MARKET · NEGATIVE LMP & CFD HEDGING</span>
              <h2>电力现货节点边际电价 (LMP) · 午间负电价捕获与中长期差价合约对冲</h2>
            </div>
            <span class="pill pass-pill">午间负电价 {{ bess.spot_market.negative_price_hours }} 小时 · 额外套利 +{{ fmt(bess.spot_market.est_spot_extra_revenue_cny, 0) }} 元/日</span>
          </div>
          <div class="mini-kpi-3" style="margin-top:16px">
            <div class="mk-box cyan"><span>午间现货负电价窗口</span><b>{{ bess.spot_market.negative_price_hours }} 小时</b><small>充电/制氢/算力可获反向电费补贴</small></div>
            <div class="mk-box ok"><span>现货+负电价捕获增量收益</span><b>+{{ fmt(bess.spot_market.est_spot_extra_revenue_cny, 0) }} 元</b><small>对比静态目录分时电价</small></div>
            <div class="mk-box"><span>中长期 CfD 差价合约对冲比例</span><b>{{ bess.spot_market.cfd_hedge_ratio_pct }}%</b><small>锁定现货极端尖峰电价敞口</small></div>
          </div>
          <OperationsChart :option="spotChart" label="固定分时电价与现货节点边际电价对比曲线" />
        </article>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import axios from 'axios'
import OperationsChart from './OperationsChart.vue'
import AgentBotAvatar from './AgentBotAvatar.vue'

const props = defineProps({ day: String })
const api = axios.create({ baseURL: '/api/v1/frontier', timeout: 20000 })
const fmt = (n, d = 1) => Number.isFinite(Number(n)) ? Number(n).toLocaleString('zh-CN', { minimumFractionDigits: d, maximumFractionDigits: d }) : '—'

const tabs = [
  { id: 'grid', tag: 'GRID', label: '构网 GFM & 软开关 SOP', sub: '弱网惯量穿越 · 柔性配网' },
  { id: 'bess', tag: 'BESS', label: '混合储能 & PINN 热电孪生', sub: '五维长时矩阵 · 微短路预警' },
  { id: 'debate', tag: 'AI ARENA', label: '多 Agent 对抗博弈议事厅', sub: '三方 SSE 激辩 · 帕累托仲裁' },
  { id: 'spot', tag: 'MARKET', label: '电力现货负电价 & CfD', sub: 'LMP 负电价捕获 · 风险对冲' },
]
const activeTab = ref('grid')
const loading = ref(true)

const gfmForm = ref({ disturbance_pct: 25, inertia_h: 6, damping_d: 18, scr: 1.8 })
const sopForm = ref({ pv_surge_pct: 140, sop_enabled: true })
const bessForm = ref({ fault_mode: 'micro_short', v2g_ev_count: 120 })
const gfm = ref(null), sop = ref(null), bess = ref(null)

// Debate Arena state
const debateScenario = ref('negative_lmp_overvoltage')
const debateBusy = ref(false), debateTitle = ref(''), debateTurns = ref([]), debateConsensus = ref(null)
let debateAbort = null

const voltageColor = (v) => (v > 1.05 || v < 0.95) ? '#ff8b78' : '#7ef5be'
const voltageStatus = (v) => v > 1.05 ? '⚠ 过电压' : v < 0.95 ? '⚠ 低电压' : '✓ 达标'

function adoptConsensusToClosedLoop() {
  if (!debateConsensus.value) return
  window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
    detail: {
      source_module: 'frontier_debate',
      title: `采纳三方博弈共识：${debateConsensus.value.verdict.slice(0, 48)}`,
      detail: `${debateTitle.value} → ${debateConsensus.value.verdict}`,
      day: props.day || '2026-10-08',
      severity: 'warning',
      snapshot: { scenario: debateScenario.value, scores: debateConsensus.value.scores },
    },
  }))
}

async function runGfm() {
  gfm.value = (await api.post('/gfm', gfmForm.value)).data
}
function applyGfmPreset(dp, h, d, scr) {
  gfmForm.value = { disturbance_pct: dp, inertia_h: h, damping_d: d, scr }
  runGfm()
}
async function runSop() {
  sop.value = (await api.post('/sop', sopForm.value)).data
}
async function runBess() {
  bess.value = (await api.post('/hybrid-bess', { day: props.day, ...bessForm.value })).data
}
function setFault(mode) {
  bessForm.value.fault_mode = mode
  runBess()
}

async function startDebate() {
  if (debateAbort) debateAbort.abort()
  debateAbort = new AbortController()
  debateBusy.value = true
  debateTurns.value = []
  debateConsensus.value = null
  try {
    const res = await fetch('/api/v1/frontier/debate/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_key: debateScenario.value, use_llm: false }),
      signal: debateAbort.signal,
    })
    const reader = res.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buf = ''
    const delay = (ms) => new Promise((r) => setTimeout(r, ms))
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buf += decoder.decode(value, { stream: true })
      const blocks = buf.split('\n\n')
      buf = blocks.pop() || ''
      for (const b of blocks) {
        const lines = b.split('\n')
        const ev = lines.find(l => l.startsWith('event:'))?.slice(6).trim()
        const raw = lines.find(l => l.startsWith('data:'))?.slice(5).trim()
        if (!ev || !raw) continue
        const payload = JSON.parse(raw)
        if (ev === 'debate_init') debateTitle.value = payload.title
        else if (ev === 'debate_turn') {
          await delay(320)
          debateTurns.value.push(payload)
        } else if (ev === 'debate_consensus') {
          await delay(360)
          debateConsensus.value = payload
        }
      }
    }
  } catch { /* cancelled */ } finally {
    debateBusy.value = false
  }
}

const gfmChart = computed(() => {
  const rows = gfm.value?.series || []
  return {
    backgroundColor: 'transparent',
    color: ['#ff8b78', '#7ef5be', '#67e8f9'],
    tooltip: { trigger: 'axis', backgroundColor: '#0e241d', borderColor: '#3a6e59', textStyle: { color: '#ecfff4' } },
    legend: { bottom: 0, textStyle: { color: '#9abca9', fontSize: 11 } },
    grid: { top: 24, left: 54, right: 20, bottom: 50 },
    xAxis: { type: 'category', data: rows.map(r => r.t_sec + 's'), axisLine: { lineStyle: { color: '#2b4d3e' } } },
    yAxis: { type: 'value', min: 48.8, max: 50.2, splitLine: { lineStyle: { color: '#1e382e', type: 'dashed' } } },
    series: [
      {
        name: 'GFL 跟网模式 (Hz)',
        type: 'line',
        smooth: 0.25,
        showSymbol: false,
        lineStyle: { width: 2, type: 'dashed' },
        markLine: { silent: true, lineStyle: { color: '#f59e7a', type: 'dotted' }, data: [{ yAxis: 49.5, name: '低频红线 49.5Hz' }] },
        data: rows.map(r => r.gfl_hz),
      },
      { name: 'GFM 构网模式 (VSG, Hz)', type: 'line', smooth: 0.25, showSymbol: false, lineStyle: { width: 2.8 }, areaStyle: { opacity: 0.1 }, data: rows.map(r => r.gfm_hz) },
    ],
  }
})

const pinnChart = computed(() => {
  const rows = bess.value?.pinn_bms?.series || []
  return {
    backgroundColor: 'transparent',
    color: ['#ff9c70', '#67e8f9', '#fbbf24'],
    tooltip: { trigger: 'axis', backgroundColor: '#0e241d', borderColor: '#3a6e59', textStyle: { color: '#ecfff4' } },
    legend: { bottom: 0, textStyle: { color: '#9abca9', fontSize: 11 } },
    grid: { top: 26, left: 50, right: 50, bottom: 50 },
    xAxis: { type: 'category', data: rows.map(r => r.hour), axisLine: { lineStyle: { color: '#2b4d3e' } } },
    yAxis: [
      { type: 'value', name: '温度 (°C)', min: 22, splitLine: { lineStyle: { color: '#1e382e', type: 'dashed' } } },
      { type: 'value', name: 'PINN残差 (°C)', min: 0, splitLine: { show: false } },
    ],
    series: [
      { name: '实测电芯温度 (°C)', type: 'line', smooth: 0.25, showSymbol: false, lineStyle: { width: 2.5 }, data: rows.map(r => r.t_measured_c) },
      { name: 'PINN 物理预期温度 (°C)', type: 'line', smooth: 0.25, showSymbol: false, lineStyle: { width: 2, type: 'dashed' }, data: rows.map(r => r.t_pinn_expected_c) },
      {
        name: 'PINN 热残差 ΔT (°C)',
        type: 'bar',
        yAxisIndex: 1,
        barMaxWidth: 16,
        itemStyle: { opacity: 0.55 },
        markLine: { silent: true, lineStyle: { color: '#fbbf24', type: 'dashed' }, data: [{ yAxis: 3.0, name: '预警线 +3°C' }] },
        data: rows.map(r => r.thermal_residual_c),
      },
    ],
  }
})

const spotChart = computed(() => {
  const rows = bess.value?.spot_market?.series || []
  return {
    backgroundColor: 'transparent',
    color: ['#94a3b8', '#67e8f9'],
    tooltip: { trigger: 'axis', backgroundColor: '#0e241d', borderColor: '#3a6e59', textStyle: { color: '#ecfff4' } },
    legend: { bottom: 0, textStyle: { color: '#9abca9', fontSize: 11 } },
    grid: { top: 24, left: 54, right: 20, bottom: 50 },
    xAxis: { type: 'category', data: rows.map(r => r.hour), axisLine: { lineStyle: { color: '#2b4d3e' } } },
    yAxis: { type: 'value', name: '元 / kWh', splitLine: { lineStyle: { color: '#1e382e', type: 'dashed' } } },
    series: [
      { name: '目录分时电价 (TOU)', type: 'line', step: 'middle', showSymbol: false, lineStyle: { type: 'dashed', width: 1.8 }, data: rows.map(r => r.tou_cny) },
      {
        name: '电力现货 LMP (含午间负电价)',
        type: 'line',
        smooth: 0.25,
        showSymbol: false,
        lineStyle: { width: 2.5 },
        areaStyle: { opacity: 0.14 },
        markLine: { silent: true, lineStyle: { color: '#7ef5be', type: 'dashed' }, data: [{ yAxis: 0, name: '零电价红线' }] },
        data: rows.map(r => r.spot_lmp_cny),
      },
    ],
  }
})

onMounted(async () => {
  loading.value = true
  try {
    await Promise.all([runGfm(), runSop(), runBess()])
    startDebate()
  } finally {
    loading.value = false
  }
})
onBeforeUnmount(() => debateAbort?.abort())
</script>

<style scoped>
.frontier-tabs { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 18px; }
.frontier-tab {
  text-align: left;
  padding: 14px 16px;
  border-radius: 12px;
  background: rgba(10, 26, 21, 0.8);
  border: 1px solid rgba(82, 162, 128, 0.26);
  color: #cbe6d6;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.frontier-tab:hover { border-color: rgba(118, 240, 186, 0.52); transform: translateY(-2px); }
.frontier-tab.active {
  background: linear-gradient(135deg, rgba(22, 64, 52, 0.9), rgba(12, 34, 34, 0.94));
  border-color: #7ef5be;
  box-shadow: 0 10px 26px rgba(18, 102, 74, 0.28);
}
.tab-badge { font-family: monospace; font-size: 9px; letter-spacing: 1.5px; color: #67e8f9; }
.frontier-tab b { font-size: 13px; color: #f0fff6; font-weight: 560; }
.frontier-tab small { font-size: 10.5px; color: #8cb2a0; }

.frontier-two-col { display: grid; grid-template-columns: 1.15fr 1fr; gap: 18px; }
.chaos-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 14px 0 8px; font-size: 11px; color: #8eb4a2; }
.chaos-btn {
  padding: 5px 11px;
  border-radius: 999px;
  font-size: 10.5px;
  border: 1px solid rgba(114, 240, 184, 0.36);
  background: rgba(16, 44, 34, 0.72);
  color: #d6fce4;
}
.chaos-btn.warn { border-color: rgba(245, 168, 96, 0.45); background: rgba(74, 42, 22, 0.58); color: #ffe0b8; }
.chaos-btn.cyan { border-color: rgba(103, 232, 249, 0.45); background: rgba(16, 52, 66, 0.65); color: #cff8ff; }
.chaos-btn.on, .chaos-btn:hover { transform: translateY(-1px); filter: brightness(1.18); box-shadow: 0 0 12px rgba(118, 240, 190, 0.25); }

.frontier-sliders { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 12px 0; }
.frontier-sliders label { font-size: 11px; color: #9fc4b2; display: flex; flex-direction: column; gap: 7px; }
.frontier-sliders b { color: #eafff2; font-family: monospace; }

.mini-kpi-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 12px 0 14px; }
.mk-box { padding: 11px 12px; border-radius: 10px; background: rgba(10, 27, 22, 0.8); border: 1px solid rgba(82, 164, 130, 0.28); }
.mk-box.ok { border-color: rgba(110, 242, 180, 0.48); }
.mk-box.danger { border-color: rgba(242, 124, 102, 0.55); background: rgba(68, 26, 22, 0.45); }
.mk-box.cyan { border-color: rgba(103, 232, 249, 0.45); }
.mk-box span { display: block; font-size: 10px; color: #8cb2a0; }
.mk-box b { display: block; font-size: 19px; color: #f2fff7; font-family: monospace; margin: 5px 0 3px; }
.mk-box small { display: block; font-size: 9.5px; color: #84aa98; }

.sop-svg-box { margin: 10px 0 14px; border-radius: 11px; background: rgba(7, 19, 16, 0.88); border: 1px solid rgba(82, 168, 136, 0.28); padding: 8px; }
.sop-svg { width: 100%; display: block; }

.v2g-slider-inline { display: inline-flex; align-items: center; gap: 10px; font-size: 11px; color: #a4cbd6; }
.v2g-slider-inline b { color: #d8f8ff; font-family: monospace; }
.hybrid-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; margin-top: 16px; }
.hybrid-card {
  padding: 15px 14px;
  border-radius: 11px;
  background: rgba(10, 26, 21, 0.84);
  border: 1px solid rgba(82, 162, 128, 0.26);
  border-top-width: 3px;
  display: flex;
  flex-direction: column;
}
.layer-time { font-family: monospace; font-size: 9.5px; letter-spacing: 1px; }
.hybrid-card h3 { margin: 7px 0 6px; font-size: 13px; color: #f0fff6; }
.hybrid-card p { margin: 0 0 12px; font-size: 10.5px; color: #8cb2a0; line-height: 1.6; flex: 1; }
.layer-nums { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding-top: 10px; border-top: 1px solid rgba(76, 146, 118, 0.2); }
.layer-nums small { display: block; font-size: 9px; color: #7aa390; }
.layer-nums b { display: block; font-size: 11.5px; font-family: monospace; color: #e8fff0; margin-top: 2px; }
.cyan-pill { border-color: rgba(103, 232, 249, 0.45); color: #bdf6ff; background: rgba(18, 58, 72, 0.45); }

/* Multi-Agent Debate Arena */
.debate-topic-banner {
  margin: 16px 0;
  padding: 12px 16px;
  border-radius: 10px;
  background: linear-gradient(90deg, rgba(64, 42, 22, 0.48), rgba(16, 44, 38, 0.65));
  border: 1px solid rgba(242, 184, 96, 0.4);
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.debate-topic-banner span { font-size: 10px; font-family: monospace; padding: 3px 8px; border-radius: 5px; background: rgba(245, 178, 86, 0.2); color: #ffd98e; }
.debate-topic-banner b { font-size: 13px; color: #fff5df; }

.debate-pods { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 16px 0; }
.debate-pod {
  padding: 16px;
  border-radius: 12px;
  background: rgba(10, 26, 22, 0.86);
  border: 1px solid rgba(86, 174, 138, 0.34);
  animation: podIn 0.32s ease-out;
}
.debate-pod.pod-risk { border-color: rgba(245, 168, 96, 0.58); background: linear-gradient(155deg, rgba(58, 32, 20, 0.48), rgba(12, 26, 22, 0.9)); }
.debate-pod.pod-economics { border-color: rgba(245, 210, 115, 0.45); }
.debate-pod.pod-carbon { border-color: rgba(118, 245, 186, 0.48); }
@keyframes podIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.pod-head { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.pod-head h3 { margin: 3px 0 0; font-size: 13.5px; }
.pod-head time { margin-left: auto; font-size: 9.5px; font-family: monospace; color: #7ea896; }
.pod-proposal { font-size: 11.5px; line-height: 1.75; color: #d0eadc; margin: 0 0 12px; }
.pod-kpis { display: flex; flex-wrap: wrap; gap: 6px; padding-top: 10px; border-top: 1px solid rgba(82, 158, 126, 0.22); }
.pod-kpis span { font-size: 10px; padding: 3px 8px; border-radius: 6px; background: rgba(14, 38, 31, 0.8); border: 1px solid rgba(86, 168, 134, 0.3); }
.pod-kpis i { font-style: normal; color: #8cb2a0; margin-right: 4px; }
.pod-kpis b { font-family: monospace; color: #eefff4; }

.consensus-box {
  margin-top: 16px;
  padding: 18px 20px;
  border-radius: 13px;
  background: linear-gradient(125deg, rgba(20, 62, 48, 0.88), rgba(12, 34, 38, 0.92));
  border: 1px solid rgba(118, 245, 192, 0.58);
  box-shadow: 0 12px 34px rgba(18, 110, 78, 0.28);
  animation: podIn 0.35s ease-out;
}
.consensus-head { display: flex; align-items: center; gap: 14px; margin-bottom: 14px; }
.consensus-head h3 { margin: 5px 0 0; font-size: 15px; color: #f2fff7; }
.consensus-bars { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 14px; }
.c-bar-item span { display: flex; justify-content: space-between; font-size: 11px; color: #b6d8c6; margin-bottom: 6px; }
.c-bar-item b { color: #a8ffc8; font-family: monospace; }
.c-bar-item > div { height: 7px; border-radius: 999px; background: rgba(10, 26, 22, 0.8); overflow: hidden; }
.c-bar-item i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #67e8f9, #8ef5be); }
.consensus-metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.consensus-metrics > div { padding: 10px 12px; border-radius: 8px; background: rgba(8, 22, 18, 0.72); border: 1px solid rgba(98, 206, 158, 0.3); }
.consensus-metrics span { display: block; font-size: 9.5px; color: #8cb4a2; }
.consensus-metrics b { display: block; font-size: 13px; font-family: monospace; color: #ebfff3; margin-top: 4px; }

@media (max-width: 1150px) {
  .frontier-tabs, .hybrid-grid { grid-template-columns: repeat(2, 1fr); }
  .frontier-two-col, .debate-pods { grid-template-columns: 1fr; }
}
@media (max-width: 720px) {
  .frontier-tabs, .hybrid-grid, .mini-kpi-3, .frontier-sliders, .consensus-bars, .consensus-metrics { grid-template-columns: 1fr; }
}
</style>
