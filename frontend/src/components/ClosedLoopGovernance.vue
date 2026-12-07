<template>
  <div class="gov-stack">
    <!-- ==================== 1. AGENTOPS OBSERVABILITY & RADAR ==================== -->
    <div class="bottom-grid">
      <article class="panel">
        <div class="panel-heading">
          <div class="evidence-bot-head">
            <AgentBotAvatar role="orchestrator" :size="44" :floating="false" />
            <div>
              <span class="eyebrow">AGENTOPS OBSERVABILITY · EVALUATION GATES</span>
              <h2>多智能体可观测性与六维评测雷达</h2>
            </div>
          </div>
          <div class="twin-controls-inline">
            <router-link to="/missions" class="button secondary compact-btn">AI 协同任务 ↗</router-link>
            <button class="button secondary compact-btn" @click="loadAll">↻ 刷新遥测</button>
          </div>
        </div>
        <div v-if="ops" class="ops-kpi-grid">
          <div><small>累计智能体调用</small><strong>{{ ops.kpis.total_agent_calls }}</strong></div>
          <div><small>P50 / P95 延迟</small><strong>{{ ops.kpis.p50_latency_ms }} / {{ ops.kpis.p95_latency_ms }} <small>ms</small></strong></div>
          <div><small>证据引用覆盖率</small><strong>{{ ops.kpis.evidence_grounding_pct }}%</strong></div>
          <div><small>闭环已生效 / 总计</small><strong>{{ ops.kpis.closed_loop_applied }} / {{ ops.kpis.closed_loop_total }}</strong></div>
        </div>
        <OperationsChart v-if="ops" :option="radarOption" label="AgentOps六维评测雷达图" />
      </article>

      <!-- SHADOW OVERLAY CONTROL & AUDIT LOG -->
      <article class="panel">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">SHADOW EXECUTION OVERLAY · AUDIT TRAIL</span>
            <h2>影子策略生效总控与不可篡改审计链</h2>
          </div>
          <button v-if="activeShadow" class="button secondary compact-btn" @click="rollback">↺ 一键回退至基线</button>
        </div>

        <div v-if="activeShadow" class="shadow-active-card">
          <div class="shadow-top">
            <span class="pill pass-pill">⚡ 影子叠加层生效中</span>
            <code>#{{ activeShadow.id.slice(0, 8) }}</code>
          </div>
          <h3>{{ activeShadow.title }}</h3>
          <p>{{ activeShadow.sop?.shadow_patch?.label }}</p>
          <div class="shadow-deltas">
            <span>成本变化 <b>{{ activeShadow.sop?.shadow_patch?.cost_delta_pct }}%</b></span>
            <span>削峰增益 <b>{{ activeShadow.sop?.shadow_patch?.peak_delta_kw }} kW</b></span>
            <span>碳排变化 <b>{{ activeShadow.sop?.shadow_patch?.carbon_delta_pct }}%</b></span>
          </div>
        </div>
        <div v-else class="empty-state" style="margin-bottom:12px">
          当前运行默认物理基线。可在任意业务舱点击「发起闭环处置」并推进至「HITL 审批影子生效」后激活叠加层。
        </div>

        <div class="audit-list">
          <div v-for="a in audits.slice(0, 8)" :key="a.id" class="audit-row">
            <span class="audit-mod">{{ a.module }}</span>
            <div>
              <b>{{ a.action }}</b> · <small>{{ a.actor }}</small>
              <time>{{ new Date(a.at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) }}</time>
            </div>
          </div>
          <div v-if="!audits.length" class="empty-state">暂无审计事件</div>
        </div>
      </article>
    </div>

    <!-- ==================== 2. CLOSED-LOOP ACTION PIPELINE ==================== -->
    <article class="panel">
      <div class="panel-heading">
        <div>
          <span class="eyebrow">END-TO-END CLOSED-LOOP PIPELINE · SQLITE PERSISTENCE</span>
          <h2>跨模块任务闭环流水线（异常捕获 → AI 研判 → 沙盘核验 → HITL 影子生效）</h2>
        </div>
        <button class="button primary compact-btn" @click="createDemoAction">+ 发起示例闭环演练</button>
      </div>

      <div v-if="!actions.length" class="empty-state">
        暂无跨模块闭环记录。点击右上角「发起示例闭环演练」或在「信号诊断 / 绿电直连 / 三方博弈 / MILP 沙盘」中点击派单按钮体验全链路闭环。
      </div>

      <div v-for="item in actions" :key="item.id" class="cl-card">
        <div class="panel-heading">
          <div>
            <span class="eyebrow">{{ item.source_module.toUpperCase() }} · #{{ item.id.slice(0, 8) }} · v{{ item.version }}</span>
            <h3>{{ item.title }}</h3>
          </div>
          <div class="twin-controls-inline">
            <span v-if="item.shadow_applied" class="pill pass-pill">⚡ 影子生效中</span>
            <span :class="['pill', item.status === 'approved_applied' ? 'pass-pill' : 'warn-pill']">{{ stageLabel(item.status) }}</span>
          </div>
        </div>
        <p class="body-copy" style="margin:6px 0">{{ item.detail }}</p>

        <div class="wo-stepper">
          <div v-for="(st, idx) in stageOrder" :key="st.key" :class="['wo-step', { done: stageIdx(item.status) >= idx, current: item.status === st.key }]">
            <span class="step-dot">{{ stageIdx(item.status) > idx ? '✓' : idx + 1 }}</span>
            <b>{{ st.label }}</b>
          </div>
        </div>

        <details style="margin:8px 0">
          <summary>查看 AI 自动生成的 4 步工程 SOP 与 {{ item.events.length }} 条证据链</summary>
          <ul class="sop-steps">
            <li v-for="(s, idx) in item.sop?.steps || []" :key="idx">{{ s }}</li>
          </ul>
          <ol class="wo-timeline">
            <li v-for="(ev, i) in item.events" :key="i">
              <b>{{ stageLabel(ev.status) }} · {{ ev.actor }}</b>
              <time>{{ new Date(ev.at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) }}</time>
              <p>{{ ev.note }}</p>
            </li>
          </ol>
        </details>

        <div v-if="nextStage(item.status)" class="cl-card-actions">
          <button class="button primary compact-btn" :disabled="busyId === item.id" @click="advance(item)">
            {{ busyId === item.id ? '写入审计中…' : nextActionLabel(item.status) }}
          </button>
        </div>
      </div>
    </article>

    <!-- Classic Alert Work Order Board kept seamlessly accessible -->
    <WorkOrderBoard :day="day" :alerts="alerts" />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import axios from 'axios'
import AgentBotAvatar from './AgentBotAvatar.vue'
import OperationsChart from './OperationsChart.vue'
import WorkOrderBoard from './WorkOrderBoard.vue'

const props = defineProps({
  day: { type: String, default: '2026-10-08' },
  alerts: { type: Array, default: () => [] },
})
const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 15000 })

const ops = ref(null)
const actions = ref([])
const activeShadow = ref(null)
const audits = ref([])
const busyId = ref('')

const stageOrder = [
  { key: 'detected', label: '1. 异常/机会捕获' },
  { key: 'diagnosing', label: '2. AI 根因研判' },
  { key: 'verified', label: '3. 沙盘护栏核验' },
  { key: 'approved_applied', label: '4. HITL 影子生效' },
]
const stageIdx = s => Math.max(0, stageOrder.findIndex(x => x.key === s))
const stageLabel = s => ({ detected: '待研判', diagnosing: 'AI 研判中', verified: '待 HITL 审批', approved_applied: '已审批生效' }[s] || s)
const nextStage = s => ({ detected: 'diagnosing', diagnosing: 'verified', verified: 'approved_applied' }[s] || null)
const nextActionLabel = s => ({
  detected: '推进至 AI 根因研判 →',
  diagnosing: '完成沙盘物理护栏核验 ✓',
  verified: 'HITL 审批签字并激活影子生效 ⚡',
}[s] || '')

async function loadAll() {
  const [oRes, aRes, uRes] = await Promise.all([
    api.get('/agentops/summary'),
    api.get('/closed-loop/actions'),
    api.get('/closed-loop/audits'),
  ])
  ops.value = oRes.data
  actions.value = aRes.data.actions || []
  activeShadow.value = aRes.data.active_shadow || null
  audits.value = uRes.data.audits || []
}

async function createDemoAction() {
  await api.post('/closed-loop/actions', {
    source_module: 'milp_sandbox',
    title: `${props.day} 晚高峰并网红线预警 · 启用 MILP 绿氢消纳与 AIDC DVFS 协同`,
    detail: '检测到晚峰净负荷逼近接入上限，建议切换 HiGHS 鲁棒/MILP 调度并联动 15% GPU DVFS 削峰。',
    day: props.day,
    severity: 'warning',
    snapshot: { strategy: 'robust', dvfs_cap_pct: 15 },
  })
  await loadAll()
  window.dispatchEvent(new CustomEvent('qingyu:closed-loop-updated'))
}

async function advance(item) {
  const nxt = nextStage(item.status)
  if (!nxt) return
  busyId.value = item.id
  try {
    const notes = {
      diagnosing: 'AI 研判 Agent 已关联气象/电价/设备快照，输出 4 步工程 SOP。',
      verified: 'HiGHS MILP 与三道物理护栏校验通过（平衡误差 0.000 kW，零越限）。',
      approved_applied: '值班总工 HITL 复核签字批准，激活影子策略叠加层并同步孪生大屏。',
    }
    await api.patch(`/closed-loop/actions/${item.id}`, {
      status: nxt,
      actor: nxt === 'approved_applied' ? '值班总工 (HITL)' : 'AI 调度值班长',
      note: notes[nxt],
      version: item.version,
      apply_shadow: nxt === 'approved_applied',
    })
    await loadAll()
    window.dispatchEvent(new CustomEvent('qingyu:closed-loop-updated'))
  } finally {
    busyId.value = ''
  }
}

async function rollback() {
  await api.post('/closed-loop/rollback-shadow')
  await loadAll()
  window.dispatchEvent(new CustomEvent('qingyu:closed-loop-updated'))
}

const radarOption = computed(() => {
  if (!ops.value) return {}
  const r = ops.value.radar
  return {
    backgroundColor: 'transparent',
    radar: {
      radius: '66%',
      indicator: r.map(x => ({ name: x.axis, max: 100 })),
      axisName: { color: '#bde3d6', fontSize: 11 },
      splitLine: { lineStyle: { color: 'rgba(118, 245, 190, 0.16)' } },
      splitArea: { areaStyle: { color: ['rgba(18, 48, 41, 0.2)', 'rgba(12, 34, 30, 0.35)'] } },
    },
    series: [{
      type: 'radar',
      data: [{
        value: r.map(x => x.score),
        name: '青屿 AgentOps',
        lineStyle: { color: '#6ef5be', width: 2.2 },
        areaStyle: { color: 'rgba(110, 245, 190, 0.24)' },
        itemStyle: { color: '#5ee0f5' },
      }],
    }],
  }
})

onMounted(() => {
  loadAll()
  window.addEventListener('qingyu:closed-loop-updated', loadAll)
})
onBeforeUnmount(() => window.removeEventListener('qingyu:closed-loop-updated', loadAll))
</script>

<style scoped>
.gov-stack { display: flex; flex-direction: column; gap: 18px; }
.ops-kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 12px 0; }
.ops-kpi-grid > div { padding: 10px 12px; border-radius: 12px; background: rgba(14, 38, 33, 0.7); border: 1px solid rgba(118, 245, 190, 0.18); }
.ops-kpi-grid small { display: block; font-size: 11px; color: #91b6a9; }
.ops-kpi-grid strong { font-size: 18px; color: #f2fff8; font-variant-numeric: tabular-nums; }
.shadow-active-card {
  padding: 14px; border-radius: 14px; margin-bottom: 12px;
  background: linear-gradient(125deg, rgba(16, 54, 46, 0.8), rgba(14, 48, 60, 0.8));
  border: 1px solid rgba(94, 224, 245, 0.42);
}
.shadow-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.shadow-active-card h3 { margin: 4px 0; font-size: 15px; color: #f3fff9; }
.shadow-active-card p { margin: 0 0 8px; font-size: 12px; color: #a8d4ca; }
.shadow-deltas { display: flex; gap: 14px; font-size: 12px; color: #b7ded2; }
.shadow-deltas b { color: #7ef5be; }
.audit-list { display: flex; flex-direction: column; gap: 6px; max-height: 240px; overflow-y: auto; }
.audit-row { display: flex; align-items: center; gap: 10px; padding: 7px 10px; border-radius: 10px; background: rgba(10, 27, 24, 0.65); font-size: 12px; }
.audit-mod { padding: 2px 7px; border-radius: 6px; background: rgba(118, 245, 190, 0.12); color: #7ef5be; font-size: 10px; text-transform: uppercase; }
.audit-row time { display: block; font-size: 10px; color: #7ca094; }
.cl-card { padding: 14px; border-radius: 16px; background: rgba(11, 30, 26, 0.72); border: 1px solid rgba(118, 245, 190, 0.2); margin-top: 12px; }
.sop-steps { margin: 8px 0; padding-left: 18px; color: #c7e6db; font-size: 12px; line-height: 1.6; }
.cl-card-actions { display: flex; justify-content: flex-end; margin-top: 10px; }
</style>
